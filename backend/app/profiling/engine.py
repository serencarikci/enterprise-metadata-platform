
from __future__ import annotations

from collections import Counter
from datetime import date, datetime
from typing import Any

import pandas as pd

from app.models.enums import SensitivityType
from app.security.sensitivity import detect_column_sensitivity, mask_value


def profile_dataframe(
    df: pd.DataFrame,
    column_meta: dict[str, dict[str, Any]],
    *,
    mask_sensitive: bool = True,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    total = len(df)
    for col_name, meta in column_meta.items():
        series = df[col_name] if col_name in df.columns else pd.Series(dtype=object)
        null_count = int(series.isna().sum()) if total else 0
        non_null = series.dropna()
        distinct = int(non_null.nunique()) if len(non_null) else 0
        null_pct = (null_count / total * 100.0) if total else 0.0
        uniq_pct = (distinct / total * 100.0) if total else 0.0

        profile: dict[str, Any] = {
            "column_name": col_name,
            "total_count": total,
            "null_count": null_count,
            "null_percentage": round(null_pct, 4),
            "distinct_count": distinct,
            "uniqueness_percentage": round(uniq_pct, 4),
            "minimum_value": None,
            "maximum_value": None,
            "mean_value": None,
            "median_value": None,
            "standard_deviation": None,
            "minimum_length": None,
            "maximum_length": None,
            "average_length": None,
            "zero_count": None,
            "negative_count": None,
            "empty_string_count": None,
            "true_count": None,
            "false_count": None,
            "most_frequent_values": [],
            "detected_data_category": None,
            "extra_metrics": {},
        }

        norm = meta.get("normalized_data_type", "UNKNOWN")
        is_sensitive = bool(meta.get("is_sensitive"))
        sensitivity_type = meta.get("sensitivity_type")

        if len(non_null) == 0:
            results.append(profile)
            continue

        counts = Counter(non_null.astype(str).tolist())
        top = counts.most_common(5)
        freq = []
        for value, cnt in top:
            display = (
                mask_value(value, sensitivity_type)
                if mask_sensitive and is_sensitive
                else (value[:100] if len(value) > 100 else value)
            )
            freq.append({"value": display, "count": cnt})
        profile["most_frequent_values"] = freq

        if norm in {"INTEGER", "BIGINT", "DECIMAL", "FLOAT"}:
            numeric = pd.to_numeric(non_null, errors="coerce").dropna()
            if len(numeric):
                profile["minimum_value"] = str(numeric.min())
                profile["maximum_value"] = str(numeric.max())
                profile["mean_value"] = float(numeric.mean())
                profile["median_value"] = float(numeric.median())
                profile["standard_deviation"] = float(numeric.std()) if len(numeric) > 1 else 0.0
                profile["zero_count"] = int((numeric == 0).sum())
                profile["negative_count"] = int((numeric < 0).sum())
        elif norm == "STRING":
            as_str = non_null.astype(str)
            lengths = as_str.str.len()
            profile["minimum_length"] = int(lengths.min())
            profile["maximum_length"] = int(lengths.max())
            profile["average_length"] = float(lengths.mean())
            profile["empty_string_count"] = int((as_str.str.strip() == "").sum())
            profile["extra_metrics"]["pattern"] = _classify_text_pattern(as_str.head(50).tolist())
        elif norm in {"DATE", "TIMESTAMP"}:
            parsed = pd.to_datetime(non_null, errors="coerce", utc=True)
            valid = parsed.dropna()
            invalid = len(non_null) - len(valid)
            profile["extra_metrics"]["invalid_date_count"] = invalid
            if len(valid):
                profile["minimum_value"] = str(valid.min())
                profile["maximum_value"] = str(valid.max())
                now = pd.Timestamp.now(tz="UTC")
                future = valid[valid > now]
                profile["extra_metrics"]["future_date_count"] = int(len(future))
        elif norm == "BOOLEAN":
            lowered = non_null.astype(str).str.lower()
            profile["true_count"] = int(lowered.isin(["true", "1", "t", "yes"]).sum())
            profile["false_count"] = int(lowered.isin(["false", "0", "f", "no"]).sum())

        if not is_sensitive:
            hit = detect_column_sensitivity(
                col_name,
                sample_values=[str(v) for v in non_null.head(20).tolist()],
            )
            if hit:
                profile["detected_data_category"] = hit.sensitivity_type.value
        else:
            profile["detected_data_category"] = sensitivity_type

        results.append(profile)
    return results

def _classify_text_pattern(values: list[str]) -> str:
    if not values:
        return "empty"
    if all("@" in v for v in values if v):
        return "email-like"
    if all(v.replace("-", "").replace("+", "").isdigit() for v in values if v):
        return "numeric-string"
    if all(len(v) == 36 and v.count("-") == 4 for v in values if v):
        return "uuid-like"
    return "free-text"

def safe_stringify(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (bytes, bytearray, memoryview)):
        return None
    return str(value)

_ = SensitivityType
