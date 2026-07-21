# Metadata discovery

Runs as Celery task `run_scan_task` on the `scans` queue.

## Steps

1. Load data source and decrypt credentials in the worker
2. Set scan status to RUNNING
3. Connect via the matching connector (PostgreSQL / MySQL / Oracle / SQL Server)
4. Discover schemas → tables/views → columns → constraints → indexes → FKs
5. Normalize types
6. Flag sensitive columns by name patterns
7. Persist snapshot and lineage nodes/edges
8. Mark COMPLETED or FAILED

## Scan types

- `FULL` — full catalog extract
- `SCHEMA` — same pipeline, schema-scoped
- `INCREMENTAL` — currently same as full (delta not implemented yet)

## Limits

- Oracle and SQL Server are implemented but not started in Docker Compose
- PostgreSQL view lineage uses dependency catalogs; MySQL stores view definitions without a full SQL parser
