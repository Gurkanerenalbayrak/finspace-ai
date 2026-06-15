from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CashflowEntry, Invoice
from app.models.enums import CashflowEntryStatus, InvoiceDirection


async def mark_invoices_as_cashflow_entries(
    session: AsyncSession, invoices: list[Invoice]
) -> list[CashflowEntry]:
    """Create EXPECTED `CashflowEntry` rows for newly-created invoices.

    One entry per invoice: `SALES` -> positive amount (expected inflow),
    `PURCHASE` -> negative amount (expected outflow), same signed convention
    as `Transaction.amount`. `expected_date` is the invoice's `due_date`, or
    its `issue_date` if no due date was present on the e-Fatura.

    `invoices` is expected to be `PersistResult.created_invoices` from
    `efatura_persister.persist_invoices` - already-deduplicated, so no
    separate idempotency check is needed here.

    Does not commit - the caller (T4.4) owns the transaction and the
    batch-level audit entry.
    """
    if not invoices:
        return []

    await session.flush()  # populate invoice.id (server-side default)

    entries: list[CashflowEntry] = []
    for invoice in invoices:
        sign = 1 if invoice.direction == InvoiceDirection.SALES else -1
        entry = CashflowEntry(
            org_id=invoice.org_id,
            status=CashflowEntryStatus.EXPECTED,
            amount=sign * invoice.total_amount,
            currency=invoice.currency,
            expected_date=invoice.due_date or invoice.issue_date,
            source_invoice_id=invoice.id,
        )
        session.add(entry)
        entries.append(entry)

    return entries
