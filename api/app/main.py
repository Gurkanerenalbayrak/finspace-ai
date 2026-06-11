from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.health import check_database, check_redis

app = FastAPI(title="Finspace API")


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/readyz")
async def readyz() -> JSONResponse:
    db_ok = await check_database(settings.database_url)
    redis_ok = await check_redis(settings.redis_url)
    ready = db_ok and redis_ok
    body = {"status": "ok" if ready else "unavailable", "db": db_ok, "redis": redis_ok}
    status_code = status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(content=body, status_code=status_code)
