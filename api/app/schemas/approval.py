from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.enums import ApprovalStatus


class ApprovalRequestSchema(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    org_id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID | None
    action: str
    payload: dict[str, object]
    status: ApprovalStatus
    requested_by: uuid.UUID
    reviewed_by: uuid.UUID | None
    reviewed_at: datetime | None
    rejection_reason: str | None
    created_at: datetime
    updated_at: datetime


class ApprovalRejectBody(BaseModel):
    rejection_reason: str = ""
