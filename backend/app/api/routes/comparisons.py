
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import CurrentUser, DbSession, require_roles
from app.core.exceptions import NotFoundError, ValidationAppError
from app.models import MetadataScan, SchemaChange, SchemaComparison
from app.models.enums import JobStatus, UserRole
from app.schemas import ComparisonCreate, ComparisonOut, SchemaChangeOut
from app.tasks.celery_app import run_comparison_task

router = APIRouter(prefix="/comparisons", tags=["Schema Comparison"])

@router.post("", response_model=ComparisonOut, status_code=202)
def create_comparison(
    payload: ComparisonCreate,
    db: DbSession,
    user: Annotated[object, Depends(require_roles(UserRole.DATA_ENGINEER, UserRole.ADMIN))],
) -> SchemaComparison:
    source = db.get(MetadataScan, payload.source_scan_id)
    target = db.get(MetadataScan, payload.target_scan_id)
    if not source or not target:
        raise NotFoundError("Scan not found")
    if (
        source.data_source_id != target.data_source_id
        or source.data_source_id != payload.data_source_id
    ):
        raise ValidationAppError("Scans must belong to the same data source")
    if source.status != JobStatus.COMPLETED.value or target.status != JobStatus.COMPLETED.value:
        raise ValidationAppError("Both scans must be completed")
    comparison = SchemaComparison(
        data_source_id=payload.data_source_id,
        source_scan_id=payload.source_scan_id,
        target_scan_id=payload.target_scan_id,
        status=JobStatus.PENDING.value,
    )
    db.add(comparison)
    db.commit()
    db.refresh(comparison)
    run_comparison_task.delay(str(comparison.id))
    return comparison

@router.get("/{comparison_id}", response_model=ComparisonOut)
def get_comparison(comparison_id: uuid.UUID, db: DbSession, user: CurrentUser) -> SchemaComparison:
    comparison = db.get(SchemaComparison, comparison_id)
    if not comparison:
        raise NotFoundError("Comparison not found")
    return comparison

@router.get("/{comparison_id}/changes", response_model=list[SchemaChangeOut])
def list_changes(
    comparison_id: uuid.UUID, db: DbSession, user: CurrentUser, severity: str | None = None
) -> list[SchemaChange]:
    q = db.query(SchemaChange).filter(SchemaChange.comparison_id == comparison_id)
    if severity:
        q = q.filter(SchemaChange.severity == severity)
    return q.order_by(SchemaChange.severity.desc(), SchemaChange.asset_path).all()
