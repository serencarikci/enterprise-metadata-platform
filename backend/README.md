# Backend

FastAPI service for metadata discovery, profiling, quality checks, schema comparison, lineage, and exports.

Full stack setup: [../README.md](../README.md).

## Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Required settings (edit `../config/config.env`; copy from `config-temp.env` first):

- `secret_key` (≥ 32 chars)
- `encryption_key`
- `database_url` — e.g. `postgresql+psycopg://metadata:metadata_secret@localhost:5433/metadata_catalog`
- `celery_broker_url`, `celery_result_backend`

Postgres + Redis + samples:

```bash
docker compose up -d metadata-postgres redis sample-postgres sample-mysql
```

## Run

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

celery -A app.tasks.celery_app worker --loglevel=INFO \
  --queues=scans,profiling,quality,exports -c 2
```

```bash
alembic upgrade head
python -m app.db.seed
```

- Docs: http://localhost:8000/docs
- Prefix: `/api/v1`

## Layout

| Area | Path |
|------|------|
| Routes | `app/api/routes/` |
| Connectors | `app/connectors/` |
| Scan pipeline | `app/scanners/` |
| Profiling / quality / lineage / comparison | `app/profiling/`, `app/quality/`, `app/lineage/`, `app/comparison/` |
| Celery | `app/tasks/celery_app.py` |
| Models | `app/models/` |
| Migrations | `migrations/` |

## Tests

```bash
pytest tests/unit -q
ruff check app tests
ruff format app tests
mypy app
```

Or from the repo root: `make test-backend`, `make lint`, `make type-check`.

## Notes

- SQLAlchemy 2.x + Pydantic settings
- Encrypt source credentials; never log or return them
- Long jobs go on Celery queues: `scans`, `profiling`, `quality`, `exports`

## Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /auth/login` | Login |
| `POST /data-sources` | Register a source |
| `POST /data-sources/{id}/scans` | Start scan |
| `GET /metadata/search` | Search |
| `POST /tables/{id}/profiles` | Profile table |
| `POST /quality/rules` | Create rule |
| `POST /comparisons` | Diff two scans |
| `GET /lineage/assets/{type}/{id}` | Lineage |
