-- Cohort retention: group callers by the month of their first call, then show
-- how many of that cohort called again in each following month. A caller
-- counts once per month no matter how many times they called.
WITH first_call AS (
    SELECT caller_id,
           min(date_trunc('month', started_at))::date AS cohort_month
    FROM calls
    GROUP BY caller_id
), activity AS (
    SELECT c.caller_id,
           date_trunc('month', c.started_at)::date AS activity_month
    FROM calls c
    GROUP BY c.caller_id, date_trunc('month', c.started_at)
), joined AS (
    SELECT f.cohort_month, a.caller_id, a.activity_month
    FROM first_call f
    JOIN activity a USING (caller_id)
), sized AS (
    SELECT cohort_month, count(*) AS cohort_size FROM first_call GROUP BY cohort_month
)
SELECT s.cohort_month,
       s.cohort_size,
       count(DISTINCT j.caller_id) FILTER (WHERE j.activity_month = s.cohort_month)                              AS month_0,
       count(DISTINCT j.caller_id) FILTER (WHERE j.activity_month = (s.cohort_month + interval '1 month')::date)  AS month_1,
       count(DISTINCT j.caller_id) FILTER (WHERE j.activity_month = (s.cohort_month + interval '2 month')::date)  AS month_2,
       count(DISTINCT j.caller_id) FILTER (WHERE j.activity_month = (s.cohort_month + interval '3 month')::date)  AS month_3,
       round(100.0 * count(DISTINCT j.caller_id) FILTER (WHERE j.activity_month = (s.cohort_month + interval '1 month')::date)
             / NULLIF(s.cohort_size, 0), 1) AS month_1_pct
FROM sized s
LEFT JOIN joined j ON j.cohort_month = s.cohort_month
GROUP BY s.cohort_month, s.cohort_size
ORDER BY s.cohort_month;
