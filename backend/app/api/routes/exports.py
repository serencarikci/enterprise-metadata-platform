
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.api.dependencies.auth import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.models import ExportJob
from app.models.enums import ExportStatus
from app.schemas import ExportCreate, ExportOut
from app.tasks.celery_app import run_export_task

router = APIRouter(prefix="/exports", tags=["Exports"])

@router.post("/data-dictionary", response_model=ExportOut, status_code=202)
def create_export(payload: ExportCreate, db: DbSession, user: CurrentUser) -> ExportJob:
    job = ExportJob(
        format=payload.format.upper(),
        status=ExportStatus.PENDING.value,
        scan_id=payload.scan_id,
        data_source_id=payload.data_source_id,
        created_by=user.id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    result = run_export_task.delay(str(job.id))
    job.celery_task_id = result.id
    db.commit()
    db.refresh(job)
    return job

@router.get("/{export_id}", response_model=ExportOut)
def get_export(export_id: uuid.UUID, db: DbSession, user: CurrentUser) -> ExportJob:
    job = db.get(ExportJob, export_id)
    if not job:
        raise NotFoundError("Export not found")
    if job.expires_at and job.expires_at < datetime.now(UTC):
        job.status = ExportStatus.EXPIRED.value
        db.commit()
    return job

@router.get("/{export_id}/download")
def download_export(export_id: uuid.UUID, db: DbSession, user: CurrentUser):
    job = db.get(ExportJob, export_id)
    if not job or not job.file_path:
        raise NotFoundError("Export file not found")
    if job.expires_at and job.expires_at < datetime.now(UTC):
        raise NotFoundError("Export has expired")
    path = Path(job.file_path)
    if not path.exists():
        raise NotFoundError("Export file missing on disk")
    return FileResponse(path, filename=job.file_name or path.name)
