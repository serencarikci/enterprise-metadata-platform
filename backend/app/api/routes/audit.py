
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import DbSession, Pagination, require_roles
from app.models import AuditLog
from app.models.enums import UserRole
from app.schemas import AuditLogOut, Page

router = APIRouter(prefix="/audit-logs", tags=["Audit"])

@router.get("", response_model=Page[AuditLogOut])
def list_audit_logs(
    db: DbSession,
    pagination: Pagination,
    user: Annotated[object, Depends(require_roles(UserRole.ADMIN, UserRole.DATA_STEWARD))],
) -> Page[AuditLogOut]:
    q = db.query(AuditLog).order_by(AuditLog.created_at.desc())
    total = q.count()
    items = q.offset(pagination["offset"]).limit(pagination["page_size"]).all()
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )
