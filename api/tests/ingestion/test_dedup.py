from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ingestion.dedup import filter_duplicates
from app.models import Organization, Transaction
from app.models.enums import TransactionSource


def _transaction(org_id: UUID, description: str, dedup_hash: str) -> Transaction:
    return Transaction(
        org_id=org_id,
        source=TransactionSource.BANK_CSV,
        value_date=date(2026, 1, 1),
        amount=Decimal("100.00"),
        currency="TRY",
        description=description,
        dedup_hash=dedup_hash,
    )


async def test_empty_input_returns_empty_result(
    db_session: AsyncSession, org: Organization
) -> None:
    result = await filter_duplicates(db_session, org.id, [])

    assert result.new_transactions == []
    assert result.skipped_count == 0


async def test_no_duplicates_passthrough(db_session: AsyncSession, org: Organization) -> None:
    transactions = [
        _transaction(org.id, "row 1", "hash-1"),
        _transaction(org.id, "row 2", "hash-2"),
    ]

    result = await filter_duplicates(db_session, org.id, transactions)

    assert result.new_transactions == transactions
    assert result.skipped_count == 0


async def test_existing_db_hash_is_skipped(db_session: AsyncSession, org: Organization) -> None:
    existing = _transaction(org.id, "already imported", "dup-hash")
    db_session.add(existing)
    await db_session.commit()

    incoming = _transaction(org.id, "re-uploaded", "dup-hash")

    result = await filter_duplicates(db_session, org.id, [incoming])

    assert result.new_transactions == []
    assert result.skipped_count == 1


async def test_within_batch_duplicate_is_skipped(
    db_session: AsyncSession, org: Organization
) -> None:
    first = _transaction(org.id, "row 1", "batch-dup")
    second = _transaction(org.id, "row 2", "batch-dup")

    result = await filter_duplicates(db_session, org.id, [first, second])

    assert result.new_transactions == [first]
    assert result.skipped_count == 1


async def test_cross_org_hash_is_not_deduped(db_session: AsyncSession, org: Organization) -> None:
    other_org = Organization(name="Other Org", base_currency="TRY")
    db_session.add(other_org)
    await db_session.flush()

    other_org_transaction = _transaction(other_org.id, "other org row", "shared-hash")
    db_session.add(other_org_transaction)
    await db_session.commit()

    try:
        incoming = _transaction(org.id, "my row", "shared-hash")

        result = await filter_duplicates(db_session, org.id, [incoming])

        assert result.new_transactions == [incoming]
        assert result.skipped_count == 0
    finally:
        await db_session.delete(other_org)
        await db_session.commit()
