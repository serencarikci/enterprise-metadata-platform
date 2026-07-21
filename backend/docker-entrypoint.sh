#!/bin/bash
set -euo pipefail

echo "Waiting for PostgreSQL..."
python - <<'PY'
import os, time, sys
import psycopg

url = os.environ.get("DATABASE_URL", "")
dsn = url.replace("postgresql+psycopg://", "postgresql://")
for i in range(60):
    try:
        with psycopg.connect(dsn, connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        print("PostgreSQL is ready")
        sys.exit(0)
    except Exception as e:
        print(f"Waiting ({i+1}/60): {e}")
        time.sleep(2)
print("PostgreSQL not ready", file=sys.stderr)
sys.exit(1)
PY

echo "Running migrations..."
alembic upgrade head

echo "Seeding database..."
python -m app.db.seed

echo "Starting: $*"
exec "$@"
