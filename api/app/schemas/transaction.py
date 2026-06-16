from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.enums import TransactionSource
from app.schemas.common import MoneyStr


class TransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    org_id: UUID
    bank_account_id: UUID | None
    source: TransactionSource
    value_date: date
    amount: MoneyStr
    currency: str
    description: str
    category: str | None
    created_at: datetime


class TransactionListResponse(BaseModel):
    items: list[TransactionRead]
    next_cursor: str | None
    has_next: bool
