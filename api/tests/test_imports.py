import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.deps import get_current_user
from app.core.storage import ensure_bucket, get_s3_client
from app.db.session import org_scoped
from app.main import app
from app.models import ImportBatch, Organization, User
from app.workers.tasks import process_efatura_batch, process_import_batch


async def test_create_import_uploads_to_minio_and_creates_batch(
    db_session: AsyncSession,
    org: Organization,
    user: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await ensure_bucket()
    monkeypatch.setattr(process_import_batch, "delay", lambda *args, **kwargs: None)
    csv_bytes = b"date,description,amount\n2026-01-01,Test,100.00\n"

    app.dependency_overrides[get_current_user] = lambda: user
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/imports",
                files={"file": ("statement.csv", csv_bytes, "text/csv")},
            )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 201
    body = response.json()
    assert body["org_id"] == str(org.id)
    assert body["status"] == "received"
    assert body["source"] == "bank_csv"
    assert body["original_filename"] == "statement.csv"

    rows = (await db_session.execute(org_scoped(ImportBatch, org.id))).scalars().all()
    assert len(rows) == 1
    batch = rows[0]
    assert batch.file_path == body["file_path"]

    obj = get_s3_client().get_object(Bucket=settings.minio_bucket, Key=batch.file_path)
    assert obj["Body"].read() == csv_bytes


async def test_create_import_with_efatura_source_dispatches_efatura_task(
    db_session: AsyncSession,
    org: Organization,
    user: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await ensure_bucket()

    efatura_calls: list[str] = []
    bank_calls: list[str] = []
    monkeypatch.setattr(
        process_efatura_batch, "delay", lambda batch_id: efatura_calls.append(batch_id)
    )
    monkeypatch.setattr(process_import_batch, "delay", lambda batch_id: bank_calls.append(batch_id))

    app.dependency_overrides[get_current_user] = lambda: user
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/imports",
                files={"file": ("fatura.xml", b"<Invoice></Invoice>", "application/xml")},
                data={"source": "efatura"},
            )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 201
    body = response.json()
    assert body["source"] == "efatura"

    rows = (await db_session.execute(org_scoped(ImportBatch, org.id))).scalars().all()
    assert len(rows) == 1

    assert efatura_calls == [body["id"]]
    assert bank_calls == []


async def test_create_import_rejects_empty_file(
    db_session: AsyncSession,
    org: Organization,
    user: User,
) -> None:
    await ensure_bucket()

    app.dependency_overrides[get_current_user] = lambda: user
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/imports",
                files={"file": ("empty.csv", b"", "text/csv")},
            )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 400

    rows = (await db_session.execute(org_scoped(ImportBatch, org.id))).scalars().all()
    assert rows == []
