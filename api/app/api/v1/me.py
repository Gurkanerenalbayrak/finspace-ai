from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import audit
from app.core.deps import get_current_org_id, get_current_user
from app.core.privacy import mask_email, mask_tax_id
from app.db.session import get_db
from app.models import User
from app.models.invoice import Invoice
from app.models.organization import Organization
from app.models.transaction import Transaction

router = APIRouter(prefix="/me", tags=["me"])


@router.get("/data-export")
async def data_export(
    current_user: User = Depends(get_current_user),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    org = await session.get(Organization, org_id)

    txn_count_result = await session.execute(
        select(func.count()).where(Transaction.org_id == org_id)
    )
    txn_count = txn_count_result.scalar_one()

    inv_count_result = await session.execute(select(func.count()).where(Invoice.org_id == org_id))
    inv_count = inv_count_result.scalar_one()

    await audit.record(
        session,
        org_id=org_id,
        actor=current_user.email,
        action="user.data_exported",
        entity="User",
        entity_id=current_user.id,
    )
    await session.commit()

    return {
        "user": {
            "id": str(current_user.id),
            "email": mask_email(current_user.email),
            "full_name": current_user.full_name,
            "role": current_user.role.value,
            "is_active": current_user.is_active,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        },
        "organization": {
            "id": str(org.id) if org else None,
            "name": org.name if org else None,
            "tax_id": mask_tax_id(org.tax_id) if org and org.tax_id else None,
            "base_currency": org.base_currency if org else None,
            "data_retention_days": org.data_retention_days if org else None,
        },
        "summary": {
            "transaction_count": txn_count,
            "invoice_count": inv_count,
        },
    }


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    current_user: User = Depends(get_current_user),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> None:
    user = await session.merge(current_user)
    user.email = f"deleted_{current_user.id}@removed.finspace"
    user.full_name = "Kullanıcı Silindi"
    user.is_active = False

    await audit.record(
        session,
        org_id=org_id,
        actor=str(current_user.id),
        action="user.anonymized",
        entity="User",
        entity_id=current_user.id,
    )
    await session.commit()
