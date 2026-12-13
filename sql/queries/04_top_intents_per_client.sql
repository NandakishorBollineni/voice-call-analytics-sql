-- Top three intents per client, with each intent's share of that client's
-- calls. RANK() gives the top-N per group; SUM() OVER gives the denominator
-- without a second pass.
WITH intent_calls AS (
    SELECT cl.name AS client_name,
           i.name  AS intent_name,
           i.category,
           count(*) AS calls
    FROM calls c
    JOIN clients cl       ON cl.client_id = c.client_id
    JOIN call_outcomes o  ON o.call_id = c.call_id
    JOIN intents i        ON i.intent_id = o.primary_intent_id
    GROUP BY cl.name, i.name, i.category
), ranked AS (
    SELECT *,
           rank() OVER (PARTITION BY client_name ORDER BY calls DESC) AS rnk,
           sum(calls) OVER (PARTITION BY client_name)                 AS client_calls
    FROM intent_calls
)
SELECT client_name,
       rnk,
       intent_name,
       category,
       calls,
       round(100.0 * calls / client_calls, 1) AS pct_of_client_calls
FROM ranked
WHERE rnk <= 3
ORDER BY client_name, rnk;
