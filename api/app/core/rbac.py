from collections.abc import Callable
from typing import Any

from fastapi import Depends, HTTPException, status

from app.core.deps import get_current_user
from app.models import User
from app.models.enums import UserRole


def require_role(*roles: UserRole) -> Callable[..., Any]:
    async def _check(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Yetersiz yetki")
        return user

    return _check
