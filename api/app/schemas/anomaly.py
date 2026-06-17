from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import AnomalySeverity


class AnomalySchema(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    rule_code: str
    severity: AnomalySeverity
    explanation: str
    related_entity_type: str | None
    related_entity_id: UUID | None
    created_at: datetime
