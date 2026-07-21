# Architecture

Processes:

- FastAPI API
- Celery worker
- Angular SPA (Nginx)
- PostgreSQL metadata store
- Redis broker
- Sample PostgreSQL and MySQL sources

```mermaid
flowchart LR
  User[User Browser] --> FE[Angular + Nginx]
  FE --> API[FastAPI]
  API --> PG[(Metadata PostgreSQL)]
  API --> Redis[(Redis)]
  Worker[Celery Worker] --> Redis
  Worker --> PG
  Worker --> SamplePG[(Sample PostgreSQL)]
  Worker --> SampleMySQL[(Sample MySQL)]
```

## Layers

1. API — routers, auth, validation
2. Domain — scanners, profiling, quality, lineage, comparison
3. Connectors — per-engine metadata extraction
4. Persistence — SQLAlchemy models
5. Tasks — Celery jobs

## Scan flow

```mermaid
sequenceDiagram
  participant UI as Angular
  participant API as FastAPI
  participant Q as Redis/Celery
  participant W as Worker
  participant SRC as Source DB
  participant MD as Metadata PG

  UI->>API: POST /data-sources/{id}/scans
  API->>MD: create MetadataScan PENDING
  API->>Q: enqueue run_scan_task
  API-->>UI: 202 scan id
  Q->>W: deliver task
  W->>MD: status RUNNING
  W->>SRC: discover schemas/tables/columns/keys
  W->>MD: persist snapshot + lineage
  W->>MD: status COMPLETED
  UI->>API: GET /scans/{id}/status
```

## Snapshots

Completed scans are not mutated. Comparison diffs two snapshots.

## Security

- Source passwords encrypted at rest (`ENCRYPTION_KEY` / Fernet)
- Passwords not returned by the API
- Logs redact secrets
- Celery tasks receive UUIDs only
