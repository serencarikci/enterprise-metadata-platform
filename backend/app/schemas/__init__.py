
from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import DatabaseType, UserRole

T = TypeVar("T")

class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str
    role: UserRole = UserRole.VIEWER

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class UserOut(ORMModel):
    id: UUID
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

class DataSourceCreate(BaseModel):
    name: str
    description: str | None = None
    database_type: DatabaseType
    host: str
    port: int = Field(ge=1, le=65535)
    database_name: str
    username: str
    password: str
    ssl_enabled: bool = False
    connection_options: dict[str, Any] = Field(default_factory=dict)

class DataSourceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    host: str | None = None
    port: int | None = None
    database_name: str | None = None
    username: str | None = None
    password: str | None = None
    ssl_enabled: bool | None = None
    connection_options: dict[str, Any] | None = None
    status: str | None = None

class DataSourceOut(ORMModel):
    id: UUID
    name: str
    description: str | None
    database_type: str
    host: str
    port: int
    database_name: str
    username: str
    ssl_enabled: bool
    status: str
    created_at: datetime
    updated_at: datetime

class ConnectionTestResult(BaseModel):
    success: bool
    database_type: str | None = None
    database: str | None = None
    server_version: str | None = None
    message: str | None = None

class ScanCreate(BaseModel):
    scan_type: str = "FULL"

class ScanOut(ORMModel):
    id: UUID
    data_source_id: UUID
    scan_type: str
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    duration_ms: int | None
    discovered_schema_count: int
    discovered_table_count: int
    discovered_column_count: int
    error_message: str | None
    created_at: datetime

class SchemaOut(ORMModel):
    id: UUID
    metadata_scan_id: UUID
    name: str
    description: str | None
    owner_name: str | None

class TableOut(ORMModel):
    id: UUID
    metadata_scan_id: UUID
    schema_id: UUID
    name: str
    asset_type: str
    description: str | None
    estimated_row_count: int | None
    schema_name: str | None = None

class ColumnOut(ORMModel):
    id: UUID
    table_id: UUID
    name: str
    ordinal_position: int
    native_data_type: str
    normalized_data_type: str
    length: int | None
    precision: int | None
    scale: int | None
    nullable: bool
    default_value: str | None
    description: str | None
    is_primary_key: bool
    is_foreign_key: bool
    is_unique: bool
    is_sensitive: bool
    sensitivity_type: str | None
    sensitivity_confidence: float | None
    sensitivity_reason: str | None
    sensitivity_confirmed: bool | None

class RelationshipOut(ORMModel):
    id: UUID
    name: str | None
    source_table_id: UUID
    target_table_id: UUID
    source_column_id: UUID | None
    target_column_id: UUID | None
    relationship_type: str
    foreign_key_name: str | None

class ProfileCreate(BaseModel):
    sample_size: int = Field(default=10000, ge=1, le=50000)

class ProfileOut(ORMModel):
    id: UUID
    metadata_scan_id: UUID
    table_id: UUID
    status: str
    sample_size: int
    started_at: datetime | None
    completed_at: datetime | None
    duration_ms: int | None
    error_message: str | None

class ColumnProfileOut(ORMModel):
    id: UUID
    column_id: UUID
    total_count: int
    null_count: int
    null_percentage: float
    distinct_count: int
    uniqueness_percentage: float
    minimum_value: str | None
    maximum_value: str | None
    mean_value: float | None
    median_value: float | None
    standard_deviation: float | None
    minimum_length: int | None
    maximum_length: int | None
    average_length: float | None
    most_frequent_values: list[dict[str, Any]] | None
    detected_data_category: str | None

class QualityRuleCreate(BaseModel):
    name: str
    description: str | None = None
    rule_type: str
    table_id: UUID | None = None
    column_id: UUID | None = None
    data_source_id: UUID | None = None
    configuration: dict[str, Any] = Field(default_factory=dict)
    severity: str = "WARNING"
    is_active: bool = True

class QualityRuleOut(ORMModel):
    id: UUID
    name: str
    description: str | None
    rule_type: str
    table_id: UUID | None
    column_id: UUID | None
    data_source_id: UUID | None
    configuration: dict[str, Any]
    severity: str
    is_active: bool

class QualityExecutionOut(ORMModel):
    id: UUID
    rule_id: UUID
    status: str
    evaluated_row_count: int
    failed_row_count: int
    quality_score: float
    execution_details: dict[str, Any] | None
    executed_at: datetime

class ComparisonCreate(BaseModel):
    data_source_id: UUID
    source_scan_id: UUID
    target_scan_id: UUID

class ComparisonOut(ORMModel):
    id: UUID
    data_source_id: UUID
    source_scan_id: UUID
    target_scan_id: UUID
    status: str
    created_at: datetime

class SchemaChangeOut(ORMModel):
    id: UUID
    change_type: str
    asset_type: str
    asset_path: str
    previous_value: str | None
    current_value: str | None
    severity: str

class TagCreate(BaseModel):
    name: str
    description: str | None = None
    tag_type: str = "GENERAL"

class TagOut(ORMModel):
    id: UUID
    name: str
    description: str | None
    tag_type: str

class GlossaryCreate(BaseModel):
    name: str
    definition: str
    owner: str | None = None
    status: str = "DRAFT"

class GlossaryOut(ORMModel):
    id: UUID
    name: str
    definition: str
    owner: str | None
    status: str

class ExportCreate(BaseModel):
    scan_id: UUID
    format: str = "CSV"
    data_source_id: UUID | None = None

class ExportOut(ORMModel):
    id: UUID
    format: str
    status: str
    file_name: str | None
    expires_at: datetime | None
    created_at: datetime

class ManualLineageCreate(BaseModel):
    metadata_scan_id: UUID
    source_asset_type: str
    source_asset_id: UUID
    target_asset_type: str
    target_asset_id: UUID
    lineage_type: str = "MANUAL"
    transformation_expression: str | None = None
    confidence_score: float = 1.0

class SearchResult(BaseModel):
    asset_type: str
    asset_id: UUID
    name: str
    path: str
    description: str | None = None
    data_source_id: UUID | None = None
    is_sensitive: bool | None = None

class DashboardStats(BaseModel):
    data_source_count: int
    latest_completed_scans: int
    failed_scans: int
    discovered_table_count: int
    discovered_column_count: int
    sensitive_column_count: int
    average_quality_score: float
    active_profiling_jobs: int
    assets_by_database_type: dict[str, int]
    scans_over_time: list[dict[str, Any]]
    quality_score_trend: list[dict[str, Any]]
    sensitive_categories: dict[str, int]

class SensitivityConfirm(BaseModel):
    confirmed: bool
    sensitivity_type: str | None = None

    @field_validator("sensitivity_type")
    @classmethod
    def empty_to_none(cls, v: str | None) -> str | None:
        return v or None

class AuditLogOut(ORMModel):
    id: UUID
    user_id: UUID | None
    action: str
    resource_type: str
    resource_id: str | None
    details: dict[str, Any] | None
    created_at: datetime

class IndexOut(ORMModel):
    id: UUID
    name: str
    is_unique: bool
    index_type: str | None
    definition: str | None

class ConstraintOut(ORMModel):
    id: UUID
    name: str
    constraint_type: str
    definition: str | None
