"""API tests for /ai endpoints with mocked Claude client."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import ChatResult, ClaudeClient, VarianceSummaryResult
from app.core.deps import get_claude_client, get_current_org_id, get_current_user
from app.main import app
from app.models import User
from app.models.enums import UserRole
from app.models.organization import Organization


def _make_claude_mock(answer: str = "Nakit pozisyonunuz güçlü görünüyor.") -> ClaudeClient:
    mock = MagicMock(spec=ClaudeClient)
    mock.run_chat = AsyncMock(
        return_value=ChatResult(
            answer=answer,
            tools_used=[{"name": "get_cash_position", "input": {}}],
            input_tokens=100,
            output_tokens=50,
            model="claude-sonnet-4-6",
        )
    )
    mock.generate_variance_summary = AsyncMock(
        return_value=VarianceSummaryResult(
            summary="Son 4 haftada nakit akışı istikrarlı seyretti.",
            actuals=[],
            forecast=[],
            input_tokens=80,
            output_tokens=40,
        )
    )
    return mock


def _make_user(org_id: UUID) -> User:
    u = User(
        org_id=org_id,
        email="tester@example.com",
        hashed_password="x",
        full_name="Tester",
        role=UserRole.OWNER,
        is_active=True,
    )
    u.id = uuid4()  # type: ignore[assignment]
    return u


@pytest.fixture(autouse=True)
def _clear_overrides() -> None:  # type: ignore[return]
    yield
    app.dependency_overrides.pop(get_current_org_id, None)
    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(get_claude_client, None)


async def test_chat_returns_answer(db_session: AsyncSession, org: Organization) -> None:
    mock_user = _make_user(org.id)
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_claude_client] = lambda: _make_claude_mock()

    with patch("app.api.v1.ai.settings") as mock_settings:
        mock_settings.anthropic_api_key = "sk-test"
        mock_settings.redis_url = "redis://localhost:6379/0"

        with patch("app.api.v1.ai._load_history", return_value=[]):
            with patch("app.api.v1.ai._save_history"):
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    resp = await client.post(
                        "/api/v1/ai/chat",
                        json={"message": "Bu ay nakit durumum nedir?"},
                    )

    assert resp.status_code == 200
    data = resp.json()
    assert data["answer"] == "Nakit pozisyonunuz güçlü görünüyor."
    assert "session_id" in data
    assert "tools_used" in data


async def test_chat_generates_session_id_when_not_provided(
    db_session: AsyncSession, org: Organization
) -> None:
    mock_user = _make_user(org.id)
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_claude_client] = lambda: _make_claude_mock()

    with patch("app.api.v1.ai.settings") as mock_settings:
        mock_settings.anthropic_api_key = "sk-test"
        mock_settings.redis_url = "redis://localhost:6379/0"

        with patch("app.api.v1.ai._load_history", return_value=[]):
            with patch("app.api.v1.ai._save_history"):
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    resp = await client.post(
                        "/api/v1/ai/chat",
                        json={"message": "Sorgu"},
                    )

    assert resp.status_code == 200
    session_id = resp.json()["session_id"]
    assert len(session_id) > 0


async def test_chat_no_api_key_returns_503(db_session: AsyncSession, org: Organization) -> None:
    mock_user = _make_user(org.id)
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_claude_client] = lambda: _make_claude_mock()

    with patch("app.api.v1.ai.settings") as mock_settings:
        mock_settings.anthropic_api_key = None

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post(
                "/api/v1/ai/chat",
                json={"message": "test"},
            )

    assert resp.status_code == 503


async def test_variance_summary_returns_data(db_session: AsyncSession, org: Organization) -> None:
    mock_user = _make_user(org.id)
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_claude_client] = lambda: _make_claude_mock()

    with patch("app.api.v1.ai.settings") as mock_settings:
        mock_settings.anthropic_api_key = "sk-test"
        mock_settings.redis_url = "redis://localhost:6379/0"

        with patch("app.api.v1.ai._redis") as mock_redis_factory:
            mock_r = MagicMock()
            mock_r.get.return_value = None
            mock_r.set.return_value = True
            mock_redis_factory.return_value = mock_r

            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                resp = await client.get("/api/v1/ai/variance-summary?currency=TRY")

    assert resp.status_code == 200
    data = resp.json()
    assert "summary" in data
    assert data["currency"] == "TRY"
    assert data["cached"] is False


async def test_variance_summary_no_api_key_returns_503(
    db_session: AsyncSession, org: Organization
) -> None:
    mock_user = _make_user(org.id)
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_current_org_id] = lambda: org.id
    app.dependency_overrides[get_claude_client] = lambda: _make_claude_mock()

    with patch("app.api.v1.ai.settings") as mock_settings:
        mock_settings.anthropic_api_key = None

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/v1/ai/variance-summary")

    assert resp.status_code == 503
