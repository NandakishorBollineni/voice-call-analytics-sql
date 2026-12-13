-- Invariants a client report depends on. Every count here should be 0; the
-- test suite runs this file and asserts exactly that.
WITH overlapping_bookings AS (
    SELECT b1.booking_id
    FROM bookings b1
    JOIN bookings b2 ON b1.resource_id = b2.resource_id
                    AND b1.booking_id < b2.booking_id
                    AND b1.status = 'confirmed' AND b2.status = 'confirmed'
                    AND tstzrange(b1.slot_start, b1.slot_end) && tstzrange(b2.slot_start, b2.slot_end)
), cost_mismatch AS (
    SELECT c.call_id
    FROM calls c
    JOIN (SELECT call_id, sum(amount_usd) AS itemised FROM call_costs GROUP BY call_id) cc
      ON cc.call_id = c.call_id
    WHERE abs(c.total_cost_usd - cc.itemised) > 0.01
), booked_without_booking AS (
    SELECT o.call_id
    FROM call_outcomes o
    LEFT JOIN bookings b ON b.call_id = o.call_id
    WHERE o.outcome = 'booked' AND b.booking_id IS NULL
), booking_without_outcome AS (
    SELECT b.call_id
    FROM bookings b
    JOIN call_outcomes o ON o.call_id = b.call_id
    WHERE o.outcome <> 'booked'
), orphan_transcripts AS (
    SELECT tr.transcript_id
    FROM transcripts tr
    LEFT JOIN calls c ON c.call_id = tr.call_id
    WHERE c.call_id IS NULL
)
SELECT 'overlapping confirmed bookings' AS check_name, count(*) AS offenders FROM overlapping_bookings
UNION ALL SELECT 'cost rollup does not match call_costs', count(*) FROM cost_mismatch
UNION ALL SELECT 'outcome booked but no booking row',      count(*) FROM booked_without_booking
UNION ALL SELECT 'booking row on a non-booked outcome',    count(*) FROM booking_without_outcome
UNION ALL SELECT 'transcript with no call',                count(*) FROM orphan_transcripts
ORDER BY check_name;
