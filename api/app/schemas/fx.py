from pydantic import BaseModel

from app.schemas.common import MoneyStr


class FXExposureRow(BaseModel):
    currency: str
    receivable: MoneyStr
    payable: MoneyStr
    net_exposure: MoneyStr
