from collections.abc import AsyncGenerator

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models import Organization, User
from app.models.enums import UserRole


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


@pytest.fixture
async def user(db_session: AsyncSession, org: Organization) -> User:
    u = User(
        org_id=org.id,
        email="owner@test.com",
        hashed_password=hash_password("testpass123"),
        full_name="Test Owner",
        role=UserRole.OWNER,
        is_active=True,
    )
    db_session.add(u)
    await db_session.commit()
    return u
