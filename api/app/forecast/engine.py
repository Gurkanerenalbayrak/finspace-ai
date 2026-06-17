from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

import pandas as pd
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import org_scoped
from app.models.cashflow_entry import CashflowEntry
from app.models.enums import CashflowEntryStatus


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _sunday(d: date) -> date:
    return _monday(d) + timedelta(days=6)


def _to_decimal(v: float) -> Decimal:
    return Decimal(str(round(v, 2))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class ForecastWeekResult:
    week_start: date
    week_end: date
    currency: str
    planned_net: Decimal
    base_net: Decimal
    optimistic_net: Decimal
    pessimistic_net: Decimal
    base_closing: Decimal
    optimistic_closing: Decimal
    pessimistic_closing: Decimal


class ForecastEngine:
    def __init__(
        self,
        session: AsyncSession,
        org_id: UUID,
        currency: str = "TRY",
    ) -> None:
        self._session = session
        self._org_id = org_id
        self._currency = currency

    async def compute(self, weeks: int = 13) -> list[ForecastWeekResult]:
        today = date.today()
        history_from = _monday(today) - timedelta(weeks=16)

        trend, stddev, last_closing = await self._historical_stats(history_from, today)
        planned = await self._planned_by_week(today, weeks)

        results: list[ForecastWeekResult] = []
        base_close = last_closing
        opt_close = last_closing
        pess_close = last_closing

        for i in range(weeks):
            week_start = _monday(today) + timedelta(weeks=i + 1)
            week_end = _sunday(week_start)
            planned_net = planned.get(week_start, Decimal("0.00"))

            base_net = _to_decimal(float(planned_net) + trend)
            opt_net = _to_decimal(float(planned_net) + trend + 0.5 * stddev)
            pess_net = _to_decimal(float(planned_net) + trend - 0.5 * stddev)

            base_close = (base_close + base_net).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            opt_close = (opt_close + opt_net).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            pess_close = (pess_close + pess_net).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            results.append(
                ForecastWeekResult(
                    week_start=week_start,
                    week_end=week_end,
                    currency=self._currency,
                    planned_net=planned_net,
                    base_net=base_net,
                    optimistic_net=opt_net,
                    pessimistic_net=pess_net,
                    base_closing=base_close,
                    optimistic_closing=opt_close,
                    pessimistic_closing=pess_close,
                )
            )

        return results

    async def _historical_stats(
        self, date_from: date, date_to: date
    ) -> tuple[float, float, Decimal]:
        sql = (
            "SELECT date, net, closing_balance "
            "FROM mv_daily_cash_position "
            "WHERE org_id = :oid AND currency = :cur "
            "AND date >= :df AND date <= :dt "
            "ORDER BY date"
        )
        result = await self._session.execute(
            text(sql),
            {
                "oid": self._org_id,
                "cur": self._currency,
                "df": date_from,
                "dt": date_to,
            },
        )
        rows = result.mappings().all()

        if not rows:
            return 0.0, 0.0, Decimal("0.00")

        last_closing = Decimal(str(rows[-1]["closing_balance"]))

        df = pd.DataFrame([{"date": r["date"], "net": float(r["net"])} for r in rows])
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date")

        weekly = df["net"].resample("W-MON", label="left", closed="left").sum()

        if len(weekly) < 2:
            return float(weekly.iloc[-1]) if len(weekly) == 1 else 0.0, 0.0, last_closing

        trend_series = weekly.rolling(window=4, min_periods=1).mean()
        trend = float(trend_series.iloc[-1])

        std_series = weekly.rolling(window=8, min_periods=2).std()
        raw_std = std_series.iloc[-1]
        stddev = 0.0 if math.isnan(raw_std) else float(raw_std)

        return trend, stddev, last_closing

    async def _planned_by_week(self, from_date: date, weeks: int) -> dict[date, Decimal]:
        to_date = _monday(from_date) + timedelta(weeks=weeks + 1)
        q = (
            org_scoped(CashflowEntry, self._org_id)
            .where(CashflowEntry.status == CashflowEntryStatus.EXPECTED)
            .where(CashflowEntry.currency == self._currency)
            .where(CashflowEntry.expected_date >= from_date)
            .where(CashflowEntry.expected_date < to_date)
        )
        result = await self._session.execute(q)
        entries = result.scalars().all()

        by_week: dict[date, Decimal] = {}
        for entry in entries:
            week = _monday(entry.expected_date)
            by_week[week] = by_week.get(week, Decimal("0.00")) + entry.amount

        return {k: v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for k, v in by_week.items()}
