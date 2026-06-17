from uuid import UUID

import structlog
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import ClaudeClient
from app.config import settings
from app.core.security import decode_token
from app.db.session import get_db
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_token(token)
    user = await session.get(User, UUID(str(payload["sub"])))
    if user is None or not user.is_active:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )
    structlog.contextvars.bind_contextvars(org_id=str(user.org_id), user_id=str(user.id))
    return user


async def get_current_org_id(user: User = Depends(get_current_user)) -> UUID:
    return user.org_id


def get_claude_client() -> ClaudeClient:
    return ClaudeClient(settings)
