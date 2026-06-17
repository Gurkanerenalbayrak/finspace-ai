from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPkMixin
from app.models.enums import AnomalySeverity


class OrgAlertConfig(UUIDPkMixin, TimestampMixin, Base):
    __tablename__ = "org_alert_configs"

    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    alert_min_severity: Mapped[AnomalySeverity] = mapped_column(
        SAEnum(AnomalySeverity, name="anomaly_severity", create_type=False),
        default=AnomalySeverity.MEDIUM,
    )
    throttle_minutes: Mapped[int] = mapped_column(Integer, default=60)
    slack_webhook_url: Mapped[str | None] = mapped_column(String, nullable=True)
    generic_webhook_url: Mapped[str | None] = mapped_column(String, nullable=True)
    email_to: Mapped[str | None] = mapped_column(String, nullable=True)
