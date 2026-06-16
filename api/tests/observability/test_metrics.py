from httpx import ASGITransport, AsyncClient

from app.main import app


async def test_metrics_endpoint_exposes_request_duration() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.get("/healthz")
        response = await client.get("/metrics")

    assert response.status_code == 200
    assert "http_request_duration_seconds" in response.text
    assert 'path="/healthz"' in response.text
