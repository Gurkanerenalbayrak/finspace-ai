from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.db.session import get_db
from app.models.enums import InvoiceDirection
from app.schemas.cashflow import AgingRow, CategoryFlowRow, DailyPositionRow

router = APIRouter(tags=["cashflow"])


@router.get("/cashflow/position", response_model=list[DailyPositionRow])
async def get_cash_position(
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
) -> list[DailyPositionRow]:
    clauses = ["org_id = :oid"]
    params: dict[str, object] = {"oid": org_id}
    if date_from:
        clauses.append("date >= :df")
        params["df"] = date_from
    if date_to:
        clauses.append("date <= :dt")
        params["dt"] = date_to

    sql = (
        "SELECT date, currency, inflows, outflows, net, closing_balance "
        "FROM mv_daily_cash_position "
        f"WHERE {' AND '.join(clauses)} "
        "ORDER BY date DESC"
    )
    result = await session.execute(text(sql), params)
    return [DailyPositionRow.model_validate(dict(row)) for row in result.mappings()]


@router.get("/cashflow/by-category", response_model=list[CategoryFlowRow])
async def get_cashflow_by_category(
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
    currency: str | None = Query(None),
) -> list[CategoryFlowRow]:
    clauses = ["org_id = :oid"]
    params: dict[str, object] = {"oid": org_id}
    if currency:
        clauses.append("currency = :cur")
        params["cur"] = currency

    sql = (
        "SELECT category, currency, total_inflow, total_outflow, transaction_count "
        "FROM mv_cashflow_by_category "
        f"WHERE {' AND '.join(clauses)} "
        "ORDER BY total_inflow + total_outflow DESC"
    )
    result = await session.execute(text(sql), params)
    return [CategoryFlowRow.model_validate(dict(row)) for row in result.mappings()]


@router.get("/ar/aging", response_model=list[AgingRow])
async def get_ar_aging(
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
    direction: InvoiceDirection | None = Query(None),
) -> list[AgingRow]:
    clauses = ["org_id = :oid"]
    params: dict[str, object] = {"oid": org_id}
    if direction:
        clauses.append("direction = :dir")
        params["dir"] = direction.value

    sql = (
        "SELECT direction, bucket, currency, invoice_count, total_amount "
        "FROM mv_ar_aging "
        f"WHERE {' AND '.join(clauses)} "
        "ORDER BY direction, bucket"
    )
    result = await session.execute(text(sql), params)
    rows = []
    for row in result.mappings():
        d = dict(row)
        d["direction"] = d["direction"].lower()  # DB enum uppercase → StrEnum lowercase
        rows.append(AgingRow.model_validate(d))
    return rows
