
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import DbSession, require_roles
from app.models import User
from app.models.enums import UserRole
from app.schemas import UserOut

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("", response_model=list[UserOut])
def list_users(
    db: DbSession,
    user: Annotated[object, Depends(require_roles(UserRole.ADMIN))],
) -> list[User]:
    return db.query(User).order_by(User.created_at.desc()).all()
