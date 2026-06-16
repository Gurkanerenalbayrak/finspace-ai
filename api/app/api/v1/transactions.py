from datetime import UTC, date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.db.session import get_db
from app.models import Transaction
from app.schemas.transaction import TransactionListResponse, TransactionRead

router = APIRouter(prefix="/transactions", tags=["transactions"])

_MAX_LIMIT = 200
_DEFAULT_LIMIT = 50


@router.get("", response_model=TransactionListResponse)
async def list_transactions(
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
    limit: int = Query(_DEFAULT_LIMIT, ge=1, le=_MAX_LIMIT),
    cursor: str | None = Query(None, description="ISO datetime of last seen created_at"),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    category: str | None = Query(None),
    account_id: UUID | None = Query(None),
) -> TransactionListResponse:
    q = select(Transaction).where(Transaction.org_id == org_id)

    if cursor:
        cursor_ts = datetime.fromisoformat(cursor).replace(tzinfo=UTC)
        q = q.where(Transaction.created_at < cursor_ts)
    if date_from:
        q = q.where(Transaction.value_date >= date_from)
    if date_to:
        q = q.where(Transaction.value_date <= date_to)
    if category:
        q = q.where(Transaction.category == category)
    if account_id:
        q = q.where(Transaction.bank_account_id == account_id)

    q = q.order_by(Transaction.created_at.desc()).limit(limit + 1)

    result = await session.execute(q)
    rows = list(result.scalars().all())

    has_next = len(rows) > limit
    items = rows[:limit]
    next_cursor = items[-1].created_at.isoformat() if has_next and items else None

    return TransactionListResponse(
        items=[TransactionRead.model_validate(r) for r in items],
        next_cursor=next_cursor,
        has_next=has_next,
    )
