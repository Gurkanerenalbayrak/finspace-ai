import zipfile
from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest

from app.ingestion.efatura_parser import InvalidEFaturaError, parse_efatura_batch


def _invoice_xml(
    invoice_number: str = "GIB2026000000001",
    *,
    include_payment_terms: bool = True,
    include_line_tax: bool = True,
    root_tag: str = "Invoice",
) -> bytes:
    payment_terms = (
        "<cac:PaymentTerms><cbc:PaymentDueDate>2026-02-15</cbc:PaymentDueDate></cac:PaymentTerms>"
        if include_payment_terms
        else ""
    )
    line_tax = (
        "<cac:TaxTotal><cac:TaxSubtotal>"
        "<cbc:Percent>20</cbc:Percent>"
        "</cac:TaxSubtotal></cac:TaxTotal>"
        if include_line_tax
        else ""
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<{root_tag} "
        'xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" '
        'xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" '
        'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">'
        f"<cbc:ID>{invoice_number}</cbc:ID>"
        "<cbc:IssueDate>2026-01-15</cbc:IssueDate>"
        "<cbc:DocumentCurrencyCode>TRY</cbc:DocumentCurrencyCode>"
        f"{payment_terms}"
        "<cac:AccountingSupplierParty><cac:Party>"
        '<cac:PartyIdentification><cbc:ID schemeID="VKN">1234567890</cbc:ID>'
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
        '<cbc:LineExtensionAmount currencyID="TRY">1000.00</cbc:LineExtensionAmount>'
        f"{line_tax}"
        "<cac:Item><cbc:Name>Danışmanlık Hizmeti</cbc:Name></cac:Item>"
        '<cac:Price><cbc:PriceAmount currencyID="TRY">100.00</cbc:PriceAmount></cac:Price>'
        "</cac:InvoiceLine>"
        "<cac:InvoiceLine>"
        '<cbc:InvoicedQuantity unitCode="C62">5</cbc:InvoicedQuantity>'
        '<cbc:LineExtensionAmount currencyID="TRY">1000.00</cbc:LineExtensionAmount>'
        "<cac:TaxTotal><cac:TaxSubtotal>"
        "<cbc:Percent>20</cbc:Percent>"
        "</cac:TaxSubtotal></cac:TaxTotal>"
        "<cac:Item><cbc:Name>Lisans Bedeli</cbc:Name></cac:Item>"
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


def test_parses_single_invoice_xml() -> None:
    result = parse_efatura_batch(_invoice_xml(), filename="fatura.xml")

    assert result.errors == []
    assert len(result.invoices) == 1

    invoice = result.invoices[0]
    assert invoice.invoice_number == "GIB2026000000001"
    assert invoice.issue_date == date(2026, 1, 15)
    assert invoice.due_date == date(2026, 2, 15)
    assert invoice.currency == "TRY"
    assert invoice.supplier_tax_id == "1234567890"
    assert invoice.supplier_name == "Tedarikçi A.Ş."
    assert invoice.customer_tax_id == "9876543210"
    assert invoice.customer_name == "Müşteri Ltd. Şti."
    assert invoice.subtotal_amount == Decimal("2000.00")
    assert invoice.tax_amount == Decimal("400.00")
    assert invoice.total_amount == Decimal("2400.00")

    assert len(invoice.lines) == 2
    line = invoice.lines[0]
    assert line.description == "Danışmanlık Hizmeti"
    assert line.quantity == Decimal("10")
    assert line.unit_price == Decimal("100.00")
    assert line.tax_rate == Decimal("20")
    assert line.line_total == Decimal("1000.00")


def test_parses_zip_with_multiple_invoices() -> None:
    content = _zip_bytes(
        {
            "GIB2026000000001.xml": _invoice_xml("GIB2026000000001"),
            "GIB2026000000002.xml": _invoice_xml("GIB2026000000002"),
        }
    )

    result = parse_efatura_batch(content, filename="efaturalar.zip")

    assert result.errors == []
    assert sorted(inv.invoice_number for inv in result.invoices) == [
        "GIB2026000000001",
        "GIB2026000000002",
    ]


def test_zip_with_one_invalid_member_is_tolerated() -> None:
    content = _zip_bytes(
        {
            "GIB2026000000001.xml": _invoice_xml("GIB2026000000001"),
            "bozuk.xml": _invoice_xml(""),
        }
    )

    result = parse_efatura_batch(content, filename="efaturalar.zip")

    assert len(result.invoices) == 1
    assert result.invoices[0].invoice_number == "GIB2026000000001"
    assert len(result.errors) == 1
    assert result.errors[0].filename == "bozuk.xml"


def test_invalid_single_xml_raises() -> None:
    content = _invoice_xml(root_tag="CreditNote")

    with pytest.raises(InvalidEFaturaError):
        parse_efatura_batch(content, filename="fatura.xml")


def test_invoice_without_due_date_and_tax_exemption() -> None:
    content = _invoice_xml(include_payment_terms=False, include_line_tax=False)

    result = parse_efatura_batch(content, filename="fatura.xml")

    invoice = result.invoices[0]
    assert invoice.due_date is None
    assert invoice.lines[0].tax_rate == Decimal("0")
