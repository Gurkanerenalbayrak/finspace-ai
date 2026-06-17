from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, OrgScopedMixin, TimestampMixin, UUIDPkMixin
from app.models.enums import AlertStatus

if TYPE_CHECKING:
    from app.models.anomaly import Anomaly


class Alert(UUIDPkMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "alerts"

    anomaly_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("anomalies.id", ondelete="CASCADE"), index=True
    )
    channel: Mapped[str] = mapped_column(String)
    status: Mapped[AlertStatus] = mapped_column(
        SAEnum(AlertStatus, name="alert_status"), default=AlertStatus.OPEN
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    anomaly: Mapped[Anomaly] = relationship("Anomaly", lazy="raise", viewonly=True)
