from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

import pandas as pd

from app.anomaly.config import (
    CASH_DROP_PCT,
    IQR_FACTOR,
    MIN_SAMPLES,
    OVERDUE_HIGH_DAYS,
    OVERDUE_MED_DAYS,
    Z_SCORE_HIGH,
    Z_SCORE_MED,
)
from app.models.anomaly import Anomaly  # noqa: F401 — re-exported for engine
from app.models.enums import AnomalySeverity


@dataclass
class AnomalyFinding:
    rule_code: str
    severity: AnomalySeverity
    explanation: str
    related_entity_type: str | None = None
    related_entity_id: UUID | None = None


# ---------------------------------------------------------------------------
# Rule: LARGE_TRANSACTION
# ---------------------------------------------------------------------------


@dataclass
class _TxRow:
    id: UUID
    amount: Decimal
    currency: str
    description: str
    value_date: date
    category: str | None = field(default=None)


def check_large_transaction(txs: list[_TxRow]) -> list[AnomalyFinding]:
    """Flag transactions whose absolute amount is a z-score outlier."""
    if len(txs) < MIN_SAMPLES:
        return []

    amounts = [float(abs(t.amount)) for t in txs]
    s = pd.Series(amounts)
    mean = float(s.mean())
    std = float(s.std(ddof=1))
    if std == 0:
        return []

    findings: list[AnomalyFinding] = []
    for tx in txs:
        z = (float(abs(tx.amount)) - mean) / std
        if z >= Z_SCORE_MED:
            sev = AnomalySeverity.HIGH if z >= Z_SCORE_HIGH else AnomalySeverity.MEDIUM
            findings.append(
                AnomalyFinding(
                    rule_code="LARGE_TRANSACTION",
                    severity=sev,
                    explanation=(
                        f"{tx.description or 'İşlem'}: {abs(tx.amount):.2f} {tx.currency} "
                        f"tutarındaki işlem geçmiş ortalamadan {z:.1f}σ uzakta "
                        f"(ort. {mean:.0f} {tx.currency})."
                    ),
                    related_entity_type="Transaction",
                    related_entity_id=tx.id,
                )
            )
    return findings


# ---------------------------------------------------------------------------
# Rule: CATEGORY_SPEND_DEVIATION
# ---------------------------------------------------------------------------


def check_category_deviation(txs: list[_TxRow]) -> list[AnomalyFinding]:
    """Flag categories whose current-week spend is an IQR outlier."""
    if len(txs) < MIN_SAMPLES:
        return []

    rows = [
        {
            "category": t.category or "Diğer",
            "amount": float(abs(t.amount)),
            "value_date": pd.Timestamp(t.value_date),
        }
        for t in txs
        if float(t.amount) < 0  # outflows only
    ]
    if not rows:
        return []

    df = pd.DataFrame(rows)
    df = df.set_index("value_date")

    findings: list[AnomalyFinding] = []
    for cat, group in df.groupby("category"):
        weekly = group["amount"].resample("W-MON").sum()
        if len(weekly) < 3:
            continue
        q1 = float(weekly.quantile(0.25))
        q3 = float(weekly.quantile(0.75))
        iqr = q3 - q1
        upper = q3 + IQR_FACTOR * iqr
        last_week = float(weekly.iloc[-1])
        if last_week > upper and iqr > 0:
            factor = last_week / upper if upper > 0 else 0.0
            findings.append(
                AnomalyFinding(
                    rule_code="CATEGORY_SPEND_DEVIATION",
                    severity=AnomalySeverity.MEDIUM,
                    explanation=(
                        f"'{cat}' kategorisi bu hafta {last_week:.0f} TRY — "
                        f"geçmiş {factor:.1f}× IQR üzerinde."
                    ),
                )
            )
    return findings


# ---------------------------------------------------------------------------
# Rule: DUPLICATE_SUSPECTED
# ---------------------------------------------------------------------------


