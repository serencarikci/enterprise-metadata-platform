
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import (
    AssetType,
    DataSourceStatus,
    ExportStatus,
    GlossaryStatus,
    JobStatus,
    LineageEdgeType,
    RelationshipType,
    ScanType,
    Severity,
    UserRole,
)


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default=UserRole.VIEWER.value)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    data_sources: Mapped[list[DataSource]] = relationship(back_populates="creator")
    audit_logs: Mapped[list[AuditLog]] = relationship(back_populates="user")

class DataSource(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "data_sources"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    database_type: Mapped[str] = mapped_column(String(50), nullable=False)
    host: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(Integer, nullable=False)
    database_name: Mapped[str] = mapped_column(String(255), nullable=False)
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    encrypted_password: Mapped[str] = mapped_column(Text, nullable=False)
    ssl_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    connection_options: Mapped[dict[str, Any] | None] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(
        String(50), default=DataSourceStatus.ACTIVE.value, nullable=False
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )

    creator: Mapped[User | None] = relationship(back_populates="data_sources")
    scans: Mapped[list[MetadataScan]] = relationship(
        back_populates="data_source", cascade="all, delete-orphan"
    )

class MetadataScan(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "metadata_scans"

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False
    )
    scan_type: Mapped[str] = mapped_column(String(50), default=ScanType.FULL.value)
    status: Mapped[str] = mapped_column(String(50), default=JobStatus.PENDING.value, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    discovered_schema_count: Mapped[int] = mapped_column(Integer, default=0)
    discovered_table_count: Mapped[int] = mapped_column(Integer, default=0)
    discovered_column_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text)
    triggered_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    celery_task_id: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    data_source: Mapped[DataSource] = relationship(back_populates="scans")
    catalogs: Mapped[list[Catalog]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )
    schemas: Mapped[list[SchemaAsset]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )

class Catalog(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "catalogs"
    __table_args__ = (UniqueConstraint("metadata_scan_id", "name", name="uq_catalog_scan_name"),)

    metadata_scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    scan: Mapped[MetadataScan] = relationship(back_populates="catalogs")
    schemas: Mapped[list[SchemaAsset]] = relationship(back_populates="catalog")

class SchemaAsset(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "schema_assets"
    __table_args__ = (
        UniqueConstraint("metadata_scan_id", "name", name="uq_schema_scan_name"),
        Index("ix_schema_assets_name", "name"),
    )

    metadata_scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="CASCADE"), nullable=False
    )
    catalog_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("catalogs.id", ondelete="SET NULL")
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    owner_name: Mapped[str | None] = mapped_column(String(255))
    source_identifier: Mapped[str | None] = mapped_column(String(512))

    scan: Mapped[MetadataScan] = relationship(back_populates="schemas")
    catalog: Mapped[Catalog | None] = relationship(back_populates="schemas")
    tables: Mapped[list[TableAsset]] = relationship(
        back_populates="schema", cascade="all, delete-orphan"
    )

class TableAsset(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "table_assets"
    __table_args__ = (
        UniqueConstraint("schema_id", "name", name="uq_table_schema_name"),
        Index("ix_table_assets_name", "name"),
        Index("ix_table_assets_scan", "metadata_scan_id"),
    )

    metadata_scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="CASCADE"), nullable=False
    )
    schema_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schema_assets.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(50), default=AssetType.TABLE.value)
    description: Mapped[str | None] = mapped_column(Text)
    estimated_row_count: Mapped[int | None] = mapped_column(BigInteger)
    source_identifier: Mapped[str | None] = mapped_column(String(512))
    created_at_source: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at_source: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    view_definition: Mapped[str | None] = mapped_column(Text)

    schema: Mapped[SchemaAsset] = relationship(back_populates="tables")
    columns: Mapped[list[ColumnAsset]] = relationship(
        back_populates="table", cascade="all, delete-orphan"
    )
    constraints: Mapped[list[ConstraintAsset]] = relationship(
        back_populates="table", cascade="all, delete-orphan"
    )
    indexes: Mapped[list[IndexAsset]] = relationship(
        back_populates="table", cascade="all, delete-orphan"
    )

