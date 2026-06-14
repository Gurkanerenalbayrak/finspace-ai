from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.enums import ImportBatchStatus, TransactionSource


class ImportBatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    org_id: UUID
    source: TransactionSource
    status: ImportBatchStatus
    file_path: str
    original_filename: str | None
    row_count: int | None
    error_count: int | None
    errors: list[dict[str, Any]] | None
    created_at: datetime
    updated_at: datetime
