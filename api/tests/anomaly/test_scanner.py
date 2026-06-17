"""Integration tests for AnomalyScanner — requires live DB."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.anomaly.engine import AnomalyScanner
from app.models import Organization, Transaction
from app.models.audit_log import AuditLog
from app.models.enums import AnomalySeverity, TransactionSource


async def _make_transactions(
    session: AsyncSession, org_id: object, count: int, amount: Decimal, start_days_ago: int = 30
) -> list[Transaction]:
    txs = []
    for i in range(count):
        tx = Transaction(
            org_id=org_id,
            source=TransactionSource.MANUAL,
            value_date=date.today() - timedelta(days=start_days_ago + i),
            amount=amount,
            currency="TRY",
            description="normal",
            dedup_hash=f"scan-{org_id}-{amount}-{i}",
        )
        session.add(tx)
        txs.append(tx)
    await session.commit()
    return txs


async def test_scanner_detects_large_transaction(
    db_session: AsyncSession, org: Organization
) -> None:
    # 20 normal + 1 extreme outlier
    await _make_transactions(db_session, org.id, 20, Decimal("100.00"))
    outlier = Transaction(
        org_id=org.id,
        source=TransactionSource.MANUAL,
        value_date=date.today(),
        amount=Decimal("100000.00"),
        currency="TRY",
        description="giant payment",
        dedup_hash=f"scan-outlier-{org.id}",
    )
    db_session.add(outlier)
    await db_session.commit()

    scanner = AnomalyScanner(db_session, org.id)
    anomalies = await scanner.scan()

    large_tx = [a for a in anomalies if a.rule_code == "LARGE_TRANSACTION"]
    assert len(large_tx) >= 1
    assert large_tx[0].severity == AnomalySeverity.HIGH
    assert large_tx[0].explanation != ""


async def test_scanner_dedup_prevents_double_write(
    db_session: AsyncSession, org: Organization
) -> None:
    await _make_transactions(db_session, org.id, 20, Decimal("100.00"), start_days_ago=40)
    outlier = Transaction(
        org_id=org.id,
        source=TransactionSource.MANUAL,
        value_date=date.today(),
        amount=Decimal("100000.00"),
        currency="TRY",
        description="giant again",
        dedup_hash=f"scan-dedup-{org.id}",
    )
    db_session.add(outlier)
    await db_session.commit()

    scanner = AnomalyScanner(db_session, org.id)
    first = await scanner.scan()
    second = await scanner.scan()

    # Second run should produce no new anomalies for the same outlier
    first_ids = {a.id for a in first}
    for a in second:
        assert a.id not in first_ids, "Dedup failed: same anomaly written twice"


async def test_scanner_writes_audit_log(db_session: AsyncSession, org: Organization) -> None:
    await _make_transactions(db_session, org.id, 20, Decimal("100.00"), start_days_ago=50)
    outlier = Transaction(
        org_id=org.id,
        source=TransactionSource.MANUAL,
        value_date=date.today(),
        amount=Decimal("100000.00"),
        currency="TRY",
        description="audit log test",
        dedup_hash=f"scan-audit-{org.id}",
    )
    db_session.add(outlier)
    await db_session.commit()

    scanner = AnomalyScanner(db_session, org.id)
    anomalies = await scanner.scan()
    assert len(anomalies) > 0

    result = await db_session.execute(
        select(AuditLog).where(
            AuditLog.org_id == org.id,
            AuditLog.action == "anomaly.detected",
        )
    )
    logs = result.scalars().all()
    assert len(logs) >= 1
    assert logs[0].actor == "system"
