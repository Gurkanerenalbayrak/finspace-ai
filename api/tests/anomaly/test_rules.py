"""Pure unit tests for anomaly rule functions — no DB required."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from app.anomaly.rules import (
    _CashRow,
    _InvoiceRow,
    _TxRow,
    check_cash_drop,
    check_duplicate_suspected,
    check_large_transaction,
    check_overdue_invoices,
)
from app.models.enums import AnomalySeverity


def _make_tx(
    amount: Decimal,
    description: str = "test",
    days_ago: int = 0,
) -> _TxRow:
    return _TxRow(
        id=uuid4(),
        amount=amount,
        currency="TRY",
        description=description,
        value_date=date.today() - timedelta(days=days_ago),
    )


# ---------------------------------------------------------------------------
# LARGE_TRANSACTION
# ---------------------------------------------------------------------------


def test_large_tx_high_severity() -> None:
    # 20 normal transactions + 1 extreme outlier → HIGH (z ≈ 4.36)
    normal = [_make_tx(Decimal("100.00"), days_ago=i) for i in range(20)]
    outlier = _make_tx(Decimal("100000.00"))
    findings = check_large_transaction(normal + [outlier])
    assert len(findings) == 1
    assert findings[0].rule_code == "LARGE_TRANSACTION"
    assert findings[0].severity == AnomalySeverity.HIGH
    assert findings[0].related_entity_id == outlier.id


def test_large_tx_no_outlier_returns_empty() -> None:
    txs = [_make_tx(Decimal("100.00"), days_ago=i) for i in range(10)]
    assert check_large_transaction(txs) == []


def test_large_tx_min_samples_guard() -> None:
    # Fewer than MIN_SAMPLES (5) → always empty
    txs = [_make_tx(Decimal("999999.00"), days_ago=i) for i in range(4)]
    assert check_large_transaction(txs) == []


def test_large_tx_all_zero_std_returns_empty() -> None:
    # All identical values → std=0, no anomalies
    txs = [_make_tx(Decimal("500.00"), days_ago=i) for i in range(8)]
    assert check_large_transaction(txs) == []


# ---------------------------------------------------------------------------
# OVERDUE_COLLECTION
# ---------------------------------------------------------------------------


def _make_inv(days_overdue: int) -> _InvoiceRow:
    return _InvoiceRow(
        id=uuid4(),
        invoice_number=f"INV-{days_overdue}",
        total_amount=Decimal("1000.00"),
        currency="TRY",
        due_date=date.today() - timedelta(days=days_overdue),
    )


def test_overdue_high_severity() -> None:
    inv = _make_inv(65)
    findings = check_overdue_invoices([inv])
    assert len(findings) == 1
    assert findings[0].rule_code == "OVERDUE_COLLECTION"
    assert findings[0].severity == AnomalySeverity.HIGH
    assert findings[0].related_entity_id == inv.id


def test_overdue_medium_severity() -> None:
    inv = _make_inv(35)
    findings = check_overdue_invoices([inv])
    assert len(findings) == 1
    assert findings[0].severity == AnomalySeverity.MEDIUM


def test_overdue_not_yet_due_returns_empty() -> None:
    inv = _make_inv(10)
    assert check_overdue_invoices([inv]) == []


def test_overdue_no_due_date_skipped() -> None:
    inv = _InvoiceRow(
        id=uuid4(),
        invoice_number="INV-NODATE",
        total_amount=Decimal("1000.00"),
        currency="TRY",
        due_date=None,
    )
    assert check_overdue_invoices([inv]) == []


# ---------------------------------------------------------------------------
# DUPLICATE_SUSPECTED
# ---------------------------------------------------------------------------


def test_duplicate_within_24h() -> None:
    tx1 = _make_tx(Decimal("500.00"), description="Fatura ödemesi", days_ago=0)
    tx2 = _make_tx(Decimal("500.00"), description="Fatura ödemesi", days_ago=0)
    findings = check_duplicate_suspected([tx1, tx2])
    assert len(findings) == 1
    assert findings[0].rule_code == "DUPLICATE_SUSPECTED"


def test_duplicate_beyond_24h_no_finding() -> None:
    tx1 = _make_tx(Decimal("500.00"), description="same", days_ago=0)
    tx2 = _make_tx(Decimal("500.00"), description="same", days_ago=2)
    assert check_duplicate_suspected([tx1, tx2]) == []


def test_duplicate_different_amounts_no_finding() -> None:
    tx1 = _make_tx(Decimal("500.00"), description="same", days_ago=0)
    tx2 = _make_tx(Decimal("600.00"), description="same", days_ago=0)
    assert check_duplicate_suspected([tx1, tx2]) == []


# ---------------------------------------------------------------------------
# CASH_POSITION_DROP
# ---------------------------------------------------------------------------


def test_cash_drop_triggers() -> None:
    today = date.today()
    rows = [
        _CashRow(
            date=today - timedelta(days=1), closing_balance=Decimal("10000.00"), currency="TRY"
        ),  # noqa: E501
        _CashRow(date=today, closing_balance=Decimal("7000.00"), currency="TRY"),
    ]
    findings = check_cash_drop(rows)
    assert len(findings) == 1
    assert findings[0].rule_code == "CASH_POSITION_DROP"
    assert findings[0].severity == AnomalySeverity.MEDIUM


def test_cash_drop_small_drop_no_finding() -> None:
    today = date.today()
    rows = [
        _CashRow(
            date=today - timedelta(days=1), closing_balance=Decimal("10000.00"), currency="TRY"
        ),  # noqa: E501
        _CashRow(date=today, closing_balance=Decimal("9500.00"), currency="TRY"),  # 5% drop
    ]
    assert check_cash_drop(rows) == []


def test_cash_drop_single_row_returns_empty() -> None:
    rows = [_CashRow(date=date.today(), closing_balance=Decimal("10000.00"), currency="TRY")]
    assert check_cash_drop(rows) == []
