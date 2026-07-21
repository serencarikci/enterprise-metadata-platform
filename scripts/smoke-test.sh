#!/usr/bin/env bash
set -euo pipefail
BASE="${API_BASE:-http://localhost:8000/api/v1}"
curl -sf "$BASE/health" >/dev/null
TOKEN=$(curl -sf -X POST "$BASE/auth/login" -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"Admin123!"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
curl -sf "$BASE/dashboard" -H "Authorization: Bearer $TOKEN" >/dev/null
echo "smoke ok"
