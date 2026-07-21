
from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.routes import api_router
from app.api.routes.health import REQUEST_COUNT, REQUEST_LATENCY
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import get_logger, setup_logging

settings = get_settings()
setup_logging(json_logs=settings.app_env != "development" or True)
logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    Path(settings.export_dir).mkdir(parents=True, exist_ok=True)
    logger.info("application_started", app=settings.app_name, env=settings.app_env)
    yield
    logger.info("application_stopped")

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Enterprise Metadata Platform — Metadata Catalog, Data Lineage, "
        "Data Profiling and Data Quality"
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start
        response.headers["X-Correlation-ID"] = correlation_id
        endpoint = request.url.path
        REQUEST_COUNT.labels(request.method, endpoint, str(response.status_code)).inc()
        REQUEST_LATENCY.labels(endpoint).observe(duration)
        return response

app.add_middleware(CorrelationIdMiddleware)

@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    correlation_id = getattr(request.state, "correlation_id", None)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": exc.code,
            "message": exc.message,
            "correlation_id": correlation_id,
            "details": exc.details if not settings.is_production else {},
        },
    )

@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    correlation_id = getattr(request.state, "correlation_id", None)
    logger.exception("unhandled_error", correlation_id=correlation_id)
    return JSONResponse(
        status_code=500,
        content={
            "error_code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred",
            "correlation_id": correlation_id,
            "details": {"error": str(exc)} if settings.debug else {},
        },
    )

app.include_router(api_router, prefix=settings.api_prefix)

@app.get("/")
def root() -> dict:
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "api": settings.api_prefix,
        "health": f"{settings.api_prefix}/health",
    }
