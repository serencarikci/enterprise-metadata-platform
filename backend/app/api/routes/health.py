
from __future__ import annotations

from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import text

from app.api.dependencies.auth import DbSession
from app.core.config import get_settings

router = APIRouter(tags=["Operations"])

REQUEST_COUNT = Counter(
    "emp_http_requests_total", "HTTP requests", ["method", "endpoint", "status"]
)
REQUEST_LATENCY = Histogram("emp_http_request_latency_seconds", "HTTP latency", ["endpoint"])

@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": get_settings().app_name}

@router.get("/health/liveness")
def liveness() -> dict:
    return {"status": "alive"}

@router.get("/health/readiness")
def readiness(db: DbSession) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ready"}

@router.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
