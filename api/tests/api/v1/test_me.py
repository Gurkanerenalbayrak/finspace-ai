"""API tests for /me endpoints (KVKK data export + anonymize)."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id, get_current_user
from app.core.security import hash_password
from app.main import app
from app.models import User
from app.models.enums import UserRole
from app.models.organization import Organization


async def _seed_user(session: AsyncSession, org_id: object, email: str) -> User:
    u = User(
        org_id=org_id,
        email=email,
        hashed_password=hash_password("testpass"),
        full_name="Test User",
        role=UserRole.OWNER,
        is_active=True,
    )
    session.add(u)
    await session.commit()
    return u


@pytest.fixture(autouse=True)
def _clear_overrides() -> None:  # type: ignore[return]
    yield
    app.dependency_overrides.pop(get_current_org_id, None)
    app.dependency_overrides.pop(get_current_user, None)


async def test_data_export_returns_user_info(db_session: AsyncSession, org: Organization) -> None:
    real_user = await _seed_user(db_session, org.id, "export1@example.com")
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: real_user

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/me/data-export")

    assert resp.status_code == 200
    data = resp.json()
    assert "user" in data
    assert "organization" in data
    assert "summary" in data
    assert "export1@example.com" not in data["user"]["email"]
    assert "@" in data["user"]["email"]
    assert "transaction_count" in data["summary"]


async def test_data_export_masks_email(db_session: AsyncSession, org: Organization) -> None:
    real_user = await _seed_user(db_session, org.id, "johndoe@company.com")
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: real_user

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/me/data-export")

    data = resp.json()
    email = data["user"]["email"]
    assert "johndoe@company.com" not in email
    assert "@" in email


async def test_delete_me_anonymizes_user(db_session: AsyncSession, org: Organization) -> None:
    real_user = await _seed_user(db_session, org.id, "todelete@example.com")
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: real_user

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.delete("/api/v1/me")

    assert resp.status_code == 204

    db_session.expire(real_user)
    await db_session.refresh(real_user)
    assert real_user.is_active is False
    assert "deleted_" in real_user.email
    assert real_user.full_name == "Kullanıcı Silindi"
