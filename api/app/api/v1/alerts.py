from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core import audit
from app.core.deps import get_current_org_id
from app.core.rbac import require_role
from app.db.session import get_db, org_scoped
from app.models import User
from app.models.alert import Alert
from app.models.enums import AlertStatus, AnomalySeverity, UserRole
from app.models.org_alert_config import OrgAlertConfig
from app.schemas.alert import AlertSchema, OrgAlertConfigSchema, OrgAlertConfigUpdateSchema

router = APIRouter(prefix="/alerts", tags=["alerts"])

_SEVERITY_RANK = {"low": 0, "medium": 1, "high": 2}

_DEFAULT_CONFIG = OrgAlertConfig(
    enabled=False,
    alert_min_severity=AnomalySeverity.MEDIUM,
    throttle_minutes=60,
    slack_webhook_url=None,
    generic_webhook_url=None,
    email_to=None,
)


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


@router.get("/settings", response_model=OrgAlertConfigSchema)
async def get_alert_settings(
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> OrgAlertConfig:
    result = await session.execute(select(OrgAlertConfig).where(OrgAlertConfig.org_id == org_id))
    config = result.scalar_one_or_none()
    if config is None:
        return _DEFAULT_CONFIG
    return config


@router.put("/settings", response_model=OrgAlertConfigSchema)
async def update_alert_settings(
    body: OrgAlertConfigUpdateSchema,
    _user: User = Depends(require_role(UserRole.OWNER)),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> OrgAlertConfig:
    result = await session.execute(select(OrgAlertConfig).where(OrgAlertConfig.org_id == org_id))
    config = result.scalar_one_or_none()
    if config is None:
        config = OrgAlertConfig(org_id=org_id)
        session.add(config)

    update = body.model_dump(exclude_unset=True)
    for field, value in update.items():
        setattr(config, field, value)

    await audit.record(
        session,
        org_id=org_id,
        actor="user",
        action="alert_settings.updated",
        entity="OrgAlertConfig",
        payload=update,
    )
    await session.commit()
    await session.refresh(config)
    return config


@router.get("", response_model=list[AlertSchema])
async def list_alerts(
    status_filter: AlertStatus | None = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> list[Alert]:
    q = (
        org_scoped(Alert, org_id)
        .options(selectinload(Alert.anomaly))
        .order_by(Alert.created_at.desc())
        .limit(limit)
    )
    if status_filter is not None:
        q = q.where(Alert.status == status_filter)
    result = await session.execute(q)
    return list(result.scalars().all())


@router.patch("/{alert_id}/acknowledge", response_model=AlertSchema)
async def acknowledge_alert(
    alert_id: UUID,
    _user: User = Depends(require_role(UserRole.OWNER, UserRole.FINANCE)),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> Alert:
    result = await session.execute(
        select(Alert)
        .options(selectinload(Alert.anomaly))
        .where(Alert.id == alert_id, Alert.org_id == org_id)
    )
    alert = result.scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    alert.status = AlertStatus.ACKNOWLEDGED
    alert.acknowledged_at = _now()

    await audit.record(
        session,
        org_id=org_id,
        actor="user",
        action="alert.acknowledged",
        entity="Alert",
        entity_id=alert.id,
    )
    await session.commit()
    await session.refresh(alert)
    return alert


@router.patch("/{alert_id}/resolve", response_model=AlertSchema)
async def resolve_alert(
    alert_id: UUID,
    _user: User = Depends(require_role(UserRole.OWNER, UserRole.FINANCE)),
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> Alert:
    result = await session.execute(
        select(Alert)
        .options(selectinload(Alert.anomaly))
        .where(Alert.id == alert_id, Alert.org_id == org_id)
    )
    alert = result.scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    alert.status = AlertStatus.RESOLVED
    alert.resolved_at = _now()

    await audit.record(
        session,
        org_id=org_id,
        actor="user",
        action="alert.resolved",
        entity="Alert",
        entity_id=alert.id,
    )
    await session.commit()
    await session.refresh(alert)
    return alert


@router.get("/{alert_id}", response_model=AlertSchema)
async def get_alert(
    alert_id: UUID,
    org_id: UUID = Depends(get_current_org_id),
    session: AsyncSession = Depends(get_db),
) -> Alert:
    result = await session.execute(
        select(Alert)
        .options(selectinload(Alert.anomaly))
        .where(Alert.id == alert_id, Alert.org_id == org_id)
    )
    alert = result.scalar_one_or_none()
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    return alert
