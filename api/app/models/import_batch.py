from typing import Any

from sqlalchemy import Enum as SAEnum
from sqlalchemy import Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, OrgScopedMixin, TimestampMixin, UUIDPkMixin
from app.models.enums import ImportBatchStatus, TransactionSource


class ImportBatch(UUIDPkMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "import_batches"

    source: Mapped[TransactionSource] = mapped_column(
        SAEnum(TransactionSource, name="transaction_source")
    )
    status: Mapped[ImportBatchStatus] = mapped_column(
        SAEnum(ImportBatchStatus, name="import_batch_status"),
        default=ImportBatchStatus.RECEIVED,
    )
    file_path: Mapped[str] = mapped_column(String)
    original_filename: Mapped[str | None] = mapped_column(String)
    row_count: Mapped[int | None] = mapped_column(Integer)
    error_count: Mapped[int | None] = mapped_column(Integer)
    errors: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
