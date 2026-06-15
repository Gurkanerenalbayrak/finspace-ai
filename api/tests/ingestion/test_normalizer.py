import uuid
from datetime import date
from decimal import Decimal

from app.ingestion.csv_parser import ParsedRow, ParseResult
from app.ingestion.normalizer import normalize_rows
from app.models.enums import TransactionSource

ORG_ID = uuid.uuid4()
BANK_ACCOUNT_ID = uuid.uuid4()
IMPORT_BATCH_ID = uuid.uuid4()


def _parse_result(*rows: ParsedRow) -> ParseResult:
    return ParseResult(template_name="isbank_csv", rows=list(rows), errors=[])


def _normalize(*rows: ParsedRow):
    return normalize_rows(
        _parse_result(*rows),
        org_id=ORG_ID,
        bank_account_id=BANK_ACCOUNT_ID,
        import_batch_id=IMPORT_BATCH_ID,
        currency="TRY",
    )


def test_debit_and_credit_rows_produce_signed_amount() -> None:
    debit_row = ParsedRow(
        row_number=2, value_date=date(2026, 1, 1), description="Kira", debit=Decimal("1500.00")
    )
    credit_row = ParsedRow(
        row_number=3, value_date=date(2026, 1, 2), description="Tahsilat", credit=Decimal("3250.75")
    )

    result = _normalize(debit_row, credit_row)

    assert result.errors == []
    assert [t.amount for t in result.transactions] == [Decimal("-1500.00"), Decimal("3250.75")]


def test_amount_row_passthrough_and_quantized() -> None:
    row = ParsedRow(
        row_number=2, value_date=date(2026, 1, 1), description="Kira", amount=Decimal("100.1")
    )

    result = _normalize(row)

    assert result.transactions[0].amount == Decimal("100.10")


def test_transaction_fields_set_from_context() -> None:
    row = ParsedRow(
        row_number=2, value_date=date(2026, 1, 1), description="Kira", credit=Decimal("100.00")
    )

    transaction = _normalize(row).transactions[0]

    assert transaction.org_id == ORG_ID
    assert transaction.bank_account_id == BANK_ACCOUNT_ID
    assert transaction.import_batch_id == IMPORT_BATCH_ID
    assert transaction.source == TransactionSource.BANK_CSV
    assert transaction.currency == "TRY"
    assert transaction.value_date == date(2026, 1, 1)
    assert transaction.description == "Kira"


def test_dedup_hash_stable_across_whitespace_and_case() -> None:
    row_a = ParsedRow(
        row_number=2,
        value_date=date(2026, 1, 1),
        description="Kira Ödemesi",
        credit=Decimal("100.00"),
    )
    row_b = ParsedRow(
        row_number=5,
        value_date=date(2026, 1, 1),
        description="  kira   ödemesi ",
        credit=Decimal("100.00"),
    )

    result = _normalize(row_a, row_b)

    assert result.transactions[0].dedup_hash == result.transactions[1].dedup_hash


def test_dedup_hash_differs_for_different_amounts() -> None:
    row_a = ParsedRow(
        row_number=2, value_date=date(2026, 1, 1), description="Kira", credit=Decimal("100.00")
    )
    row_b = ParsedRow(
        row_number=3, value_date=date(2026, 1, 1), description="Kira", credit=Decimal("200.00")
    )

    result = _normalize(row_a, row_b)

    assert result.transactions[0].dedup_hash != result.transactions[1].dedup_hash


def test_row_without_amount_or_debit_credit_is_reported_as_error() -> None:
    row = ParsedRow(row_number=4, value_date=date(2026, 1, 1), description="Bilinmeyen satır")

    result = _normalize(row)

    assert result.transactions == []
    assert len(result.errors) == 1
    assert result.errors[0].row_number == 4
