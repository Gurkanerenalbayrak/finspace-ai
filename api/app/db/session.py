from collections.abc import AsyncGenerator
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.db.base import OrgScopedMixin

engine = create_async_engine(settings.database_url)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a request-scoped async session."""
    async with AsyncSessionLocal() as session:
        yield session


def org_scoped[ModelT: OrgScopedMixin](model: type[ModelT], org_id: UUID) -> Select[tuple[ModelT]]:
    """select(model) filtered to a single organization.

    Use this for every query against an org-scoped table so org_id is never
    forgotten; org_id must come from the auth/token context, not user input.
    """
    return select(model).where(model.org_id == org_id)
