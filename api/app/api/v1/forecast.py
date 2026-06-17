from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.db.session import get_db
from app.forecast.engine import ForecastEngine
from app.schemas.forecast import ForecastWeekSchema

router = APIRouter(prefix="/forecast", tags=["forecast"])


@router.get("/cashflow", response_model=list[ForecastWeekSchema])
async def forecast_cashflow(
    weeks: int = Query(13, ge=1, le=26),
    currency: str = Query("TRY"),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> list[ForecastWeekSchema]:
    engine = ForecastEngine(session, org_id, currency)
    results = await engine.compute(weeks=weeks)
    return [
        ForecastWeekSchema(
            week_start=r.week_start,
            week_end=r.week_end,
            currency=r.currency,
            planned_net=r.planned_net,
            base_net=r.base_net,
            optimistic_net=r.optimistic_net,
            pessimistic_net=r.pessimistic_net,
            base_closing=r.base_closing,
            optimistic_closing=r.optimistic_closing,
            pessimistic_closing=r.pessimistic_closing,
        )
        for r in results
    ]
