
from __future__ import annotations


def normalize_data_type(native: str) -> str:
    t = (native or "").lower().strip()
    if t in {"int", "integer", "int4", "serial", "smallint", "int2", "tinyint", "mediumint"}:
        return "INTEGER"
    if t in {"bigint", "int8", "bigserial"}:
        return "BIGINT"
    if t in {"numeric", "decimal", "number"}:
        return "DECIMAL"
    if t in {"real", "float4", "float", "double", "float8", "double precision"}:
        return "FLOAT"
    if t in {"bool", "boolean", "bit"}:
        return "BOOLEAN"
    if t in {"date"}:
        return "DATE"
    if t.startswith("timestamp") or t in {"datetime", "datetime2", "smalldatetime"}:
        return "TIMESTAMP"
    if t.startswith("time"):
        return "TIME"
    if t in {"uuid", "uniqueidentifier"}:
        return "UUID"
    if t in {"json", "jsonb"}:
        return "JSON"
    if "char" in t or t in {
        "text",
        "clob",
        "longtext",
        "mediumtext",
        "tinytext",
        "nvarchar",
        "nchar",
        "ntext",
    }:
        return "STRING"
    if "binary" in t or "blob" in t or t in {"bytea", "raw", "varbinary", "image"}:
        return "BINARY"
    if t in {"xml"}:
        return "XML"
    return "UNKNOWN"
