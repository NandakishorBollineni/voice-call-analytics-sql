-- "Which calls mentioned a refund or a cancellation?" The kind of question an
-- agency gets by email, answered from the transcripts rather than from memory.
-- This is the query the GIN index on turns.body exists for: without it
-- Postgres seq-scans all 65k turns and the plan takes ~370ms, with it ~13ms.
-- See docs/explain.md for both plans.
SELECT c.call_id,
       cl.name            AS client_name,
       c.started_at,
       c.duration_seconds,
       c.total_cost_usd,
       (array_agg(left(t.body, 100) ORDER BY t.turn_index))[1] AS first_matching_turn
FROM turns t
JOIN transcripts tr ON tr.transcript_id = t.transcript_id
JOIN calls c        ON c.call_id = tr.call_id
JOIN clients cl     ON cl.client_id = c.client_id
WHERE to_tsvector('english', t.body) @@ websearch_to_tsquery('english', 'refund OR cancel')
GROUP BY c.call_id, cl.name, c.started_at, c.duration_seconds, c.total_cost_usd
ORDER BY c.started_at DESC
LIMIT 25;
