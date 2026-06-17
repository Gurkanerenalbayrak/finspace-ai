from datetime import date, timedelta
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
    due_date: date | None = None,
    status: InvoiceStatus = InvoiceStatus.OPEN,
    direction: InvoiceDirection = InvoiceDirection.SALES,
) -> Invoice:
    return Invoice(
        org_id=org_id,
        counterparty_id=counterparty_id,
        direction=direction,
        invoice_number=number,
        issue_date=date(2026, 1, 1),
        due_date=due_date,
        currency="TRY",
        subtotal_amount=amount,
        tax_amount=Decimal("0.00"),
        total_amount=amount,
        status=status,
    )


async def test_ar_worklist_returns_open_sales(db_session: AsyncSession, org: Organization) -> None:
    cp = Counterparty(org_id=org.id, tax_id="1111111111", name="Acme Ltd")
    db_session.add(cp)
    await db_session.flush()

    inv = _make_invoice(
        org.id, cp.id, "INV-001", Decimal("1000.00"), due_date=date.today() - timedelta(days=10)
    )
    db_session.add(inv)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/ar/worklist")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    items = response.json()
    assert any(i["invoice_number"] == "INV-001" for i in items)


async def test_ar_worklist_excludes_paid(db_session: AsyncSession, org: Organization) -> None:
    cp = Counterparty(org_id=org.id, tax_id="2222222222", name="Paid Co")
    db_session.add(cp)
    await db_session.flush()

    paid = _make_invoice(org.id, cp.id, "INV-PAID", Decimal("500.00"), status=InvoiceStatus.PAID)
    db_session.add(paid)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/ar/worklist")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    items = response.json()
    assert not any(i["invoice_number"] == "INV-PAID" for i in items)


async def test_ar_worklist_risk_score_ordering(db_session: AsyncSession, org: Organization) -> None:
    cp = Counterparty(org_id=org.id, tax_id="3333333333", name="Risk Co")
    db_session.add(cp)
    await db_session.flush()

    low_risk = _make_invoice(
        org.id, cp.id, "INV-LOW", Decimal("100.00"), due_date=date.today() - timedelta(days=1)
    )
    high_risk = _make_invoice(
        org.id, cp.id, "INV-HIGH", Decimal("5000.00"), due_date=date.today() - timedelta(days=30)
    )
    db_session.add_all([low_risk, high_risk])
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/ar/worklist")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    items = response.json()
    numbers = [i["invoice_number"] for i in items]
    assert numbers.index("INV-HIGH") < numbers.index("INV-LOW")


async def test_ar_worklist_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    from app.models import Organization as Org

    org_b = Org(name="Org B AR", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    cp_b = Counterparty(org_id=org_b.id, tax_id="9999999999", name="Other Corp")
    db_session.add(cp_b)
    await db_session.flush()

    inv_b = _make_invoice(org_b.id, cp_b.id, "INV-B", Decimal("99999.00"))
    db_session.add(inv_b)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/ar/worklist")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    items = response.json()
    assert not any(i["invoice_number"] == "INV-B" for i in items)


async def test_reminder_returns_text(db_session: AsyncSession, org: Organization) -> None:
    cp = Counterparty(org_id=org.id, tax_id="4444444444", name="Reminder Co")
    db_session.add(cp)
    await db_session.flush()

    inv = _make_invoice(
        org.id, cp.id, "INV-REM", Decimal("2500.00"), due_date=date.today() - timedelta(days=5)
    )
    db_session.add(inv)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/ar/{inv.id}/reminder")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    data = response.json()
    assert "Reminder Co" in data["reminder_text"]
    assert "INV-REM" in data["reminder_text"]


async def test_reminder_404_for_other_org(db_session: AsyncSession, org: Organization) -> None:
    from app.models import Organization as Org

    org_b = Org(name="Org B Reminder", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    cp_b = Counterparty(org_id=org_b.id, tax_id="8888888888", name="Spy Corp")
    db_session.add(cp_b)
    await db_session.flush()

    inv_b = _make_invoice(org_b.id, cp_b.id, "INV-SPY", Decimal("1000.00"))
    db_session.add(inv_b)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/ar/{inv_b.id}/reminder")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    assert response.status_code == 404
