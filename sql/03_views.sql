-- ============================================================================
-- Reporting layer. Analysts and the agency's dashboard read these, not the
-- base tables, so the join logic lives in one place.
-- ============================================================================

-- One row per call with everything a client report needs.
CREATE OR REPLACE VIEW v_call_facts AS
SELECT c.call_id,
       c.client_id,
       cl.name                                   AS client_name,
       cl.industry,
       a.agent_id,
       a.name                                    AS agent_name,
       av.version_label,
       cp.campaign_id,
       cp.name                                   AS campaign_name,
       cp.channel                                AS campaign_channel,
       c.direction,
       c.started_at,
       c.started_at::date                        AS call_date,
       date_trunc('month', c.started_at AT TIME ZONE cl.timezone)::date AS call_month,
       c.duration_seconds,
       round(c.duration_seconds / 60.0, 2)       AS duration_minutes,
       c.status,
       c.ended_by,
       c.total_cost_usd,
       o.outcome,
       o.resolved,
       o.csat_score,
       i.name                                    AS primary_intent,
       (b.booking_id IS NOT NULL AND b.status = 'confirmed') AS booked,
       b.slot_start                              AS booked_slot_start,
       b.value_usd                               AS booking_value_usd,
       (t.transfer_id IS NOT NULL)               AS transferred
FROM calls c
JOIN clients cl               ON cl.client_id = c.client_id
JOIN agent_versions av        ON av.agent_version_id = c.agent_version_id
JOIN agents a                 ON a.agent_id = av.agent_id
LEFT JOIN campaigns cp        ON cp.campaign_id = c.campaign_id
LEFT JOIN call_outcomes o     ON o.call_id = c.call_id
LEFT JOIN intents i           ON i.intent_id = o.primary_intent_id
LEFT JOIN bookings b          ON b.call_id = c.call_id
LEFT JOIN LATERAL (
    SELECT tr.transfer_id FROM transfers tr
    WHERE tr.call_id = c.call_id ORDER BY tr.requested_at LIMIT 1
) t ON true;

-- Client-month KPIs: the numbers on the first page of a client report.
CREATE OR REPLACE VIEW v_client_monthly_kpis AS
SELECT client_id,
       client_name,
       call_month,
       count(*)                                              AS calls,
       count(*) FILTER (WHERE status = 'completed')           AS completed_calls,
       count(*) FILTER (WHERE booked)                         AS bookings,
       round(count(*) FILTER (WHERE booked)::numeric
             / NULLIF(count(*) FILTER (WHERE status = 'completed'), 0), 4) AS booking_rate,
       round(sum(total_cost_usd), 2)                          AS cost_usd,
       round(avg(duration_seconds), 1)                        AS avg_duration_seconds,
       round(avg(csat_score), 2)                              AS avg_csat,
       round(100.0 * count(*) FILTER (WHERE transferred)
             / NULLIF(count(*), 0), 1)                        AS transfer_rate_pct
FROM v_call_facts
GROUP BY client_id, client_name, call_month;

-- Version-level performance, the view the "did the prompt change hurt us"
-- conversation runs on.
CREATE OR REPLACE VIEW v_agent_version_performance AS
SELECT client_id,
       client_name,
       agent_id,
       agent_name,
       version_label,
       min(call_date)                                AS first_call_date,
       max(call_date)                                AS last_call_date,
       count(*)                                      AS calls,
       count(*) FILTER (WHERE booked)                AS bookings,
       round(count(*) FILTER (WHERE booked)::numeric / NULLIF(count(*), 0), 4) AS booking_rate,
       round(avg(duration_seconds), 1)               AS avg_duration_seconds,
       round(sum(total_cost_usd), 2)                 AS cost_usd,
       round(sum(total_cost_usd) / NULLIF(count(*) FILTER (WHERE booked), 0), 2) AS cost_per_booking_usd
FROM v_call_facts
WHERE status = 'completed'
GROUP BY client_id, client_name, agent_id, agent_name, version_label;

-- Campaign efficiency: what each outbound list actually produced.
CREATE OR REPLACE VIEW v_campaign_efficiency AS
SELECT f.client_id,
       f.client_name,
       f.campaign_id,
       f.campaign_name,
       f.campaign_channel,
       cp.objective,
       count(*)                                       AS calls,
       count(*) FILTER (WHERE f.booked)               AS bookings,
       round(count(*) FILTER (WHERE f.booked)::numeric / NULLIF(count(*), 0), 4) AS booking_rate,
       round(sum(f.total_cost_usd), 2)                AS cost_usd,
       round(sum(f.total_cost_usd) / NULLIF(count(*) FILTER (WHERE f.booked), 0), 2) AS cost_per_booking_usd,
       round(sum(f.booking_value_usd) FILTER (WHERE f.booked), 2) AS booked_value_usd
FROM v_call_facts f
JOIN campaigns cp ON cp.campaign_id = f.campaign_id
WHERE f.campaign_id IS NOT NULL
GROUP BY f.client_id, f.client_name, f.campaign_id, f.campaign_name, f.campaign_channel, cp.objective;
