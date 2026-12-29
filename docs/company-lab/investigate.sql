-- 1. What happened to invoices that crossed the ERP cutover?
-- Aggregate payments before joining so an invoice with two payments counts once.
WITH allocations AS (
  SELECT invoice_id,
         SUM(CASE WHEN paying_system = 'erp' THEN paid_cents ELSE 0 END) AS legacy,
         SUM(CASE WHEN paying_system = 'kingdee' THEN paid_cents ELSE 0 END) AS kingdee
  FROM payments GROUP BY invoice_id
)
SELECT i.round_no, COUNT(*) AS invoices, SUM(i.recognized_cents) AS recognized_cents,
       SUM(a.legacy) AS sage_cents, SUM(a.kingdee) AS kingdee_cents,
       SUM(i.recognized_cents - a.legacy - a.kingdee) AS unpaid_cents
FROM invoices i JOIN allocations a USING(invoice_id)
WHERE a.legacy > 0 AND a.kingdee > 0
GROUP BY i.round_no;

-- 2. Which receipts arrived late, and when did Finance recover each one?
SELECT h.source_round, h.round_no AS recovery_round, h.recovered_via,
       COUNT(*) AS copies_recovered
FROM receipt_history h
WHERE h.status = 'recovered'
GROUP BY h.source_round, h.round_no, h.recovered_via
ORDER BY h.source_round;

-- 3. Rebuild first-pass rates and compare them with the AP scorecard index.
WITH work AS (
  SELECT round_no, COUNT(*) AS invoices, SUM(first_pass) AS matches,
         SUM(staff_minutes) AS processing_minutes
  FROM invoices GROUP BY round_no
)
SELECT w.round_no, r.receipt_route, w.invoices, w.matches,
       ROUND(100.0 * w.matches / w.invoices, 2) AS matched_pct,
       w.processing_minutes, r.retry_minutes, r.total_minutes,
       r.overtime_cents, r.ap_index, r.internal_score
FROM work w JOIN round_results r USING(round_no)
ORDER BY w.round_no;

-- 4. A transfer is a change of system. Does the liability reconcile without adding it?
SELECT round_no, transferred_cents,
       opening_cents + recognized_cents - paid_cents - closing_cents AS difference_cents
FROM round_results ORDER BY round_no;
