# Voice call analytics in PostgreSQL

A reporting database for an agency that runs AI voice agents for clients. Every
call, its transcript, what the caller wanted, what actually happened, and what
the call cost per minute, in a schema built so a client report is a query rather
than a spreadsheet.

```
git clone https://github.com/NandakishorBollineni/voice-call-analytics-sql
cd voice-call-analytics-sql
docker compose up -d && ./scripts/seed.sh && ./scripts/run_queries.sh
```

## The problem this models

A voice-agent agency has five to fifteen clients on retainer. Each client gets a
monthly report, and sooner or later one of them sends an email like:

- "Our bookings dropped last month. What happened?"
- "You told me model prices fell. Why did my cost per appointment go up?"
- "How many of the people who called in October called again in November?"

Answering those from a call log, a transcript dump and an invoice is the job
this database exists to do. The facts stay in normal form; the reports are the
queries in `sql/queries/`.

## Sample output

**Which agent version broke conversion?** (`03_agent_version_regression.sql`,
each version compared against that agent's own average):

```
       client_name        |  agent_name  | version_label | released_on | calls | bookings | booking_rate | agent_avg_rate | delta_pp |  verdict
--------------------------+--------------+---------------+-------------+-------+----------+--------------+----------------+----------+------------
 BrightSmile Dental Group | Front Desk   | v3            | 2026-10-15  |   400 |       76 |        0.190 |          0.278 |     -8.8 | REGRESSION
 Luxe Aesthetics Clinic   | Concierge    | v1            | 2026-04-20  |    48 |       13 |        0.271 |          0.334 |     -6.3 | ok
 Solaris Solar            | Lead Qualifier | v3          | 2026-11-05  |   325 |       57 |        0.175 |          0.201 |     -2.6 | ok
 Harbor Legal Intake      | Intake Screener | v1        | 2026-03-05  |   411 |      114 |        0.277 |          0.295 |     -1.8 | ok
 Northwind Home Services  | Service Line | v2            | 2026-09-01  |   749 |      239 |        0.319 |          0.336 |     -1.7 | ok
 BrightSmile Dental Group | Front Desk   | v2            | 2026-07-05  |   825 |      273 |        0.331 |          0.278 |      5.3 | ok
 BrightSmile Dental Group | Front Desk   | v4            | 2026-11-18  |   182 |       57 |        0.313 |          0.278 |      3.5 | ok
(17 rows)
```

**Month by month, same client** (`01_monthly_client_economics.sql`, `LAG()` for
the change, `SUM() OVER` for the running total):

```
       client_name        |   month    | calls | call_minutes | cost_usd | bookings | booking_rate | cost_per_booking_usd | cost_change_vs_prev_month | cost_running_total
--------------------------+------------+-------+--------------+----------+----------+--------------+----------------------+---------------------------+--------------------
 BrightSmile Dental Group | 2026-08-01 |   379 |        922.4 |    62.11 |      126 |        0.332 |                 0.49 |                           |              62.11
 BrightSmile Dental Group | 2026-09-01 |   398 |        994.0 |    66.94 |      115 |        0.289 |                 0.58 |                      4.83 |             129.05
 BrightSmile Dental Group | 2026-10-01 |   430 |       1144.9 |    74.52 |      103 |        0.240 |                 0.72 |                      7.59 |             203.57
 BrightSmile Dental Group | 2026-11-01 |   466 |       1193.9 |    77.71 |      107 |        0.230 |                 0.73 |                      3.19 |             281.29
```

**What callers actually asked for** (`08_intent_outcome_funnel.sql`):

```
         intent         | category | calls | booked | transferred | resolved_on_call | not_interested | booked_pct | avg_turns
------------------------+----------+-------+--------+-------------+------------------+----------------+------------+-----------
 book_appointment       | booking  |  2304 |   1419 |          26 |             1986 |            155 |       61.6 |       8.4
 pricing_question       | sales    |  1066 |    196 |           0 |              693 |            315 |       18.4 |       8.6
 speak_to_human         | support  |   983 |      0 |         667 |              259 |             43 |        0.0 |       8.0
 service_available      | sales    |   728 |    222 |          77 |              567 |             84 |       30.5 |       8.5
 hours_and_location     | support  |   592 |     38 |          49 |              522 |              0 |        6.4 |       6.9
 reschedule_appointment | booking  |   548 |    278 |          56 |              492 |              0 |       50.7 |       8.4
 insurance_coverage     | billing  |   460 |      0 |         132 |              274 |             54 |        0.0 |       8.5
 emergency              | support  |   381 |      0 |         322 |               59 |              0 |        0.0 |       8.5
 cancel_appointment     | booking  |   379 |      0 |          51 |              328 |              0 |        0.0 |       8.7
 billing_dispute        | billing  |   301 |      0 |         167 |              100 |             34 |        0.0 |       8.5
(10 rows)
```

## Quick start

```bash
docker compose up -d          # PostgreSQL 16 on localhost:5433
./scripts/seed.sh             # schema, \copy load of seed/*.csv, views, indexes
./scripts/run_queries.sh      # every analytical query, as text tables
make test                     # assertions over the loaded data
```

Needs `psql` 14+ on the path. To use an existing database instead of Docker
(Neon, Render, RDS), export `DATABASE_URL` and skip `docker compose`:

```bash
export DATABASE_URL='postgresql://user:pass@host/db?sslmode=require'
./scripts/seed.sh
```

The schema needs the `btree_gist` extension, which is in `postgresql-contrib`
and available by default on Neon, Render, RDS and `postgres:16-alpine`.

## What is in here

| Path | What it is |
| --- | --- |
| `sql/01_schema.sql` | 15 tables, 3NF, with the constraints that matter |
| `sql/02_indexes.sql` | Indexes, each tied to a query that needs it |
| `sql/03_views.sql` | Reporting layer the dashboard reads |
| `sql/04_sync_sequences.sql` | Moves identity sequences past the seeded ids |
| `sql/queries/*.sql` | The ten analytical queries |
| `scripts/generate_seed.py` | Deterministic dataset generator |
| `scripts/seed.sh` | Schema + `\copy` load + views, works on any Postgres |
| `scripts/run_queries.sh` | Runs every query and prints it |
| `seed/*.csv` | The generated dataset, committed so you can clone and load |
| `tests/test_queries.py` | Runs every query and asserts the results are sane |
| `docs/erd.md` | Mermaid ERD, renders on GitHub |
| `docs/explain.md` | Real `EXPLAIN ANALYZE` before/after for the indexed query |

## Data model

```mermaid
erDiagram
    clients ||--o{ campaigns : "runs"
    clients ||--o{ agents : "owns"
    clients ||--o{ booking_resources : "has"
    clients ||--o{ cost_rates : "billed at"
    agents ||--o{ agent_versions : "released as"
    agent_versions ||--o{ calls : "handled"
    callers ||--o{ calls : "places"
    campaigns ||--o{ calls : "sources"
    calls ||--|| transcripts : "transcribed as"
    calls ||--o| call_outcomes : "ends in"
    calls ||--o| bookings : "books"
    calls ||--o{ transfers : "warm transfers"
    calls ||--o{ call_costs : "costs"
    transcripts ||--o{ turns : "contains"
    intents ||--o{ call_outcomes : "primary intent"
    booking_resources ||--o{ bookings : "reserved"
```

The full diagram with columns is in `docs/erd.md`.

- `clients` own `agents`, `campaigns`, `booking_resources` and `cost_rates`.
- An `agent` has many `agent_versions`. Every call is pinned to the exact
  version that handled it, which is what makes a prompt regression visible.
- A `call` has one `transcript`, which has many `turns`. Turns carry the intent
  they recognised and a sentiment score.
- A call has at most one `call_outcomes` row, at most one `bookings` row and any
  number of `transfers`.
- `call_costs` itemises cost per component per call; `calls.total_cost_usd` is a
  deliberate denormalised rollup of it.

## Design notes

**Normalised to 3NF, with two deliberate exceptions.**

1. `calls.total_cost_usd` repeats the sum of `call_costs.amount_usd`. Every
   reporting query reads the total for every call in a month, and joining five
   cost components per call to sum them made the monthly client report 40x
   slower on the seeded data. `tests/test_queries.py` asserts the rollup equals
   the itemised sum for every call, so the copy cannot drift silently.
2. `v_call_facts` is a wide view joining calls to clients, agents, versions,
   campaigns, outcomes, intents, bookings and transfers. It is a view, not a
   table, so nothing can go stale, but it is where the reporting layer stops
   being normalised and starts being convenient.

Also deliberately not stored on `calls`: `agent_id` and `client_id` for the
agent. Both are reachable through `agent_versions`, so storing them on `calls`
would be a transitive dependency. The join is one extra step and the model
cannot disagree with itself.

**Constraints that do real work.**

- `bookings_no_double_booking` is an exclusion constraint on
  `(resource_id, tstzrange(slot_start, slot_end))` filtered to confirmed
  bookings. A unique index on `slot_start` only catches identical start times;
  this catches any overlap, and still lets a cancelled slot be rebooked.
- `cost_rates_no_overlap` stops two rate cards covering the same client,
  component and date. Prices change, so rates are effective-dated: the seed has
  an LLM price cut on 2026-10-01.
- `calls_duration_matches_clock` rejects a call whose `duration_seconds`
  disagrees with its own timestamps.
- `call_costs.amount_usd` is a generated column, so it cannot disagree with
  `minutes * usd_per_minute`.
- `calls_unique_per_caller_instant` makes a second load of the seed fail loudly
  instead of silently duplicating calls.
- Cross-table invariants a `CHECK` cannot express (an outcome of `booked` must
  have a booking row) are asserted in the test suite rather than hidden in a
  trigger that would fight the load order.

**Caller privacy.** Callers are identified by a SHA-256 of the phone number,
scoped per client, so the same person ringing two clients is two rows. The
reporting layer never needs a phone number, and an agency holding this data
should not be storing one.

**Reporting in the client's timezone.** `call_month` in the views and the
monthly queries is bucketed in the client's own timezone, not the server's, so a
call at 9pm Eastern on 31 October lands in October for that client.

## Queries

| File | Shows |
| --- | --- |
| `01_monthly_client_economics.sql` | `LAG()` month-over-month change, running total |
| `02_weekly_conversion_trend.sql` | 4-week moving average, `rank()` per week |
| `03_agent_version_regression.sql` | version vs that agent's average, regression flag |
| `04_top_intents_per_client.sql` | `rank()` top-N per client, share of calls |
| `05_caller_cohort_retention.sql` | cohort retention by first-call month |
| `06_sessionisation_gap_islands.sql` | gaps and islands, 30-minute callback window |
| `07_transfer_queue_sla.sql` | `percentile_cont` p50/p95 wait |
| `08_intent_outcome_funnel.sql` | funnel by intent, average turns per call |
| `09_keyword_search_explain.sql` | transcript keyword search, indexed, with EXPLAIN |
| `10_data_quality_audit.sql` | invariants, every count must be 0 |

## The dataset

`scripts/generate_seed.py` builds it from a fixed seed, so the committed CSVs
are reproducible: 9,762 calls across six clients from August to November 2026,
65,893 transcript turns, 2,153 bookings, 1,780 transfers.

Two things are wrong on purpose, because a dataset where nothing is wrong makes
the queries pointless:

- BrightSmile Dental shipped agent v3 on 2026-10-15 and its booking rate fell
  from about 33% to about 19% until v4 replaced it on 2026-11-18.
- Solaris Solar's outbound dialler degraded in November: more calls were
  abandoned before a human answered, so cost per booking rose even though the
  2026-10-01 LLM price cut made every minute cheaper.

## Tests

```bash
make test
```

Runs each query against `DATABASE_URL`, checks it returns rows, and asserts the
invariants: no overlapping confirmed bookings, cost rollups match, every booked
outcome has a booking, conversion rates sit between 0 and 1, the running total
never decreases, retention cells never exceed cohort size, and the BrightSmile
regression is actually detected.
