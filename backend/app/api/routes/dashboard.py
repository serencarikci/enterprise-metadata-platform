
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import func

from app.api.dependencies.auth import CurrentUser, DbSession
from app.models import (
    ColumnAsset,
    DataQualityExecution,
    DataSource,
    MetadataScan,
    ProfileExecution,
    TableAsset,
)
from app.models.enums import JobStatus
from app.schemas import DashboardStats

router = APIRouter(tags=["Dashboard"])

@router.get("/dashboard", response_model=DashboardStats)
def dashboard(db: DbSession, user: CurrentUser) -> DashboardStats:
    data_source_count = db.query(DataSource).count()
    latest_completed = (
        db.query(MetadataScan).filter(MetadataScan.status == JobStatus.COMPLETED.value).count()
    )
    failed = db.query(MetadataScan).filter(MetadataScan.status == JobStatus.FAILED.value).count()
    tables = db.query(TableAsset).count()
    columns = db.query(ColumnAsset).count()
    sensitive = db.query(ColumnAsset).filter(ColumnAsset.is_sensitive.is_(True)).count()
    avg_q = db.query(func.avg(DataQualityExecution.quality_score)).scalar() or 0.0
    active_profiles = (
        db.query(ProfileExecution)
        .filter(ProfileExecution.status.in_([JobStatus.PENDING.value, JobStatus.RUNNING.value]))
        .count()
    )

    by_type = dict(
        db.query(DataSource.database_type, func.count(DataSource.id))
        .group_by(DataSource.database_type)
        .all()
    )
    scans_over_time = [
        {"date": r[0].isoformat() if r[0] else None, "count": r[1]}
        for r in db.query(func.date(MetadataScan.created_at), func.count(MetadataScan.id))
        .group_by(func.date(MetadataScan.created_at))
        .order_by(func.date(MetadataScan.created_at))
        .limit(30)
        .all()
    ]
    quality_trend = [
        {
            "date": r[0].isoformat() if hasattr(r[0], "isoformat") else str(r[0]),
            "score": float(r[1] or 0),
        }
        for r in db.query(
            func.date(DataQualityExecution.executed_at),
            func.avg(DataQualityExecution.quality_score),
        )
        .group_by(func.date(DataQualityExecution.executed_at))
        .order_by(func.date(DataQualityExecution.executed_at))
        .limit(30)
        .all()
    ]
    sensitive_cats = dict(
        db.query(ColumnAsset.sensitivity_type, func.count(ColumnAsset.id))
        .filter(ColumnAsset.is_sensitive.is_(True), ColumnAsset.sensitivity_type.isnot(None))
        .group_by(ColumnAsset.sensitivity_type)
        .all()
    )
    return DashboardStats(
        data_source_count=data_source_count,
        latest_completed_scans=latest_completed,
        failed_scans=failed,
        discovered_table_count=tables,
        discovered_column_count=columns,
        sensitive_column_count=sensitive,
        average_quality_score=float(avg_q),
        active_profiling_jobs=active_profiles,
        assets_by_database_type=by_type,
        scans_over_time=scans_over_time,
        quality_score_trend=quality_trend,
        sensitive_categories=sensitive_cats,
    )
