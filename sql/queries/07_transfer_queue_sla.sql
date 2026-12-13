-- Transfer queue health: how often a warm transfer is actually answered and
-- how long the caller waits first. percentile_cont gives a real p50/p95
-- instead of an average that one bad call can hide.
SELECT t.department,
       count(*)                                        AS transfers,
       count(*) FILTER (WHERE t.answered_at IS NOT NULL) AS answered,
       round(100.0 * count(*) FILTER (WHERE t.answered_at IS NOT NULL) / count(*), 1) AS answer_rate_pct,
       round(percentile_cont(0.5) WITHIN GROUP (
             ORDER BY extract(epoch FROM t.answered_at - t.requested_at))::numeric, 1) AS p50_wait_seconds,
       round(percentile_cont(0.95) WITHIN GROUP (
             ORDER BY extract(epoch FROM t.answered_at - t.requested_at))::numeric, 1) AS p95_wait_seconds,
       count(*) FILTER (WHERE t.abandoned)             AS abandoned
FROM transfers t
GROUP BY t.department
ORDER BY transfers DESC;
