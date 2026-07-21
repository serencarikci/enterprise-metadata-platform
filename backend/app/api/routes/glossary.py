
from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.dependencies.auth import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.models import BusinessGlossaryTerm, GlossaryAssetMapping
from app.schemas import GlossaryCreate, GlossaryOut

router = APIRouter(prefix="/glossary", tags=["Glossary"])

@router.get("", response_model=list[GlossaryOut])
def list_terms(db: DbSession, user: CurrentUser) -> list[BusinessGlossaryTerm]:
    return db.query(BusinessGlossaryTerm).order_by(BusinessGlossaryTerm.name).all()

@router.post("", response_model=GlossaryOut, status_code=201)
def create_term(payload: GlossaryCreate, db: DbSession, user: CurrentUser) -> BusinessGlossaryTerm:
    term = BusinessGlossaryTerm(**payload.model_dump())
    db.add(term)
    db.commit()
    db.refresh(term)
    return term

@router.put("/{term_id}", response_model=GlossaryOut)
def update_term(
    term_id: uuid.UUID, payload: GlossaryCreate, db: DbSession, user: CurrentUser
) -> BusinessGlossaryTerm:
    term = db.get(BusinessGlossaryTerm, term_id)
    if not term:
        raise NotFoundError("Glossary term not found")
    for k, v in payload.model_dump().items():
        setattr(term, k, v)
    db.commit()
    db.refresh(term)
    return term

@router.post("/{term_id}/assets", status_code=201)
def map_asset(
    term_id: uuid.UUID, asset_type: str, asset_id: uuid.UUID, db: DbSession, user: CurrentUser
) -> dict:
    term = db.get(BusinessGlossaryTerm, term_id)
    if not term:
        raise NotFoundError("Glossary term not found")
    mapping = GlossaryAssetMapping(
        glossary_term_id=term_id, asset_type=asset_type.upper(), asset_id=asset_id
    )
    db.add(mapping)
    db.commit()
    return {"glossary_term_id": str(term_id), "asset_type": asset_type, "asset_id": str(asset_id)}
