import structlog
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.security import create_access_token
from app.main import app
from app.models import Organization, User


async def test_request_id_header_is_echoed_back() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/healthz", headers={"x-request-id": "test-request-id"})

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "test-request-id"


async def test_request_id_is_generated_when_absent() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/healthz")

    assert response.status_code == 200
    assert response.headers["x-request-id"]


async def test_get_current_user_binds_org_id_to_context(
    db_session: AsyncSession, org: Organization, user: User
) -> None:
    structlog.contextvars.clear_contextvars()

    token = create_access_token(user.id, user.org_id, user.role)
    result_user = await get_current_user(token=token, session=db_session)

    ctx = structlog.contextvars.get_contextvars()
    assert ctx["org_id"] == str(user.org_id)
    assert ctx["user_id"] == str(user.id)
    assert result_user.id == user.id
