from datetime import date

from pydantic import BaseModel

from app.schemas.common import MoneyStr


class ForecastWeekSchema(BaseModel):
    week_start: date
    week_end: date
    currency: str
    planned_net: MoneyStr
    base_net: MoneyStr
    optimistic_net: MoneyStr
    pessimistic_net: MoneyStr
    base_closing: MoneyStr
    optimistic_closing: MoneyStr
    pessimistic_closing: MoneyStr
