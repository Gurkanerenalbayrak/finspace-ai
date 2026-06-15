from datetime import date
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import org_scoped
from app.ingestion.efatura_parser import ParsedInvoice, ParsedInvoiceLine
from app.ingestion.efatura_persister import persist_invoices
from app.models import Counterparty, Invoice, Organization
from app.models.enums import InvoiceDirection


def _parsed_invoice(
    *,
    invoice_number: str = "GIB2026000000001",
    supplier_tax_id: str = "1111111111",
    supplier_name: str = "Tedarikçi A.Ş.",
    customer_tax_id: str = "2222222222",
    customer_name: str = "Müşteri Ltd. Şti.",
) -> ParsedInvoice:
    return ParsedInvoice(
        invoice_number=invoice_number,
        issue_date=date(2026, 1, 15),
        due_date=date(2026, 2, 15),
        currency="TRY",
        supplier_tax_id=supplier_tax_id,
        supplier_name=supplier_name,
        customer_tax_id=customer_tax_id,
        customer_name=customer_name,
        subtotal_amount=Decimal("1000.00"),
        tax_amount=Decimal("200.00"),
        total_amount=Decimal("1200.00"),
        lines=[
            ParsedInvoiceLine(
                description="Danışmanlık Hizmeti",
                quantity=Decimal("10"),
                unit_price=Decimal("100.00"),
                tax_rate=Decimal("20"),
                line_total=Decimal("1000.00"),
            )
        ],
    )


async def _make_org(db_session: AsyncSession, tax_id: str | None) -> Organization:
    organization = Organization(name="Test Org", base_currency="TRY", tax_id=tax_id)
    db_session.add(organization)
    await db_session.commit()
    return organization


async def _cleanup_org(db_session: AsyncSession, organization: Organization) -> None:
    await db_session.delete(organization)
    await db_session.commit()


async def test_sales_invoice_creates_counterparty_and_invoice(db_session: AsyncSession) -> None:
    organization = await _make_org(db_session, tax_id="1111111111")
    try:
        result = await persist_invoices(db_session, organization.id, [_parsed_invoice()])

        assert result.errors == []
        assert result.skipped_count == 0
        assert len(result.created_invoices) == 1

        invoice = result.created_invoices[0]
        assert invoice.direction == InvoiceDirection.SALES
        assert invoice.invoice_number == "GIB2026000000001"
        assert invoice.subtotal_amount == Decimal("1000.00")
        assert invoice.tax_amount == Decimal("200.00")
        assert invoice.total_amount == Decimal("1200.00")
        assert len(invoice.lines) == 1
        assert invoice.lines[0].description == "Danışmanlık Hizmeti"
        assert invoice.lines[0].line_total == Decimal("1000.00")

        counterparties = (
            (await db_session.execute(org_scoped(Counterparty, organization.id))).scalars().all()
        )
        assert len(counterparties) == 1
        assert counterparties[0].tax_id == "2222222222"
        assert counterparties[0].name == "Müşteri Ltd. Şti."
        assert invoice.counterparty_id == counterparties[0].id
    finally:
        await _cleanup_org(db_session, organization)


async def test_purchase_invoice_resolves_direction_from_customer_match(
    db_session: AsyncSession,
) -> None:
    organization = await _make_org(db_session, tax_id="2222222222")
    try:
        result = await persist_invoices(db_session, organization.id, [_parsed_invoice()])

        assert result.errors == []
        assert len(result.created_invoices) == 1

        invoice = result.created_invoices[0]
        assert invoice.direction == InvoiceDirection.PURCHASE

        counterparties = (
            (await db_session.execute(org_scoped(Counterparty, organization.id))).scalars().all()
        )
        assert len(counterparties) == 1
        assert counterparties[0].tax_id == "1111111111"
        assert counterparties[0].name == "Tedarikçi A.Ş."
    finally:
        await _cleanup_org(db_session, organization)


async def test_undeterminable_direction_is_reported_as_error(
    db_session: AsyncSession, org: Organization
) -> None:
    result = await persist_invoices(db_session, org.id, [_parsed_invoice()])

    assert result.created_invoices == []
    assert result.skipped_count == 0
    assert len(result.errors) == 1
    assert result.errors[0].invoice_number == "GIB2026000000001"

    counterparties = (await db_session.execute(org_scoped(Counterparty, org.id))).scalars().all()
    assert counterparties == []


async def test_reprocessing_same_invoice_is_skipped(db_session: AsyncSession) -> None:
    organization = await _make_org(db_session, tax_id="1111111111")
    try:
        first = await persist_invoices(db_session, organization.id, [_parsed_invoice()])
        assert len(first.created_invoices) == 1

        second = await persist_invoices(db_session, organization.id, [_parsed_invoice()])
        assert second.created_invoices == []
        assert second.skipped_count == 1
        assert second.errors == []

        invoices = (await db_session.execute(org_scoped(Invoice, organization.id))).scalars().all()
        assert len(invoices) == 1

        counterparties = (
            (await db_session.execute(org_scoped(Counterparty, organization.id))).scalars().all()
        )
        assert len(counterparties) == 1
    finally:
        await _cleanup_org(db_session, organization)


async def test_existing_counterparty_name_changed_is_updated(db_session: AsyncSession) -> None:
    organization = await _make_org(db_session, tax_id="1111111111")
    try:
        existing = Counterparty(org_id=organization.id, tax_id="2222222222", name="Old Name")
        db_session.add(existing)
        await db_session.flush()

        parsed = _parsed_invoice(customer_name="New Name")
        result = await persist_invoices(db_session, organization.id, [parsed])

        assert result.errors == []
        assert len(result.created_invoices) == 1

        counterparties = (
            (await db_session.execute(org_scoped(Counterparty, organization.id))).scalars().all()
        )
        assert len(counterparties) == 1
        assert counterparties[0].id == existing.id
        assert counterparties[0].name == "New Name"
    finally:
        await _cleanup_org(db_session, organization)
