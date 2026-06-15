import zipfile
from datetime import date
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

from pydantic import BaseModel

NS = {
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
}


class ParsedInvoiceLine(BaseModel):
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_rate: Decimal
    line_total: Decimal


class ParsedInvoice(BaseModel):
    invoice_number: str
    issue_date: date
    due_date: date | None = None
    currency: str
    supplier_tax_id: str
    supplier_name: str
    customer_tax_id: str
    customer_name: str
    subtotal_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    lines: list[ParsedInvoiceLine]


class FileError(BaseModel):
    filename: str
    message: str


class EFaturaParseResult(BaseModel):
    invoices: list[ParsedInvoice]
    errors: list[FileError]


class InvalidEFaturaError(Exception):
    """Raised when an XML document is not a parseable UBL-TR Invoice."""


def _text(el: ET.Element, path: str, source_name: str) -> str:
    found = el.find(path, NS)
    if found is None or found.text is None or not found.text.strip():
        raise InvalidEFaturaError(f"{source_name}: missing required element '{path}'")
    return found.text.strip()


def _decimal(el: ET.Element, path: str, source_name: str) -> Decimal:
    text = _text(el, path, source_name)
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise InvalidEFaturaError(f"{source_name}: invalid decimal '{text}' at '{path}'") from exc


def _date(el: ET.Element, path: str, source_name: str) -> date:
    text = _text(el, path, source_name)
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise InvalidEFaturaError(f"{source_name}: invalid date '{text}' at '{path}'") from exc


def _optional_date(el: ET.Element, path: str, source_name: str) -> date | None:
    found = el.find(path, NS)
    if found is None or found.text is None or not found.text.strip():
        return None
    text = found.text.strip()
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise InvalidEFaturaError(f"{source_name}: invalid date '{text}' at '{path}'") from exc


def _party_tax_id(party_el: ET.Element, source_name: str) -> str:
    return _text(party_el, "cac:PartyIdentification/cbc:ID", source_name)


def _party_name(party_el: ET.Element, source_name: str) -> str:
    name = party_el.find("cac:PartyName/cbc:Name", NS)
    if name is not None and name.text and name.text.strip():
        return name.text.strip()
    legal_name = party_el.find("cac:PartyLegalEntity/cbc:RegistrationName", NS)
    if legal_name is not None and legal_name.text and legal_name.text.strip():
        return legal_name.text.strip()
    raise InvalidEFaturaError(f"{source_name}: missing party name")


def _line_tax_rate(line_el: ET.Element, source_name: str) -> Decimal:
    path = "cac:TaxTotal/cac:TaxSubtotal/cbc:Percent"
    found = line_el.find(path, NS)
    if found is None or found.text is None or not found.text.strip():
        return Decimal("0")
    text = found.text.strip()
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise InvalidEFaturaError(f"{source_name}: invalid decimal '{text}' at '{path}'") from exc


def _parse_invoice_line(line_el: ET.Element, source_name: str) -> ParsedInvoiceLine:
    return ParsedInvoiceLine(
        description=_text(line_el, "cac:Item/cbc:Name", source_name),
        quantity=_decimal(line_el, "cbc:InvoicedQuantity", source_name),
        unit_price=_decimal(line_el, "cac:Price/cbc:PriceAmount", source_name),
        tax_rate=_line_tax_rate(line_el, source_name),
        line_total=_decimal(line_el, "cbc:LineExtensionAmount", source_name),
    )


def _parse_invoice_xml(xml_bytes: bytes, source_name: str) -> ParsedInvoice:
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise InvalidEFaturaError(f"{source_name}: malformed XML ({exc})") from exc

    local_tag = root.tag.rsplit("}", 1)[-1]
    if local_tag != "Invoice":
        raise InvalidEFaturaError(
            f"{source_name}: root element is not an Invoice (got '{local_tag}')"
        )

    supplier_party = root.find("cac:AccountingSupplierParty/cac:Party", NS)
    if supplier_party is None:
        raise InvalidEFaturaError(f"{source_name}: missing cac:AccountingSupplierParty/cac:Party")

    customer_party = root.find("cac:AccountingCustomerParty/cac:Party", NS)
    if customer_party is None:
        raise InvalidEFaturaError(f"{source_name}: missing cac:AccountingCustomerParty/cac:Party")

    monetary_total = root.find("cac:LegalMonetaryTotal", NS)
    if monetary_total is None:
        raise InvalidEFaturaError(f"{source_name}: missing cac:LegalMonetaryTotal")

    tax_total = root.find("cac:TaxTotal", NS)
    if tax_total is None:
        raise InvalidEFaturaError(f"{source_name}: missing cac:TaxTotal")

    line_elements = root.findall("cac:InvoiceLine", NS)
    if not line_elements:
        raise InvalidEFaturaError(f"{source_name}: no cac:InvoiceLine elements")

    return ParsedInvoice(
        invoice_number=_text(root, "cbc:ID", source_name),
        issue_date=_date(root, "cbc:IssueDate", source_name),
        due_date=_optional_date(root, "cac:PaymentTerms/cbc:PaymentDueDate", source_name),
        currency=_text(root, "cbc:DocumentCurrencyCode", source_name),
        supplier_tax_id=_party_tax_id(supplier_party, source_name),
        supplier_name=_party_name(supplier_party, source_name),
        customer_tax_id=_party_tax_id(customer_party, source_name),
        customer_name=_party_name(customer_party, source_name),
        subtotal_amount=_decimal(monetary_total, "cbc:TaxExclusiveAmount", source_name),
        tax_amount=_decimal(tax_total, "cbc:TaxAmount", source_name),
        total_amount=_decimal(monetary_total, "cbc:TaxInclusiveAmount", source_name),
        lines=[_parse_invoice_line(line_el, source_name) for line_el in line_elements],
    )


def parse_efatura_batch(content: bytes, filename: str | None = None) -> EFaturaParseResult:
    """Parse a UBL-TR 1.2 invoice XML, or a zip archive of such XML files.

    A single XML file that fails to parse raises `InvalidEFaturaError` -
    there is nothing else in the batch to recover. Inside a zip, a member
    that fails to parse is recorded in `errors` and the rest of the archive
    is still processed (file-level "bozuk satır toleransı").
    """
    suffix = Path(filename).suffix.lower() if filename else ""

    if suffix == ".zip":
        invoices: list[ParsedInvoice] = []
        errors: list[FileError] = []
        with zipfile.ZipFile(BytesIO(content)) as archive:
            for name in archive.namelist():
                if not name.lower().endswith(".xml"):
                    continue
                try:
                    invoices.append(_parse_invoice_xml(archive.read(name), name))
                except InvalidEFaturaError as exc:
                    errors.append(FileError(filename=name, message=str(exc)))
        return EFaturaParseResult(invoices=invoices, errors=errors)

    source_name = filename or "invoice.xml"
    invoice = _parse_invoice_xml(content, source_name)
    return EFaturaParseResult(invoices=[invoice], errors=[])
