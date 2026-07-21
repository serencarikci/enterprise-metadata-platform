
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
from celery import Celery
from celery.utils.log import get_task_logger

from app.comparison.engine import compare_snapshots
from app.connectors.base import ConnectionConfig
from app.connectors.factory import create_connector
from app.core.config import get_settings
from app.core.security import decrypt_secret
from app.db.session import SessionLocal
from app.models import (
    ColumnAsset,
    ColumnProfile,
    DataQualityExecution,
    DataQualityRule,
    DataSource,
    ExportJob,
    ProfileExecution,
    SchemaChange,
    SchemaComparison,
    TableAsset,
)
from app.models.enums import ExportStatus, JobStatus, QualityRuleType
from app.profiling.engine import profile_dataframe, safe_stringify
from app.quality.engine import evaluate_rule_on_sample, validate_custom_sql
from app.scanners.pipeline import build_snapshot_dict, run_metadata_scan
from app.services.export_service import generate_data_dictionary

settings = get_settings()
celery_app = Celery(
    "enterprise_metadata_platform",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "app.tasks.celery_app.run_scan_task": {"queue": "scans"},
        "app.tasks.celery_app.run_profile_task": {"queue": "profiling"},
        "app.tasks.celery_app.run_quality_task": {"queue": "quality"},
        "app.tasks.celery_app.run_export_task": {"queue": "exports"},
        "app.tasks.celery_app.run_comparison_task": {"queue": "scans"},
    },
    task_annotations={
        "app.tasks.celery_app.run_scan_task": {"time_limit": 1800, "soft_time_limit": 1700},
        "app.tasks.celery_app.run_profile_task": {"time_limit": 900},
        "app.tasks.celery_app.run_quality_task": {"time_limit": 900},
    },
)

logger = get_task_logger(__name__)

