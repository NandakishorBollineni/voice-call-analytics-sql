-- Sessionisation, the classic gaps-and-islands problem: a caller who calls
-- back within 30 minutes of hanging up is really still in the same
-- conversation. LAG() finds the gap, the running SUM() of the new-session
-- flag numbers the islands.
WITH ordered AS (
    SELECT call_id,
           client_id,
           caller_id,
           started_at,
           ended_at,
           lag(ended_at) OVER (PARTITION BY caller_id ORDER BY started_at) AS prev_ended_at
    FROM calls
), flagged AS (
    SELECT *,
           CASE WHEN prev_ended_at IS NULL
                  OR started_at - prev_ended_at > interval '30 minutes'
                THEN 1 ELSE 0 END AS starts_new_session
    FROM ordered
), numbered AS (
    SELECT *,
           sum(starts_new_session) OVER (PARTITION BY caller_id
                                         ORDER BY started_at
                                         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS session_no
    FROM flagged
)
SELECT cl.name                          AS client_name,
       n.caller_id,
       n.session_no,
       count(*)                         AS calls_in_session,
       min(n.started_at)                AS session_start,
       max(n.ended_at)                  AS session_end,
       round(extract(epoch FROM max(n.ended_at) - min(n.started_at)) / 60.0, 1) AS session_minutes
FROM numbered n
JOIN clients cl ON cl.client_id = n.client_id
GROUP BY cl.name, n.caller_id, n.session_no
HAVING count(*) > 1
ORDER BY calls_in_session DESC, session_start
LIMIT 20;
