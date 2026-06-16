from datetime import date
from decimal import Decimal
from uuid import UUID

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.main import app
from app.models import Counterparty, Invoice, InvoiceLine, Organization
from app.models.enums import InvoiceDirection, InvoiceStatus


def _make_invoice(org_id: UUID, counterparty_id: UUID, suffix: str = "") -> Invoice:
    return Invoice(
        org_id=org_id,
        counterparty_id=counterparty_id,
        direction=InvoiceDirection.SALES,
        invoice_number=f"INV-{suffix or '001'}",
        issue_date=date(2026, 1, 15),
        currency="TRY",
        subtotal_amount=Decimal("1000.00"),
        tax_amount=Decimal("180.00"),
        total_amount=Decimal("1180.00"),
        status=InvoiceStatus.OPEN,
    )


async def _add_counterparty(session: AsyncSession, org_id: UUID, suffix: str = "") -> Counterparty:
    cp = Counterparty(org_id=org_id, tax_id=f"1111{suffix}", name=f"Müşteri {suffix}")
    session.add(cp)
    await session.flush()
    return cp


async def test_list_invoices_with_lines(db_session: AsyncSession, org: Organization) -> None:
    cp = await _add_counterparty(db_session, org.id, "A")
    invoice = _make_invoice(org.id, cp.id, "A01")
    db_session.add(invoice)
    await db_session.flush()

    line = InvoiceLine(
        org_id=org.id,
        invoice_id=invoice.id,
        description="Hizmet",
        quantity=Decimal("2"),
        unit_price=Decimal("500.00"),
        tax_rate=Decimal("18.00"),
        line_total=Decimal("1000.00"),
    )
    db_session.add(line)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/invoices")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    items = response.json()["items"]
    our = next(i for i in items if i["id"] == str(invoice.id))
    assert len(our["lines"]) == 1
    assert our["lines"][0]["description"] == "Hizmet"


async def test_invoice_decimal_fields_are_strings(
    db_session: AsyncSession, org: Organization
) -> None:
    cp = await _add_counterparty(db_session, org.id, "B")
    invoice = _make_invoice(org.id, cp.id, "B01")
    db_session.add(invoice)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/invoices")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    our = next(i for i in response.json()["items"] if i["id"] == str(invoice.id))
    assert isinstance(our["total_amount"], str)
    assert our["total_amount"] == "1180.00"


async def test_invoices_direction_filter(db_session: AsyncSession, org: Organization) -> None:
    cp = await _add_counterparty(db_session, org.id, "C")
    inv_sales = _make_invoice(org.id, cp.id, "C01")
    inv_purchase = Invoice(
        org_id=org.id,
        counterparty_id=cp.id,
        direction=InvoiceDirection.PURCHASE,
        invoice_number="C02",
        issue_date=date(2026, 1, 20),
        currency="TRY",
        subtotal_amount=Decimal("500.00"),
        tax_amount=Decimal("90.00"),
        total_amount=Decimal("590.00"),
        status=InvoiceStatus.OPEN,
    )
    db_session.add_all([inv_sales, inv_purchase])
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/invoices", params={"direction": "sales"})
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    ids = {i["id"] for i in response.json()["items"]}
    assert str(inv_sales.id) in ids
    assert str(inv_purchase.id) not in ids


async def test_invoices_cursor_pagination(db_session: AsyncSession, org: Organization) -> None:
    cp = await _add_counterparty(db_session, org.id, "D")
    invoices = [_make_invoice(org.id, cp.id, f"D0{i}") for i in range(3)]
    db_session.add_all(invoices)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            r1 = await client.get("/api/v1/invoices", params={"limit": 2})
            page1 = r1.json()
            assert page1["has_next"] is True

            r2 = await client.get(
                "/api/v1/invoices",
                params={"limit": 2, "cursor": page1["next_cursor"]},
            )
            ids1 = {i["id"] for i in page1["items"]}
            ids2 = {i["id"] for i in r2.json()["items"]}
            assert ids1.isdisjoint(ids2)
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)


async def test_invoices_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    org_b = Organization(name="Org B inv", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    cp_b = await _add_counterparty(db_session, org_b.id, "Z")
    inv_b = _make_invoice(org_b.id, cp_b.id, "Z01")
    db_session.add(inv_b)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/invoices")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    ids = {i["id"] for i in response.json()["items"]}
    assert str(inv_b.id) not in ids
