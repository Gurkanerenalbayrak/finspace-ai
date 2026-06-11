from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, OrgScopedMixin, TimestampMixin, UUIDPkMixin


class Counterparty(UUIDPkMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "counterparties"
    __table_args__ = (UniqueConstraint("org_id", "tax_id", name="uq_counterparties_org_tax_id"),)

    tax_id: Mapped[str] = mapped_column(String)
    name: Mapped[str] = mapped_column(String)
    email: Mapped[str | None] = mapped_column(String)
