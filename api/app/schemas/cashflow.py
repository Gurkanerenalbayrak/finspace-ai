from datetime import date

from pydantic import BaseModel

from app.models.enums import InvoiceDirection
from app.schemas.common import MoneyStr


class DailyPositionRow(BaseModel):
    date: date
    currency: str
    inflows: MoneyStr
    outflows: MoneyStr
    net: MoneyStr
    closing_balance: MoneyStr


class CategoryFlowRow(BaseModel):
    category: str
    currency: str
    total_inflow: MoneyStr
    total_outflow: MoneyStr
    transaction_count: int


class AgingRow(BaseModel):
    direction: InvoiceDirection
    bucket: str
    currency: str
    invoice_count: int
    total_amount: MoneyStr
