from __future__ import annotations

from app.comparison.engine import (
    classify_length_change,
    classify_nullability_change,
    compare_snapshots,
)
from app.models.enums import ChangeType, Severity


def test_column_added_and_removed() -> None:
    source = {
        "schemas": {"public": {}},
        "tables": {"public.t": {"asset_type": "TABLE"}},
        "columns": {
            "public.t.id": {
                "native_data_type": "int",
                "nullable": False,
                "is_primary_key": True,
                "is_foreign_key": False,
            },
            "public.t.old_col": {
                "native_data_type": "text",
                "nullable": True,
                "is_primary_key": False,
                "is_foreign_key": False,
            },
        },
        "indexes": {},
        "constraints": {},
        "relationships": {},
    }
    target = {
        "schemas": {"public": {}},
        "tables": {"public.t": {"asset_type": "TABLE"}},
        "columns": {
            "public.t.id": {
                "native_data_type": "int",
                "nullable": False,
                "is_primary_key": True,
                "is_foreign_key": False,
            },
            "public.t.new_col": {
                "native_data_type": "text",
                "nullable": True,
                "is_primary_key": False,
                "is_foreign_key": False,
            },
        },
        "indexes": {},
        "constraints": {},
        "relationships": {},
    }
    changes = compare_snapshots(source, target)
    types = {c.change_type for c in changes}
    assert ChangeType.COLUMN_ADDED.value in types
    assert ChangeType.COLUMN_REMOVED.value in types
    removed = next(c for c in changes if c.change_type == ChangeType.COLUMN_REMOVED.value)
    assert removed.severity == Severity.BREAKING.value

def test_type_change_is_breaking() -> None:
    source = {
        "schemas": {"public": {}},
        "tables": {"public.t": {"asset_type": "TABLE"}},
        "columns": {
            "public.t.c": {
                "native_data_type": "varchar(100)",
                "length": 100,
                "nullable": True,
                "is_primary_key": False,
                "is_foreign_key": False,
            }
        },
        "indexes": {},
        "constraints": {},
        "relationships": {},
    }
    target = {
        "schemas": {"public": {}},
        "tables": {"public.t": {"asset_type": "TABLE"}},
        "columns": {
            "public.t.c": {
                "native_data_type": "integer",
                "length": None,
                "nullable": True,
                "is_primary_key": False,
                "is_foreign_key": False,
            }
        },
        "indexes": {},
        "constraints": {},
        "relationships": {},
    }
    changes = compare_snapshots(source, target)
    assert any(c.change_type == ChangeType.COLUMN_TYPE_CHANGED.value for c in changes)
    assert any(c.severity == Severity.BREAKING.value for c in changes)

def test_length_shrink_breaking() -> None:
    assert classify_length_change(100, 50) == Severity.BREAKING.value
    assert classify_length_change(50, 100) == Severity.INFO.value

def test_nullability_tighten_breaking() -> None:
    assert classify_nullability_change(True, False) == Severity.BREAKING.value
    assert classify_nullability_change(False, True) == Severity.INFO.value
