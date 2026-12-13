DATABASE_URL ?= postgresql://vca:vca@localhost:5433/vca
export DATABASE_URL

.PHONY: up down schema seed queries test psql reset

up:
	docker compose up -d

down:
	docker compose down

schema:
	psql "$(DATABASE_URL)" -v ON_ERROR_STOP=1 -f sql/01_schema.sql
	psql "$(DATABASE_URL)" -v ON_ERROR_STOP=1 -f sql/02_indexes.sql

seed:
	./scripts/seed.sh

queries:
	./scripts/run_queries.sh

test:
	python3 tests/test_queries.py

psql:
	psql "$(DATABASE_URL)"

reset: down up seed
