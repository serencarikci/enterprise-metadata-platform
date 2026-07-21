
from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.dependencies.auth import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.models import AssetTag, Tag
from app.schemas import TagCreate, TagOut

router = APIRouter(prefix="/tags", tags=["Tags"])

@router.get("", response_model=list[TagOut])
def list_tags(db: DbSession, user: CurrentUser) -> list[Tag]:
    return db.query(Tag).order_by(Tag.name).all()

@router.post("", response_model=TagOut, status_code=201)
def create_tag(payload: TagCreate, db: DbSession, user: CurrentUser) -> Tag:
    tag = Tag(**payload.model_dump())
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return tag

@router.post("/assets/{asset_type}/{asset_id}", response_model=dict, status_code=201)
def assign_tag(
    asset_type: str, asset_id: uuid.UUID, tag_id: uuid.UUID, db: DbSession, user: CurrentUser
) -> dict:
    tag = db.get(Tag, tag_id)
    if not tag:
        raise NotFoundError("Tag not found")
    mapping = AssetTag(tag_id=tag_id, asset_type=asset_type.upper(), asset_id=asset_id)
    db.add(mapping)
    db.commit()
    return {"tag_id": str(tag_id), "asset_type": asset_type, "asset_id": str(asset_id)}
