
from fastapi import APIRouter

from app.api.routes import (
    audit,
    auth,
    comparisons,
    dashboard,
    data_sources,
    exports,
    glossary,
    health,
    lineage,
    metadata,
    profiling,
    quality,
    scans,
    tags,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(data_sources.router)
api_router.include_router(scans.router)
api_router.include_router(metadata.router)
api_router.include_router(profiling.router)
api_router.include_router(quality.router)
api_router.include_router(comparisons.router)
api_router.include_router(lineage.router)
api_router.include_router(tags.router)
api_router.include_router(glossary.router)
api_router.include_router(exports.router)
api_router.include_router(dashboard.router)
api_router.include_router(users.router)
api_router.include_router(audit.router)
