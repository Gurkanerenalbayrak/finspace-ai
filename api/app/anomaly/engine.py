from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.anomaly.config import Z_SCORE_MED
from app.anomaly.rules import (
    AnomalyFinding,
    _CashRow,
    _InvoiceRow,
    _TxRow,
    check_cash_drop,
    check_category_deviation,
    check_duplicate_suspected,
    check_large_transaction,
    check_overdue_invoices,
)
from app.anomaly.streaming import OrgStreamModel
from app.core import audit
from app.db.session import org_scoped
from app.models.anomaly import Anomaly
from app.models.enums import AnomalySeverity, InvoiceDirection, InvoiceStatus
from app.models.invoice import Invoice
from app.models.transaction import Transaction


class AnomalyScanner:
    def __init__(self, session: AsyncSession, org_id: UUID) -> None:
        self._session = session
        self._org_id = org_id

    async def scan(self) -> list[Anomaly]:
        txs = await self._fetch_transactions(days=90)
        invs = await self._fetch_open_invoices()
        mv_rows = await self._fetch_cash_positions(days=30)

        findings: list[AnomalyFinding] = [
            *check_large_transaction(txs),
            *check_category_deviation(txs),
            *check_duplicate_suspected(txs),
            *check_overdue_invoices(invs),
            *check_cash_drop(mv_rows),
        ]
        new_findings = await self._dedup(findings)
        return await self._persist(new_findings)

    async def streaming_check(self, new_tx_ids: list[UUID]) -> list[Anomaly]:
        """Process specific new transactions through the online River model."""
        if not new_tx_ids:
            return []

        q = org_scoped(Transaction, self._org_id).where(Transaction.id.in_(new_tx_ids))
        result = await self._session.execute(q)
        txs = list(result.scalars().all())

        model = OrgStreamModel.load(self._org_id)
        findings: list[AnomalyFinding] = []
        for tx in txs:
            z = model.score_and_update(float(abs(tx.amount)))
            if z >= Z_SCORE_MED:
                from app.anomaly.config import Z_SCORE_HIGH

                sev = AnomalySeverity.HIGH if z >= Z_SCORE_HIGH else AnomalySeverity.MEDIUM
                findings.append(
                    AnomalyFinding(
                        rule_code="LARGE_TRANSACTION",
                        severity=sev,
                        explanation=(
                            f"{tx.description or 'İşlem'}: {abs(tx.amount):.2f} {tx.currency} "
                            f"tutarındaki işlem online modelde {z:.1f}σ outlier."
                        ),
                        related_entity_type="Transaction",
                        related_entity_id=tx.id,
                    )
                )
        model.save(self._org_id)

        new_findings = await self._dedup(findings)
        return await self._persist(new_findings)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    async def _fetch_transactions(self, days: int) -> list[_TxRow]:
        cutoff = date.today() - timedelta(days=days)
        q = org_scoped(Transaction, self._org_id).where(Transaction.value_date >= cutoff)
        result = await self._session.execute(q)
        return [
            _TxRow(
                id=tx.id,
                amount=tx.amount,
                currency=tx.currency,
                description=tx.description,
                value_date=tx.value_date,
                category=tx.category,
            )
            for tx in result.scalars().all()
        ]

    async def _fetch_open_invoices(self) -> list[_InvoiceRow]:
        q = (
            org_scoped(Invoice, self._org_id)
            .where(Invoice.status == InvoiceStatus.OPEN)
            .where(Invoice.direction == InvoiceDirection.SALES)
        )
        result = await self._session.execute(q)
        return [
            _InvoiceRow(
                id=inv.id,
                invoice_number=inv.invoice_number,
                total_amount=inv.total_amount,
                currency=inv.currency,
                due_date=inv.due_date,
            )
            for inv in result.scalars().all()
        ]

    async def _fetch_cash_positions(self, days: int) -> list[_CashRow]:
        cutoff = date.today() - timedelta(days=days)
        sql = (
            "SELECT date, closing_balance, currency "
            "FROM mv_daily_cash_position "
            "WHERE org_id = :oid AND currency = 'TRY' AND date >= :cutoff "
            "ORDER BY date"
        )
        result = await self._session.execute(text(sql), {"oid": self._org_id, "cutoff": cutoff})
        return [
            _CashRow(
                date=row["date"],
                closing_balance=Decimal(str(row["closing_balance"])),
                currency=row["currency"],
            )
            for row in result.mappings().all()
        ]

    async def _dedup(self, findings: list[AnomalyFinding]) -> list[AnomalyFinding]:
        if not findings:
            return []

        window_24h = datetime.now(UTC) - timedelta(hours=24)
        window_4h = datetime.now(UTC) - timedelta(hours=4)

        # Existing anomalies in the dedup window
        q = select(Anomaly.rule_code, Anomaly.related_entity_id).where(
            and_(
                Anomaly.org_id == self._org_id,
                Anomaly.created_at >= window_24h,
            )
        )
        result = await self._session.execute(q)
        existing: set[tuple[str, UUID | None]] = {
            (row.rule_code, row.related_entity_id) for row in result
        }

        new: list[AnomalyFinding] = []
        for f in findings:
            key = (f.rule_code, f.related_entity_id)
            if f.related_entity_id is None:
                # Entity-less rules (e.g., CASH_DROP): tighter 4h window
                q4 = select(Anomaly.id).where(
                    and_(
                        Anomaly.org_id == self._org_id,
                        Anomaly.rule_code == f.rule_code,
                        Anomaly.related_entity_id.is_(None),
                        Anomaly.created_at >= window_4h,
                    )
                )
                r4 = await self._session.execute(q4)
                if r4.first() is not None:
                    continue
            elif key in existing:
                continue
            new.append(f)
        return new

    async def _persist(self, findings: list[AnomalyFinding]) -> list[Anomaly]:
        anomalies: list[Anomaly] = []
        for f in findings:
            a = Anomaly(
                org_id=self._org_id,
                rule_code=f.rule_code,
                severity=f.severity,
                explanation=f.explanation,
                related_entity_type=f.related_entity_type,
                related_entity_id=f.related_entity_id,
            )
            self._session.add(a)
            await self._session.flush()
            await audit.record(
                self._session,
                org_id=self._org_id,
                actor="system",
                action="anomaly.detected",
                entity="Anomaly",
                entity_id=a.id,
                payload={"rule_code": f.rule_code, "severity": f.severity.value},
            )
            anomalies.append(a)
        if anomalies:
            await self._session.commit()
        return anomalies
