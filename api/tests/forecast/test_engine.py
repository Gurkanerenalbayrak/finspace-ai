from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.forecast.engine import ForecastEngine, _monday
from app.models import Organization, Transaction
from app.models.cashflow_entry import CashflowEntry
from app.models.enums import CashflowEntryStatus, TransactionSource


async def _refresh_mvs(session: AsyncSession) -> None:
    await session.execute(text("REFRESH MATERIALIZED VIEW mv_daily_cash_position"))
    await session.commit()


async def test_engine_returns_13_weeks(db_session: AsyncSession, org: Organization) -> None:
    engine = ForecastEngine(db_session, org.id, "TRY")
    results = await engine.compute(weeks=13)
    assert len(results) == 13


async def test_engine_week_starts_next_monday(db_session: AsyncSession, org: Organization) -> None:
    engine = ForecastEngine(db_session, org.id, "TRY")
    results = await engine.compute(weeks=1)
    today = date.today()
    expected_start = _monday(today) + timedelta(weeks=1)
    assert results[0].week_start == expected_start


async def test_engine_no_history_returns_zeros(db_session: AsyncSession, org: Organization) -> None:
    engine = ForecastEngine(db_session, org.id, "TRY")
    results = await engine.compute(weeks=3)
    for r in results:
        assert r.planned_net == Decimal("0.00")
        assert r.base_net == Decimal("0.00")


async def test_engine_includes_planned_cashflow_entries(
    db_session: AsyncSession, org: Organization
) -> None:
    today = date.today()
    next_monday = _monday(today) + timedelta(weeks=1)
    entry = CashflowEntry(
        org_id=org.id,
        status=CashflowEntryStatus.EXPECTED,
        amount=Decimal("5000.00"),
        currency="TRY",
        expected_date=next_monday + timedelta(days=2),
    )
    db_session.add(entry)
    await db_session.commit()

    engine = ForecastEngine(db_session, org.id, "TRY")
    results = await engine.compute(weeks=1)

    assert results[0].planned_net == Decimal("5000.00")
    assert results[0].base_net >= Decimal("5000.00")


async def test_engine_trend_from_history(db_session: AsyncSession, org: Organization) -> None:
    today = date.today()
    for i in range(8):
        tx_date = _monday(today) - timedelta(weeks=i + 1)
        tx = Transaction(
            org_id=org.id,
            source=TransactionSource.MANUAL,
            value_date=tx_date,
            amount=Decimal("1000.00"),
            currency="TRY",
            description="weekly",
            dedup_hash=f"eng-trend-{org.id}-{i}",
        )
        db_session.add(tx)
    await db_session.commit()
    await _refresh_mvs(db_session)

    engine = ForecastEngine(db_session, org.id, "TRY")
    results = await engine.compute(weeks=1)
    # trend ~ 1000/week → base_net > 0
    assert results[0].base_net > Decimal("0.00")


async def test_engine_closing_is_cumulative(db_session: AsyncSession, org: Organization) -> None:
    engine = ForecastEngine(db_session, org.id, "TRY")
    results = await engine.compute(weeks=3)
    # base_closing[1] = base_closing[0] + base_net[1]
    expected = results[0].base_closing + results[1].base_net
    assert results[1].base_closing == expected
