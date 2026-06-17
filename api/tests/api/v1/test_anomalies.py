from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.main import app
from app.models import Organization
from app.models.anomaly import Anomaly
from app.models.enums import (
    AnomalySeverity,
)


async def _seed_anomaly(
    session: AsyncSession,
    org_id: object,
    rule_code: str = "LARGE_TRANSACTION",
    severity: AnomalySeverity = AnomalySeverity.HIGH,
) -> Anomaly:
    a = Anomaly(
        org_id=org_id,
        rule_code=rule_code,
        severity=severity,
        explanation="Test anomaly",
    )
    session.add(a)
    await session.commit()
    return a


async def test_list_anomalies_returns_200(db_session: AsyncSession, org: Organization) -> None:
    await _seed_anomaly(db_session, org.id)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/anomalies")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["rule_code"] == "LARGE_TRANSACTION"


async def test_list_anomalies_severity_filter(db_session: AsyncSession, org: Organization) -> None:
    await _seed_anomaly(db_session, org.id, severity=AnomalySeverity.HIGH)
    await _seed_anomaly(  # noqa: E501
        db_session, org.id, rule_code="OVERDUE_COLLECTION", severity=AnomalySeverity.MEDIUM
    )

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/anomalies?severity=high")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    data = response.json()
    assert all(row["severity"] == "high" for row in data)


async def test_list_anomalies_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    from app.models import Organization as Org

    org_b = Org(name="Org B Anomaly", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    b_anomaly = Anomaly(
        org_id=org_b.id,
        rule_code="LARGE_TRANSACTION",
        severity=AnomalySeverity.HIGH,
        explanation="Org B secret",
    )
    db_session.add(b_anomaly)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/anomalies")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    data = response.json()
    assert not any(row["explanation"] == "Org B secret" for row in data)


async def test_list_anomalies_fields_present(db_session: AsyncSession, org: Organization) -> None:
    await _seed_anomaly(db_session, org.id)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/anomalies?limit=1")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    row = response.json()[0]
    for field in ("id", "rule_code", "severity", "explanation", "created_at"):
        assert field in row, f"Missing field: {field}"
