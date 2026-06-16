from datetime import date
from decimal import Decimal
from uuid import UUID

from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.main import app
from app.models import Counterparty, Invoice, Organization, Transaction
from app.models.enums import InvoiceDirection, InvoiceStatus, TransactionSource

_MVS = ["mv_daily_cash_position", "mv_cashflow_by_category", "mv_ar_aging"]


async def _refresh_mvs(session: AsyncSession) -> None:
    for mv in _MVS:
        await session.execute(text(f"REFRESH MATERIALIZED VIEW {mv}"))
    await session.commit()


def _make_tx(org_id: UUID, amount: Decimal, value_date: date, suffix: str = "") -> Transaction:
    return Transaction(
        org_id=org_id,
        source=TransactionSource.MANUAL,
        value_date=value_date,
        amount=amount,
        currency="TRY",
        description="Test",
        dedup_hash=f"mv-hash-{org_id}-{suffix}",
    )


async def test_cash_position_returns_daily_rows(
    db_session: AsyncSession, org: Organization
) -> None:
    tx = _make_tx(org.id, Decimal("5000.00"), date(2026, 3, 1), "pos1")
    db_session.add(tx)
    await db_session.commit()
    await _refresh_mvs(db_session)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/cashflow/position")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) >= 1
    row = next(r for r in rows if r["date"] == "2026-03-01")
    assert isinstance(row["inflows"], str)
    assert Decimal(row["inflows"]) == Decimal("5000.00")
    assert Decimal(row["closing_balance"]) == Decimal("5000.00")


async def test_cash_position_date_filter(db_session: AsyncSession, org: Organization) -> None:
    tx_jan = _make_tx(org.id, Decimal("1000.00"), date(2026, 1, 5), "filter-jan")
    tx_jun = _make_tx(org.id, Decimal("2000.00"), date(2026, 6, 5), "filter-jun")
    db_session.add_all([tx_jan, tx_jun])
    await db_session.commit()
    await _refresh_mvs(db_session)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/cashflow/position",
                params={"date_from": "2026-06-01", "date_to": "2026-12-31"},
            )
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    dates = {r["date"] for r in response.json()}
    assert "2026-06-05" in dates
    assert "2026-01-05" not in dates


async def test_cashflow_by_category(db_session: AsyncSession, org: Organization) -> None:
    tx = _make_tx(org.id, Decimal("3000.00"), date(2026, 4, 1), "cat1")
    tx.category = "Satış"
    db_session.add(tx)
    await db_session.commit()
    await _refresh_mvs(db_session)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/cashflow/by-category")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    rows = response.json()
    satis = next((r for r in rows if r["category"] == "Satış"), None)
    assert satis is not None
    assert isinstance(satis["total_inflow"], str)
    assert Decimal(satis["total_inflow"]) >= Decimal("3000.00")


async def test_ar_aging_open_invoice_in_bucket(db_session: AsyncSession, org: Organization) -> None:
    cp = Counterparty(org_id=org.id, tax_id="9998887771", name="Alacaklı Müşteri")
    db_session.add(cp)
    await db_session.flush()

    # Invoice 45 days overdue → "31_60" bucket
    invoice = Invoice(
        org_id=org.id,
        counterparty_id=cp.id,
        direction=InvoiceDirection.SALES,
        invoice_number="AGING-001",
        issue_date=date(2026, 4, 1),
        due_date=date(2026, 5, 2),  # 45 days before 2026-06-16
        currency="TRY",
        subtotal_amount=Decimal("1000.00"),
        tax_amount=Decimal("180.00"),
        total_amount=Decimal("1180.00"),
        status=InvoiceStatus.OPEN,
    )
    db_session.add(invoice)
    await db_session.commit()
    await _refresh_mvs(db_session)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/ar/aging")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) >= 1
    assert all(isinstance(r["total_amount"], str) for r in rows)
    buckets = {r["bucket"] for r in rows}
    assert "31_60" in buckets


async def test_cashflow_position_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    org_b = Organization(name="Org B CF", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    tx_b = _make_tx(org_b.id, Decimal("99999.00"), date(2026, 2, 1), "iso-cf")
    db_session.add(tx_b)
    await db_session.commit()
    await _refresh_mvs(db_session)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/cashflow/position")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    # Org A's position rows must not include org_b's data
    for row in response.json():
        assert Decimal(row["inflows"]) != Decimal("99999.00")
