from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import org_scoped
from app.models import Organization, Transaction
from app.models.enums import TransactionSource


def _transaction(org_id: UUID, description: str, dedup_hash: str) -> Transaction:
    return Transaction(
        org_id=org_id,
        source=TransactionSource.MANUAL,
        value_date=date.today(),
        amount=Decimal("100.00"),
        currency="TRY",
        description=description,
        dedup_hash=dedup_hash,
    )


async def test_org_scoped_excludes_other_orgs(db_session: AsyncSession, org: Organization) -> None:
    other_org = Organization(name="Other Org", base_currency="TRY")
    db_session.add(other_org)
    await db_session.flush()

    mine = _transaction(org.id, "mine", "hash-mine")
    other = _transaction(other_org.id, "other", "hash-other")
    db_session.add_all([mine, other])
    await db_session.commit()

    try:
        result = await db_session.execute(org_scoped(Transaction, org.id))
        rows = result.scalars().all()

        assert [row.id for row in rows] == [mine.id]
    finally:
        await db_session.delete(other_org)
        await db_session.commit()
