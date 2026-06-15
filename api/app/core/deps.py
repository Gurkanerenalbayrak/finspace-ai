from uuid import UUID

import structlog
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import Organization


async def get_current_org_id(session: AsyncSession = Depends(get_db)) -> UUID:
    """Resolve the org context for the current request.

    Placeholder until T6.1 adds JWT auth: returns the oldest organization in
    the database (the seeded demo org in dev/CI). T6.1 will swap this
    implementation to read org_id from the verified token; endpoints
    depending on `get_current_org_id` won't need to change.
    """
    stmt = select(Organization.id).order_by(Organization.created_at).limit(1)
    org_id = await session.scalar(stmt)
    if org_id is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "No organization configured. Run `uv run python -m scripts.seed`.",
        )
    structlog.contextvars.bind_contextvars(org_id=str(org_id))
    return org_id
