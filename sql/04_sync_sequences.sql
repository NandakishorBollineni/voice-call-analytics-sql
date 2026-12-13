-- The seed CSVs carry explicit ids, so the identity sequences have to be moved
-- past them or the first INSERT from the application would collide.
SELECT setval(pg_get_serial_sequence('clients', 'client_id'),           (SELECT max(client_id) FROM clients));
SELECT setval(pg_get_serial_sequence('campaigns', 'campaign_id'),       (SELECT max(campaign_id) FROM campaigns));
SELECT setval(pg_get_serial_sequence('agents', 'agent_id'),             (SELECT max(agent_id) FROM agents));
SELECT setval(pg_get_serial_sequence('agent_versions', 'agent_version_id'), (SELECT max(agent_version_id) FROM agent_versions));
SELECT setval(pg_get_serial_sequence('callers', 'caller_id'),           (SELECT max(caller_id) FROM callers));
SELECT setval(pg_get_serial_sequence('calls', 'call_id'),               (SELECT max(call_id) FROM calls));
SELECT setval(pg_get_serial_sequence('transcripts', 'transcript_id'),   (SELECT max(transcript_id) FROM transcripts));
SELECT setval(pg_get_serial_sequence('intents', 'intent_id'),           (SELECT max(intent_id) FROM intents));
SELECT setval(pg_get_serial_sequence('turns', 'turn_id'),               (SELECT max(turn_id) FROM turns));
SELECT setval(pg_get_serial_sequence('booking_resources', 'resource_id'), (SELECT max(resource_id) FROM booking_resources));
SELECT setval(pg_get_serial_sequence('bookings', 'booking_id'),         (SELECT max(booking_id) FROM bookings));
SELECT setval(pg_get_serial_sequence('transfers', 'transfer_id'),       (SELECT max(transfer_id) FROM transfers));
SELECT setval(pg_get_serial_sequence('cost_rates', 'rate_id'),          (SELECT max(rate_id) FROM cost_rates));
SELECT setval(pg_get_serial_sequence('call_costs', 'call_cost_id'),     (SELECT max(call_cost_id) FROM call_costs));
