from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.db.session import get_db
from app.models import BankAccount
from app.schemas.account import BankAccountRead

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("", response_model=list[BankAccountRead])
async def list_accounts(
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> list[BankAccount]:
    result = await session.execute(
        select(BankAccount).where(BankAccount.org_id == org_id).order_by(BankAccount.created_at)
    )
    return list(result.scalars().all())
