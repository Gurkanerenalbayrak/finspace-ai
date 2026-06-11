from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPkMixin


class Organization(UUIDPkMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String)
    tax_id: Mapped[str | None] = mapped_column(String, unique=True)
    base_currency: Mapped[str] = mapped_column(String(3), default="TRY", server_default="TRY")
