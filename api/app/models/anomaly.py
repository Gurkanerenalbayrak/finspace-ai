import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, OrgScopedMixin, TimestampMixin, UUIDPkMixin
from app.models.enums import AnomalySeverity


class Anomaly(UUIDPkMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "anomalies"

    rule_code: Mapped[str] = mapped_column(String, index=True)
    severity: Mapped[AnomalySeverity] = mapped_column(
        SAEnum(AnomalySeverity, name="anomaly_severity")
    )
    explanation: Mapped[str] = mapped_column(Text)
    related_entity_type: Mapped[str | None] = mapped_column(String)
    related_entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
