import zipfile
from decimal import Decimal
from io import BytesIO

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.storage import ensure_bucket, upload_bytes
from app.db.session import org_scoped
from app.models import CashflowEntry, ImportBatch, Invoice, Organization
from app.models.enums import ImportBatchStatus, InvoiceDirection, TransactionSource
from app.workers.tasks import run_efatura_batch


def _invoice_xml(invoice_number: str = "GIB2026000000001", *, root_tag: str = "Invoice") -> bytes:
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<{root_tag} "
        'xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" '
        'xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" '
        'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">'
        f"<cbc:ID>{invoice_number}</cbc:ID>"
        "<cbc:IssueDate>2026-01-15</cbc:IssueDate>"
        "<cbc:DocumentCurrencyCode>TRY</cbc:DocumentCurrencyCode>"
        "<cac:PaymentTerms><cbc:PaymentDueDate>2026-02-15</cbc:PaymentDueDate></cac:PaymentTerms>"
        "<cac:AccountingSupplierParty><cac:Party>"
        '<cac:PartyIdentification><cbc:ID schemeID="VKN">5555555555</cbc:ID>'
        "</cac:PartyIdentification>"
        "<cac:PartyName><cbc:Name>Tedarikçi A.Ş.</cbc:Name></cac:PartyName>"
        "</cac:Party></cac:AccountingSupplierParty>"
        "<cac:AccountingCustomerParty><cac:Party>"
        '<cac:PartyIdentification><cbc:ID schemeID="VKN">9876543210</cbc:ID>'
        "</cac:PartyIdentification>"
        "<cac:PartyName><cbc:Name>Müşteri Ltd. Şti.</cbc:Name></cac:PartyName>"
        "</cac:Party></cac:AccountingCustomerParty>"
        '<cac:TaxTotal><cbc:TaxAmount currencyID="TRY">400.00</cbc:TaxAmount></cac:TaxTotal>'
        "<cac:LegalMonetaryTotal>"
        '<cbc:LineExtensionAmount currencyID="TRY">2000.00</cbc:LineExtensionAmount>'
        '<cbc:TaxExclusiveAmount currencyID="TRY">2000.00</cbc:TaxExclusiveAmount>'
        '<cbc:TaxInclusiveAmount currencyID="TRY">2400.00</cbc:TaxInclusiveAmount>'
        '<cbc:PayableAmount currencyID="TRY">2400.00</cbc:PayableAmount>'
        "</cac:LegalMonetaryTotal>"
        "<cac:InvoiceLine>"
        '<cbc:InvoicedQuantity unitCode="C62">10</cbc:InvoicedQuantity>'
        '<cbc:LineExtensionAmount currencyID="TRY">2000.00</cbc:LineExtensionAmount>'
        "<cac:TaxTotal><cac:TaxSubtotal>"
        "<cbc:Percent>20</cbc:Percent>"
        "</cac:TaxSubtotal></cac:TaxTotal>"
        "<cac:Item><cbc:Name>Danışmanlık Hizmeti</cbc:Name></cac:Item>"
        '<cac:Price><cbc:PriceAmount currencyID="TRY">200.00</cbc:PriceAmount></cac:Price>'
        "</cac:InvoiceLine>"
        f"</{root_tag}>"
    )
    return xml.encode("utf-8")


def _zip_bytes(files: dict[str, bytes]) -> bytes:
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buf.getvalue()


async def _make_org(db_session: AsyncSession, tax_id: str | None) -> Organization:
    organization = Organization(name="Test Org", base_currency="TRY", tax_id=tax_id)
    db_session.add(organization)
    await db_session.commit()
    return organization


async def _cleanup_org(db_session: AsyncSession, organization: Organization) -> None:
    await db_session.delete(organization)
    await db_session.commit()


async def _make_batch(
    db_session: AsyncSession, org: Organization, content: bytes, filename: str = "fatura.xml"
) -> ImportBatch:
    await ensure_bucket()
    batch = ImportBatch(
        org_id=org.id,
        source=TransactionSource.EFATURA,
        status=ImportBatchStatus.RECEIVED,
        file_path="",
        original_filename=filename,
    )
    db_session.add(batch)
    await db_session.flush()

    key = f"{org.id}/{batch.id}/{filename}"
    await upload_bytes(key, content, "application/xml")
    batch.file_path = key
    await db_session.commit()
    return batch


