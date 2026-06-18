import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.core.audit import record
from app.core.storage import download_bytes
from app.ingestion.cashflow_marker import mark_invoices_as_cashflow_entries
from app.ingestion.csv_parser import RowError, UnknownTemplateError, parse_bank_statement
from app.ingestion.dedup import filter_duplicates
from app.ingestion.efatura_parser import FileError, InvalidEFaturaError, parse_efatura_batch
from app.ingestion.efatura_persister import InvoiceError, persist_invoices
from app.ingestion.normalizer import normalize_rows
from app.models import ImportBatch, Organization
from app.models.enums import ImportBatchStatus
from app.observability.metrics import IMPORT_BATCHES_TOTAL
from app.workers.celery_app import celery_app


@asynccontextmanager
async def _worker_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a fresh engine + session per Celery task.

    asyncio.run() spawns a new event loop for each task. asyncpg connections
    are loop-bound, so a module-level engine accumulates connections tied to
    dead loops and raises 'Future attached to a different loop'.

    Creating the engine inside asyncio.run() ensures every connection belongs
    to the current loop. NullPool means no connection is retained after the
    context exits, so there is nothing to become stale.
    """
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            yield session
    finally:
        await engine.dispose()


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
        IMPORT_BATCHES_TOTAL.labels(source=batch.source.value, status=batch.status.value).inc()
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
    IMPORT_BATCHES_TOTAL.labels(source=batch.source.value, status=batch.status.value).inc()
    refresh_materialized_views.delay()
    scan_anomalies.apply_async(args=[str(batch.org_id)], countdown=5)


@celery_app.task(name="ingestion.process_import_batch")  # type: ignore[untyped-decorator]
def process_import_batch(import_batch_id: str) -> None:
    async def _run() -> None:
        async with _worker_session() as session:
            await run_import_batch(session, UUID(import_batch_id))

    asyncio.run(_run())


async def run_efatura_batch(session: AsyncSession, import_batch_id: UUID) -> None:
    """Parse, persist and cashflow-mark invoices for an e-Fatura ImportBatch.

    Updates `ImportBatch.status` (received -> processing -> done/failed) and
    writes a summary AuditLog entry, mirroring `run_import_batch`. A single
    invalid e-Fatura XML fails the whole batch; bad zip members (T4.1) and
    invoices whose direction can't be resolved (T4.2) are tolerated and
    collected into `ImportBatch.errors` (the batch still ends `done`).
    """
    batch = await session.get(ImportBatch, import_batch_id)
    if batch is None:
        return

    batch.status = ImportBatchStatus.PROCESSING
    await session.commit()

    content = await download_bytes(batch.file_path)

    try:
        parsed = parse_efatura_batch(content, filename=batch.original_filename)
    except InvalidEFaturaError as exc:
        batch.status = ImportBatchStatus.FAILED
        batch.row_count = 0
        batch.error_count = 1
        batch.errors = [
            FileError(filename=batch.original_filename or "", message=str(exc)).model_dump()
        ]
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
        IMPORT_BATCHES_TOTAL.labels(source=batch.source.value, status=batch.status.value).inc()
        return

    persisted = await persist_invoices(
        session, batch.org_id, parsed.invoices, import_batch_id=batch.id
    )
    cashflow_entries = await mark_invoices_as_cashflow_entries(session, persisted.created_invoices)

    errors: list[FileError | InvoiceError] = [*parsed.errors, *persisted.errors]
    batch.status = ImportBatchStatus.DONE
    batch.row_count = len(parsed.invoices)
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
            "created_count": len(persisted.created_invoices),
            "skipped_count": persisted.skipped_count,
            "cashflow_entries_count": len(cashflow_entries),
        },
    )
    await session.commit()
    IMPORT_BATCHES_TOTAL.labels(source=batch.source.value, status=batch.status.value).inc()
    refresh_materialized_views.delay()
    scan_anomalies.apply_async(args=[str(batch.org_id)], countdown=5)


@celery_app.task(name="ingestion.process_efatura_batch")  # type: ignore[untyped-decorator]
def process_efatura_batch(import_batch_id: str) -> None:
    async def _run() -> None:
        async with _worker_session() as session:
            await run_efatura_batch(session, UUID(import_batch_id))

    asyncio.run(_run())


_MATERIALIZED_VIEWS = [
    "mv_daily_cash_position",
    "mv_cashflow_by_category",
    "mv_ar_aging",
]


@celery_app.task(name="workers.refresh_materialized_views")  # type: ignore[untyped-decorator]
def refresh_materialized_views() -> None:
    async def _run() -> None:
        async with _worker_session() as session:
            for mv in _MATERIALIZED_VIEWS:
                await session.execute(text(f"REFRESH MATERIALIZED VIEW {mv}"))
            await session.commit()

    asyncio.run(_run())


@celery_app.task(name="workers.scan_anomalies")  # type: ignore[untyped-decorator]
def scan_anomalies(org_id_str: str) -> None:
    from app.anomaly.engine import AnomalyScanner

    async def _run() -> None:
        async with _worker_session() as session:
            scanner = AnomalyScanner(session, UUID(org_id_str))
            new_anomalies = await scanner.scan()
        if new_anomalies:
            send_alerts.apply_async(
                args=[org_id_str, [str(a.id) for a in new_anomalies]],
                countdown=2,
            )

    asyncio.run(_run())


@celery_app.task(name="workers.send_alerts")  # type: ignore[untyped-decorator]
def send_alerts(org_id_str: str, anomaly_ids: list[str]) -> None:
    from sqlalchemy import select as sa_select

    from app.core import audit
    from app.core.alerting import dispatch_alert
    from app.models.anomaly import Anomaly
    from app.models.enums import AnomalySeverity
    from app.models.org_alert_config import OrgAlertConfig

    _SEVERITY_RANK = {AnomalySeverity.LOW: 0, AnomalySeverity.MEDIUM: 1, AnomalySeverity.HIGH: 2}

    async def _run() -> None:
        org_id = UUID(org_id_str)
        async with _worker_session() as session:
            cfg_result = await session.execute(
                sa_select(OrgAlertConfig).where(OrgAlertConfig.org_id == org_id)
            )
            config = cfg_result.scalar_one_or_none()
            if not config or not config.enabled:
                return

            for aid in anomaly_ids:
                anomaly = await session.get(Anomaly, UUID(aid))
                if not anomaly:
                    continue
                if _SEVERITY_RANK[anomaly.severity] < _SEVERITY_RANK[config.alert_min_severity]:
                    continue
                alerts = await dispatch_alert(session, org_id, anomaly, config)
                for a in alerts:
                    await audit.record(
                        session,
                        org_id=org_id,
                        actor="system",
                        action="alert.dispatched",
                        entity="Alert",
                        entity_id=a.id,
                        payload={"channel": a.channel, "rule_code": anomaly.rule_code},
                    )
            await session.commit()

    asyncio.run(_run())


@celery_app.task(name="workers.execute_reminder")  # type: ignore[untyped-decorator]
def execute_reminder(approval_request_id: str) -> None:
    from sqlalchemy import select as sa_select

    from app.core.alerting import _dispatch_email_sync
    from app.models.approval_request import ApprovalRequest
    from app.models.enums import ApprovalStatus
    from app.models.org_alert_config import OrgAlertConfig

    async def _run() -> None:
        async with _worker_session() as session:
            req = await session.get(ApprovalRequest, UUID(approval_request_id))
            if req is None or req.status != ApprovalStatus.APPROVED:
                return

            cfg_result = await session.execute(
                sa_select(OrgAlertConfig).where(OrgAlertConfig.org_id == req.org_id)
            )
            config = cfg_result.scalar_one_or_none()
            sent = False
            if config and config.email_to:
                reminder_text = str(req.payload.get("reminder_text", ""))
                subject = f"[Finspace] Hatırlatma: {req.payload.get('invoice_number', '')}"
                sent = _dispatch_email_sync(config.email_to, subject, reminder_text)

            await record(
                session,
                org_id=req.org_id,
                actor="system",
                action="approval.executed",
                entity="ApprovalRequest",
                entity_id=req.id,
                payload={"sent": sent, "action": req.action},
            )
            await session.commit()

    asyncio.run(_run())


@celery_app.task(name="workers.scan_all_anomalies")  # type: ignore[untyped-decorator]
def scan_all_anomalies() -> None:
    from sqlalchemy import select as sa_select

    from app.anomaly.engine import AnomalyScanner
    from app.models import Organization

    async def _run() -> None:
        async with _worker_session() as session:
            result = await session.execute(sa_select(Organization.id))
            org_ids = list(result.scalars().all())

        for org_id in org_ids:
            async with _worker_session() as session:
                scanner = AnomalyScanner(session, org_id)
                await scanner.scan()

    asyncio.run(_run())