class ColumnAsset(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "column_assets"
    __table_args__ = (
        UniqueConstraint("table_id", "name", name="uq_column_table_name"),
        Index("ix_column_assets_name", "name"),
        Index("ix_column_assets_sensitive", "is_sensitive"),
    )

    table_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("table_assets.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    ordinal_position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    native_data_type: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_data_type: Mapped[str] = mapped_column(String(100), nullable=False)
    length: Mapped[int | None] = mapped_column(Integer)
    precision: Mapped[int | None] = mapped_column(Integer)
    scale: Mapped[int | None] = mapped_column(Integer)
    nullable: Mapped[bool] = mapped_column(Boolean, default=True)
    default_value: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    is_primary_key: Mapped[bool] = mapped_column(Boolean, default=False)
    is_foreign_key: Mapped[bool] = mapped_column(Boolean, default=False)
    is_unique: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False)
    sensitivity_type: Mapped[str | None] = mapped_column(String(50))
    sensitivity_confidence: Mapped[float | None] = mapped_column(Float)
    sensitivity_reason: Mapped[str | None] = mapped_column(Text)
    sensitivity_confirmed: Mapped[bool | None] = mapped_column(Boolean)
    source_identifier: Mapped[str | None] = mapped_column(String(512))

    table: Mapped[TableAsset] = relationship(back_populates="columns")

class ConstraintAsset(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "constraint_assets"

    table_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("table_assets.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    constraint_type: Mapped[str] = mapped_column(String(50), nullable=False)
    definition: Mapped[str | None] = mapped_column(Text)
    columns: Mapped[list[str] | None] = mapped_column(JSONB)

    table: Mapped[TableAsset] = relationship(back_populates="constraints")

class IndexAsset(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "index_assets"

    table_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("table_assets.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_unique: Mapped[bool] = mapped_column(Boolean, default=False)
    index_type: Mapped[str | None] = mapped_column(String(100))
    definition: Mapped[str | None] = mapped_column(Text)

    table: Mapped[TableAsset] = relationship(back_populates="indexes")
    index_columns: Mapped[list[IndexColumn]] = relationship(
        back_populates="index", cascade="all, delete-orphan"
    )

class IndexColumn(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "index_columns"

    index_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("index_assets.id", ondelete="CASCADE"), nullable=False
    )
    column_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("column_assets.id", ondelete="SET NULL")
    )
    column_name: Mapped[str | None] = mapped_column(String(255))
    ordinal_position: Mapped[int] = mapped_column(Integer, default=0)
    sort_direction: Mapped[str] = mapped_column(String(10), default="ASC")

    index: Mapped[IndexAsset] = relationship(back_populates="index_columns")

class RelationshipAsset(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "relationship_assets"
    __table_args__ = (Index("ix_relationship_scan", "metadata_scan_id"),)

    metadata_scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str | None] = mapped_column(String(255))
    source_table_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("table_assets.id", ondelete="CASCADE"), nullable=False
    )
    target_table_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("table_assets.id", ondelete="CASCADE"), nullable=False
    )
    source_column_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("column_assets.id", ondelete="SET NULL")
    )
    target_column_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("column_assets.id", ondelete="SET NULL")
    )
    relationship_type: Mapped[str] = mapped_column(
        String(50), default=RelationshipType.FOREIGN_KEY.value
    )
    foreign_key_name: Mapped[str | None] = mapped_column(String(255))

class ProfileExecution(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "profile_executions"

    metadata_scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="CASCADE"), nullable=False
    )
    table_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("table_assets.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(50), default=JobStatus.PENDING.value)
    sample_size: Mapped[int] = mapped_column(Integer, default=10000)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    error_message: Mapped[str | None] = mapped_column(Text)
    celery_task_id: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    column_profiles: Mapped[list[ColumnProfile]] = relationship(
        back_populates="execution", cascade="all, delete-orphan"
    )

class ColumnProfile(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "column_profiles"

    profile_execution_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("profile_executions.id", ondelete="CASCADE"), nullable=False
    )
    column_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("column_assets.id", ondelete="CASCADE"), nullable=False
    )
    total_count: Mapped[int] = mapped_column(Integer, default=0)
    null_count: Mapped[int] = mapped_column(Integer, default=0)
    null_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    distinct_count: Mapped[int] = mapped_column(Integer, default=0)
    uniqueness_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    minimum_value: Mapped[str | None] = mapped_column(Text)
    maximum_value: Mapped[str | None] = mapped_column(Text)
    mean_value: Mapped[float | None] = mapped_column(Float)
    median_value: Mapped[float | None] = mapped_column(Float)
    standard_deviation: Mapped[float | None] = mapped_column(Float)
    minimum_length: Mapped[int | None] = mapped_column(Integer)
    maximum_length: Mapped[int | None] = mapped_column(Integer)
    average_length: Mapped[float | None] = mapped_column(Float)
    zero_count: Mapped[int | None] = mapped_column(Integer)
    negative_count: Mapped[int | None] = mapped_column(Integer)
    empty_string_count: Mapped[int | None] = mapped_column(Integer)
    true_count: Mapped[int | None] = mapped_column(Integer)
    false_count: Mapped[int | None] = mapped_column(Integer)
    most_frequent_values: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB)
    detected_data_category: Mapped[str | None] = mapped_column(String(100))
    extra_metrics: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    execution: Mapped[ProfileExecution] = relationship(back_populates="column_profiles")

