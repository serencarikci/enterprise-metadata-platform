
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func

from app.api.dependencies.auth import CurrentUser, DbSession, Pagination, require_roles
from app.core.exceptions import NotFoundError
from app.models import DataQualityExecution, DataQualityRule
from app.models.enums import JobStatus, UserRole
from app.quality.engine import validate_custom_sql
from app.schemas import Page, QualityExecutionOut, QualityRuleCreate, QualityRuleOut
from app.tasks.celery_app import run_quality_task

router = APIRouter(prefix="/quality", tags=["Data Quality"])

@router.get("/rules", response_model=Page[QualityRuleOut])
def list_rules(db: DbSession, user: CurrentUser, pagination: Pagination) -> Page[QualityRuleOut]:
    q = db.query(DataQualityRule).order_by(DataQualityRule.created_at.desc())
    total = q.count()
    items = q.offset(pagination["offset"]).limit(pagination["page_size"]).all()
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )

@router.post("/rules", response_model=QualityRuleOut, status_code=201)
def create_rule(
    payload: QualityRuleCreate,
    db: DbSession,
    user: Annotated[
        object,
        Depends(require_roles(UserRole.DATA_STEWARD, UserRole.DATA_ENGINEER, UserRole.ADMIN)),
    ],
) -> DataQualityRule:
    if payload.rule_type == "CUSTOM_SQL":
        validate_custom_sql(payload.configuration.get("sql", ""))
    rule = DataQualityRule(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule

@router.put("/rules/{rule_id}", response_model=QualityRuleOut)
def update_rule(
    rule_id: uuid.UUID,
    payload: QualityRuleCreate,
    db: DbSession,
    user: Annotated[
        object,
        Depends(require_roles(UserRole.DATA_STEWARD, UserRole.DATA_ENGINEER, UserRole.ADMIN)),
    ],
) -> DataQualityRule:
    rule = db.get(DataQualityRule, rule_id)
    if not rule:
        raise NotFoundError("Rule not found")
    for k, v in payload.model_dump().items():
        setattr(rule, k, v)
    if rule.rule_type == "CUSTOM_SQL":
        validate_custom_sql(rule.configuration.get("sql", ""))
    db.commit()
    db.refresh(rule)
    return rule

@router.delete("/rules/{rule_id}", status_code=204)
def delete_rule(
    rule_id: uuid.UUID,
    db: DbSession,
    user: Annotated[object, Depends(require_roles(UserRole.DATA_STEWARD, UserRole.ADMIN))],
) -> None:
    rule = db.get(DataQualityRule, rule_id)
    if not rule:
        raise NotFoundError("Rule not found")
    db.delete(rule)
    db.commit()

@router.post("/rules/{rule_id}/execute", response_model=QualityExecutionOut, status_code=202)
def execute_rule(
    rule_id: uuid.UUID,
    db: DbSession,
    user: Annotated[
        object,
        Depends(require_roles(UserRole.DATA_ENGINEER, UserRole.DATA_STEWARD, UserRole.ADMIN)),
    ],
) -> DataQualityExecution:
    rule = db.get(DataQualityRule, rule_id)
    if not rule:
        raise NotFoundError("Rule not found")
    execution = DataQualityExecution(rule_id=rule.id, status=JobStatus.PENDING.value)
    db.add(execution)
    db.commit()
    db.refresh(execution)
    result = run_quality_task.delay(str(execution.id))
    execution.celery_task_id = result.id
    db.commit()
    db.refresh(execution)
    return execution

@router.get("/executions", response_model=Page[QualityExecutionOut])
def list_executions(
    db: DbSession, user: CurrentUser, pagination: Pagination
) -> Page[QualityExecutionOut]:
    q = db.query(DataQualityExecution).order_by(DataQualityExecution.executed_at.desc())
    total = q.count()
    items = q.offset(pagination["offset"]).limit(pagination["page_size"]).all()
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )

@router.get("/dashboard")
def quality_dashboard(db: DbSession, user: CurrentUser) -> dict:
    avg = db.query(func.avg(DataQualityExecution.quality_score)).scalar() or 0.0
    total_rules = db.query(DataQualityRule).filter(DataQualityRule.is_active.is_(True)).count()
    recent = (
        db.query(DataQualityExecution)
        .order_by(DataQualityExecution.executed_at.desc())
        .limit(20)
        .all()
    )
    return {
        "average_quality_score": float(avg),
        "active_rules": total_rules,
        "recent_executions": [
            {
                "id": str(e.id),
                "rule_id": str(e.rule_id),
                "quality_score": e.quality_score,
                "status": e.status,
                "executed_at": e.executed_at.isoformat() if e.executed_at else None,
            }
            for e in recent
        ],
    }
