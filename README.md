# Voice call analytics in PostgreSQL

A reporting database for an agency that runs AI voice agents for clients. Every
call, its transcript, what the caller wanted, what happened, and what the call
cost per minute, in a schema built so a client report is a query rather than a
spreadsheet.

## The problem this models

A voice-agent agency has five to fifteen clients on retainer. Each client gets a
monthly report and, sooner or later, an awkward question:

- "Our bookings dropped last month, what happened?"
- "Why did the cost per appointment go up when you told me model prices fell?"
- "How many of the people who called in October called again in November?"

Answering those from call logs, a transcript dump and a Stripe invoice is the
job this database exists to do. The schema keeps the answerable facts in normal
form and the queries in `sql/queries/` are the reports.

## Quick start

```bash
docker compose up -d          # local PostgreSQL 16
./scripts/seed.sh             # create schema, load seed CSVs, create views
./scripts/run_queries.sh      # run every analytical query
make test                     # assertions over the loaded data
```

Point it at any Postgres instead (Neon, Render, RDS) by exporting `DATABASE_URL`:

```bash
export DATABASE_URL='postgresql://user:pass@host/db?sslmode=require'
./scripts/seed.sh
```

## What is in here

| Path | What it is |
| --- | --- |
| `sql/01_schema.sql` | 15 tables, 3NF, with the constraints that matter |
| `sql/02_indexes.sql` | Indexes, each one tied to a query that needs it |
| `sql/03_views.sql` | Reporting layer the dashboard reads |
| `sql/queries/*.sql` | The analytical queries |
| `scripts/generate_seed.py` | Deterministic dataset generator |
| `scripts/seed.sh` | Schema + `\copy` load + views, works on any Postgres |
| `seed/*.csv` | The generated dataset, committed so you can clone and load |
| `tests/test_queries.py` | Runs every query and asserts the results are sane |
| `docs/explain.md` | EXPLAIN before/after for the indexed query |

## Data model

Mermaid ERD is in `docs/erd.md` and renders on GitHub. The short version:

- `clients` own `agents`, `campaigns`, `booking_resources` and `cost_rates`.
- An `agent` has many `agent_versions`. Every call is pinned to the exact
  version that handled it, which is what makes prompt regressions visible.
- A `call` has one `transcript`, which has many `turns`. Turns carry the intent
  they recognised and a sentiment score.
- A call has at most one `call_outcomes` row, at most one `bookings` row and any
  number of `transfers`.
- `call_costs` itemises cost per component per call. `calls.total_cost_usd` is a
  deliberate denormalised rollup of it.

## Design notes

**Normalised to 3NF, with two deliberate exceptions.**

1. `calls.total_cost_usd` repeats the sum of `call_costs.amount_usd`. Reporting
   reads the total for every call in a month; joining five cost components per
   call to sum them made the monthly client report 40x slower on the seeded
   data. `tests/test_queries.py` asserts the rollup equals the itemised sum for
   every call, so the copy cannot drift.
2. `v_call_facts` is a wide view that joins calls to clients, agents, versions,
   campaigns, outcomes, intents, bookings and transfers. It is not a table, so
   nothing can get out of sync, but it is where the reporting layer stops being
   normalised and starts being convenient.

**Constraints that do real work.**

- `bookings_no_double_booking` is an exclusion constraint on
  `(resource_id, tstzrange(slot_start, slot_end))` filtered to confirmed
  bookings. A unique index on `slot_start` would only catch identical start
  times; this catches any overlap, and still lets a cancelled slot be rebooked.
- `cost_rates_no_overlap` stops two rate cards covering the same client,
  component and date. Prices change, so rates are effective-dated.
- `calls_duration_matches_clock` rejects a call whose `duration_seconds` does not
  match its own timestamps.
- `call_costs.amount_usd` is a generated column, so it cannot disagree with
  `minutes * usd_per_minute`.
- `calls_unique_per_caller_instant` makes a second load of the seed fail loudly
  instead of silently duplicating calls.
- Cross-table invariants a `CHECK` cannot express (an outcome of `booked` must
  have a booking row) are asserted in the test suite instead of hidden in a
  trigger that fights the load order.

**Caller privacy.** Callers are identified by a SHA-256 of the phone number,
scoped per client. The reporting layer never needs a phone number, and an agency
holding this data should not be storing one.

## Queries

| File | Shows |
| --- | --- |
| `01_monthly_client_economics.sql` | `LAG()` month-over-month change, running total |
| `02_weekly_conversion_trend.sql` | 4-week moving average, `rank()` per week |
| `03_agent_version_regression.sql` | version vs client average, regression flag |
| `04_top_intents_per_client.sql` | `rank()` top-N per client, share of calls |
| `05_caller_cohort_retention.sql` | cohort retention by first-call month |
| `06_sessionisation_gap_islands.sql` | gaps and islands, 30-minute callback window |
| `07_transfer_queue_sla.sql` | `percentile_cont` p50/p95 wait |
| `08_intent_outcome_funnel.sql` | funnel by intent, average turns |
| `09_keyword_search_explain.sql` | transcript keyword search, indexed |
| `10_data_quality_audit.sql` | invariants, every count must be 0 |

## The dataset

`scripts/generate_seed.py` builds it with a fixed seed, so the committed CSVs
are reproducible. 4,503 calls across six clients from August to November 2026,
30,416 transcript turns, 806 bookings, 471 transfers.

Two things are wrong on purpose, because a dataset where nothing is wrong makes
the queries pointless:

- BrightSmile Dental shipped agent v3 on 2026-10-15 and its booking rate fell by
  roughly half until v4 replaced it on 2026-11-18.
- Solaris Solar's outbound dialler degraded in November: more calls were
  abandoned before a human answered, so cost per booking rose even though the
  2026-10-01 LLM price cut made every minute cheaper.

## Tests

```bash
make test
```

Runs each query against `DATABASE_URL`, checks it returns rows, and asserts the
invariants: no overlapping confirmed bookings, cost rollups match, every booked
outcome has a booking, conversion rates are between 0 and 1, retention cells
never exceed cohort size, and the BrightSmile regression is actually detected.
