# E5 · Investigating Finance productivity

In Instructor Setup choose **Company operations and employee productivity** for a new Quellis 0.9 competitive section. The eight-system catalogue adds Confluence and Microsoft 365 under IT Infrastructure. Use **Decisions → Operations** for guide access and Finance staffing. Review the results in **Workspace**.

## Student lab

1. In Company data, choose the snapshot through Round 3. Open **Investigate productivity**. Choose Price and Lookup minutes on new invoices. Compare arrivals with lookup time. Trace one exception from Invoice tasks to its invoice and identify the department that Finance contacted.
2. State what you think explains the result. Propose an action and predict the next round's lookup minutes. Save the investigation file. In a live class, change guide permissions separately before the decision deadline. Saving a prediction does not submit a decision.
3. Open the next snapshot and reopen the saved file. Compare your prediction with the measured result. Check whether incoming volume, staffing, adoption or other systems changed. The notebook reads the full snapshot. Its task filter is independent of the table search.
4. Use the [paired results](productivity-comparison.csv) to isolate the effect of access within a single round. Explain why the same guide can change overtime, completions or neither. Consider the recurring application cost before recommending a purchase. Savings on invoice work alone need not justify an enterprise subscription.

## Worked case

Firm 1 uses cost leadership and buys both tools in Round 1. The team initially allows no overtime. It removes the price guide in Round 3, restores it in Round 4 and switches to standard staffing in Round 8. Delivery faults are disabled in this example. Each comparison starts from a copy of the same opening company.

| Round 3 policy | Price lookup time | Handoff time across tasks | Completed | Waiting |
|---|---:|---:|---:|---:|
| Both guides | 54 min | 168 min | 84 | 22 |
| Quantity only | 72 min | 168 min | 83 | 23 |
| Neither guide | 72 min | 168 min | 81 | 25 |

The observed decline from 72 minutes in Round 3 to 42 in Round 4 combines restored access with fewer price exceptions. Holding the nine Round 3 price exceptions fixed isolates an 18-minute reduction. In Round 9 all policies completed 89 invoices. Restoring the price guide alone reduced overtime from $111.75 to $102.75. The assumed wage and task times are teaching parameters.

## Evidence and calculations

* New quantity and price discrepancies already include 20 minutes of correction work. Eight minutes cover lookup and eight cover handoff. A missing receipt alone has 12 minutes of review with four minutes each for lookup and handoff. The remaining verification work stays in place. Discrepancies take precedence so time cannot be saved twice.
* Confluence reduces lookup time only with an accessible guide. Microsoft 365 reduces handoff time independently. Both require a live system and use the engine's effective capability after rollout and adoption. Each reduction rounds to the nearest whole minute. Routine work is unchanged. The task's original requirements and remaining work persist across closes.
* Finance spends capacity on migration and recovery before invoice verification. Verification throughput divides completed invoices by processing hours, including work on carried invoices. Incremental labor cost combines actual overtime and paid extra staffing. Regular wages are already included in running costs. Saved minutes represent reduced work requirements. They need not become cash savings.
* Invoice tasks has one row per invoice per active quarter. Group by period and invoice_id. Repeated rows are carried work. Sum worked_minutes for effort consumed, completed for output, and saved_minutes for avoided effort at arrival. Work by department groups the full population. Department identifies the handoff partner or Finance for routine work. This is an AP workflow model, with no individual employee surveillance or separate queues for partner departments.
* The ten-round case has 900 invoices and 1,037 task rows. All three work tables reconcile to 730 minutes avoided, 19,486 minutes worked on verification and 900 completions. The final 37 rows are part of the totals.

## BI exercise

Import work_tasks.csv, productivity.csv and work_summary.csv into a separate analysis workspace. Use the [SQL exercise](productivity.sql) with those table names. The local Nexus parser verified the exported work tables. To repeat, extract the company ZIP and run `node_modules/.bin/tsx ~/projects/mis-sim/backend/scripts/check_nexus_import.cjs /path/to/extracted` from the Nexus api-server directory. This reads files only. Managed workspace publishing and chart return remain pending the P3 integration review.

A saved investigation is a portable JSON file with the chart series, grouping, original snapshot ID, evidence ID, finding, proposed action and prediction. Keep it with your course work. It can be reopened for the same company and historical evidence. It is editable and unsuitable as a tamper-proof graded submission. On a temporary refresh failure the previous dated snapshot remains visible with downloads disabled. Changing teams or losing access clears it.
