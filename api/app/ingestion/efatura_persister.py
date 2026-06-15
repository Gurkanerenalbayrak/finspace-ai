from dataclasses import dataclass
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import org_scoped
from app.ingestion.efatura_parser import ParsedInvoice
from app.models import Counterparty, Invoice, InvoiceLine, Organization
from app.models.enums import InvoiceDirection


class InvoiceError(BaseModel):
    invoice_number: str
    message: str


@dataclass
class PersistResult:
    created_invoices: list[Invoice]
    skipped_count: int
    errors: list[InvoiceError]


def _resolve_direction(
    org_tax_id: str | None, parsed: ParsedInvoice
) -> tuple[InvoiceDirection, str, str] | None:
    """Return (direction, counterparty_tax_id, counterparty_name), or None if undeterminable.

    The org is the supplier on its own sales invoices and the customer on
    its own purchase invoices; the counterparty is whichever side isn't the
    org.
    """
    if org_tax_id == parsed.supplier_tax_id:
        return InvoiceDirection.SALES, parsed.customer_tax_id, parsed.customer_name
    if org_tax_id == parsed.customer_tax_id:
        return InvoiceDirection.PURCHASE, parsed.supplier_tax_id, parsed.supplier_name
    return None


async def _get_or_create_counterparty(
    session: AsyncSession,
    org_id: UUID,
    tax_id: str,
    name: str,
    cache: dict[str, Counterparty],
) -> Counterparty:
    cached = cache.get(tax_id)
    if cached is not None:
        if cached.name != name:
            cached.name = name
        return cached

    stmt = org_scoped(Counterparty, org_id).where(Counterparty.tax_id == tax_id)
    counterparty = (await session.execute(stmt)).scalar_one_or_none()
    if counterparty is None:
        counterparty = Counterparty(org_id=org_id, tax_id=tax_id, name=name)
        session.add(counterparty)
        await session.flush()
    elif counterparty.name != name:
        counterparty.name = name

    cache[tax_id] = counterparty
    return counterparty


async def _invoice_exists(
    session: AsyncSession,
    org_id: UUID,
    counterparty_id: UUID,
    direction: InvoiceDirection,
    invoice_number: str,
) -> bool:
    stmt = org_scoped(Invoice, org_id).where(
        Invoice.counterparty_id == counterparty_id,
        Invoice.direction == direction,
        Invoice.invoice_number == invoice_number,
    )
    return (await session.execute(stmt)).scalar_one_or_none() is not None


async def persist_invoices(
    session: AsyncSession,
    org_id: UUID,
    parsed_invoices: list[ParsedInvoice],
    *,
    import_batch_id: UUID | None = None,
) -> PersistResult:
    """Persist parsed e-Fatura invoices as `Invoice`/`InvoiceLine` rows.

    For each invoice, the direction (sales/purchase) is resolved by
    comparing the org's own `tax_id` against the invoice's supplier and
    customer tax_ids; the other party becomes (or matches) a `Counterparty`.
    An invoice whose direction can't be resolved is reported in `errors` and
    not persisted - it doesn't fail the rest of the batch. Re-processing an
    invoice that already exists (same org/counterparty/direction/number) is
    skipped (idempotent re-import, same "skip + sayaç" as T3.4's dedup).

    Does not commit or write AuditLog - the caller (T4.4) owns the
    transaction and the batch-level audit entry.
    """
    org = await session.get(Organization, org_id)
    org_tax_id = org.tax_id if org is not None else None

    created_invoices: list[Invoice] = []
    errors: list[InvoiceError] = []
    skipped_count = 0
    counterparty_cache: dict[str, Counterparty] = {}

    for parsed in parsed_invoices:
        resolved = _resolve_direction(org_tax_id, parsed)
        if resolved is None:
            if org_tax_id is None:
                message = "organization has no tax_id configured; cannot determine direction"
            else:
                message = (
                    f"org tax_id ({org_tax_id}) matches neither supplier "
                    f"({parsed.supplier_tax_id}) nor customer ({parsed.customer_tax_id})"
                )
            errors.append(InvoiceError(invoice_number=parsed.invoice_number, message=message))
            continue

        direction, counterparty_tax_id, counterparty_name = resolved
        counterparty = await _get_or_create_counterparty(
            session, org_id, counterparty_tax_id, counterparty_name, counterparty_cache
        )

        if await _invoice_exists(
            session, org_id, counterparty.id, direction, parsed.invoice_number
        ):
            skipped_count += 1
            continue

        invoice = Invoice(
            org_id=org_id,
            counterparty_id=counterparty.id,
            import_batch_id=import_batch_id,
            direction=direction,
            invoice_number=parsed.invoice_number,
            issue_date=parsed.issue_date,
            due_date=parsed.due_date,
            currency=parsed.currency,
            subtotal_amount=parsed.subtotal_amount,
            tax_amount=parsed.tax_amount,
            total_amount=parsed.total_amount,
            lines=[
                InvoiceLine(
                    org_id=org_id,
                    description=line.description,
                    quantity=line.quantity,
                    unit_price=line.unit_price,
                    tax_rate=line.tax_rate,
                    line_total=line.line_total,
                )
                for line in parsed.lines
            ],
        )
        session.add(invoice)
        created_invoices.append(invoice)

    return PersistResult(
        created_invoices=created_invoices, skipped_count=skipped_count, errors=errors
    )
