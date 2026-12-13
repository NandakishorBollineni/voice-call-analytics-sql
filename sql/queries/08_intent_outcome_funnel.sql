-- Funnel per intent: of the calls that came in asking for X, how many booked,
-- transferred, resolved on the call, or ended unresolved. The turn count comes
-- from a scalar subquery over the transcript so the join does not multiply rows.
SELECT i.name                                   AS intent,
       i.category,
       count(*)                                 AS calls,
       count(*) FILTER (WHERE o.outcome = 'booked')            AS booked,
       count(*) FILTER (WHERE o.outcome = 'transferred')       AS transferred,
       count(*) FILTER (WHERE o.resolved)                      AS resolved_on_call,
       count(*) FILTER (WHERE o.outcome = 'not_interested')    AS not_interested,
       round(100.0 * count(*) FILTER (WHERE o.outcome = 'booked') / count(*), 1) AS booked_pct,
       round(avg((SELECT count(*) FROM turns t
                  JOIN transcripts tr ON tr.transcript_id = t.transcript_id
                  WHERE tr.call_id = c.call_id)), 1)        AS avg_turns
FROM calls c
JOIN call_outcomes o ON o.call_id = c.call_id
JOIN intents i       ON i.intent_id = o.primary_intent_id
WHERE c.status = 'completed'
GROUP BY i.name, i.category
ORDER BY calls DESC;
