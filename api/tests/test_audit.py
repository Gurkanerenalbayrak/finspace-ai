from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import record
from app.db.session import org_scoped
from app.models import AuditLog, Organization


async def test_record_writes_audit_log(db_session: AsyncSession, org: Organization) -> None:
    entry = await record(
        db_session,
        org_id=org.id,
        actor="user:owner",
        action="transaction.create",
        entity="Transaction",
        entity_id=org.id,
        source_ref="import_batch:test",
        payload={"amount": "100.00"},
    )
    await db_session.commit()

    result = await db_session.execute(org_scoped(AuditLog, org.id))
    rows = result.scalars().all()

    assert [row.id for row in rows] == [entry.id]
    assert rows[0].actor == "user:owner"
    assert rows[0].action == "transaction.create"
    assert rows[0].payload == {"amount": "100.00"}
