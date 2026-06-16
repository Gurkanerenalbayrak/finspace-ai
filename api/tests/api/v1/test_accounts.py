from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.main import app
from app.models import BankAccount, Organization


async def test_list_accounts_returns_org_accounts(
    db_session: AsyncSession, org: Organization
) -> None:
    account = BankAccount(
        org_id=org.id,
        bank_name="Test Bank",
        account_name="Main Account",
        iban="TR000001234567890",
        currency="TRY",
    )
    db_session.add(account)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/accounts")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    items = response.json()
    assert any(i["id"] == str(account.id) for i in items)
    assert all(i["org_id"] == str(org.id) for i in items)


async def test_accounts_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    org_b = Organization(name="Org B", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    account_b = BankAccount(
        org_id=org_b.id,
        bank_name="Other Bank",
        account_name="B Account",
        currency="TRY",
    )
    db_session.add(account_b)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/accounts")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    ids = {i["id"] for i in response.json()}
    assert str(account_b.id) not in ids