async def test_happy_path_creates_invoice_and_cashflow_entry(db_session: AsyncSession) -> None:
    organization = await _make_org(db_session, tax_id="5555555555")
    try:
        batch = await _make_batch(db_session, organization, _invoice_xml())

        await run_efatura_batch(db_session, batch.id)

        assert batch.status == ImportBatchStatus.DONE
        assert batch.row_count == 1
        assert batch.error_count == 0
        assert batch.errors is None

        invoices = (await db_session.execute(org_scoped(Invoice, organization.id))).scalars().all()
        assert len(invoices) == 1
        assert invoices[0].direction == InvoiceDirection.SALES
        assert invoices[0].total_amount == Decimal("2400.00")

        entries = (
            (await db_session.execute(org_scoped(CashflowEntry, organization.id))).scalars().all()
        )
        assert len(entries) == 1
        assert entries[0].amount == invoices[0].total_amount
        assert entries[0].source_invoice_id == invoices[0].id
    finally:
        await _cleanup_org(db_session, organization)


async def test_zip_with_invalid_member_is_tolerated(db_session: AsyncSession) -> None:
    organization = await _make_org(db_session, tax_id="5555555555")
    try:
        content = _zip_bytes(
            {
                "GIB2026000000001.xml": _invoice_xml("GIB2026000000001"),
                "bozuk.xml": _invoice_xml(""),
            }
        )
        batch = await _make_batch(db_session, organization, content, filename="efaturalar.zip")

        await run_efatura_batch(db_session, batch.id)

        assert batch.status == ImportBatchStatus.DONE
        assert batch.row_count == 1
        assert batch.error_count == 1
        assert batch.errors is not None
        assert batch.errors[0]["filename"] == "bozuk.xml"

        invoices = (await db_session.execute(org_scoped(Invoice, organization.id))).scalars().all()
        assert len(invoices) == 1
    finally:
        await _cleanup_org(db_session, organization)


async def test_invalid_single_xml_marks_batch_failed(
    db_session: AsyncSession, org: Organization
) -> None:
    batch = await _make_batch(db_session, org, _invoice_xml(root_tag="CreditNote"))

    await run_efatura_batch(db_session, batch.id)

    assert batch.status == ImportBatchStatus.FAILED
    assert batch.row_count == 0
    assert batch.error_count == 1
    assert batch.errors is not None
    assert batch.errors[0]["filename"] == "fatura.xml"

    invoices = (await db_session.execute(org_scoped(Invoice, org.id))).scalars().all()
    assert invoices == []


async def test_undeterminable_direction_is_reported_as_error(
    db_session: AsyncSession, org: Organization
) -> None:
    batch = await _make_batch(db_session, org, _invoice_xml())

    await run_efatura_batch(db_session, batch.id)

    assert batch.status == ImportBatchStatus.DONE
    assert batch.row_count == 1
    assert batch.error_count == 1
    assert batch.errors is not None
    assert "invoice_number" in batch.errors[0]
    assert "filename" not in batch.errors[0]

    invoices = (await db_session.execute(org_scoped(Invoice, org.id))).scalars().all()
    assert invoices == []

    entries = (await db_session.execute(org_scoped(CashflowEntry, org.id))).scalars().all()
    assert entries == []


async def test_reimport_same_efatura_does_not_duplicate(db_session: AsyncSession) -> None:
    organization = await _make_org(db_session, tax_id="5555555555")
    try:
        content = _invoice_xml()
        batch1 = await _make_batch(db_session, organization, content, filename="fatura1.xml")
        await run_efatura_batch(db_session, batch1.id)

        batch2 = await _make_batch(db_session, organization, content, filename="fatura2.xml")
        await run_efatura_batch(db_session, batch2.id)

        assert batch2.status == ImportBatchStatus.DONE
        assert batch2.row_count == 1
        assert batch2.error_count == 0

        invoices = (await db_session.execute(org_scoped(Invoice, organization.id))).scalars().all()
        assert len(invoices) == 1

        entries = (
            (await db_session.execute(org_scoped(CashflowEntry, organization.id))).scalars().all()
        )
        assert len(entries) == 1
    finally:
        await _cleanup_org(db_session, organization)


async def test_run_efatura_batch_increments_import_counter(db_session: AsyncSession) -> None:
    from app.observability.metrics import IMPORT_BATCHES_TOTAL

    organization = await _make_org(db_session, tax_id="5555555555")
    try:
        batch = await _make_batch(db_session, organization, _invoice_xml())

        counter = IMPORT_BATCHES_TOTAL.labels(source="efatura", status="done")
        before = counter._value.get()

        await run_efatura_batch(db_session, batch.id)

        assert counter._value.get() == before + 1
    finally:
        await _cleanup_org(db_session, organization)
