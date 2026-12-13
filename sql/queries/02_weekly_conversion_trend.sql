-- Weekly booking rate per client with a 4-week moving average and a rank
-- against the other clients that week. The moving average is what makes the
-- BrightSmile regression visible before the monthly report catches it.
WITH weekly AS (
    SELECT cl.name                                 AS client_name,
           date_trunc('week', c.started_at AT TIME ZONE cl.timezone)::date AS week_start,
           count(*)                                AS calls,
           count(*) FILTER (WHERE o.outcome = 'booked') AS bookings
    FROM calls c
    JOIN clients cl           ON cl.client_id = c.client_id
    LEFT JOIN call_outcomes o ON o.call_id = c.call_id
    WHERE c.status = 'completed'
      AND c.started_at >= '2026-09-01'
    GROUP BY cl.name, date_trunc('week', c.started_at AT TIME ZONE cl.timezone)
), scored AS (
    SELECT client_name,
           week_start,
           calls,
           bookings,
           bookings::numeric / NULLIF(calls, 0) AS booking_rate
    FROM weekly
)
SELECT client_name,
       week_start,
       calls,
       bookings,
       round(booking_rate, 3) AS booking_rate,
       round(avg(booking_rate) OVER (PARTITION BY client_name ORDER BY week_start
                                     ROWS BETWEEN 3 PRECEDING AND CURRENT ROW), 3) AS rate_4wk_avg,
       rank() OVER (PARTITION BY week_start ORDER BY booking_rate DESC) AS rank_in_week
FROM scored
ORDER BY week_start DESC, rank_in_week, client_name;
