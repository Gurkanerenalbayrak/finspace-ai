from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.storage import ensure_bucket, upload_bytes
from app.db.session import org_scoped
from app.models import ImportBatch, Organization, Transaction
from app.models.enums import ImportBatchStatus, TransactionSource
from app.workers.tasks import run_import_batch

ISBANK_HEADER = "Tarih;Açıklama;Borç;Alacak;Bakiye\n"


def _isbank_csv(*rows: str) -> bytes:
    return (ISBANK_HEADER + "".join(rows)).encode("cp1254")


async def _make_batch(
    db_session: AsyncSession, org: Organization, content: bytes, filename: str = "statement.csv"
) -> ImportBatch:
    await ensure_bucket()
    batch = ImportBatch(
        org_id=org.id,
        source=TransactionSource.BANK_CSV,
        status=ImportBatchStatus.RECEIVED,
        file_path="",
        original_filename=filename,
    )
    db_session.add(batch)
    await db_session.flush()

    key = f"{org.id}/{batch.id}/{filename}"
    await upload_bytes(key, content, "text/csv")
    batch.file_path = key
    await db_session.commit()
    return batch


async def test_happy_path_creates_transactions_and_marks_done(
    db_session: AsyncSession, org: Organization
) -> None:
    content = _isbank_csv(
        "01.01.2026;Kira Ödemesi;1.500,00;;8.500,00\n",
        "02.01.2026;Müşteri Tahsilatı;;3.250,75;11.750,75\n",
    )
    batch = await _make_batch(db_session, org, content)

    await run_import_batch(db_session, batch.id)

    assert batch.status == ImportBatchStatus.DONE
    assert batch.row_count == 2
    assert batch.error_count == 0
    assert batch.errors is None

    rows = (await db_session.execute(org_scoped(Transaction, org.id))).scalars().all()
    assert sorted(t.amount for t in rows) == [Decimal("-1500.00"), Decimal("3250.75")]
    assert all(t.currency == org.base_currency for t in rows)
    assert all(t.import_batch_id == batch.id for t in rows)


async def test_malformed_row_is_tolerated(db_session: AsyncSession, org: Organization) -> None:
    content = _isbank_csv(
        "01.01.2026;Kira Ödemesi;1.500,00;;8.500,00\n",
        "BADDATE;Bozuk satır;abc;;11.750,75\n",
    )
    batch = await _make_batch(db_session, org, content)

    await run_import_batch(db_session, batch.id)

    assert batch.status == ImportBatchStatus.DONE
    assert batch.row_count == 1
    assert batch.error_count == 1
    assert batch.errors is not None
    assert batch.errors[0]["row_number"] == 3

    rows = (await db_session.execute(org_scoped(Transaction, org.id))).scalars().all()
    assert len(rows) == 1


async def test_unknown_template_marks_batch_failed(
    db_session: AsyncSession, org: Organization
) -> None:
    content = b"Foo;Bar\n1;2\n"
    batch = await _make_batch(db_session, org, content, filename="weird.csv")

    await run_import_batch(db_session, batch.id)

    assert batch.status == ImportBatchStatus.FAILED
    assert batch.row_count == 0
    assert batch.error_count == 1
    assert batch.errors is not None
    assert "template" in batch.errors[0]["message"].lower()

    rows = (await db_session.execute(org_scoped(Transaction, org.id))).scalars().all()
    assert rows == []


async def test_reimport_same_file_does_not_duplicate_transactions(
    db_session: AsyncSession, org: Organization
) -> None:
    content = _isbank_csv(
        "01.01.2026;Kira Ödemesi;1.500,00;;8.500,00\n",
        "02.01.2026;Müşteri Tahsilatı;;3.250,75;11.750,75\n",
    )
    batch1 = await _make_batch(db_session, org, content)
    await run_import_batch(db_session, batch1.id)

    batch2 = await _make_batch(db_session, org, content)
    await run_import_batch(db_session, batch2.id)

    assert batch2.status == ImportBatchStatus.DONE
    assert batch2.row_count == 2

    rows = (await db_session.execute(org_scoped(Transaction, org.id))).scalars().all()
    assert len(rows) == 2
    assert all(t.import_batch_id == batch1.id for t in rows)


async def test_run_import_batch_increments_import_counter(
    db_session: AsyncSession, org: Organization
) -> None:
    from app.observability.metrics import IMPORT_BATCHES_TOTAL

    content = _isbank_csv("01.01.2026;Kira Ödemesi;1.500,00;;8.500,00\n")
    batch = await _make_batch(db_session, org, content)

    counter = IMPORT_BATCHES_TOTAL.labels(source="bank_csv", status="done")
    before = counter._value.get()

    await run_import_batch(db_session, batch.id)

    assert counter._value.get() == before + 1