def check_duplicate_suspected(txs: list[_TxRow]) -> list[AnomalyFinding]:
    """Flag transactions with same absolute amount + description appearing ≥2 times within 24h."""
    findings: list[AnomalyFinding] = []
    # Sort by (description, amount, date) for O(n log n) check
    sorted_txs = sorted(txs, key=lambda t: (t.description, abs(t.amount), t.value_date))
    i = 0
    while i < len(sorted_txs):
        j = i + 1
        group: list[_TxRow] = [sorted_txs[i]]
        while j < len(sorted_txs):
            cur = sorted_txs[j]
            ref = sorted_txs[i]
            if cur.description != ref.description or abs(cur.amount) != abs(ref.amount):
                break
            d1 = datetime(ref.value_date.year, ref.value_date.month, ref.value_date.day, tzinfo=UTC)
            d2 = datetime(cur.value_date.year, cur.value_date.month, cur.value_date.day, tzinfo=UTC)
            if abs((d2 - d1).total_seconds()) <= 86400:
                group.append(cur)
            j += 1
        if len(group) >= 2:
            amt = abs(sorted_txs[i].amount)
            cur_code = sorted_txs[i].currency
            findings.append(
                AnomalyFinding(
                    rule_code="DUPLICATE_SUSPECTED",
                    severity=AnomalySeverity.MEDIUM,
                    explanation=(
                        f"Şüpheli tekrar: {amt:.2f} {cur_code} tutarlı işlem "
                        f"24 saat içinde {len(group)} kez görüldü."
                    ),
                    related_entity_type="Transaction",
                    related_entity_id=group[0].id,
                )
            )
        i = j
    return findings


# ---------------------------------------------------------------------------
# Rule: OVERDUE_COLLECTION
# ---------------------------------------------------------------------------


@dataclass
class _InvoiceRow:
    id: UUID
    invoice_number: str
    total_amount: Decimal
    currency: str
    due_date: date | None


def check_overdue_invoices(invoices: list[_InvoiceRow]) -> list[AnomalyFinding]:
    """Flag open SALES invoices overdue beyond thresholds."""
    today = date.today()
    findings: list[AnomalyFinding] = []
    for inv in invoices:
        if inv.due_date is None:
            continue
        days = (today - inv.due_date).days
        if days >= OVERDUE_MED_DAYS:
            sev = AnomalySeverity.HIGH if days >= OVERDUE_HIGH_DAYS else AnomalySeverity.MEDIUM
            findings.append(
                AnomalyFinding(
                    rule_code="OVERDUE_COLLECTION",
                    severity=sev,
                    explanation=(
                        f"Fatura {inv.invoice_number}: {days} gün vadesi geçmiş, "
                        f"tutar {inv.total_amount:.2f} {inv.currency}."
                    ),
                    related_entity_type="Invoice",
                    related_entity_id=inv.id,
                )
            )
    return findings


# ---------------------------------------------------------------------------
# Rule: CASH_POSITION_DROP
# ---------------------------------------------------------------------------


@dataclass
class _CashRow:
    date: date
    closing_balance: Decimal
    currency: str


def check_cash_drop(rows: list[_CashRow]) -> list[AnomalyFinding]:
    """Flag days where closing balance dropped by ≥ CASH_DROP_PCT vs previous day."""
    if len(rows) < 2:
        return []
    findings: list[AnomalyFinding] = []
    sorted_rows = sorted(rows, key=lambda r: r.date)
    for i in range(1, len(sorted_rows)):
        prev = sorted_rows[i - 1]
        curr = sorted_rows[i]
        if prev.closing_balance <= 0:
            continue
        drop = float((prev.closing_balance - curr.closing_balance) / prev.closing_balance)
        if drop >= CASH_DROP_PCT:
            findings.append(
                AnomalyFinding(
                    rule_code="CASH_POSITION_DROP",
                    severity=AnomalySeverity.MEDIUM,
                    explanation=(
                        f"Nakit pozisyonu {drop * 100:.1f}% düştü: "
                        f"{prev.closing_balance:.0f} → {curr.closing_balance:.0f} "
                        f"{curr.currency} ({curr.date})."
                    ),
                )
            )
    return findings


__all__ = [
    "AnomalyFinding",
    "_TxRow",
    "_InvoiceRow",
    "_CashRow",
    "check_large_transaction",
    "check_category_deviation",
    "check_duplicate_suspected",
    "check_overdue_invoices",
    "check_cash_drop",
]
