import asyncio
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import record
from app.core.storage import download_bytes
from app.db.session import AsyncSessionLocal
from app.ingestion.csv_parser import RowError, UnknownTemplateError, parse_bank_statement
from app.ingestion.dedup import filter_duplicates
from app.ingestion.normalizer import normalize_rows
from app.models import ImportBatch, Organization
from app.models.enums import ImportBatchStatus
from app.workers.celery_app import celery_app


async def run_import_batch(session: AsyncSession, import_batch_id: UUID) -> None:
    """Parse, normalize, dedup and persist transactions for an ImportBatch.

    Updates `ImportBatch.status` (received -> processing -> done/failed) and
    writes a summary AuditLog entry. An unrecognized file format fails the
    whole batch; per-row parse/normalize errors are tolerated and collected
    into `ImportBatch.errors` (the batch still ends `done`).
    """
    batch = await session.get(ImportBatch, import_batch_id)
    if batch is None:
        return

    batch.status = ImportBatchStatus.PROCESSING
    await session.commit()

    content = await download_bytes(batch.file_path)

    try:
        parsed = parse_bank_statement(content, filename=batch.original_filename)
    except UnknownTemplateError as exc:
        batch.status = ImportBatchStatus.FAILED
        batch.row_count = 0
        batch.error_count = 1
        batch.errors = [RowError(row_number=0, message=str(exc)).model_dump()]
        await record(
            session,
            org_id=batch.org_id,
            actor="system",
            action="import_batch.process",
            entity="ImportBatch",
            entity_id=batch.id,
            payload={"status": "failed", "reason": str(exc)},
        )
        await session.commit()
        return

    org = await session.get(Organization, batch.org_id)
    currency = org.base_currency if org else "TRY"

    normalized = normalize_rows(
        parsed,
        org_id=batch.org_id,
        bank_account_id=None,
        import_batch_id=batch.id,
        currency=currency,
    )
    dedup = await filter_duplicates(session, batch.org_id, normalized.transactions)
    session.add_all(dedup.new_transactions)

    errors = parsed.errors + normalized.errors
    batch.status = ImportBatchStatus.DONE
    batch.row_count = len(parsed.rows)
    batch.error_count = len(errors)
    batch.errors = [e.model_dump() for e in errors] if errors else None

    await record(
        session,
        org_id=batch.org_id,
        actor="system",
        action="import_batch.process",
        entity="ImportBatch",
        entity_id=batch.id,
        payload={
            "status": "done",
            "row_count": batch.row_count,
            "error_count": batch.error_count,
            "created_count": len(dedup.new_transactions),
            "skipped_count": dedup.skipped_count,
        },
    )
    await session.commit()


@celery_app.task(name="ingestion.process_import_batch")  # type: ignore[untyped-decorator]
def process_import_batch(import_batch_id: str) -> None:
    async def _run() -> None:
        async with AsyncSessionLocal() as session:
            await run_import_batch(session, UUID(import_batch_id))

    asyncio.run(_run())
