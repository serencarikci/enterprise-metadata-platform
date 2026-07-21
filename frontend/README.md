# Frontend

Angular 19 SPA (standalone components, Material, Cytoscape.js). API base: `/api/v1`.

Full stack setup: [../README.md](../README.md).

## Setup

```bash
cd frontend
npm install
npm start
```

App: http://localhost:4200  
`proxy.conf.json` forwards `/api` to `http://localhost:8000`.

Production-like stack from the repo root:

```bash
docker compose up --build
```

Then open http://localhost:8088.

## Layout

```
src/app/
├── core/          # auth, API client, models
├── features/      # pages
├── layouts/       # shell / sidenav
└── shared/        # shared helpers
```

API URL: `src/environments/environment.ts` → `apiUrl: '/api/v1'`.

## Routes

Protected by `authGuard` (except login). Examples: `/dashboard`, `/data-sources`, `/scans`, `/metadata`, `/tables/:id`, `/er-diagram`, `/lineage`, `/quality`, `/comparisons`, `/exports`.

## Test / build

```bash
npm test -- --watch=false --browsers=ChromeHeadless
npm run build
```

Output: `dist/frontend/browser` (served by Nginx in Docker).

## Docker

- `Dockerfile` — build then Nginx
- `nginx.conf` — SPA fallback, `/api` → `backend:8000`, `/health`
