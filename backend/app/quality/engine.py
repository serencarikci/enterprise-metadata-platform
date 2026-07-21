
from __future__ import annotations

import re
from typing import Any

import pandas as pd

from app.core.exceptions import QualityRuleError
from app.models.enums import QualityRuleType

_FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|GRANT|REVOKE|MERGE|CREATE|REPLACE|CALL|EXEC)\b",
    re.IGNORECASE,
)

def validate_custom_sql(sql: str) -> str:
    cleaned = sql.strip().rstrip(";")
    if not cleaned.lower().startswith("select"):
        raise QualityRuleError("CUSTOM_SQL rules must be SELECT queries")
    if _FORBIDDEN_SQL.search(cleaned):
        raise QualityRuleError("CUSTOM_SQL contains forbidden statements")
    return cleaned

def evaluate_rule_on_sample(
    rule_type: str,
    configuration: dict[str, Any],
    df: pd.DataFrame,
    column_name: str | None = None,
) -> dict[str, Any]:
    total = len(df)
    failed = 0
    details: dict[str, Any] = {"rule_type": rule_type}

    if rule_type == QualityRuleType.ROW_COUNT_MINIMUM.value:
        minimum = int(configuration.get("minimum", 1))
        failed = 0 if total >= minimum else 1
        details["observed"] = total
        details["minimum"] = minimum
        evaluated = 1
        score = 100.0 if failed == 0 else 0.0
        return _result(evaluated, failed, score, details)

    if column_name is None or column_name not in df.columns:
        raise QualityRuleError(f"Column '{column_name}' not found in sample")

    series = df[column_name]
    evaluated = total

    if rule_type == QualityRuleType.NOT_NULL.value:
        failed = int(series.isna().sum())
    elif rule_type == QualityRuleType.UNIQUE.value:
        non_null = series.dropna()
        failed = int(len(non_null) - non_null.nunique())
    elif rule_type == QualityRuleType.ACCEPTED_VALUES.value:
        allowed = set(configuration.get("values", []))
        failed = int((~series.dropna().astype(str).isin(allowed)).sum() + series.isna().sum())
    elif rule_type == QualityRuleType.REGEX.value:
        pattern = re.compile(configuration.get("pattern", ".*"))
        failed = int(
            sum(1 for v in series.dropna().astype(str) if not pattern.search(v))
            + series.isna().sum()
        )
    elif rule_type == QualityRuleType.NUMERIC_RANGE.value:
        numeric = pd.to_numeric(series, errors="coerce")
        minimum = configuration.get("min")
        maximum = configuration.get("max")
        mask = pd.Series([True] * len(numeric))
        if minimum is not None:
            mask &= numeric >= float(minimum)
        if maximum is not None:
            mask &= numeric <= float(maximum)
        failed = int((~mask | numeric.isna()).sum())
    elif rule_type == QualityRuleType.DATE_RANGE.value:
        parsed = pd.to_datetime(series, errors="coerce")
        minimum = configuration.get("min")
        maximum = configuration.get("max")
        mask = pd.Series([True] * len(parsed))
        if minimum:
            mask &= parsed >= pd.to_datetime(minimum)
        if maximum:
            mask &= parsed <= pd.to_datetime(maximum)
        failed = int((~mask | parsed.isna()).sum())
    elif rule_type == QualityRuleType.MAX_LENGTH.value:
        max_len = int(configuration.get("max_length", 255))
        failed = int((series.dropna().astype(str).str.len() > max_len).sum())
    elif rule_type == QualityRuleType.MIN_LENGTH.value:
        min_len = int(configuration.get("min_length", 1))
        failed = int((series.dropna().astype(str).str.len() < min_len).sum() + series.isna().sum())
    elif rule_type == QualityRuleType.REFERENTIAL_INTEGRITY.value:

        valid_keys = set(str(v) for v in configuration.get("valid_keys", []))
        failed = int((~series.dropna().astype(str).isin(valid_keys)).sum())
    elif rule_type == QualityRuleType.CUSTOM_SQL.value:
        raise QualityRuleError("CUSTOM_SQL must be evaluated against the source database")
    else:
        raise QualityRuleError(f"Unsupported rule type: {rule_type}")

    score = ((evaluated - failed) / evaluated * 100.0) if evaluated else 100.0
    details["failed"] = failed
    return _result(evaluated, failed, score, details)

def _result(evaluated: int, failed: int, score: float, details: dict[str, Any]) -> dict[str, Any]:
    return {
        "evaluated_row_count": evaluated,
        "failed_row_count": failed,
        "quality_score": round(max(0.0, min(100.0, score)), 4),
        "pass_percentage": round(max(0.0, min(100.0, score)), 4),
        "execution_details": details,
    }
