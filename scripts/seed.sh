#!/usr/bin/env bash
# Create the schema, load the committed seed CSVs and build the views.
# Works against any Postgres: local docker, Neon, Render, RDS.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${DATABASE_URL:=postgresql://vca:vca@localhost:5433/vca}"
export DATABASE_URL

echo "seeding $DATABASE_URL"
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f sql/01_schema.sql

for table in clients campaigns agents agent_versions callers calls transcripts intents \
             turns booking_resources bookings call_outcomes transfers cost_rates call_costs; do
    printf '  loading %-18s' "$table"
    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q \
        -c "\copy $table FROM 'seed/$table.csv' WITH (FORMAT csv, HEADER true)"
    echo "ok"
done

psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f sql/04_sync_sequences.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f sql/02_indexes.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f sql/03_views.sql
echo "done"
