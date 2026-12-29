-- Run after importing the three productivity tables. Use every task row.
SELECT COUNT(*) AS task_rows, SUM(worked_minutes) AS verification_minutes,
       SUM(saved_minutes) AS minutes_avoided, SUM(completed) AS verified
FROM work_tasks;

-- Compare price lookups per new discrepancy. Carried work is excluded.
SELECT period, access, COUNT(*) AS price_exceptions,
       SUM(search_minutes) AS lookup_minutes,
       AVG(1.0 * search_minutes) AS minutes_per_exception
FROM work_tasks
WHERE source_period = period AND kind = 'Price'
GROUP BY period, access
ORDER BY period;

-- Sum by period before joining the single Finance cost row.
WITH totals AS (
    SELECT period, SUM(worked_minutes) AS worked, SUM(completions) AS verified,
           SUM(backlog_count) AS waiting, SUM(saved_minutes) AS avoided
    FROM productivity
    GROUP BY period
)
SELECT s.period, t.verified, t.waiting, t.avoided, s.labor_cents / 100.0 AS extra_cost_usd,
       t.worked - s.processing_minutes AS minutes_difference,
       t.verified - s.completed_count AS completion_difference
FROM totals t JOIN work_summary s ON s.period = t.period
ORDER BY s.period;
