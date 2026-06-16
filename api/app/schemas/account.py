from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class BankAccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    org_id: UUID
    bank_name: str
    account_name: str
    iban: str | None
    currency: str
    created_at: datetime
