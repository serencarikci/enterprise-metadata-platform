
from __future__ import annotations

import uuid

from fastapi import APIRouter, Query
from sqlalchemy import or_

from app.api.dependencies.auth import CurrentUser, DbSession, Pagination
from app.core.exceptions import NotFoundError
from app.models import (
    ColumnAsset,
    ConstraintAsset,
    IndexAsset,
    RelationshipAsset,
    SchemaAsset,
    TableAsset,
)
from app.schemas import (
    ColumnOut,
    ConstraintOut,
    IndexOut,
    Page,
    RelationshipOut,
    SchemaOut,
    SearchResult,
    SensitivityConfirm,
    TableOut,
)

router = APIRouter(prefix="/metadata", tags=["Metadata"])

@router.get("/scans/{scan_id}/schemas", response_model=Page[SchemaOut])
def list_schemas(
    scan_id: uuid.UUID, db: DbSession, user: CurrentUser, pagination: Pagination
) -> Page[SchemaOut]:
    q = (
        db.query(SchemaAsset)
        .filter(SchemaAsset.metadata_scan_id == scan_id)
        .order_by(SchemaAsset.name)
    )
    total = q.count()
    items = q.offset(pagination["offset"]).limit(pagination["page_size"]).all()
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )

@router.get("/scans/{scan_id}/tables", response_model=Page[TableOut])
def list_tables(
    scan_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    pagination: Pagination,
    schema_id: uuid.UUID | None = None,
    q: str | None = None,
) -> Page[TableOut]:
    query = db.query(TableAsset).filter(TableAsset.metadata_scan_id == scan_id)
    if schema_id:
        query = query.filter(TableAsset.schema_id == schema_id)
    if q:
        query = query.filter(TableAsset.name.ilike(f"%{q}%"))
    total = query.count()
    tables = (
        query.order_by(TableAsset.name)
        .offset(pagination["offset"])
        .limit(pagination["page_size"])
        .all()
    )
    items = []
    for t in tables:
        out = TableOut.model_validate(t)
        out.schema_name = t.schema.name if t.schema else None
        items.append(out)
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )

@router.get("/tables/{table_id}", response_model=TableOut)
def get_table(table_id: uuid.UUID, db: DbSession, user: CurrentUser) -> TableOut:
    table = db.get(TableAsset, table_id)
    if not table:
        raise NotFoundError("Table not found")
    out = TableOut.model_validate(table)
    out.schema_name = table.schema.name if table.schema else None
    return out

@router.get("/tables/{table_id}/columns", response_model=Page[ColumnOut])
def list_columns(
    table_id: uuid.UUID, db: DbSession, user: CurrentUser, pagination: Pagination
) -> Page[ColumnOut]:
    q = (
        db.query(ColumnAsset)
        .filter(ColumnAsset.table_id == table_id)
        .order_by(ColumnAsset.ordinal_position)
    )
    total = q.count()
    items = q.offset(pagination["offset"]).limit(pagination["page_size"]).all()
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )

@router.get("/tables/{table_id}/relationships", response_model=list[RelationshipOut])
def list_relationships(
    table_id: uuid.UUID, db: DbSession, user: CurrentUser
) -> list[RelationshipAsset]:
    return (
        db.query(RelationshipAsset)
        .filter(
            or_(
                RelationshipAsset.source_table_id == table_id,
                RelationshipAsset.target_table_id == table_id,
            )
        )
        .all()
    )

@router.get("/tables/{table_id}/indexes", response_model=list[IndexOut])
def list_indexes(table_id: uuid.UUID, db: DbSession, user: CurrentUser) -> list[IndexAsset]:
    return db.query(IndexAsset).filter(IndexAsset.table_id == table_id).all()

@router.get("/tables/{table_id}/constraints", response_model=list[ConstraintOut])
def list_constraints(
    table_id: uuid.UUID, db: DbSession, user: CurrentUser
) -> list[ConstraintAsset]:
    return db.query(ConstraintAsset).filter(ConstraintAsset.table_id == table_id).all()

@router.get("/columns/{column_id}", response_model=ColumnOut)
def get_column(column_id: uuid.UUID, db: DbSession, user: CurrentUser) -> ColumnAsset:
    col = db.get(ColumnAsset, column_id)
    if not col:
        raise NotFoundError("Column not found")
    return col

@router.post("/columns/{column_id}/sensitivity", response_model=ColumnOut)
def confirm_sensitivity(
    column_id: uuid.UUID, payload: SensitivityConfirm, db: DbSession, user: CurrentUser
) -> ColumnAsset:
    col = db.get(ColumnAsset, column_id)
    if not col:
        raise NotFoundError("Column not found")
    col.sensitivity_confirmed = payload.confirmed
    if payload.confirmed:
        col.is_sensitive = True
        if payload.sensitivity_type:
            col.sensitivity_type = payload.sensitivity_type
    else:
        col.is_sensitive = False
        col.sensitivity_type = None
    db.commit()
    db.refresh(col)
    return col

@router.get("/search", response_model=Page[SearchResult])
def search_metadata(
    db: DbSession,
    user: CurrentUser,
    pagination: Pagination,
    q: str = Query(min_length=1),
    asset_type: str | None = None,
    sensitive_only: bool = False,
) -> Page[SearchResult]:
    results: list[SearchResult] = []
    like = f"%{q}%"

    if asset_type in (None, "TABLE", "VIEW"):
        tq = db.query(TableAsset).filter(
            or_(TableAsset.name.ilike(like), TableAsset.description.ilike(like))
        )
        if asset_type:
            tq = tq.filter(TableAsset.asset_type == asset_type)
        for t in tq.limit(100).all():
            results.append(
                SearchResult(
                    asset_type=t.asset_type,
                    asset_id=t.id,
                    name=t.name,
                    path=f"{t.schema.name}.{t.name}" if t.schema else t.name,
                    description=t.description,
                )
            )

    if asset_type in (None, "COLUMN"):
        cq = db.query(ColumnAsset).filter(
            or_(ColumnAsset.name.ilike(like), ColumnAsset.description.ilike(like))
        )
        if sensitive_only:
            cq = cq.filter(ColumnAsset.is_sensitive.is_(True))
        for c in cq.limit(100).all():
            results.append(
                SearchResult(
                    asset_type="COLUMN",
                    asset_id=c.id,
                    name=c.name,
                    path=c.source_identifier or c.name,
                    description=c.description,
                    is_sensitive=c.is_sensitive,
                )
            )

    if asset_type in (None, "SCHEMA"):
        for s in db.query(SchemaAsset).filter(SchemaAsset.name.ilike(like)).limit(50).all():
            results.append(
                SearchResult(
                    asset_type="SCHEMA",
                    asset_id=s.id,
                    name=s.name,
                    path=s.name,
                    description=s.description,
                )
            )

    total = len(results)
    start = pagination["offset"]
    end = start + pagination["page_size"]
    return Page(
        items=results[start:end],
        total=total,
        page=pagination["page"],
        page_size=pagination["page_size"],
    )

@router.get("/sensitive", response_model=Page[ColumnOut])
def list_sensitive(db: DbSession, user: CurrentUser, pagination: Pagination) -> Page[ColumnOut]:
    q = db.query(ColumnAsset).filter(ColumnAsset.is_sensitive.is_(True)).order_by(ColumnAsset.name)
    total = q.count()
    items = q.offset(pagination["offset"]).limit(pagination["page_size"]).all()
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )
