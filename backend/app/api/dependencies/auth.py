
from __future__ import annotations

from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models import User
from app.models.enums import UserRole

security = HTTPBearer(auto_error=False)

ROLE_RANK = {
    UserRole.VIEWER.value: 1,
    UserRole.DATA_STEWARD.value: 2,
    UserRole.DATA_ENGINEER.value: 3,
    UserRole.ADMIN.value: 4,
}

def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> User:
    if credentials is None:
        raise UnauthorizedError("Missing authentication credentials")
    payload = decode_token(credentials.credentials, expected_type="access")
    user_id = payload.get("sub")
    user = db.get(User, UUID(user_id)) if user_id else None
    if user is None or not user.is_active:
        raise UnauthorizedError("User not found or inactive")
    return user

def require_roles(*roles: UserRole) -> Callable[..., User]:
    allowed = {r.value for r in roles}

    def _dependency(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role == UserRole.ADMIN.value:
            return user
        if user.role not in allowed:

            min_rank = min(ROLE_RANK[r.value] for r in roles)
            if ROLE_RANK.get(user.role, 0) < min_rank and user.role not in allowed:
                raise ForbiddenError("Insufficient permissions")
        return user

    return _dependency

def pagination(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> dict[str, int]:
    return {"page": page, "page_size": page_size, "offset": (page - 1) * page_size}

CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]
Pagination = Annotated[dict[str, int], Depends(pagination)]
