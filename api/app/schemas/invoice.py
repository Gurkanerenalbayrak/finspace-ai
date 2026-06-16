from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.enums import InvoiceDirection, InvoiceStatus
from app.schemas.common import MoneyStr


class InvoiceLineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    description: str
    quantity: MoneyStr
    unit_price: MoneyStr
    tax_rate: MoneyStr
    line_total: MoneyStr


class InvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    org_id: UUID
    direction: InvoiceDirection
    invoice_number: str
    issue_date: date
    due_date: date | None
    currency: str
    subtotal_amount: MoneyStr
    tax_amount: MoneyStr
    total_amount: MoneyStr
    status: InvoiceStatus
    lines: list[InvoiceLineRead]
    created_at: datetime


class InvoiceListResponse(BaseModel):
    items: list[InvoiceRead]
    next_cursor: str | None
    has_next: bool
