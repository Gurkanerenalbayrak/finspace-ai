"""API tests for /approvals endpoints."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id, get_current_user
from app.core.security import hash_password
from app.main import app
from app.models import User
from app.models.approval_request import ApprovalRequest
from app.models.enums import ApprovalStatus, UserRole
from app.models.organization import Organization


async def _seed_db_user(
    session: AsyncSession,
    org_id: object,
    email: str,
    role: UserRole = UserRole.OWNER,
) -> User:
    u = User(
        org_id=org_id,
        email=email,
        hashed_password=hash_password("testpass"),
        full_name="Test",
        role=role,
        is_active=True,
    )
    session.add(u)
    await session.flush()
    return u


async def _seed_approval(
    session: AsyncSession,
    org_id: object,
    requested_by: object,
    status: ApprovalStatus = ApprovalStatus.PENDING,
) -> ApprovalRequest:
    req = ApprovalRequest(
        org_id=org_id,
        entity_type="reminder",
        entity_id=None,
        action="send_reminder",
        payload={"reminder_text": "Ödemenizi yapın.", "invoice_number": "INV-001"},
        status=status,
        requested_by=requested_by,
    )
    session.add(req)
    await session.commit()
    return req


@pytest.fixture(autouse=True)
def _clear_overrides() -> None:  # type: ignore[return]
    yield
    app.dependency_overrides.pop(get_current_org_id, None)
    app.dependency_overrides.pop(get_current_user, None)


async def test_list_approvals_empty(db_session: AsyncSession, org: Organization) -> None:
    owner = await _seed_db_user(db_session, org.id, "owner_list@test.com")
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: owner

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/approvals")

    assert resp.status_code == 200
    assert resp.json() == []


async def test_list_approvals_returns_pending(db_session: AsyncSession, org: Organization) -> None:
    owner = await _seed_db_user(db_session, org.id, "owner_list2@test.com")
    await _seed_approval(db_session, org.id, owner.id)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: owner

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/approvals?status=pending")

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert data[0]["status"] == "pending"


async def test_approve_request(db_session: AsyncSession, org: Organization) -> None:
    owner = await _seed_db_user(db_session, org.id, "owner_approve@test.com")
    req = await _seed_approval(db_session, org.id, owner.id)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: owner

    with patch("app.api.v1.approvals.execute_reminder"):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post(f"/api/v1/approvals/{req.id}/approve")

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "approved"
    assert data["reviewed_by"] == str(owner.id)


async def test_approve_already_approved_returns_409(
    db_session: AsyncSession, org: Organization
) -> None:
    owner = await _seed_db_user(db_session, org.id, "owner_dup@test.com")
    req = await _seed_approval(db_session, org.id, owner.id, status=ApprovalStatus.APPROVED)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: owner

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(f"/api/v1/approvals/{req.id}/approve")

    assert resp.status_code == 409


async def test_reject_request(db_session: AsyncSession, org: Organization) -> None:
    owner = await _seed_db_user(db_session, org.id, "owner_reject@test.com")
    req = await _seed_approval(db_session, org.id, owner.id)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: owner

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            f"/api/v1/approvals/{req.id}/reject",
            json={"rejection_reason": "Bütçe yok"},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "rejected"
    assert data["rejection_reason"] == "Bütçe yok"


async def test_viewer_cannot_approve(db_session: AsyncSession, org: Organization) -> None:
    owner = await _seed_db_user(db_session, org.id, "owner_viewer@test.com")
    viewer = await _seed_db_user(
        db_session, org.id, "viewer_approvals@test.com", role=UserRole.VIEWER
    )
    req = await _seed_approval(db_session, org.id, owner.id)

    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: viewer

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(f"/api/v1/approvals/{req.id}/approve")

    assert resp.status_code == 403


async def test_approvals_org_isolation(db_session: AsyncSession, org: Organization) -> None:
    org_b = Organization(name="Org B Approvals", base_currency="TRY")
    db_session.add(org_b)
    await db_session.flush()

    owner_b = await _seed_db_user(db_session, org_b.id, "owner_b_iso@test.com")
    await _seed_approval(db_session, org_b.id, owner_b.id)

    owner = await _seed_db_user(db_session, org.id, "owner_iso@test.com")
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_current_user] = lambda: owner

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/approvals")

    await db_session.delete(org_b)
    await db_session.commit()

    assert resp.status_code == 200
    assert resp.json() == []
