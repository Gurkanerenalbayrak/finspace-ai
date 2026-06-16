from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import record
from app.core.rbac import require_role
from app.core.storage import upload_bytes
from app.db.session import get_db
from app.models import ImportBatch, User
from app.models.enums import ImportBatchStatus, TransactionSource, UserRole
from app.schemas.import_batch import ImportBatchRead
from app.workers.tasks import process_efatura_batch, process_import_batch

router = APIRouter(prefix="/imports", tags=["imports"])

MAX_UPLOAD_SIZE = 20 * 1024 * 1024  # 20 MB
_require_owner_or_finance = require_role(UserRole.OWNER, UserRole.FINANCE)


@router.post("", response_model=ImportBatchRead, status_code=status.HTTP_201_CREATED)
async def create_import(
    file: UploadFile = File(...),
    source: TransactionSource = Form(TransactionSource.BANK_CSV),
    current_user: User = Depends(_require_owner_or_finance),
    session: AsyncSession = Depends(get_db),
) -> ImportBatch:
    org_id = current_user.org_id
    content = await file.read()
    if not content:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Empty file")
    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File too large")

    batch = ImportBatch(
        org_id=org_id,
        source=source,
        status=ImportBatchStatus.RECEIVED,
        file_path="",
        original_filename=file.filename,
    )
    session.add(batch)
    await session.flush()

    key = f"{org_id}/{batch.id}/{file.filename or 'upload'}"
    await upload_bytes(key, content, file.content_type)
    batch.file_path = key

    await record(
        session,
        org_id=org_id,
        actor=str(current_user.id),
        action="import_batch.create",
        entity="ImportBatch",
        entity_id=batch.id,
        source_ref=key,
        payload={"original_filename": file.filename, "source": source.value},
    )

    await session.commit()
    # The second flush (above) UPDATEs file_path, which expires updated_at
    # via its onupdate=func.now() server default — reload before serializing.
    await session.refresh(batch)
    if source == TransactionSource.EFATURA:
        process_efatura_batch.delay(str(batch.id))
    else:
        process_import_batch.delay(str(batch.id))
    return batch
