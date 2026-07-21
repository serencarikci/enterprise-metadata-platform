
from __future__ import annotations

import contextlib
import time
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.connectors.base import ConnectionConfig
from app.connectors.factory import create_connector
from app.connectors.postgresql import PostgreSQLConnector
from app.core.logging import get_logger
from app.core.security import decrypt_secret
from app.models import (
    Catalog,
    ColumnAsset,
    ConstraintAsset,
    DataSource,
    IndexAsset,
    IndexColumn,
    LineageEdge,
    LineageNode,
    MetadataScan,
    RelationshipAsset,
    SchemaAsset,
    TableAsset,
)
from app.models.enums import JobStatus, LineageAssetType, LineageEdgeType
from app.security.sensitivity import detect_column_sensitivity

logger = get_logger(__name__)

def run_metadata_scan(db: Session, scan_id: uuid.UUID) -> None:
    scan = db.get(MetadataScan, scan_id)
    if scan is None:
        logger.error("scan_not_found", scan_id=str(scan_id))
        return

    data_source = db.get(DataSource, scan.data_source_id)
    if data_source is None:
        _fail(db, scan, "Data source not found")
        return

    scan.status = JobStatus.RUNNING.value
    scan.started_at = datetime.now(UTC)
    db.commit()

    started = time.perf_counter()
    password = decrypt_secret(data_source.encrypted_password)
    config = ConnectionConfig(
        host=data_source.host,
        port=data_source.port,
        database=data_source.database_name,
        username=data_source.username,
        password=password,
        ssl_enabled=data_source.ssl_enabled,
        options=data_source.connection_options or {},
    )

    connector = create_connector(data_source.database_type, config)
    try:
        connector.connect()
        catalog = Catalog(
            metadata_scan_id=scan.id,
            name=data_source.database_name,
            description=f"Catalog for {data_source.name}",
        )
        db.add(catalog)
        db.flush()

        schemas = connector.discover_schemas()

        if data_source.database_type == "MYSQL":
            schemas = [s for s in schemas if s.name == data_source.database_name] or schemas

        schema_count = 0
        table_count = 0
        column_count = 0

        table_lookup: dict[tuple[str, str], TableAsset] = {}
        column_lookup: dict[tuple[str, str, str], ColumnAsset] = {}
        node_lookup: dict[tuple[str, uuid.UUID], LineageNode] = {}

        ds_node = LineageNode(
            metadata_scan_id=scan.id,
            asset_type=LineageAssetType.DATA_SOURCE.value,
            asset_reference_id=data_source.id,
            display_name=data_source.name,
        )
        db.add(ds_node)
        db.flush()
        node_lookup[(LineageAssetType.DATA_SOURCE.value, data_source.id)] = ds_node

        for schema_info in schemas:
            schema_asset = SchemaAsset(
                metadata_scan_id=scan.id,
                catalog_id=catalog.id,
                name=schema_info.name,
                description=schema_info.description,
                owner_name=schema_info.owner_name,
                source_identifier=f"{data_source.database_name}.{schema_info.name}",
            )
            db.add(schema_asset)
            db.flush()
            schema_count += 1

            schema_node = LineageNode(
                metadata_scan_id=scan.id,
                asset_type=LineageAssetType.SCHEMA.value,
                asset_reference_id=schema_asset.id,
                display_name=schema_info.name,
            )
            db.add(schema_node)
            db.flush()
            node_lookup[(LineageAssetType.SCHEMA.value, schema_asset.id)] = schema_node
            db.add(
                LineageEdge(
                    metadata_scan_id=scan.id,
                    source_node_id=ds_node.id,
                    target_node_id=schema_node.id,
                    lineage_type=LineageEdgeType.CONTAINS.value,
                    confidence_score=1.0,
                )
            )

            tables = connector.discover_tables(schema_info.name)
            for table_info in tables:
                table_asset = TableAsset(
                    metadata_scan_id=scan.id,
                    schema_id=schema_asset.id,
                    name=table_info.name,
                    asset_type=table_info.asset_type,
                    description=table_info.description,
                    estimated_row_count=table_info.estimated_row_count,
                    source_identifier=f"{schema_info.name}.{table_info.name}",
                    view_definition=table_info.view_definition,
                )
                db.add(table_asset)
                db.flush()
                table_count += 1
                table_lookup[(schema_info.name, table_info.name)] = table_asset

                table_node = LineageNode(
                    metadata_scan_id=scan.id,
                    asset_type=(
                        LineageAssetType.VIEW.value
                        if table_info.asset_type == "VIEW"
                        else LineageAssetType.TABLE.value
                    ),
                    asset_reference_id=table_asset.id,
                    display_name=f"{schema_info.name}.{table_info.name}",
                )
                db.add(table_node)
                db.flush()
                node_lookup[(table_node.asset_type, table_asset.id)] = table_node
                db.add(
                    LineageEdge(
                        metadata_scan_id=scan.id,
                        source_node_id=schema_node.id,
                        target_node_id=table_node.id,
                        lineage_type=LineageEdgeType.CONTAINS.value,
                        confidence_score=1.0,
                    )
                )

                for col in table_info.columns:
                    hit = detect_column_sensitivity(col.name, col.native_data_type)
                    column_asset = ColumnAsset(
                        table_id=table_asset.id,
                        name=col.name,
                        ordinal_position=col.ordinal_position,
                        native_data_type=col.native_data_type,
                        normalized_data_type=col.normalized_data_type,
                        length=col.length,
                        precision=col.precision,
                        scale=col.scale,
                        nullable=col.nullable,
                        default_value=col.default_value,
                        description=col.description,
                        is_primary_key=col.is_primary_key,
                        is_foreign_key=col.is_foreign_key,
                        is_unique=col.is_unique,
                        is_sensitive=hit is not None,
                        sensitivity_type=hit.sensitivity_type.value if hit else None,
                        sensitivity_confidence=hit.confidence if hit else None,
                        sensitivity_reason=hit.reason if hit else None,
                        source_identifier=f"{schema_info.name}.{table_info.name}.{col.name}",
                    )
                    db.add(column_asset)
                    db.flush()
                    column_count += 1
                    column_lookup[(schema_info.name, table_info.name, col.name)] = column_asset

                    col_node = LineageNode(
                        metadata_scan_id=scan.id,
                        asset_type=LineageAssetType.COLUMN.value,
                        asset_reference_id=column_asset.id,
                        display_name=f"{schema_info.name}.{table_info.name}.{col.name}",
                    )
                    db.add(col_node)
                    db.flush()
                    db.add(
                        LineageEdge(
                            metadata_scan_id=scan.id,
                            source_node_id=table_node.id,
                            target_node_id=col_node.id,
                            lineage_type=LineageEdgeType.CONTAINS.value,
                            confidence_score=1.0,
                        )
                    )

            for cons in connector.discover_constraints(schema_info.name):
                table = table_lookup.get((cons.schema_name, cons.table_name))
                if table is None:
                    continue
                db.add(
                    ConstraintAsset(
                        table_id=table.id,
                        name=cons.name,
                        constraint_type=cons.constraint_type,
                        definition=cons.definition,
                        columns=cons.columns,
                    )
                )
                if (
                    cons.constraint_type == "FOREIGN_KEY"
                    and cons.referenced_table
                    and cons.columns
                    and cons.referenced_columns
                ):
                    target = table_lookup.get(
                        (cons.referenced_schema or cons.schema_name, cons.referenced_table)
                    )
                    if target is None:
                        continue
                    src_col = column_lookup.get(
                        (cons.schema_name, cons.table_name, cons.columns[0])
                    )
                    tgt_col = column_lookup.get(
                        (
                            cons.referenced_schema or cons.schema_name,
                            cons.referenced_table,
                            cons.referenced_columns[0],
                        )
                    )
                    rel = RelationshipAsset(
                        metadata_scan_id=scan.id,
                        name=cons.name,
                        source_table_id=table.id,
                        target_table_id=target.id,
                        source_column_id=src_col.id if src_col else None,
                        target_column_id=tgt_col.id if tgt_col else None,
                        relationship_type="FOREIGN_KEY",
                        foreign_key_name=cons.name,
                    )
                    db.add(rel)

                    src_node = node_lookup.get(
                        (
                            LineageAssetType.VIEW.value
                            if table.asset_type == "VIEW"
                            else LineageAssetType.TABLE.value,
                            table.id,
                        )
                    )
                    tgt_node = node_lookup.get(
                        (
                            LineageAssetType.VIEW.value
                            if target.asset_type == "VIEW"
                            else LineageAssetType.TABLE.value,
                            target.id,
                        )
                    )
                    if src_node and tgt_node:
                        db.add(
                            LineageEdge(
                                metadata_scan_id=scan.id,
                                source_node_id=src_node.id,
                                target_node_id=tgt_node.id,
                                lineage_type=LineageEdgeType.REFERENCES.value,
                                confidence_score=1.0,
                                transformation_expression=cons.definition,
                            )
                        )

            for idx in connector.discover_indexes(schema_info.name):
                table = table_lookup.get((idx.schema_name, idx.table_name))
                if table is None:
                    continue
                index_asset = IndexAsset(
                    table_id=table.id,
                    name=idx.name,
                    is_unique=idx.is_unique,
                    index_type=idx.index_type,
                    definition=idx.definition,
                )
                db.add(index_asset)
                db.flush()
                for ord_pos, (col_name, direction) in enumerate(idx.columns):
                    col_asset = column_lookup.get((idx.schema_name, idx.table_name, col_name))
                    db.add(
                        IndexColumn(
                            index_id=index_asset.id,
                            column_id=col_asset.id if col_asset else None,
                            column_name=col_name,
                            ordinal_position=ord_pos,
                            sort_direction=direction,
                        )
                    )

            if isinstance(connector, PostgreSQLConnector):
                for dep in connector.get_view_dependencies(schema_info.name):
                    view = table_lookup.get((dep["view_schema"], dep["view_name"]))
                    ref = table_lookup.get((dep["ref_schema"], dep["ref_name"]))
                    if not view or not ref:
                        continue
                    view_node = node_lookup.get(
                        (LineageAssetType.VIEW.value, view.id)
                    ) or node_lookup.get((LineageAssetType.TABLE.value, view.id))
                    ref_node = node_lookup.get(
                        (LineageAssetType.TABLE.value, ref.id)
                    ) or node_lookup.get((LineageAssetType.VIEW.value, ref.id))
                    if view_node and ref_node:
                        db.add(
                            LineageEdge(
                                metadata_scan_id=scan.id,
                                source_node_id=ref_node.id,
                                target_node_id=view_node.id,
                                lineage_type=LineageEdgeType.DERIVES_FROM.value,
                                confidence_score=0.9,
                            )
                        )

            db.commit()

        duration_ms = int((time.perf_counter() - started) * 1000)
        scan.status = JobStatus.COMPLETED.value
        scan.completed_at = datetime.now(UTC)
        scan.duration_ms = duration_ms
        scan.discovered_schema_count = schema_count
        scan.discovered_table_count = table_count
        scan.discovered_column_count = column_count
        scan.error_message = None
        db.commit()
        logger.info(
            "scan_completed",
            scan_id=str(scan.id),
            schemas=schema_count,
            tables=table_count,
            columns=column_count,
            duration_ms=duration_ms,
        )
    except Exception as exc:
        db.rollback()
        scan = db.get(MetadataScan, scan_id)
        if scan:
            _fail(db, scan, str(exc))
        logger.exception("scan_failed", scan_id=str(scan_id))
    finally:
        with contextlib.suppress(Exception):
            connector.close()

