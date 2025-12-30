#!/bin/bash
# Apply LLM telemetry migration - Run as: bash scripts/apply_llm_telemetry_migration.sh

cd "$(dirname "$0")/.."

echo "===== Applying LLM Telemetry Migration (002) ====="
docker compose exec -T postgres psql -U ragadmin -d ragdb -f /docker-entrypoint-initdb.d/migrations/002_add_llm_telemetry.sql

if [ $? -eq 0 ]; then
    echo "✓ Migration applied successfully"
    
    echo ""
    echo "===== Verifying table creation ====="
    docker compose exec -T postgres psql -U ragadmin -d ragdb -c "\d llm_usage_logs"
    
    echo ""
    echo "===== Checking indexes ====="
    docker compose exec -T postgres psql -U ragadmin -d ragdb -c "\di llm_usage_logs*"
else
    echo "✗ Migration failed"
    exit 1
fi