class DataQualityRule(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "data_quality_rules"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    rule_type: Mapped[str] = mapped_column(String(50), nullable=False)
    table_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("table_assets.id", ondelete="CASCADE")
    )
    column_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("column_assets.id", ondelete="CASCADE")
    )
    data_source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="CASCADE")
    )
    configuration: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    severity: Mapped[str] = mapped_column(String(50), default=Severity.WARNING.value)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class DataQualityExecution(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "data_quality_executions"

    rule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_quality_rules.id", ondelete="CASCADE"), nullable=False
    )
    metadata_scan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(50), default=JobStatus.PENDING.value)
    evaluated_row_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_row_count: Mapped[int] = mapped_column(Integer, default=0)
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    execution_details: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)
    celery_task_id: Mapped[str | None] = mapped_column(String(255))
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

class LineageNode(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "lineage_nodes"
    __table_args__ = (
        UniqueConstraint(
            "metadata_scan_id",
            "asset_type",
            "asset_reference_id",
            name="uq_lineage_node",
        ),
    )

    metadata_scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="CASCADE"), nullable=False
    )
    asset_type: Mapped[str] = mapped_column(String(50), nullable=False)
    asset_reference_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    display_name: Mapped[str] = mapped_column(String(512), nullable=False)

class LineageEdge(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "lineage_edges"

    metadata_scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="CASCADE"), nullable=False
    )
    source_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lineage_nodes.id", ondelete="CASCADE"), nullable=False
    )
    target_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lineage_nodes.id", ondelete="CASCADE"), nullable=False
    )
    lineage_type: Mapped[str] = mapped_column(String(50), default=LineageEdgeType.REFERENCES.value)
    transformation_expression: Mapped[str | None] = mapped_column(Text)
    confidence_score: Mapped[float] = mapped_column(Float, default=1.0)

class SchemaComparison(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "schema_comparisons"

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False
    )
    source_scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="CASCADE"), nullable=False
    )
    target_scan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(50), default=JobStatus.COMPLETED.value)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    changes: Mapped[list[SchemaChange]] = relationship(
        back_populates="comparison", cascade="all, delete-orphan"
    )

class SchemaChange(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "schema_changes"

    comparison_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schema_comparisons.id", ondelete="CASCADE"), nullable=False
    )
    change_type: Mapped[str] = mapped_column(String(100), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(50), nullable=False)
    asset_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    previous_value: Mapped[str | None] = mapped_column(Text)
    current_value: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(50), default=Severity.INFO.value)

    comparison: Mapped[SchemaComparison] = relationship(back_populates="changes")

class Tag(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "tags"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    tag_type: Mapped[str] = mapped_column(String(50), default="GENERAL")

class AssetTag(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "asset_tags"
    __table_args__ = (UniqueConstraint("tag_id", "asset_type", "asset_id", name="uq_asset_tag"),)

    tag_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), nullable=False
    )
    asset_type: Mapped[str] = mapped_column(String(50), nullable=False)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

class BusinessGlossaryTerm(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "business_glossary_terms"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    owner: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50), default=GlossaryStatus.DRAFT.value)

class GlossaryAssetMapping(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "glossary_asset_mappings"
    __table_args__ = (
        UniqueConstraint("glossary_term_id", "asset_type", "asset_id", name="uq_glossary_asset"),
    )

    glossary_term_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("business_glossary_terms.id", ondelete="CASCADE"),
        nullable=False,
    )
    asset_type: Mapped[str] = mapped_column(String(50), nullable=False)
    asset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)

class AuditLog(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_created", "created_at"),)

    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(100))
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped[User | None] = relationship(back_populates="audit_logs")

class ExportJob(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "export_jobs"

    format: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default=ExportStatus.PENDING.value)
    scan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("metadata_scans.id", ondelete="SET NULL")
    )
    data_source_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("data_sources.id", ondelete="SET NULL")
    )
    file_path: Mapped[str | None] = mapped_column(String(1024))
    file_name: Mapped[str | None] = mapped_column(String(512))
    error_message: Mapped[str | None] = mapped_column(Text)
    celery_task_id: Mapped[str | None] = mapped_column(String(255))
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
