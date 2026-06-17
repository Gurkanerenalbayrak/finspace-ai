from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import AlertStatus, AnomalySeverity


class AnomalyEmbedded(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    rule_code: str
    severity: AnomalySeverity
    explanation: str


class AlertSchema(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    anomaly_id: UUID
    channel: str
    status: AlertStatus
    sent_at: datetime | None
    acknowledged_at: datetime | None
    resolved_at: datetime | None
    created_at: datetime
    anomaly: AnomalyEmbedded


class OrgAlertConfigSchema(BaseModel):
    model_config = {"from_attributes": True}

    enabled: bool
    alert_min_severity: AnomalySeverity
    throttle_minutes: int
    slack_webhook_url: str | None
    generic_webhook_url: str | None
    email_to: str | None


class OrgAlertConfigUpdateSchema(BaseModel):
    enabled: bool | None = None
    alert_min_severity: AnomalySeverity | None = None
    throttle_minutes: int | None = Field(None, ge=5, le=1440)
    slack_webhook_url: str | None = None
    generic_webhook_url: str | None = None
    email_to: str | None = None
