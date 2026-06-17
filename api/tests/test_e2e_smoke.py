"""E2E smoke test — ASGI transport, real DB, mocked external services."""

from __future__ import annotations

from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.limiter import limiter
from app.main import app


def _unique_email(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:8]}@test.com"


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> None:  # type: ignore[return]
    limiter.reset()
    yield
    limiter.reset()


async def test_register_login_flow(db_session: AsyncSession) -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": _unique_email("smoke"),
                "password": "securepass123",
                "full_name": "Smoke Test",
                "org_name": "Smoke Org",
            },
        )
    assert reg.status_code == 201
    assert "access_token" in reg.json()


async def test_login_returns_token(db_session: AsyncSession) -> None:
    email = _unique_email("login")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "securepass123",
                "full_name": "Login Smoke",
                "org_name": "Login Org",
            },
        )
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "securepass123"},
        )
    assert login.status_code == 200
    assert "access_token" in login.json()


async def test_approvals_empty_for_new_org(db_session: AsyncSession) -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": _unique_email("appr"),
                "password": "securepass123",
                "full_name": "Approval Smoke",
                "org_name": "Approval Org",
            },
        )
        token = reg.json()["access_token"]
        resp = await client.get(
            "/api/v1/approvals",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert resp.json() == []


async def test_ar_worklist_empty_for_new_org(db_session: AsyncSession) -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": _unique_email("arwl"),
                "password": "securepass123",
                "full_name": "AR Smoke",
                "org_name": "AR Org",
            },
        )
        token = reg.json()["access_token"]
        resp = await client.get(
            "/api/v1/ar/worklist",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    assert resp.json() == []


async def test_data_export_returns_user(db_session: AsyncSession) -> None:
    org_name = f"Export Org {uuid4().hex[:6]}"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/v1/auth/register",
            json={
                "email": _unique_email("exp"),
                "password": "securepass123",
                "full_name": "Export Smoke",
                "org_name": org_name,
            },
        )
        token = reg.json()["access_token"]
        resp = await client.get(
            "/api/v1/me/data-export",
            headers={"Authorization": f"Bearer {token}"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert "user" in data
    assert "organization" in data
    assert data["organization"]["name"] == org_name


async def test_ai_chat_requires_auth(db_session: AsyncSession) -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/ai/chat",
            json={"message": "Nakit durumum nedir?"},
        )
    assert resp.status_code == 401


async def test_rate_limit_login(db_session: AsyncSession) -> None:
    email = _unique_email("rl")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": "securepass123",
                "full_name": "Rate Limit",
                "org_name": f"Rate Org {uuid4().hex[:6]}",
            },
        )
        for _ in range(10):
            await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": "securepass123"},
            )
        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "securepass123"},
        )
    assert resp.status_code == 429
