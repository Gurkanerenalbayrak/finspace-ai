from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.v1.accounts import router as accounts_router
from app.api.v1.ai import router as ai_router
from app.api.v1.alerts import router as alerts_router
from app.api.v1.anomalies import router as anomalies_router
from app.api.v1.approvals import router as approvals_router
from app.api.v1.ar import router as ar_router
from app.api.v1.auth import router as auth_router
from app.api.v1.cashflow import router as cashflow_router
from app.api.v1.forecast import router as forecast_router
from app.api.v1.fx import router as fx_router
from app.api.v1.imports import router as imports_router
from app.api.v1.invoices import router as invoices_router
from app.api.v1.me import router as me_router
from app.api.v1.transactions import router as transactions_router
from app.config import settings
from app.core.health import check_database, check_redis
from app.core.limiter import limiter
from app.core.storage import ensure_bucket
from app.observability.logging import configure_logging
from app.observability.middleware import RequestContextMiddleware

configure_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    await ensure_bucket()
    yield


app = FastAPI(title="Finspace API", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestContextMiddleware)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(imports_router, prefix="/api/v1")
app.include_router(accounts_router, prefix="/api/v1")
app.include_router(transactions_router, prefix="/api/v1")
app.include_router(invoices_router, prefix="/api/v1")
app.include_router(cashflow_router, prefix="/api/v1")
app.include_router(forecast_router, prefix="/api/v1")
app.include_router(ar_router, prefix="/api/v1")
app.include_router(fx_router, prefix="/api/v1")
app.include_router(anomalies_router, prefix="/api/v1")
app.include_router(alerts_router, prefix="/api/v1")
app.include_router(ai_router, prefix="/api/v1")
app.include_router(approvals_router, prefix="/api/v1")
app.include_router(me_router, prefix="/api/v1")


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


@app.get("/metrics")
async def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
