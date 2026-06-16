import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import Organization, User
from app.models.enums import UserRole
from app.workers.tasks import process_import_batch

BASE = "http://test"


def _unique_email(prefix: str = "test") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}@example.com"


async def _register(
    client: AsyncClient,
    email: str | None = None,
    password: str = "gizli1234",
) -> dict[str, str]:
    if email is None:
        email = _unique_email()
    r = await client.post(
        "/api/v1/auth/register",
        json={
            "org_name": "Test A.Ş.",
            "email": email,
            "password": password,
            "full_name": "Test Kullanıcı",
        },
    )
    assert r.status_code == 201
    return r.json()  # type: ignore[no-any-return]


async def _cleanup_by_email(session: AsyncSession, email: str) -> None:
    user = await session.scalar(select(User).where(User.email == email))
    if user:
        org = await session.get(Organization, user.org_id)
        if org:
            await session.delete(org)
            await session.commit()


async def test_register_creates_org_and_user(db_session: AsyncSession) -> None:
    email = _unique_email("reg")
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as client:
        tokens = await _register(client, email)

    assert "access_token" in tokens
    assert tokens["token_type"] == "bearer"

    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as client:
        r = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
    assert r.status_code == 200
    me = r.json()
    assert me["email"] == email
    assert "org_id" in me

    await _cleanup_by_email(db_session, email)


async def test_register_duplicate_email_409(db_session: AsyncSession) -> None:
    email = _unique_email("dup")
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as client:
        await _register(client, email)
        r = await client.post(
            "/api/v1/auth/register",
            json={
                "org_name": "Org 2",
                "email": email,
                "password": "gizli1234",
                "full_name": "Dup",
            },
        )
    assert r.status_code == 409

    await _cleanup_by_email(db_session, email)


async def test_login_success(db_session: AsyncSession) -> None:
    email = _unique_email("login")
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as client:
        await _register(client, email)
        r = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "gizli1234"},
        )
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert "refresh_token" in body

    await _cleanup_by_email(db_session, email)


async def test_login_wrong_password_401(db_session: AsyncSession) -> None:
    email = _unique_email("wrongpw")
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as client:
        await _register(client, email)
        r = await client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "yanlis_sifre"},
        )
    assert r.status_code == 401

    await _cleanup_by_email(db_session, email)


async def test_refresh_token_works(db_session: AsyncSession) -> None:
    email = _unique_email("refresh")
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as client:
        tokens = await _register(client, email)
        r = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
    assert r.status_code == 200
    new_tokens = r.json()
    assert "access_token" in new_tokens
    assert new_tokens["refresh_token"] == tokens["refresh_token"]

    await _cleanup_by_email(db_session, email)


async def test_me_endpoint(db_session: AsyncSession) -> None:
    email = _unique_email("me")
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as client:
        tokens = await _register(client, email)
        r = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
    assert r.status_code == 200
    me = r.json()
    assert me["email"] == email
    assert me["role"] == "owner"

    await _cleanup_by_email(db_session, email)


async def test_rbac_viewer_cannot_post_import(
    db_session: AsyncSession, org: Organization, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(process_import_batch, "delay", lambda *args, **kwargs: None)

    viewer = User(
        org_id=org.id,
        email=_unique_email("viewer"),
        hashed_password=hash_password("gizli1234"),
        full_name="Viewer",
        role=UserRole.VIEWER,
        is_active=True,
    )
    db_session.add(viewer)
    await db_session.commit()

    token = create_access_token(viewer.id, org.id, viewer.role)

    from app.core.storage import ensure_bucket

    await ensure_bucket()
    async with AsyncClient(transport=ASGITransport(app=app), base_url=BASE) as client:
        r = await client.post(
            "/api/v1/imports",
            files={"file": ("test.csv", b"date,desc,amount\n2026-01-01,x,10.00\n", "text/csv")},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert r.status_code == 403
