from datetime import date
from decimal import Decimal
from uuid import UUID

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.main import app
from app.models import Organization, Transaction
from app.models.enums import TransactionSource


def _make_tx(org_id: UUID, **kwargs: object) -> Transaction:
    defaults: dict[str, object] = {
        "org_id": org_id,
        "source": TransactionSource.MANUAL,
        "value_date": date(2026, 1, 15),
        "amount": Decimal("1000.00"),
        "currency": "TRY",
        "description": "Test transaction",
        "dedup_hash": f"hash-{org_id}-{kwargs.get('description', 'default')}",
    }
    defaults.update(kwargs)
    return Transaction(**defaults)  # type: ignore[arg-type]


async def test_list_transactions_happy_path(db_session: AsyncSession, org: Organization) -> None:
    tx = _make_tx(org.id, description="Satış geliri")
    db_session.add(tx)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/transactions")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    assert response.status_code == 200
    data = response.json()
    assert "items" in data and "has_next" in data
    ids = [i["id"] for i in data["items"]]
    assert str(tx.id) in ids


async def test_transaction_amount_serialized_as_string(
    db_session: AsyncSession, org: Organization
) -> None:
    tx = _make_tx(org.id, amount=Decimal("1234.56"), description="Decimal test")
    db_session.add(tx)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/transactions")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    items = response.json()["items"]
    our_item = next(i for i in items if i["id"] == str(tx.id))
    assert isinstance(our_item["amount"], str)
    assert our_item["amount"] == "1234.56"


async def test_transactions_cursor_pagination(db_session: AsyncSession, org: Organization) -> None:
    txs = [
        _make_tx(org.id, description=f"tx-{i}", dedup_hash=f"cursor-hash-{org.id}-{i}")
        for i in range(3)
    ]
    db_session.add_all(txs)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            r1 = await client.get("/api/v1/transactions", params={"limit": 2})
            assert r1.status_code == 200
            page1 = r1.json()
            assert page1["has_next"] is True
            assert page1["next_cursor"] is not None

            r2 = await client.get(
                "/api/v1/transactions",
                params={"limit": 2, "cursor": page1["next_cursor"]},
            )
            assert r2.status_code == 200
            page2 = r2.json()
            ids1 = {i["id"] for i in page1["items"]}
            ids2 = {i["id"] for i in page2["items"]}
            assert ids1.isdisjoint(ids2), "pages must not overlap"
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)


async def test_transactions_date_filter(db_session: AsyncSession, org: Organization) -> None:
    tx_jan = _make_tx(org.id, value_date=date(2026, 1, 10), dedup_hash=f"date-jan-{org.id}")
    tx_mar = _make_tx(org.id, value_date=date(2026, 3, 10), dedup_hash=f"date-mar-{org.id}")
    db_session.add_all([tx_jan, tx_mar])
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/transactions",
                params={"date_from": "2026-02-01", "date_to": "2026-12-31"},
            )
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)

    ids = {i["id"] for i in response.json()["items"]}
    assert str(tx_mar.id) in ids
    assert str(tx_jan.id) not in ids


async def test_transactions_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    org_b = Organization(name="Org B", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    tx_b = _make_tx(org_b.id, dedup_hash=f"isolation-{org_b.id}")
    db_session.add(tx_b)
    await db_session.commit()

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/transactions")
    finally:
        app.dependency_overrides.pop(get_current_org_id, None)
        await db_session.delete(org_b)
        await db_session.commit()

    ids = {i["id"] for i in response.json()["items"]}
    assert str(tx_b.id) not in ids
