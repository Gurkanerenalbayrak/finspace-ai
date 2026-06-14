from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id
from app.models import Organization


async def test_get_current_org_id_returns_an_existing_org(
    db_session: AsyncSession, org: Organization
) -> None:
    org_id = await get_current_org_id(db_session)

    existing_ids = (await db_session.scalars(select(Organization.id))).all()
    assert org_id in existing_ids
