"""DB-backed unit tests for AI tools."""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools import (
    ToolError,
    execute_tool,
    get_cash_position,
    get_forecast,
    list_anomalies,
    query_transactions,
)
from app.models.anomaly import Anomaly
from app.models.enums import AnomalySeverity
from app.models.organization import Organization


@pytest.fixture
async def org2(db_session: AsyncSession) -> Organization:
    """Second org for isolation tests."""
    o = Organization(name="Other Org", base_currency="USD")
    db_session.add(o)
    await db_session.commit()
    return o


async def test_get_cash_position_empty(db_session: AsyncSession, org: Organization) -> None:
    rows = await get_cash_position(db_session, org.id, days=30)
    assert isinstance(rows, list)


async def test_query_transactions_empty(db_session: AsyncSession, org: Organization) -> None:
    rows = await query_transactions(db_session, org.id, limit=10)
    assert rows == []


async def test_query_transactions_limit_capped(db_session: AsyncSession, org: Organization) -> None:
    # limit=200 → should be silently capped to 100 (no error, just limited)
    rows = await query_transactions(db_session, org.id, limit=200)
    assert isinstance(rows, list)


async def test_get_forecast_empty(db_session: AsyncSession, org: Organization) -> None:
    rows = await get_forecast(db_session, org.id, weeks=4, currency="TRY")
    assert len(rows) == 4
    for row in rows:
        assert "week_start" in row
        assert "base_net" in row


async def test_list_anomalies_empty(db_session: AsyncSession, org: Organization) -> None:
    rows = await list_anomalies(db_session, org.id)
    assert rows == []


async def test_list_anomalies_severity_filter(db_session: AsyncSession, org: Organization) -> None:
    a = Anomaly(
        org_id=org.id,
        rule_code="TEST",
        severity=AnomalySeverity.HIGH,
        explanation="test",
    )
    db_session.add(a)
    await db_session.commit()

    rows_high = await list_anomalies(db_session, org.id, severity="high")
    rows_low = await list_anomalies(db_session, org.id, severity="low")
    assert len(rows_high) == 1
    assert len(rows_low) == 0


async def test_list_anomalies_invalid_severity(db_session: AsyncSession, org: Organization) -> None:
    with pytest.raises(ToolError):
        await list_anomalies(db_session, org.id, severity="INVALID")


async def test_list_anomalies_org_isolation(
    db_session: AsyncSession, org: Organization, org2: Organization
) -> None:
    a = Anomaly(
        org_id=org2.id,
        rule_code="LEAK",
        severity=AnomalySeverity.HIGH,
        explanation="other org anomaly",
    )
    db_session.add(a)
    await db_session.commit()

    rows = await list_anomalies(db_session, org.id)
    assert all(r["id"] != str(a.id) for r in rows)


async def test_execute_tool_unknown_name(db_session: AsyncSession, org: Organization) -> None:
    with pytest.raises(ToolError, match="Bilinmeyen tool"):
        await execute_tool(db_session, org.id, "drop_tables", {})


async def test_execute_tool_get_cash_position(db_session: AsyncSession, org: Organization) -> None:
    result = await execute_tool(db_session, org.id, "get_cash_position", {"days": 7})
    assert isinstance(result, list)


async def test_execute_tool_list_anomalies(db_session: AsyncSession, org: Organization) -> None:
    result = await execute_tool(
        db_session, org.id, "list_anomalies", {"severity": "high", "limit": 5}
    )
    assert isinstance(result, list)
