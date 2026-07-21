
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import CurrentUser, DbSession, require_roles
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.models import ColumnProfile, ProfileExecution, TableAsset
from app.models.enums import JobStatus, UserRole
from app.schemas import ColumnProfileOut, ProfileCreate, ProfileOut
from app.tasks.celery_app import run_profile_task

router = APIRouter(tags=["Profiling"])

@router.post("/tables/{table_id}/profiles", response_model=ProfileOut, status_code=202)
def start_profile(
    table_id: uuid.UUID,
    payload: ProfileCreate,
    db: DbSession,
    user: Annotated[object, Depends(require_roles(UserRole.DATA_ENGINEER, UserRole.ADMIN))],
) -> ProfileExecution:
    table = db.get(TableAsset, table_id)
    if not table:
        raise NotFoundError("Table not found")
    settings = get_settings()
    sample = min(payload.sample_size, settings.max_profile_sample_size)
    execution = ProfileExecution(
        metadata_scan_id=table.metadata_scan_id,
        table_id=table.id,
        status=JobStatus.PENDING.value,
        sample_size=sample,
    )
    db.add(execution)
    db.commit()
    db.refresh(execution)
    result = run_profile_task.delay(str(execution.id))
    execution.celery_task_id = result.id
    db.commit()
    db.refresh(execution)
    return execution

@router.get("/profiles/{profile_id}", response_model=ProfileOut)
def get_profile(profile_id: uuid.UUID, db: DbSession, user: CurrentUser) -> ProfileExecution:
    execution = db.get(ProfileExecution, profile_id)
    if not execution:
        raise NotFoundError("Profile execution not found")
    return execution

@router.get("/profiles/{profile_id}/columns", response_model=list[ColumnProfileOut])
def profile_columns(profile_id: uuid.UUID, db: DbSession, user: CurrentUser) -> list[ColumnProfile]:
    return db.query(ColumnProfile).filter(ColumnProfile.profile_execution_id == profile_id).all()

@router.get("/tables/{table_id}/profiles", response_model=list[ProfileOut])
def list_table_profiles(
    table_id: uuid.UUID, db: DbSession, user: CurrentUser
) -> list[ProfileExecution]:
    return (
        db.query(ProfileExecution)
        .filter(ProfileExecution.table_id == table_id)
        .order_by(ProfileExecution.created_at.desc())
        .all()
    )
