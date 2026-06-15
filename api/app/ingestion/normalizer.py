import hashlib
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from app.ingestion.csv_parser import ParsedRow, ParseResult, RowError
from app.models import Transaction
from app.models.enums import TransactionSource

AMOUNT_QUANTUM = Decimal("0.01")


@dataclass
class NormalizeResult:
    transactions: list[Transaction]
    errors: list[RowError]


def normalize_rows(
    parsed: ParseResult,
    *,
    org_id: UUID,
    bank_account_id: UUID | None,
    import_batch_id: UUID | None,
    currency: str,
) -> NormalizeResult:
    """Convert parsed bank-statement rows into canonical `Transaction` rows.

    Rows with neither a signed amount nor a debit/credit value are reported
    in `errors` (with the original file row_number) instead of raising —
    matches the "bozuk satır toleransı" used by `parse_bank_statement`.
    Does not check for existing duplicates (see T3.4) or persist anything.
    """
    transactions: list[Transaction] = []
    errors: list[RowError] = []
    for row in parsed.rows:
        try:
            amount = _signed_amount(row)
        except ValueError as exc:
            errors.append(RowError(row_number=row.row_number, message=str(exc)))
            continue

        dedup_hash = _dedup_hash(org_id, bank_account_id, row.value_date, amount, row.description)
        transactions.append(
            Transaction(
                org_id=org_id,
                bank_account_id=bank_account_id,
                import_batch_id=import_batch_id,
                source=TransactionSource.BANK_CSV,
                value_date=row.value_date,
                amount=amount,
                currency=currency,
                description=row.description,
                dedup_hash=dedup_hash,
            )
        )
    return NormalizeResult(transactions=transactions, errors=errors)


def _signed_amount(row: ParsedRow) -> Decimal:
    if row.amount is not None:
        value = row.amount
    elif row.credit is not None or row.debit is not None:
        value = (row.credit or Decimal("0")) - (row.debit or Decimal("0"))
    else:
        raise ValueError("row has neither amount nor debit/credit")
    return value.quantize(AMOUNT_QUANTUM, rounding=ROUND_HALF_UP)


def _dedup_hash(
    org_id: UUID, bank_account_id: UUID | None, value_date: date, amount: Decimal, description: str
) -> str:
    normalized_desc = " ".join(description.split()).casefold()
    raw = "|".join(
        [str(org_id), str(bank_account_id), value_date.isoformat(), str(amount), normalized_desc]
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
