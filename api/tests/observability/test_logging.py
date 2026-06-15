import structlog
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.main import app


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


async def test_get_current_org_id_binds_org_id_to_context(db_session: AsyncSession) -> None:
    structlog.contextvars.clear_contextvars()

    org_id = await get_current_org_id(db_session)

    assert structlog.contextvars.get_contextvars()["org_id"] == str(org_id)
