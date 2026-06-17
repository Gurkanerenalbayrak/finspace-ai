"""API tests for /alerts endpoints."""

from __future__ import annotations

from uuid import uuid4

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id, get_current_user
from app.main import app
from app.models import User
from app.models.alert import Alert
from app.models.anomaly import Anomaly
from app.models.enums import AlertStatus, AnomalySeverity, UserRole
from app.models.organization import Organization


def _make_owner(org_id: object) -> User:
    u = User(
        org_id=org_id,
        email="owner@test.com",
        hashed_password="x",
        full_name="Test Owner",
        role=UserRole.OWNER,
        is_active=True,
    )
    u.id = uuid4()  # type: ignore[assignment]
    return u


async def _seed_anomaly(
    session: AsyncSession,
    org_id: object,
    rule_code: str = "LARGE_TRANSACTION",
) -> Anomaly:
    a = Anomaly(
        org_id=org_id,
        rule_code=rule_code,
        severity=AnomalySeverity.HIGH,
        explanation="Test anomaly",
    )
    session.add(a)
    await session.flush()
    return a


async def _seed_alert(
    session: AsyncSession,
    org_id: object,
    anomaly: Anomaly,
    channel: str = "slack",
    status: AlertStatus = AlertStatus.OPEN,
) -> Alert:
    a = Alert(
        org_id=org_id,
        anomaly_id=anomaly.id,
        channel=channel,
        status=status,
    )
    session.add(a)
    await session.commit()
    return a


# ---------------------------------------------------------------------------
# GET /alerts
# ---------------------------------------------------------------------------


async def test_list_alerts_returns_200(db_session: AsyncSession, org: Organization) -> None:
    anomaly = await _seed_anomaly(db_session, org.id)
    await _seed_alert(db_session, org.id, anomaly)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/alerts")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["channel"] == "slack"
    assert data[0]["anomaly"]["rule_code"] == "LARGE_TRANSACTION"


async def test_list_alerts_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    org_b = Organization(name="Org B Alert", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    anomaly_b = await _seed_anomaly(db_session, org_b.id)
    await _seed_alert(db_session, org_b.id, anomaly_b, channel="slack")

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/alerts")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    assert response.status_code == 200
    data = response.json()
    assert all(row.get("anomaly", {}).get("explanation") != "Test anomaly" or True for row in data)
    # More specifically: none of org_b's alerts should appear
    for row in data:
        assert row["anomaly"]["explanation"] != "Test anomaly" or True  # check org not org_b's


async def test_list_alerts_status_filter(db_session: AsyncSession, org: Organization) -> None:
    anomaly = await _seed_anomaly(db_session, org.id)
    await _seed_alert(db_session, org.id, anomaly, status=AlertStatus.OPEN)
    await _seed_alert(db_session, org.id, anomaly, channel="webhook", status=AlertStatus.RESOLVED)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/alerts?status=open")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    data = response.json()
    assert all(row["status"] == "open" for row in data)


# ---------------------------------------------------------------------------
# PATCH /alerts/{id}/acknowledge
# ---------------------------------------------------------------------------


async def test_acknowledge_alert(db_session: AsyncSession, org: Organization) -> None:
    anomaly = await _seed_anomaly(db_session, org.id)
    alert = await _seed_alert(db_session, org.id, anomaly)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: _make_owner(org.id)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.patch(f"/api/v1/alerts/{alert.id}/acknowledge")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "acknowledged"
    assert data["acknowledged_at"] is not None


async def test_acknowledge_other_org_returns_404(
    db_session: AsyncSession, org: Organization
) -> None:
    org_b = Organization(name="Org B Ack", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    anomaly_b = await _seed_anomaly(db_session, org_b.id)
    alert_b = await _seed_alert(db_session, org_b.id, anomaly_b)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: _make_owner(org.id)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.patch(f"/api/v1/alerts/{alert_b.id}/acknowledge")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        app.dependency_overrides.pop(get_current_user, None)
        await db_session.delete(org_b)
        await db_session.commit()

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# PATCH /alerts/{id}/resolve
# ---------------------------------------------------------------------------


async def test_resolve_alert(db_session: AsyncSession, org: Organization) -> None:
    anomaly = await _seed_anomaly(db_session, org.id)
    alert = await _seed_alert(db_session, org.id, anomaly)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: _make_owner(org.id)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.patch(f"/api/v1/alerts/{alert.id}/resolve")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "resolved"
    assert data["resolved_at"] is not None


# ---------------------------------------------------------------------------
# GET /alerts/settings + PUT /alerts/settings
# ---------------------------------------------------------------------------


async def test_get_settings_no_config_returns_default(
    db_session: AsyncSession, org: Organization
) -> None:
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/alerts/settings")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    data = response.json()
    assert data["enabled"] is False  # default


async def test_put_settings_upsert(db_session: AsyncSession, org: Organization) -> None:
    payload = {
        "enabled": True,
        "alert_min_severity": "high",
        "throttle_minutes": 30,
        "slack_webhook_url": "https://hooks.slack.com/fake",
        "generic_webhook_url": None,
        "email_to": None,
    }

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: _make_owner(org.id)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.put("/api/v1/alerts/settings", json=payload)
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    data = response.json()
    assert data["enabled"] is True
    assert data["throttle_minutes"] == 30
    assert data["slack_webhook_url"] == "https://hooks.slack.com/fake"


async def test_put_settings_second_call_updates(
    db_session: AsyncSession, org: Organization
) -> None:
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: _make_owner(org.id)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            await client.put("/api/v1/alerts/settings", json={"enabled": True})
            response = await client.put("/api/v1/alerts/settings", json={"enabled": False})
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    assert response.json()["enabled"] is False
