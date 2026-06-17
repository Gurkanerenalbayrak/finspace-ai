from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import audit
from app.core.deps import get_current_org_id
from app.core.rbac import require_role
from app.db.session import get_db, org_scoped
from app.models import User
from app.models.approval_request import ApprovalRequest
from app.models.enums import ApprovalStatus, UserRole
from app.schemas.approval import ApprovalRejectBody, ApprovalRequestSchema
from app.workers.tasks import execute_reminder

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("", response_model=list[ApprovalRequestSchema])
async def list_approvals(
    status_filter: ApprovalStatus | None = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    org_id: UUID = Depends(get_current_org_id),
    _user: User = Depends(require_role(UserRole.OWNER, UserRole.FINANCE)),
    session: AsyncSession = Depends(get_db),
) -> list[ApprovalRequest]:
    q = org_scoped(ApprovalRequest, org_id).order_by(ApprovalRequest.created_at.desc()).limit(limit)
    if status_filter is not None:
        q = q.where(ApprovalRequest.status == status_filter)
    result = await session.execute(q)
    return list(result.scalars().all())


@router.post("/{approval_id}/approve", response_model=ApprovalRequestSchema)
async def approve_request(
    approval_id: UUID,
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_role(UserRole.OWNER)),
    session: AsyncSession = Depends(get_db),
) -> ApprovalRequest:
    req = await _get_pending(approval_id, org_id, session)
    req.status = ApprovalStatus.APPROVED
    req.reviewed_by = current_user.id
    req.reviewed_at = datetime.now(UTC).replace(tzinfo=None)

    await audit.record(
        session,
        org_id=org_id,
        actor=current_user.email,
        action="approval.approved",
        entity="ApprovalRequest",
        entity_id=req.id,
        payload={"action": req.action, "entity_type": req.entity_type},
    )
    await session.commit()
    await session.refresh(req)

    execute_reminder.delay(str(req.id))
    return req


@router.post("/{approval_id}/reject", response_model=ApprovalRequestSchema)
async def reject_request(
    approval_id: UUID,
    body: ApprovalRejectBody,
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_role(UserRole.OWNER)),
    session: AsyncSession = Depends(get_db),
) -> ApprovalRequest:
    req = await _get_pending(approval_id, org_id, session)
    req.status = ApprovalStatus.REJECTED
    req.reviewed_by = current_user.id
    req.reviewed_at = datetime.now(UTC).replace(tzinfo=None)
    req.rejection_reason = body.rejection_reason

    await audit.record(
        session,
        org_id=org_id,
        actor=current_user.email,
        action="approval.rejected",
        entity="ApprovalRequest",
        entity_id=req.id,
        payload={
            "action": req.action,
            "entity_type": req.entity_type,
            "reason": body.rejection_reason,
        },
    )
    await session.commit()
    await session.refresh(req)
    return req


async def _get_pending(approval_id: UUID, org_id: UUID, session: AsyncSession) -> ApprovalRequest:
    result = await session.execute(
        org_scoped(ApprovalRequest, org_id).where(ApprovalRequest.id == approval_id)
    )
    req = result.scalars().first()
    if req is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Onay talebi bulunamadı")
    if req.status != ApprovalStatus.PENDING:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Talep zaten {req.status.value} durumunda",
        )
    return req
