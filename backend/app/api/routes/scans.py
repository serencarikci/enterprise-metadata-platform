
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import CurrentUser, DbSession, Pagination, require_roles
from app.core.exceptions import NotFoundError
from app.models import DataSource, MetadataScan
from app.models.enums import JobStatus, UserRole
from app.schemas import Page, ScanCreate, ScanOut
from app.tasks.celery_app import run_scan_task

router = APIRouter(tags=["Scans"])

@router.get("/scans", response_model=Page[ScanOut])
def list_scans(
    db: DbSession,
    user: CurrentUser,
    pagination: Pagination,
    data_source_id: uuid.UUID | None = None,
) -> Page[ScanOut]:
    q = db.query(MetadataScan).order_by(MetadataScan.created_at.desc())
    if data_source_id:
        q = q.filter(MetadataScan.data_source_id == data_source_id)
    total = q.count()
    items = q.offset(pagination["offset"]).limit(pagination["page_size"]).all()
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )

@router.post("/data-sources/{data_source_id}/scans", response_model=ScanOut, status_code=202)
def start_scan(
    data_source_id: uuid.UUID,
    payload: ScanCreate,
    db: DbSession,
    user: Annotated[object, Depends(require_roles(UserRole.DATA_ENGINEER, UserRole.ADMIN))],
) -> MetadataScan:
    ds = db.get(DataSource, data_source_id)
    if not ds:
        raise NotFoundError("Data source not found")
    scan = MetadataScan(
        data_source_id=data_source_id,
        scan_type=payload.scan_type,
        status=JobStatus.PENDING.value,
        triggered_by=user.id,
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    async_result = run_scan_task.delay(str(scan.id))
    scan.celery_task_id = async_result.id
    db.commit()
    db.refresh(scan)
    return scan

@router.get("/data-sources/{data_source_id}/scans", response_model=Page[ScanOut])
def list_source_scans(
    data_source_id: uuid.UUID, db: DbSession, user: CurrentUser, pagination: Pagination
) -> Page[ScanOut]:
    q = (
        db.query(MetadataScan)
        .filter(MetadataScan.data_source_id == data_source_id)
        .order_by(MetadataScan.created_at.desc())
    )
    total = q.count()
    items = q.offset(pagination["offset"]).limit(pagination["page_size"]).all()
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )

@router.get("/scans/{scan_id}", response_model=ScanOut)
def get_scan(scan_id: uuid.UUID, db: DbSession, user: CurrentUser) -> MetadataScan:
    scan = db.get(MetadataScan, scan_id)
    if not scan:
        raise NotFoundError("Scan not found")
    return scan

@router.get("/scans/{scan_id}/status")
def scan_status(scan_id: uuid.UUID, db: DbSession, user: CurrentUser) -> dict:
    scan = db.get(MetadataScan, scan_id)
    if not scan:
        raise NotFoundError("Scan not found")
    return {
        "id": str(scan.id),
        "status": scan.status,
        "started_at": scan.started_at,
        "completed_at": scan.completed_at,
        "duration_ms": scan.duration_ms,
        "error_message": scan.error_message,
        "discovered_schema_count": scan.discovered_schema_count,
        "discovered_table_count": scan.discovered_table_count,
        "discovered_column_count": scan.discovered_column_count,
    }