@celery_app.task(
    bind=True,
    name="app.tasks.celery_app.run_scan_task",
    autoretry_for=(ConnectionError, TimeoutError, OSError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def run_scan_task(self: Any, scan_id: str) -> dict[str, str]:

    logger.info("scan_task_started", extra={"scan_id": scan_id, "task_id": self.request.id})
    db = SessionLocal()
    try:
        run_metadata_scan(db, uuid.UUID(scan_id))
        return {"scan_id": scan_id, "status": "done"}
    finally:
        db.close()

@celery_app.task(bind=True, name="app.tasks.celery_app.run_profile_task")
def run_profile_task(self: Any, profile_id: str) -> dict[str, str]:
    db = SessionLocal()
    try:
        execution = db.get(ProfileExecution, uuid.UUID(profile_id))
        if execution is None:
            return {"status": "missing"}
        execution.status = JobStatus.RUNNING.value
        execution.started_at = datetime.now(UTC)
        execution.celery_task_id = self.request.id
        db.commit()

        table = db.get(TableAsset, execution.table_id)
        if table is None:
            raise RuntimeError("Table not found")
        schema = table.schema
        from app.models import MetadataScan

        meta_scan = db.get(MetadataScan, table.metadata_scan_id)
        assert meta_scan is not None
        ds = db.get(DataSource, meta_scan.data_source_id)
        assert ds is not None

        password = decrypt_secret(ds.encrypted_password)
        connector = create_connector(
            ds.database_type,
            ConnectionConfig(
                host=ds.host,
                port=ds.port,
                database=ds.database_name,
                username=ds.username,
                password=password,
                ssl_enabled=ds.ssl_enabled,
                options=ds.connection_options or {},
            ),
        )
        connector.connect()
        try:
            columns = [c for c in table.columns if c.normalized_data_type != "BINARY"]
            col_names = [c.name for c in columns]
            rows = connector.get_sample_rows(
                schema.name, table.name, col_names, execution.sample_size
            )
            df = pd.DataFrame(rows)

            for name in col_names:
                if name not in df.columns:
                    df[name] = None
            meta = {
                c.name: {
                    "normalized_data_type": c.normalized_data_type,
                    "is_sensitive": c.is_sensitive,
                    "sensitivity_type": c.sensitivity_type,
                }
                for c in columns
            }
            profiles = profile_dataframe(df, meta)
            for p in profiles:
                col = next(c for c in columns if c.name == p["column_name"])

                if p.get("detected_data_category") and not col.is_sensitive:
                    col.is_sensitive = True
                    col.sensitivity_type = p["detected_data_category"]
                    col.sensitivity_confidence = 0.8
                    col.sensitivity_reason = "Detected from profiling sample patterns"
                db.add(
                    ColumnProfile(
                        profile_execution_id=execution.id,
                        column_id=col.id,
                        total_count=p["total_count"],
                        null_count=p["null_count"],
                        null_percentage=p["null_percentage"],
                        distinct_count=p["distinct_count"],
                        uniqueness_percentage=p["uniqueness_percentage"],
                        minimum_value=safe_stringify(p.get("minimum_value")),
                        maximum_value=safe_stringify(p.get("maximum_value")),
                        mean_value=p.get("mean_value"),
                        median_value=p.get("median_value"),
                        standard_deviation=p.get("standard_deviation"),
                        minimum_length=p.get("minimum_length"),
                        maximum_length=p.get("maximum_length"),
                        average_length=p.get("average_length"),
                        zero_count=p.get("zero_count"),
                        negative_count=p.get("negative_count"),
                        empty_string_count=p.get("empty_string_count"),
                        true_count=p.get("true_count"),
                        false_count=p.get("false_count"),
                        most_frequent_values=p.get("most_frequent_values"),
                        detected_data_category=p.get("detected_data_category"),
                        extra_metrics=p.get("extra_metrics"),
                    )
                )
            execution.status = JobStatus.COMPLETED.value
            execution.completed_at = datetime.now(UTC)
            if execution.started_at:
                execution.duration_ms = int(
                    (execution.completed_at - execution.started_at).total_seconds() * 1000
                )
            db.commit()
        finally:
            connector.close()
        return {"profile_id": profile_id, "status": "completed"}
    except Exception as exc:
        db.rollback()
        execution = db.get(ProfileExecution, uuid.UUID(profile_id))
        if execution:
            execution.status = JobStatus.FAILED.value
            execution.error_message = str(exc)[:2000]
            execution.completed_at = datetime.now(UTC)
            db.commit()
        logger.exception("profile_failed")
        raise
    finally:
        db.close()

@celery_app.task(bind=True, name="app.tasks.celery_app.run_quality_task")
def run_quality_task(self: Any, execution_id: str) -> dict[str, str]:
    db = SessionLocal()
    try:
        execution = db.get(DataQualityExecution, uuid.UUID(execution_id))
        if execution is None:
            return {"status": "missing"}
        rule = db.get(DataQualityRule, execution.rule_id)
        assert rule is not None
        execution.status = JobStatus.RUNNING.value
        execution.celery_task_id = self.request.id
        db.commit()

        table = db.get(TableAsset, rule.table_id) if rule.table_id else None
        column = db.get(ColumnAsset, rule.column_id) if rule.column_id else None
        if table is None and rule.rule_type != QualityRuleType.CUSTOM_SQL.value:
            raise RuntimeError("Rule must reference a table")

        from app.models import MetadataScan

        meta_scan = db.get(MetadataScan, table.metadata_scan_id) if table else None
        ds = db.get(
            DataSource, rule.data_source_id or (meta_scan.data_source_id if meta_scan else None)
        )
        assert ds is not None

        password = decrypt_secret(ds.encrypted_password)
        connector = create_connector(
            ds.database_type,
            ConnectionConfig(
                host=ds.host,
                port=ds.port,
                database=ds.database_name,
                username=ds.username,
                password=password,
                ssl_enabled=ds.ssl_enabled,
                options=ds.connection_options or {},
            ),
        )
        connector.connect()
        try:
            if rule.rule_type == QualityRuleType.CUSTOM_SQL.value:
                sql = validate_custom_sql(rule.configuration.get("sql", ""))

                rows: list[dict[str, Any]]
                if hasattr(connector, "_conn") and connector._conn is not None:
                    if ds.database_type == "POSTGRESQL":
                        with connector._conn.cursor() as cur:
                            cur.execute(sql)
                            rows = list(cur.fetchall())
                    else:
                        with connector._conn.cursor() as cur:
                            cur.execute(sql)
                            rows = list(cur.fetchall())
                else:
                    rows = []

                failed = 0
                if rows:
                    first = list(rows[0].values())[0] if isinstance(rows[0], dict) else rows[0][0]
                    failed = int(first or 0)
                result = {
                    "evaluated_row_count": len(rows),
                    "failed_row_count": failed,
                    "quality_score": 100.0 if failed == 0 else 0.0,
                    "execution_details": {"row_count": len(rows)},
                }
            else:
                assert table is not None
                schema_name = table.schema.name
                cols = [c.name for c in table.columns if c.normalized_data_type != "BINARY"]
                sample = connector.get_sample_rows(schema_name, table.name, cols, 10000)
                df = pd.DataFrame(sample)
                result = evaluate_rule_on_sample(
                    rule.rule_type,
                    rule.configuration or {},
                    df,
                    column.name if column else None,
                )
            execution.evaluated_row_count = result["evaluated_row_count"]
            execution.failed_row_count = result["failed_row_count"]
            execution.quality_score = result["quality_score"]
            execution.execution_details = result.get("execution_details")
            execution.status = JobStatus.COMPLETED.value
            execution.completed_at = datetime.now(UTC)
            db.commit()
        finally:
            connector.close()
        return {"execution_id": execution_id, "status": "completed"}
    except Exception as exc:
        db.rollback()
        execution = db.get(DataQualityExecution, uuid.UUID(execution_id))
        if execution:
            execution.status = JobStatus.FAILED.value
            execution.error_message = str(exc)[:2000]
            execution.completed_at = datetime.now(UTC)
            db.commit()
        raise
    finally:
        db.close()

@celery_app.task(bind=True, name="app.tasks.celery_app.run_export_task")
def run_export_task(self: Any, export_id: str) -> dict[str, str]:
    db = SessionLocal()
    try:
        job = db.get(ExportJob, uuid.UUID(export_id))
        if job is None:
            return {"status": "missing"}
        job.status = ExportStatus.RUNNING.value
        job.celery_task_id = self.request.id
        db.commit()
        path, filename = generate_data_dictionary(
            db, job.scan_id, job.format, Path(settings.export_dir)
        )
        job.file_path = str(path)
        job.file_name = filename
        job.status = ExportStatus.COMPLETED.value
        job.completed_at = datetime.now(UTC)
        job.expires_at = datetime.now(UTC) + timedelta(hours=settings.export_ttl_hours)
        db.commit()
        return {"export_id": export_id, "status": "completed"}
    except Exception as exc:
        db.rollback()
        job = db.get(ExportJob, uuid.UUID(export_id))
        if job:
            job.status = ExportStatus.FAILED.value
            job.error_message = str(exc)[:2000]
            job.completed_at = datetime.now(UTC)
            db.commit()
        raise
    finally:
        db.close()

@celery_app.task(bind=True, name="app.tasks.celery_app.run_comparison_task")
def run_comparison_task(self: Any, comparison_id: str) -> dict[str, str]:
    db = SessionLocal()
    try:
        comparison = db.get(SchemaComparison, uuid.UUID(comparison_id))
        if comparison is None:
            return {"status": "missing"}
        comparison.status = JobStatus.RUNNING.value
        db.commit()
        source = build_snapshot_dict(db, comparison.source_scan_id)
        target = build_snapshot_dict(db, comparison.target_scan_id)
        changes = compare_snapshots(source, target)
        for ch in changes:
            db.add(
                SchemaChange(
                    comparison_id=comparison.id,
                    change_type=ch.change_type,
                    asset_type=ch.asset_type,
                    asset_path=ch.asset_path,
                    previous_value=ch.previous_value,
                    current_value=ch.current_value,
                    severity=ch.severity,
                )
            )
        comparison.status = JobStatus.COMPLETED.value
        db.commit()
        return {"comparison_id": comparison_id, "changes": str(len(changes))}
    except Exception:
        db.rollback()
        comparison = db.get(SchemaComparison, uuid.UUID(comparison_id))
        if comparison:
            comparison.status = JobStatus.FAILED.value
            db.commit()
        raise
    finally:
        db.close()
