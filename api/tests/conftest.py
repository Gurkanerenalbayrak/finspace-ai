from collections.abc import AsyncGenerator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models import Organization


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


@pytest.fixture
async def org(db_session: AsyncSession) -> AsyncGenerator[Organization, None]:
    organization = Organization(name="Test Org", base_currency="TRY")
    db_session.add(organization)
    await db_session.commit()

    yield organization

    # org_id FKs are ON DELETE CASCADE, so this also removes everything
    # created under this org during the test.
    await db_session.delete(organization)
    await db_session.commit()
