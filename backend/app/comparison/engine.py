
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.models.enums import ChangeType, Severity


@dataclass
class ChangeRecord:
    change_type: str
    asset_type: str
    asset_path: str
    previous_value: str | None
    current_value: str | None
    severity: str

def _col_key(schema: str, table: str, column: str) -> str:
    return f"{schema}.{table}.{column}"

def classify_nullability_change(was_nullable: bool, is_nullable: bool) -> str:
    if was_nullable and not is_nullable:
        return Severity.BREAKING.value
    if not was_nullable and is_nullable:
        return Severity.INFO.value
    return Severity.INFO.value

def classify_length_change(old: int | None, new: int | None) -> str:
    if old is None or new is None:
        return Severity.WARNING.value
    if new < old:
        return Severity.BREAKING.value
    return Severity.INFO.value

def compare_snapshots(
    source: dict[str, Any],
    target: dict[str, Any],
) -> list[ChangeRecord]:
    changes: list[ChangeRecord] = []

    src_schemas = set(source.get("schemas", {}))
    tgt_schemas = set(target.get("schemas", {}))
    for s in sorted(tgt_schemas - src_schemas):
        changes.append(
            ChangeRecord(ChangeType.SCHEMA_ADDED.value, "SCHEMA", s, None, s, Severity.INFO.value)
        )
    for s in sorted(src_schemas - tgt_schemas):
        changes.append(
            ChangeRecord(
                ChangeType.SCHEMA_REMOVED.value, "SCHEMA", s, s, None, Severity.BREAKING.value
            )
        )

    src_tables = source.get("tables", {})
    tgt_tables = target.get("tables", {})
    for path in sorted(set(tgt_tables) - set(src_tables)):
        asset_type = tgt_tables[path].get("asset_type", "TABLE")
        ctype = (
            ChangeType.VIEW_ADDED.value if asset_type == "VIEW" else ChangeType.TABLE_ADDED.value
        )
        changes.append(ChangeRecord(ctype, asset_type, path, None, path, Severity.INFO.value))
    for path in sorted(set(src_tables) - set(tgt_tables)):
        asset_type = src_tables[path].get("asset_type", "TABLE")
        ctype = (
            ChangeType.VIEW_REMOVED.value
            if asset_type == "VIEW"
            else ChangeType.TABLE_REMOVED.value
        )
        changes.append(ChangeRecord(ctype, asset_type, path, path, None, Severity.BREAKING.value))

    src_cols = source.get("columns", {})
    tgt_cols = target.get("columns", {})
    for path in sorted(set(tgt_cols) - set(src_cols)):
        changes.append(
            ChangeRecord(
                ChangeType.COLUMN_ADDED.value,
                "COLUMN",
                path,
                None,
                _fmt_col(tgt_cols[path]),
                Severity.INFO.value
                if tgt_cols[path].get("nullable", True)
                else Severity.WARNING.value,
            )
        )
    for path in sorted(set(src_cols) - set(tgt_cols)):
        changes.append(
            ChangeRecord(
                ChangeType.COLUMN_REMOVED.value,
                "COLUMN",
                path,
                _fmt_col(src_cols[path]),
                None,
                Severity.BREAKING.value,
            )
        )
    for path in sorted(set(src_cols) & set(tgt_cols)):
        a, b = src_cols[path], tgt_cols[path]
        if a.get("native_data_type") != b.get("native_data_type"):
            changes.append(
                ChangeRecord(
                    ChangeType.COLUMN_TYPE_CHANGED.value,
                    "COLUMN",
                    path,
                    a.get("native_data_type"),
                    b.get("native_data_type"),
                    Severity.BREAKING.value,
                )
            )
        if a.get("length") != b.get("length"):
            changes.append(
                ChangeRecord(
                    ChangeType.COLUMN_LENGTH_CHANGED.value,
                    "COLUMN",
                    path,
                    str(a.get("length")),
                    str(b.get("length")),
                    classify_length_change(a.get("length"), b.get("length")),
                )
            )
        if a.get("precision") != b.get("precision"):
            changes.append(
                ChangeRecord(
                    ChangeType.COLUMN_PRECISION_CHANGED.value,
                    "COLUMN",
                    path,
                    str(a.get("precision")),
                    str(b.get("precision")),
                    Severity.WARNING.value,
                )
            )
        if a.get("scale") != b.get("scale"):
            changes.append(
                ChangeRecord(
                    ChangeType.COLUMN_SCALE_CHANGED.value,
                    "COLUMN",
                    path,
                    str(a.get("scale")),
                    str(b.get("scale")),
                    Severity.WARNING.value,
                )
            )
        if a.get("nullable") != b.get("nullable"):
            changes.append(
                ChangeRecord(
                    ChangeType.COLUMN_NULLABILITY_CHANGED.value,
                    "COLUMN",
                    path,
                    str(a.get("nullable")),
                    str(b.get("nullable")),
                    classify_nullability_change(bool(a.get("nullable")), bool(b.get("nullable"))),
                )
            )
        if a.get("default_value") != b.get("default_value"):
            changes.append(
                ChangeRecord(
                    ChangeType.COLUMN_DEFAULT_CHANGED.value,
                    "COLUMN",
                    path,
                    str(a.get("default_value")),
                    str(b.get("default_value")),
                    Severity.WARNING.value,
                )
            )
        if a.get("is_primary_key") != b.get("is_primary_key"):
            changes.append(
                ChangeRecord(
                    ChangeType.PRIMARY_KEY_CHANGED.value,
                    "COLUMN",
                    path,
                    str(a.get("is_primary_key")),
                    str(b.get("is_primary_key")),
                    Severity.BREAKING.value,
                )
            )
        if a.get("is_foreign_key") != b.get("is_foreign_key"):
            changes.append(
                ChangeRecord(
                    ChangeType.FOREIGN_KEY_CHANGED.value,
                    "COLUMN",
                    path,
                    str(a.get("is_foreign_key")),
                    str(b.get("is_foreign_key")),
                    Severity.BREAKING.value,
                )
            )

    src_idx = source.get("indexes", {})
    tgt_idx = target.get("indexes", {})
    for path in sorted(set(tgt_idx) - set(src_idx)):
        changes.append(
            ChangeRecord(
                ChangeType.INDEX_ADDED.value, "INDEX", path, None, path, Severity.INFO.value
            )
        )
    for path in sorted(set(src_idx) - set(tgt_idx)):
        changes.append(
            ChangeRecord(
                ChangeType.INDEX_REMOVED.value, "INDEX", path, path, None, Severity.WARNING.value
            )
        )

    src_cons = source.get("constraints", {})
    tgt_cons = target.get("constraints", {})
    for path in sorted(set(src_cons) | set(tgt_cons)):
        if path not in src_cons:
            continue
        if path not in tgt_cons:
            changes.append(
                ChangeRecord(
                    ChangeType.CONSTRAINT_CHANGED.value,
                    "CONSTRAINT",
                    path,
                    str(src_cons[path]),
                    None,
                    Severity.BREAKING.value,
                )
            )
        elif src_cons[path] != tgt_cons[path]:
            changes.append(
                ChangeRecord(
                    ChangeType.CONSTRAINT_CHANGED.value,
                    "CONSTRAINT",
                    path,
                    str(src_cons[path]),
                    str(tgt_cons[path]),
                    Severity.WARNING.value,
                )
            )

    src_rel = source.get("relationships", {})
    tgt_rel = target.get("relationships", {})
    for path in sorted(set(src_rel) ^ set(tgt_rel)):
        changes.append(
            ChangeRecord(
                ChangeType.RELATIONSHIP_CHANGED.value,
                "RELATIONSHIP",
                path,
                str(src_rel.get(path)),
                str(tgt_rel.get(path)),
                Severity.BREAKING.value,
            )
        )
    return changes

def _fmt_col(col: dict[str, Any]) -> str:
    return (
        f"{col.get('native_data_type')} nullable={col.get('nullable')} "
        f"pk={col.get('is_primary_key')}"
    )

__all__ = [
    "ChangeRecord",
    "compare_snapshots",
    "classify_length_change",
    "classify_nullability_change",
    "_col_key",
]
