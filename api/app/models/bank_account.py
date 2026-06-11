from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, OrgScopedMixin, TimestampMixin, UUIDPkMixin


class BankAccount(UUIDPkMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "bank_accounts"
    __table_args__ = (UniqueConstraint("org_id", "iban", name="uq_bank_accounts_org_iban"),)

    bank_name: Mapped[str] = mapped_column(String)
    account_name: Mapped[str] = mapped_column(String)
    iban: Mapped[str | None] = mapped_column(String)
    currency: Mapped[str] = mapped_column(String(3), default="TRY", server_default="TRY")
