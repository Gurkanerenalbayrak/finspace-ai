from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import org_scoped
from app.forecast.engine import ForecastEngine
from app.models.anomaly import Anomaly
from app.models.enums import AnomalySeverity, InvoiceDirection, InvoiceStatus
from app.models.invoice import Invoice
from app.models.transaction import Transaction

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "get_cash_position",
        "description": (
            "Org'un günlük nakit pozisyonunu döner: tarih, para birimi, "
            "giriş (inflows), çıkış (outflows), net ve kapanış bakiyesi."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "currency": {
                    "type": "string",
                    "description": "Para birimi (TRY, USD vb.). Belirtilmezse tüm para birimleri.",
                },
                "days": {
                    "type": "integer",
                    "description": "Kaç gün geriye bakılsın (1–365, varsayılan 30).",
                },
            },
        },
    },
    {
        "name": "query_transactions",
        "description": "Banka/işlem kayıtlarını filtrele ve listele.",
        "input_schema": {
            "type": "object",
            "properties": {
                "date_from": {"type": "string", "description": "Başlangıç tarihi ISO (YYYY-MM-DD)"},
                "date_to": {"type": "string", "description": "Bitiş tarihi ISO (YYYY-MM-DD)"},
                "category": {"type": "string", "description": "İşlem kategorisi"},
                "min_amount": {"type": "string", "description": "Minimum tutar (örn. '1000.00')"},
                "max_amount": {"type": "string", "description": "Maksimum tutar (string)"},
                "limit": {
                    "type": "integer",
                    "description": "Maks. kayıt sayısı (1–100, varsayılan 20)",
                },
            },
        },
    },
    {
        "name": "get_forecast",
        "description": "13 haftalık nakit projeksiyonunu (baz/iyimser/kötümser senaryo) döner.",
        "input_schema": {
            "type": "object",
            "properties": {
                "weeks": {
                    "type": "integer",
                    "description": "Kaç hafta ilerisi (max 13, varsayılan 13)",
                },
                "currency": {"type": "string", "description": "Para birimi (varsayılan TRY)"},
            },
        },
    },
    {
        "name": "list_anomalies",
        "description": "Anomali dedektörünün tespit ettiği anormal işlem/durumları listeler.",
        "input_schema": {
            "type": "object",
            "properties": {
                "severity": {
                    "type": "string",
                    "enum": ["low", "medium", "high"],
                    "description": "Filtrelenecek önem derecesi",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maks. kayıt sayısı (max 50, varsayılan 10)",
                },
            },
        },
    },
    {
        "name": "get_ar_aging",
        "description": "Vadesi geçmiş alacak/borç faturalarını vade dilimlerine göre özetler.",
        "input_schema": {
            "type": "object",
            "properties": {
                "direction": {
                    "type": "string",
                    "enum": ["sales", "purchase"],
                    "description": "'sales' = alacak, 'purchase' = borç",
                },
                "currency": {"type": "string", "description": "Para birimi filtresi"},
            },
        },
    },
]

_TOOL_NAMES = {td["name"] for td in TOOL_DEFINITIONS}


class ToolError(Exception):
    pass


async def get_cash_position(
    session: AsyncSession,
    org_id: UUID,
    *,
    currency: str | None = None,
    days: int = 30,
) -> list[dict[str, Any]]:
    days = min(max(days, 1), 365)
    since = date.today() - timedelta(days=days)

    sql = (
        "SELECT date, currency, inflows, outflows, net, closing_balance "
        "FROM mv_daily_cash_position "
        "WHERE org_id = :org_id AND date >= :since"
    )
    params: dict[str, Any] = {"org_id": org_id, "since": since}

    if currency:
        sql += " AND currency = :currency"
        params["currency"] = currency

    sql += " ORDER BY date DESC"
    result = await session.execute(text(sql), params)
    rows = result.mappings().all()
    return [
        {
            "date": str(r["date"]),
            "currency": r["currency"],
            "inflows": str(r["inflows"]),
            "outflows": str(r["outflows"]),
            "net": str(r["net"]),
            "closing_balance": str(r["closing_balance"]),
        }
        for r in rows
    ]


