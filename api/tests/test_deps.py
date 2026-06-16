from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_org_id, get_current_user
from app.core.security import create_access_token
from app.models import Organization, User


async def test_get_current_org_id_returns_users_org_id(
    db_session: AsyncSession, org: Organization, user: User
) -> None:
    token = create_access_token(user.id, user.org_id, user.role)
    current_user = await get_current_user(token=token, session=db_session)
    org_id = await get_current_org_id(user=current_user)
    assert org_id == org.id
