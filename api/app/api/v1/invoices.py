from datetime import UTC, date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_org_id
from app.db.session import get_db
from app.models import Invoice
from app.models.enums import InvoiceDirection, InvoiceStatus
from app.schemas.invoice import InvoiceListResponse, InvoiceRead

router = APIRouter(prefix="/invoices", tags=["invoices"])

_MAX_LIMIT = 200
_DEFAULT_LIMIT = 50


@router.get("", response_model=InvoiceListResponse)
async def list_invoices(
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
    limit: int = Query(_DEFAULT_LIMIT, ge=1, le=_MAX_LIMIT),
    cursor: str | None = Query(None, description="ISO datetime of last seen created_at"),
    direction: InvoiceDirection | None = Query(None),
    status: InvoiceStatus | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
) -> InvoiceListResponse:
    q = select(Invoice).where(Invoice.org_id == org_id).options(selectinload(Invoice.lines))

    if cursor:
        cursor_ts = datetime.fromisoformat(cursor).replace(tzinfo=UTC)
        q = q.where(Invoice.created_at < cursor_ts)
    if direction:
        q = q.where(Invoice.direction == direction)
    if status:
        q = q.where(Invoice.status == status)
    if date_from:
        q = q.where(Invoice.issue_date >= date_from)
    if date_to:
        q = q.where(Invoice.issue_date <= date_to)

    q = q.order_by(Invoice.created_at.desc()).limit(limit + 1)

    result = await session.execute(q)
    rows = list(result.scalars().all())

    has_next = len(rows) > limit
    items = rows[:limit]
    next_cursor = items[-1].created_at.isoformat() if has_next and items else None

    return InvoiceListResponse(
        items=[InvoiceRead.model_validate(r) for r in items],
        next_cursor=next_cursor,
        has_next=has_next,
    )
