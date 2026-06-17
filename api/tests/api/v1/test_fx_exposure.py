from datetime import date
from decimal import Decimal

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.main import app
from app.models import Counterparty, Invoice, Organization
from app.models.enums import InvoiceDirection, InvoiceStatus


def _make_invoice(
    org_id,
    counterparty_id,
    number: str,
    amount: Decimal,
    currency: str = "USD",
    direction: InvoiceDirection = InvoiceDirection.SALES,
    status: InvoiceStatus = InvoiceStatus.OPEN,
) -> Invoice:
    return Invoice(
        org_id=org_id,
        counterparty_id=counterparty_id,
        direction=direction,
        invoice_number=number,
        issue_date=date(2026, 1, 1),
        currency=currency,
        subtotal_amount=amount,
        tax_amount=Decimal("0.00"),
        total_amount=amount,
        status=status,
    )


async def test_fx_exposure_returns_currency_rows(
    db_session: AsyncSession, org: Organization
) -> None:
    cp = Counterparty(org_id=org.id, tax_id="5555555555", name="FX Corp")
    db_session.add(cp)
    await db_session.flush()

    inv = _make_invoice(org.id, cp.id, "FX-001", Decimal("1000.00"), currency="USD")
    db_session.add(inv)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/fx/exposure")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    rows = response.json()
    usd = next((r for r in rows if r["currency"] == "USD"), None)
    assert usd is not None
    assert Decimal(usd["receivable"]) == Decimal("1000.00")
    assert Decimal(usd["payable"]) == Decimal("0.00")
    assert Decimal(usd["net_exposure"]) == Decimal("1000.00")


async def test_fx_exposure_net_calculation(db_session: AsyncSession, org: Organization) -> None:
    cp = Counterparty(org_id=org.id, tax_id="6666666666", name="Net FX Co")
    db_session.add(cp)
    await db_session.flush()

    recv = _make_invoice(
        org.id,
        cp.id,
        "FX-RECV",
        Decimal("3000.00"),
        currency="EUR",
        direction=InvoiceDirection.SALES,
    )
    pay = _make_invoice(
        org.id,
        cp.id,
        "FX-PAY",
        Decimal("1000.00"),
        currency="EUR",
        direction=InvoiceDirection.PURCHASE,
    )
    db_session.add_all([recv, pay])
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/fx/exposure")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    eur = next(r for r in response.json() if r["currency"] == "EUR")
    assert Decimal(eur["net_exposure"]) == Decimal("2000.00")


async def test_fx_exposure_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    from app.models import Organization as Org

    org_b = Org(name="Org B FX", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    cp_b = Counterparty(org_id=org_b.id, tax_id="7777777777", name="Spy FX")
    db_session.add(cp_b)
    await db_session.flush()

    inv_b = _make_invoice(org_b.id, cp_b.id, "FX-SPY", Decimal("99999.00"), currency="GBP")
    db_session.add(inv_b)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/fx/exposure")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    rows = response.json()
    assert not any(r["currency"] == "GBP" for r in rows)
