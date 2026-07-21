
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import CurrentUser, DbSession, Pagination, require_roles
from app.connectors.base import ConnectionConfig
from app.connectors.factory import create_connector
from app.core.exceptions import NotFoundError
from app.core.security import decrypt_secret, encrypt_secret
from app.models import AuditLog, DataSource
from app.models.enums import UserRole
from app.schemas import (
    ConnectionTestResult,
    DataSourceCreate,
    DataSourceOut,
    DataSourceUpdate,
    Page,
)

router = APIRouter(prefix="/data-sources", tags=["Data Sources"])

@router.get("", response_model=Page[DataSourceOut])
def list_data_sources(
    db: DbSession, user: CurrentUser, pagination: Pagination
) -> Page[DataSourceOut]:
    q = db.query(DataSource).order_by(DataSource.created_at.desc())
    total = q.count()
    items = q.offset(pagination["offset"]).limit(pagination["page_size"]).all()
    return Page(
        items=items, total=total, page=pagination["page"], page_size=pagination["page_size"]
    )

@router.post("", response_model=DataSourceOut, status_code=201)
def create_data_source(
    payload: DataSourceCreate,
    db: DbSession,
    user: Annotated[object, Depends(require_roles(UserRole.DATA_ENGINEER, UserRole.ADMIN))],
) -> DataSource:

    ds = DataSource(
        name=payload.name,
        description=payload.description,
        database_type=payload.database_type.value,
        host=payload.host,
        port=payload.port,
        database_name=payload.database_name,
        username=payload.username,
        encrypted_password=encrypt_secret(payload.password),
        ssl_enabled=payload.ssl_enabled,
        connection_options=payload.connection_options,
        created_by=user.id,
    )
    db.add(ds)
    db.flush()
    db.add(
        AuditLog(
            user_id=user.id,
            action="CREATE_DATA_SOURCE",
            resource_type="DATA_SOURCE",
            resource_id=str(ds.id),
            details={"name": ds.name},
        )
    )
    db.commit()
    db.refresh(ds)
    return ds

@router.get("/{data_source_id}", response_model=DataSourceOut)
def get_data_source(data_source_id: uuid.UUID, db: DbSession, user: CurrentUser) -> DataSource:
    ds = db.get(DataSource, data_source_id)
    if not ds:
        raise NotFoundError("Data source not found")
    return ds

@router.put("/{data_source_id}", response_model=DataSourceOut)
def update_data_source(
    data_source_id: uuid.UUID,
    payload: DataSourceUpdate,
    db: DbSession,
    user: Annotated[object, Depends(require_roles(UserRole.DATA_ENGINEER, UserRole.ADMIN))],
) -> DataSource:
    ds = db.get(DataSource, data_source_id)
    if not ds:
        raise NotFoundError("Data source not found")
    data = payload.model_dump(exclude_unset=True)
    password = data.pop("password", None)
    for k, v in data.items():
        setattr(ds, k, v)
    if password:
        ds.encrypted_password = encrypt_secret(password)
    db.commit()
    db.refresh(ds)
    return ds

@router.delete("/{data_source_id}", status_code=204)
def delete_data_source(
    data_source_id: uuid.UUID,
    db: DbSession,
    user: Annotated[object, Depends(require_roles(UserRole.DATA_ENGINEER, UserRole.ADMIN))],
) -> None:
    ds = db.get(DataSource, data_source_id)
    if not ds:
        raise NotFoundError("Data source not found")
    db.delete(ds)
    db.commit()

@router.post("/{data_source_id}/test-connection", response_model=ConnectionTestResult)
def test_connection(
    data_source_id: uuid.UUID, db: DbSession, user: CurrentUser
) -> ConnectionTestResult:
    ds = db.get(DataSource, data_source_id)
    if not ds:
        raise NotFoundError("Data source not found")
    try:
        connector = create_connector(
            ds.database_type,
            ConnectionConfig(
                host=ds.host,
                port=ds.port,
                database=ds.database_name,
                username=ds.username,
                password=decrypt_secret(ds.encrypted_password),
                ssl_enabled=ds.ssl_enabled,
                options=ds.connection_options or {},
            ),
        )
        result = connector.test_connection()
        return ConnectionTestResult(**result, message="Connection successful")
    except Exception as exc:
        return ConnectionTestResult(success=False, message=str(exc))
