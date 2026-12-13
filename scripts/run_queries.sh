#!/usr/bin/env bash
# Run every analytical query and print its result as a text table.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${DATABASE_URL:=postgresql://vca:vca@localhost:5433/vca}"
export DATABASE_URL

for f in sql/queries/*.sql; do
    echo
    echo "=== $(basename "$f")"
    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$f"
done
