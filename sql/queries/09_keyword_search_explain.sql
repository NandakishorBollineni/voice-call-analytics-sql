-- "Which October calls mentioned a refund or a cancellation?" The kind of
-- question an agency gets in a client email, answered from the transcripts.
-- This is the query the GIN index on turns.body exists for: without it
-- Postgres seq-scans every turn and the plan in docs/explain.md goes from
-- 40ms to 900ms+.
SELECT c.call_id,
       cl.name            AS client_name,
       c.started_at,
       c.duration_seconds,
       c.total_cost_usd,
       left(t.body, 110)  AS matched_turn
FROM calls c
JOIN clients cl      ON cl.client_id = c.client_id
JOIN transcripts tr  ON tr.call_id = c.call_id
JOIN turns t         ON t.transcript_id = tr.transcript_id
WHERE c.client_id = 4
  AND c.started_at >= '2026-10-01' AND c.started_at < '2026-11-01'
  AND to_tsvector('english', t.body) @@ websearch_to_tsquery('english', 'refund OR cancel')
ORDER BY c.started_at DESC
LIMIT 25;
