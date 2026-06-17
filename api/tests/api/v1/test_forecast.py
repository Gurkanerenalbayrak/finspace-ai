from datetime import date, timedelta
from decimal import Decimal

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.forecast.engine import _monday
from app.main import app
from app.models import Organization
from app.models.cashflow_entry import CashflowEntry
from app.models.enums import CashflowEntryStatus


async def test_forecast_returns_13_weeks(db_session: AsyncSession, org: Organization) -> None:
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/forecast/cashflow")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 13


async def test_forecast_money_fields_are_strings(
    db_session: AsyncSession, org: Organization
) -> None:
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/forecast/cashflow?weeks=1")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    row = response.json()[0]
    for field in (
        "planned_net",
        "base_net",
        "optimistic_net",
        "pessimistic_net",
        "base_closing",
        "optimistic_closing",
        "pessimistic_closing",
    ):
        assert isinstance(row[field], str), f"{field} should be string"


async def test_forecast_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    from app.models import Organization as Org

    org_b = Org(name="Org B Forecast", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    today = date.today()
    next_monday = _monday(today) + timedelta(weeks=1)
    entry_b = CashflowEntry(
        org_id=org_b.id,
        status=CashflowEntryStatus.EXPECTED,
        amount=Decimal("99999.00"),
        currency="TRY",
        expected_date=next_monday,
    )
    db_session.add(entry_b)
    await db_session.commit()

    # Query as org.id — org_b's entry must not appear
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/forecast/cashflow?weeks=1")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    row = response.json()[0]
    assert Decimal(row["planned_net"]) != Decimal("99999.00")


async def test_forecast_weeks_param(db_session: AsyncSession, org: Organization) -> None:
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/forecast/cashflow?weeks=4")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    assert len(response.json()) == 4