async def query_transactions(
    session: AsyncSession,
    org_id: UUID,
    *,
    date_from: str | None = None,
    date_to: str | None = None,
    category: str | None = None,
    min_amount: str | None = None,
    max_amount: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    limit = min(max(limit, 1), 100)
    q = org_scoped(Transaction, org_id).order_by(Transaction.value_date.desc()).limit(limit)

    if date_from:
        q = q.where(Transaction.value_date >= date.fromisoformat(date_from))
    if date_to:
        q = q.where(Transaction.value_date <= date.fromisoformat(date_to))
    if category:
        q = q.where(Transaction.category == category)
    if min_amount:
        q = q.where(Transaction.amount >= Decimal(min_amount))
    if max_amount:
        q = q.where(Transaction.amount <= Decimal(max_amount))

    result = await session.execute(q)
    txns = result.scalars().all()
    return [
        {
            "id": str(t.id),
            "value_date": str(t.value_date),
            "amount": str(t.amount),
            "currency": t.currency,
            "description": t.description,
            "category": t.category,
        }
        for t in txns
    ]


async def get_forecast(
    session: AsyncSession,
    org_id: UUID,
    *,
    weeks: int = 13,
    currency: str = "TRY",
) -> list[dict[str, Any]]:
    weeks = min(max(weeks, 1), 13)
    engine = ForecastEngine(session, org_id, currency)
    results = await engine.compute(weeks=weeks)
    return [
        {
            "week_start": str(r.week_start),
            "week_end": str(r.week_end),
            "currency": r.currency,
            "planned_net": str(r.planned_net),
            "base_net": str(r.base_net),
            "optimistic_net": str(r.optimistic_net),
            "pessimistic_net": str(r.pessimistic_net),
            "base_closing": str(r.base_closing),
        }
        for r in results
    ]


async def list_anomalies(
    session: AsyncSession,
    org_id: UUID,
    *,
    severity: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    limit = min(max(limit, 1), 50)
    q = org_scoped(Anomaly, org_id).order_by(Anomaly.created_at.desc()).limit(limit)

    if severity:
        try:
            sev = AnomalySeverity(severity.lower())
        except ValueError as exc:
            raise ToolError(f"Geçersiz severity değeri: {severity!r}") from exc
        q = q.where(Anomaly.severity == sev)

    result = await session.execute(q)
    anomalies = result.scalars().all()
    return [
        {
            "id": str(a.id),
            "rule_code": a.rule_code,
            "severity": a.severity,
            "explanation": a.explanation,
            "created_at": str(a.created_at),
        }
        for a in anomalies
    ]


async def get_ar_aging(
    session: AsyncSession,
    org_id: UUID,
    *,
    direction: str | None = None,
    currency: str | None = None,
) -> list[dict[str, Any]]:
    q = select(Invoice).where(Invoice.org_id == org_id, Invoice.status == InvoiceStatus.OPEN)
    if direction:
        try:
            dir_enum = InvoiceDirection(direction.lower())
        except ValueError as exc:
            raise ToolError(f"Geçersiz direction değeri: {direction!r}") from exc
        q = q.where(Invoice.direction == dir_enum)
    if currency:
        q = q.where(Invoice.currency == currency)

    result = await session.execute(q)
    invoices = result.scalars().all()

    today = date.today()
    buckets: dict[str, Decimal] = {
        "current": Decimal("0"),
        "1_30": Decimal("0"),
        "31_60": Decimal("0"),
        "61_90": Decimal("0"),
        "over_90": Decimal("0"),
    }
    counts: dict[str, int] = dict.fromkeys(buckets, 0)

    for inv in invoices:
        if inv.due_date is None:
            continue
        overdue = (today - inv.due_date).days
        if overdue <= 0:
            key = "current"
        elif overdue <= 30:
            key = "1_30"
        elif overdue <= 60:
            key = "31_60"
        elif overdue <= 90:
            key = "61_90"
        else:
            key = "over_90"
        buckets[key] += inv.total_amount
        counts[key] += 1

    return [
        {
            "bucket": k,
            "total_amount": str(v),
            "count": counts[k],
            "currency": currency or "mixed",
        }
        for k, v in buckets.items()
    ]


async def execute_tool(
    session: AsyncSession,
    org_id: UUID,
    name: str,
    params: dict[str, Any],
) -> list[dict[str, Any]]:
    if name not in _TOOL_NAMES:
        raise ToolError(f"Bilinmeyen tool: {name!r}")

    if name == "get_cash_position":
        return await get_cash_position(
            session,
            org_id,
            currency=params.get("currency"),
            days=int(params.get("days", 30)),
        )
    if name == "query_transactions":
        return await query_transactions(
            session,
            org_id,
            date_from=params.get("date_from"),
            date_to=params.get("date_to"),
            category=params.get("category"),
            min_amount=params.get("min_amount"),
            max_amount=params.get("max_amount"),
            limit=int(params.get("limit", 20)),
        )
    if name == "get_forecast":
        return await get_forecast(
            session,
            org_id,
            weeks=int(params.get("weeks", 13)),
            currency=str(params.get("currency", "TRY")),
        )
    if name == "list_anomalies":
        return await list_anomalies(
            session,
            org_id,
            severity=params.get("severity"),
            limit=int(params.get("limit", 10)),
        )
    # get_ar_aging
    return await get_ar_aging(
        session,
        org_id,
        direction=params.get("direction"),
        currency=params.get("currency"),
    )
