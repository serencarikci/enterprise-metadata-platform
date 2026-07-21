# Enterprise Metadata Platform

Metadata catalog, lineage, profiling, and data quality for relational databases.

Stack: FastAPI + Celery + Redis + PostgreSQL (metadata store) + Angular. Sample Postgres and MySQL databases are included for local demos.

## Docs

- [backend/README.md](backend/README.md) — API, migrations, Celery, local Python
- [frontend/README.md](frontend/README.md) — Angular app, proxy, build
- [docs/architecture.md](docs/architecture.md) — system overview
- [docs/data-model.md](docs/data-model.md) — metadata schema
- [docs/metadata-discovery.md](docs/metadata-discovery.md) — scan pipeline

## Features

- Connect PostgreSQL / MySQL (Oracle and SQL Server connectors included)
- Background metadata scans (Celery + Redis)
- Schema comparison between scans (INFO / WARNING / BREAKING)
- Profiling and quality rules
- Sensitive column detection
- Lineage (FK, views, manual links)
- Data dictionary export (CSV, XLSX, JSON, Markdown)
- JWT roles: ADMIN, DATA_ENGINEER, DATA_STEWARD, VIEWER

## Architecture

```mermaid
flowchart LR
  Browser --> Nginx[Angular + Nginx]
  Nginx --> API[FastAPI]
  API --> MD[(Metadata PostgreSQL)]
  API --> Redis
  Worker[Celery Worker] --> Redis
  Worker --> MD
  Worker --> SamplePG[(sample-postgres)]
  Worker --> SampleMySQL[(sample-mysql)]
```

## Quick start

```bash
cp config/config-temp.env config/config.env
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:8088 |
| Swagger | http://localhost:8000/docs |
| API | http://localhost:8000/api/v1 |
| Health | http://localhost:8000/api/v1/health |

### Local login

| User | Password | Role |
|------|----------|------|
| `admin@example.com` | `Admin123!` | ADMIN |

### Sample databases (Docker network)

| Name | Type | Host | Port | Database | User | Password |
|------|------|------|------|----------|------|----------|
| Transit / payments | PostgreSQL | `sample-postgres` | `5432` | `transit_payments` | `transit` | `transit_secret` |
| E-commerce | MySQL | `sample-mysql` | `3306` | `ecommerce` | `shop` | `shop_secret` |

From the host: Postgres `localhost:5434`, MySQL `localhost:3307`.

## Demo

1. Log in as admin
2. Add the sample PostgreSQL source → test connection → start a scan
3. Browse catalog, ER diagram, lineage, profiling, quality, comparison, export

## Screenshots

UI at http://localhost:8088. Images live in [`docs/screenshots/`](docs/screenshots/).

### Login

![Login page](docs/screenshots/01-login.png)

### Dashboard

![Dashboard with counts and charts](docs/screenshots/02-dashboard.png)

### Data sources

![Data sources list](docs/screenshots/03-data-sources.png)

#### New data source

![Create data source form](docs/screenshots/03b-data-source-new.png)

#### Data source detail

![Data source detail with recent scans](docs/screenshots/03c-data-source-detail.png)

#### Edit data source

![Edit data source form](docs/screenshots/03d-data-source-edit.png)

### Scans

![Scan history](docs/screenshots/04-scans.png)

### Metadata catalog

![Metadata catalog with tables and views](docs/screenshots/05-metadata-catalog.png)

### Schema browser

![Schema browser](docs/screenshots/05b-schema-browser.png)

### Search

![Metadata search](docs/screenshots/06-search.png)

### Table detail

![Table detail for public.passengers](docs/screenshots/11-table-detail.png)

### Column detail

![Column detail](docs/screenshots/11b-column-detail.png)

### ER diagram

![ER diagram from foreign keys](docs/screenshots/07-er-diagram.png)

### Lineage

![Data lineage graph](docs/screenshots/08-lineage.png)

### Profiling

![Profiling page](docs/screenshots/13-profiling.png)

### Data quality

![Quality dashboard](docs/screenshots/09-quality.png)

### Quality rules

![Quality rules list](docs/screenshots/09b-quality-rules.png)

### Sensitive data

![Sensitive columns list](docs/screenshots/10-sensitive-data.png)

### Schema comparison

![Schema comparison page](docs/screenshots/12-comparisons.png)

### Tags

![Tags page](docs/screenshots/14-tags.png)

### Glossary

![Business glossary](docs/screenshots/15-glossary.png)

### Exports

![Data dictionary export](docs/screenshots/16-exports.png)

### Audit logs

![Audit logs](docs/screenshots/17-audit-logs.png)

### Users

![Users administration](docs/screenshots/18-users.png)

### System status

![System status](docs/screenshots/19-system-status.png)

## Project layout

```
enterprise-metadata-platform/
├── backend/
├── frontend/
├── config/
├── sample-databases/
├── docs/
├── scripts/
├── docker-compose.yml
└── Makefile
```

## Development

```bash
cp config/config-temp.env config/config.env
docker compose up --build
```

Backend only: `cd backend && pip install -e ".[dev]"` — see [backend/README.md](backend/README.md).  
Frontend only: `cd frontend && npm install && npm start` — see [frontend/README.md](frontend/README.md).

```bash
make test-backend
make test-frontend
make lint
make type-check
```

## Security

- Source passwords encrypted with `ENCRYPTION_KEY`; never returned by the API
- Logs redact secrets; Celery tasks receive IDs only
- CUSTOM_SQL quality rules are SELECT-only

## Known limits

- Oracle / SQL Server connectors are not wired into Docker Compose
- MySQL view lineage is basic (no full SQL parser)
- INCREMENTAL scans currently take a full snapshot
- Profiling samples rows (default 10,000)

## License

MIT — [LICENSE](LICENSE)
