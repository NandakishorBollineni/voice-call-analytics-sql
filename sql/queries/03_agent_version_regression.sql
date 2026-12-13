-- Did a prompt/model release hurt conversion? Compares every agent version
-- against that agent's own average (so an inbound agent is never judged
-- against an outbound one), and flags versions more than 15% below it. This is
-- the query that finds the BrightSmile v3 drop.
WITH per_version AS (
    SELECT cl.name          AS client_name,
           a.name           AS agent_name,
           av.version_label,
           min(av.released_at)::date AS released_on,
           count(*)         AS calls,
           count(*) FILTER (WHERE o.outcome = 'booked') AS bookings
    FROM calls c
    JOIN agent_versions av    ON av.agent_version_id = c.agent_version_id
    JOIN agents a             ON a.agent_id = av.agent_id
    JOIN clients cl           ON cl.client_id = c.client_id
    LEFT JOIN call_outcomes o ON o.call_id = c.call_id
    WHERE c.status = 'completed'
    GROUP BY cl.name, a.name, av.version_label
), scored AS (
    SELECT *,
           bookings::numeric / NULLIF(calls, 0) AS booking_rate,
           avg(bookings::numeric / NULLIF(calls, 0)) OVER (PARTITION BY client_name, agent_name) AS agent_avg_rate
    FROM per_version
)
SELECT client_name,
       agent_name,
       version_label,
       released_on,
       calls,
       bookings,
       round(booking_rate, 3)     AS booking_rate,
       round(agent_avg_rate, 3)   AS agent_avg_rate,
       round((booking_rate - agent_avg_rate) * 100, 1)  AS delta_pp,
       CASE WHEN calls >= 50 AND booking_rate < agent_avg_rate * 0.85
            THEN 'REGRESSION' ELSE 'ok' END AS verdict
FROM scored
ORDER BY delta_pp, calls DESC;
