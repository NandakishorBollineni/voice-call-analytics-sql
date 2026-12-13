-- ============================================================================
-- Indexes. Each one is here because a query in sql/queries/ needed it; the
-- comment says which. See docs/explain.md for the before/after plan.
-- ============================================================================

-- The workhorse: almost every report filters one client over a date range.
CREATE INDEX calls_client_started_idx ON calls (client_id, started_at DESC);

-- Same shape, but the reporting layer only counts calls that connected.
CREATE INDEX calls_completed_client_started_idx
    ON calls (client_id, started_at DESC) WHERE status = 'completed';

-- Version comparison and cohort work scan by version.
CREATE INDEX calls_agent_version_idx ON calls (agent_version_id, started_at);

-- Campaign cost-per-booking reports.
CREATE INDEX calls_campaign_idx ON calls (campaign_id) WHERE campaign_id IS NOT NULL;

-- Repeat-caller / sessionisation queries walk a caller's calls in time order.
CREATE INDEX calls_caller_started_idx ON calls (caller_id, started_at);

-- Failed and abandoned calls are a small slice but a common support query.
CREATE INDEX calls_failed_idx ON calls (started_at DESC) WHERE status IN ('failed','abandoned');

CREATE INDEX turns_transcript_idx ON turns (transcript_id, turn_index);
CREATE INDEX turns_intent_idx ON turns (intent_id) WHERE intent_id IS NOT NULL;

-- Keyword search over what was actually said ("did anyone ask for a refund?").
-- Without this, the search in 09_keyword_search_explain.sql seq-scans 20k rows.
CREATE INDEX turns_body_fts_idx ON turns USING gin (to_tsvector('english', body));

CREATE INDEX call_outcomes_outcome_idx ON call_outcomes (outcome);
CREATE INDEX call_outcomes_intent_idx ON call_outcomes (primary_intent_id);
CREATE INDEX bookings_resource_slot_idx ON bookings (resource_id, slot_start);
CREATE INDEX transfers_call_idx ON transfers (call_id);
CREATE INDEX cost_rates_lookup_idx ON cost_rates (client_id, component, effective_from DESC);
