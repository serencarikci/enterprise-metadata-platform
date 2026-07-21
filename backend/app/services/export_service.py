
from __future__ import annotations

import csv
import json
import uuid
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from sqlalchemy.orm import Session, joinedload

from app.models import ColumnAsset, RelationshipAsset, SchemaAsset, TableAsset
from app.models.enums import ExportFormat


def _rows_for_scan(db: Session, scan_id: uuid.UUID) -> list[dict[str, Any]]:
    tables = (
        db.query(TableAsset)
        .options(joinedload(TableAsset.columns), joinedload(TableAsset.schema))
        .filter(TableAsset.metadata_scan_id == scan_id)
        .all()
    )
    rels = db.query(RelationshipAsset).filter(RelationshipAsset.metadata_scan_id == scan_id).all()
    fk_map: dict[uuid.UUID, RelationshipAsset] = {}
    for r in rels:
        if r.source_column_id:
            fk_map[r.source_column_id] = r

    table_by_id = {t.id: t for t in tables}
    col_by_id: dict[uuid.UUID, ColumnAsset] = {c.id: c for t in tables for c in t.columns}

    rows: list[dict[str, Any]] = []
    for table in tables:
        schema: SchemaAsset = table.schema
        for col in sorted(table.columns, key=lambda c: c.ordinal_position):
            ref_table = ""
            ref_col = ""
            rel = fk_map.get(col.id)
            if rel:
                tgt_table = table_by_id.get(rel.target_table_id)
                tgt_col = col_by_id.get(rel.target_column_id) if rel.target_column_id else None
                ref_table = tgt_table.name if tgt_table else ""
                ref_col = tgt_col.name if tgt_col else ""
            rows.append(
                {
                    "schema": schema.name,
                    "table": table.name,
                    "table_description": table.description or "",
                    "estimated_row_count": table.estimated_row_count,
                    "column_name": col.name,
                    "ordinal_position": col.ordinal_position,
                    "native_data_type": col.native_data_type,
                    "normalized_data_type": col.normalized_data_type,
                    "length": col.length,
                    "precision": col.precision,
                    "scale": col.scale,
                    "nullable": col.nullable,
                    "default_value": col.default_value,
                    "is_primary_key": col.is_primary_key,
                    "is_foreign_key": col.is_foreign_key,
                    "referenced_table": ref_table,
                    "referenced_column": ref_col,
                    "column_description": col.description or "",
                    "sensitivity_category": col.sensitivity_type or "",
                }
            )
    return rows

def generate_data_dictionary(
    db: Session,
    scan_id: uuid.UUID | None,
    fmt: str,
    export_dir: Path,
) -> tuple[Path, str]:
    if scan_id is None:
        raise ValueError("scan_id is required")
    export_dir.mkdir(parents=True, exist_ok=True)
    rows = _rows_for_scan(db, scan_id)
    file_id = uuid.uuid4().hex
    fmt_u = fmt.upper()

    if fmt_u == ExportFormat.CSV.value:
        filename = f"data_dictionary_{file_id}.csv"
        path = export_dir / filename
        if rows:
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)
        else:
            path.write_text("", encoding="utf-8")
        return path, filename

    if fmt_u == ExportFormat.JSON.value:
        filename = f"data_dictionary_{file_id}.json"
        path = export_dir / filename
        path.write_text(json.dumps(rows, indent=2, default=str), encoding="utf-8")
        return path, filename

    if fmt_u == ExportFormat.MARKDOWN.value:
        filename = f"data_dictionary_{file_id}.md"
        path = export_dir / filename
        lines = [
            "# Data Dictionary",
            "",
            "| Schema | Table | Column | Type | Nullable | PK | FK | Sensitive |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for r in rows:
            lines.append(
                f"| {r['schema']} | {r['table']} | {r['column_name']} | "
                f"{r['native_data_type']} | {r['nullable']} | {r['is_primary_key']} | "
                f"{r['is_foreign_key']} | {r['sensitivity_category']} |"
            )
        path.write_text("\n".join(lines), encoding="utf-8")
        return path, filename

    if fmt_u == ExportFormat.XLSX.value:
        filename = f"data_dictionary_{file_id}.xlsx"
        path = export_dir / filename
        wb = Workbook()
        ws = wb.active
        ws.title = "Dictionary"
        if rows:
            headers = list(rows[0].keys())
            ws.append(headers)
            for r in rows:
                ws.append([r.get(h) for h in headers])
        wb.save(path)
        return path, filename

    raise ValueError(f"Unsupported export format: {fmt}")
