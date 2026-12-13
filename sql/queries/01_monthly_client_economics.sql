-- Monthly economics per client: volume, cost, bookings, and the two numbers a
-- client actually argues about: booking rate and cost per booking.
-- Window functions: LAG() for month-over-month change, SUM() OVER for the
-- running total of spend on the account.
WITH monthly AS (
    SELECT c.client_id,
           cl.name                                AS client_name,
           date_trunc('month', c.started_at AT TIME ZONE cl.timezone)::date AS month,
           count(*)                               AS calls,
           sum(c.duration_seconds) / 60.0         AS call_minutes,
           sum(c.total_cost_usd)                  AS cost_usd,
           count(*) FILTER (WHERE o.outcome = 'booked') AS bookings
    FROM calls c
    JOIN clients cl           ON cl.client_id = c.client_id
    LEFT JOIN call_outcomes o ON o.call_id = c.call_id
    WHERE c.status = 'completed'
    GROUP BY c.client_id, cl.name, date_trunc('month', c.started_at AT TIME ZONE cl.timezone)
)
SELECT client_name,
       month,
       calls,
       round(call_minutes, 1)                                      AS call_minutes,
       round(cost_usd, 2)                                          AS cost_usd,
       bookings,
       round(bookings::numeric / NULLIF(calls, 0), 3)               AS booking_rate,
       round(cost_usd / NULLIF(bookings, 0), 2)                     AS cost_per_booking_usd,
       round(cost_usd - lag(cost_usd) OVER w, 2)                    AS cost_change_vs_prev_month,
       round(sum(cost_usd) OVER (PARTITION BY client_id ORDER BY month), 2) AS cost_running_total
FROM monthly
WINDOW w AS (PARTITION BY client_id ORDER BY month)
ORDER BY client_id, month;
