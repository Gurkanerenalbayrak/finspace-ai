from datetime import date
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import org_scoped
from app.ingestion.cashflow_marker import mark_invoices_as_cashflow_entries
from app.ingestion.efatura_parser import ParsedInvoice, ParsedInvoiceLine
from app.ingestion.efatura_persister import persist_invoices
from app.models import CashflowEntry, Organization
from app.models.enums import CashflowEntryStatus


def _parsed_invoice(
    *,
    invoice_number: str = "GIB2026000000001",
    supplier_tax_id: str = "1111111111",
    supplier_name: str = "Tedarikçi A.Ş.",
    customer_tax_id: str = "2222222222",
    customer_name: str = "Müşteri Ltd. Şti.",
    due_date: date | None = date(2026, 2, 15),
) -> ParsedInvoice:
    return ParsedInvoice(
        invoice_number=invoice_number,
        issue_date=date(2026, 1, 15),
        due_date=due_date,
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


async def test_sales_invoice_creates_inflow_entry(db_session: AsyncSession) -> None:
    organization = await _make_org(db_session, tax_id="1111111111")
    try:
        result = await persist_invoices(db_session, organization.id, [_parsed_invoice()])
        entries = await mark_invoices_as_cashflow_entries(db_session, result.created_invoices)

        assert len(entries) == 1
        entry = entries[0]
        invoice = result.created_invoices[0]
        assert entry.org_id == organization.id
        assert entry.status == CashflowEntryStatus.EXPECTED
        assert entry.amount == Decimal("1200.00")
        assert entry.currency == "TRY"
        assert entry.expected_date == date(2026, 2, 15)
        assert entry.source_invoice_id == invoice.id

        rows = (
            (await db_session.execute(org_scoped(CashflowEntry, organization.id))).scalars().all()
        )
        assert len(rows) == 1
    finally:
        await _cleanup_org(db_session, organization)


async def test_purchase_invoice_creates_outflow_entry(db_session: AsyncSession) -> None:
    organization = await _make_org(db_session, tax_id="2222222222")
    try:
        result = await persist_invoices(db_session, organization.id, [_parsed_invoice()])
        entries = await mark_invoices_as_cashflow_entries(db_session, result.created_invoices)

        assert len(entries) == 1
        assert entries[0].amount == Decimal("-1200.00")
    finally:
        await _cleanup_org(db_session, organization)


async def test_invoice_without_due_date_uses_issue_date(db_session: AsyncSession) -> None:
    organization = await _make_org(db_session, tax_id="1111111111")
    try:
        result = await persist_invoices(
            db_session, organization.id, [_parsed_invoice(due_date=None)]
        )
        entries = await mark_invoices_as_cashflow_entries(db_session, result.created_invoices)

        assert len(entries) == 1
        assert entries[0].expected_date == date(2026, 1, 15)
    finally:
        await _cleanup_org(db_session, organization)


async def test_empty_invoice_list_returns_empty(db_session: AsyncSession) -> None:
    entries = await mark_invoices_as_cashflow_entries(db_session, [])

    assert entries == []
