import uuid
from datetime import date

from pydantic import BaseModel

from app.schemas.common import MoneyStr


class ARWorklistItem(BaseModel):
    invoice_id: uuid.UUID
    invoice_number: str
    counterparty_name: str
    total_amount: MoneyStr
    currency: str
    due_date: date | None
    overdue_days: int
    risk_score: MoneyStr


class ReminderResponse(BaseModel):
    invoice_id: uuid.UUID
    reminder_text: str
