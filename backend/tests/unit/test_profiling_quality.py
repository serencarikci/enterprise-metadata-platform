from __future__ import annotations

import pandas as pd
import pytest

from app.core.exceptions import QualityRuleError
from app.profiling.engine import profile_dataframe
from app.quality.engine import evaluate_rule_on_sample, validate_custom_sql


def test_profile_numeric_and_text() -> None:
    df = pd.DataFrame(
        {
            "amount": [1, 2, 3, None, 5],
            "email": ["a@x.com", "b@x.com", "a@x.com", None, "c@x.com"],
        }
    )
    meta = {
        "amount": {"normalized_data_type": "INTEGER", "is_sensitive": False},
        "email": {
            "normalized_data_type": "STRING",
            "is_sensitive": True,
            "sensitivity_type": "EMAIL",
        },
    }
    profiles = {p["column_name"]: p for p in profile_dataframe(df, meta)}
    assert profiles["amount"]["null_count"] == 1
    assert profiles["amount"]["mean_value"] == pytest.approx(2.75)
    assert profiles["email"]["most_frequent_values"]
    assert "***" in profiles["email"]["most_frequent_values"][0]["value"]

def test_not_null_rule() -> None:
    df = pd.DataFrame({"name": ["a", None, "c"]})
    result = evaluate_rule_on_sample("NOT_NULL", {}, df, "name")
    assert result["failed_row_count"] == 1
    assert result["quality_score"] < 100

def test_custom_sql_rejects_destructive() -> None:
    with pytest.raises(QualityRuleError):
        validate_custom_sql("DELETE FROM users")
    with pytest.raises(QualityRuleError):
        validate_custom_sql("UPDATE users SET x=1")
    ok = validate_custom_sql("SELECT count(*) FROM users WHERE email IS NULL")
    assert ok.lower().startswith("select")

def test_normalize_types() -> None:
    from app.connectors.normalize import normalize_data_type

    assert normalize_data_type("varchar") == "STRING"
    assert normalize_data_type("int4") == "INTEGER"
    assert normalize_data_type("timestamptz") == "TIMESTAMP"
