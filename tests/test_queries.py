#!/usr/bin/env python3
"""Run every analytical query and assert the results are sane.

    python3 tests/test_queries.py

Exit code 0 means every query ran and every invariant held.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parent.parent
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://vca:vca@localhost:5433/vca")

failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "ok  " if condition else "FAIL"
    print(f"  [{status}] {name}" + (f" - {detail}" if detail and not condition else ""))
    if not condition:
        failures.append(name)


def rows(cur, sql: str):
    cur.execute(sql)
    return cur.fetchall()


def main() -> int:
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    cur = conn.cursor()

    print("queries")
    for path in sorted((ROOT / "sql" / "queries").glob("*.sql")):
        sql = path.read_text()
        try:
            cur.execute(sql)
            result = cur.fetchall()
            check(f"{path.name} returns rows", len(result) > 0, f"{len(result)} rows")
        except Exception as exc:  # noqa: BLE001
            check(f"{path.name} runs", False, str(exc).strip().splitlines()[0])

    print("invariants")
    audit = dict(rows(cur, (ROOT / "sql" / "queries" / "10_data_quality_audit.sql").read_text()))
    for name, count in audit.items():
        check(f"no {name}", count == 0, f"{count} offenders")

    (max_rate,) = rows(cur, """
        SELECT max(bookings::numeric / NULLIF(calls, 0))
        FROM v_agent_version_performance""")[0]
    check("booking rate within 0..1", max_rate is None or 0 <= max_rate <= 1, str(max_rate))

    bad_running = rows(cur, """
        WITH monthly AS (
            SELECT client_id, date_trunc('month', started_at) AS m, sum(total_cost_usd) AS c
            FROM calls WHERE status = 'completed' GROUP BY 1, 2
        ), running AS (
            SELECT client_id, m, sum(c) OVER (PARTITION BY client_id ORDER BY m) AS total
            FROM monthly
        )
        SELECT client_id, m FROM (
            SELECT *, lag(total) OVER (PARTITION BY client_id ORDER BY m) AS prev FROM running
        ) x WHERE prev IS NOT NULL AND total < prev""")
    check("running total of cost never decreases", not bad_running, str(bad_running[:3]))

    bad_cohort = rows(cur, """
        WITH first_call AS (
            SELECT caller_id, min(date_trunc('month', started_at))::date AS cohort_month
            FROM calls GROUP BY caller_id
        ), sized AS (SELECT cohort_month, count(*) n FROM first_call GROUP BY 1),
        activity AS (
            SELECT DISTINCT f.cohort_month, c.caller_id, date_trunc('month', c.started_at)::date AS m
            FROM calls c JOIN first_call f USING (caller_id)
        )
        SELECT s.cohort_month FROM sized s
        JOIN activity a USING (cohort_month)
        GROUP BY s.cohort_month, s.n
        HAVING count(DISTINCT a.caller_id) FILTER (WHERE a.m = s.cohort_month) > s.n""")
    check("cohort month_0 never exceeds cohort size", not bad_cohort, str(bad_cohort))

    regression = rows(cur, """
        SELECT client_name, version_label, round(booking_rate, 3)
        FROM v_agent_version_performance
        WHERE client_name = 'BrightSmile Dental Group'
          AND booking_rate < 0.5 * (SELECT max(booking_rate) FROM v_agent_version_performance
                                    WHERE client_name = 'BrightSmile Dental Group')""")
    check("the seeded conversion drop is detectable", len(regression) >= 1, str(regression))

    (n_calls,) = rows(cur, "SELECT count(*) FROM calls")[0]
    check("calls loaded", n_calls > 4000, str(n_calls))

    print()
    if failures:
        print(f"{len(failures)} check(s) failed: {', '.join(failures)}")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
