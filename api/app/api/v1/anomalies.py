from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.db.session import get_db, org_scoped
from app.models.anomaly import Anomaly
from app.models.enums import AnomalySeverity
from app.schemas.anomaly import AnomalySchema

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("", response_model=list[AnomalySchema])
async def list_anomalies(
    severity: AnomalySeverity | None = Query(None),
    rule_code: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> list[Anomaly]:
    q = org_scoped(Anomaly, org_id)

    filters = []
    if severity is not None:
        filters.append(Anomaly.severity == severity)
    if rule_code is not None:
        filters.append(Anomaly.rule_code == rule_code)
    if filters:
        q = q.where(and_(*filters))

    q = q.order_by(Anomaly.created_at.desc()).limit(limit)
    result = await session.execute(q)
    return list(result.scalars().all())
