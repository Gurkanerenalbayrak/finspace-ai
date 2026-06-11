from collections.abc import Awaitable, Callable

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

CheckFn = Callable[[str], Awaitable[bool]]


async def _ok(_url: str) -> bool:
    return True


async def _fail(_url: str) -> bool:
    return False


@pytest.fixture
def client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_healthz_ok(client: AsyncClient) -> None:
    async with client as c:
        resp = await c.get("/healthz")

    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


async def test_readyz_ok(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main.check_database", _ok)
    monkeypatch.setattr("app.main.check_redis", _ok)

    async with client as c:
        resp = await c.get("/readyz")

    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "db": True, "redis": True}


async def test_readyz_db_down(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main.check_database", _fail)
    monkeypatch.setattr("app.main.check_redis", _ok)

    async with client as c:
        resp = await c.get("/readyz")

    assert resp.status_code == 503
    assert resp.json() == {"status": "unavailable", "db": False, "redis": True}


async def test_readyz_redis_down(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main.check_database", _ok)
    monkeypatch.setattr("app.main.check_redis", _fail)

    async with client as c:
        resp = await c.get("/readyz")

    assert resp.status_code == 503
    assert resp.json() == {"status": "unavailable", "db": True, "redis": False}