def _fail(db: Session, scan: MetadataScan, message: str) -> None:

    safe = message
    for token in ("password", "PWD=", "pwd="):
        if token.lower() in safe.lower():
            safe = "Connection or metadata query failed (details redacted)"
            break
    scan.status = JobStatus.FAILED.value
    scan.completed_at = datetime.now(UTC)
    scan.error_message = safe[:2000]
    if scan.started_at:
        scan.duration_ms = int(
            (scan.completed_at - scan.started_at.replace(tzinfo=UTC)).total_seconds() * 1000
        )
    db.commit()

def build_snapshot_dict(db: Session, scan_id: uuid.UUID) -> dict[str, Any]:
    schemas = db.query(SchemaAsset).filter(SchemaAsset.metadata_scan_id == scan_id).all()
    tables = db.query(TableAsset).filter(TableAsset.metadata_scan_id == scan_id).all()
    schema_by_id = {s.id: s for s in schemas}

    snap: dict[str, Any] = {
        "schemas": {s.name: {} for s in schemas},
        "tables": {},
        "columns": {},
        "indexes": {},
        "constraints": {},
        "relationships": {},
    }
    for t in tables:
        schema = schema_by_id.get(t.schema_id)
        if not schema:
            continue
        path = f"{schema.name}.{t.name}"
        snap["tables"][path] = {"asset_type": t.asset_type, "description": t.description}
        for c in t.columns:
            snap["columns"][f"{path}.{c.name}"] = {
                "native_data_type": c.native_data_type,
                "length": c.length,
                "precision": c.precision,
                "scale": c.scale,
                "nullable": c.nullable,
                "default_value": c.default_value,
                "is_primary_key": c.is_primary_key,
                "is_foreign_key": c.is_foreign_key,
            }
        for idx in t.indexes:
            snap["indexes"][f"{path}.{idx.name}"] = {
                "is_unique": idx.is_unique,
                "definition": idx.definition,
            }
        for cons in t.constraints:
            snap["constraints"][f"{path}.{cons.name}"] = {
                "type": cons.constraint_type,
                "definition": cons.definition,
            }

    rels = db.query(RelationshipAsset).filter(RelationshipAsset.metadata_scan_id == scan_id).all()
    for r in rels:
        snap["relationships"][r.foreign_key_name or str(r.id)] = {
            "source": str(r.source_table_id),
            "target": str(r.target_table_id),
        }
    return snap
