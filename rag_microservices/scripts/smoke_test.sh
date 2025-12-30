#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT_DIR"

check_service() {
  local name=$1
  shift || true
  echo "[smoke] Checking $name..."
  if ! docker compose "${@}" >/tmp/smoke_${name}.log 2>&1; then
    cat /tmp/smoke_${name}.log
    echo "[smoke] $name failed"
    exit 1
  fi
}

echo "[smoke] Verificando health de APIs"
check_service "curation_api_health" exec curation_api python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8000/health').read().decode('utf-8'))"
check_service "query_api_health" exec query_api python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8100/health').read().decode('utf-8'))"

printf '\n[smoke] Ejecutando consulta de verificación...\n'
docker compose run --rm worker python scripts/rag_query.py \
  --question "¿Cuáles son las principales conclusiones del informe 'Jobs of Tomorrow'?" \
  --chunk-top-k 5 --disable-rerank | tee /tmp/smoke_query.log

echo "[smoke] OK"
