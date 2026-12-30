# Measured performance · Quellis v8

**Release recommendation.** Ready for a controlled production rollout to fresh multiplayer sections. Start with six to ten student firms. Keep solo runs for practice. Compare scores within a section running the same version. No active class or grade needs to change.

## Getting started

In Instructor Setup select **Measured performance · 8 systems · v8** under Technology catalogue before starting a new section. Confirm the profile in the start dialog. Students use the normal company and application screens. After a quarter closes open Dashboard → Balanced Scorecard → View score evidence, or use Reports → Score.

Choose any of the six record buttons. Use search to locate an order, invoice or unit. The CSV button downloads every record for that measure in the latest close, including rows hidden by search or pagination. Save the CSV before the next close to retain a copy. Company history remains available for earlier operating transactions.

## Classroom investigation

In the accompanying offline example, a six-firm market uses the managed ERP, integration and AI invoice service with delegated approval. The first erroneous AI approval in that scenario appears in quarter 8.

* **Invoice matching and AI control risk.** Search for INV_1_08_046. The invoice shows $235,932.93 against a signed value of $232,446.24. Quantity agrees. The AI approved it at confidence 85. Finance reversed the $3,486.69 discrepancy. One of four AI approvals was wrong. The firm matched 45 of 58 new invoices correctly on the first pass. Explain why a 77.59% match rate and a 25% error rate on AI approvals can coexist.
* **Forecast and actual demand.** The firm expected 289.541 units and received 261.550 in new orders. Compare the resulting 90.33% accuracy with the quarter 9 forecast of 274.029. Explain why planning should include open orders even though the accuracy calculation excludes them.
* **Delivery performance.** The same firm missed all eligible delivery promises. Inspect order dates and compare dispatch with promised arrival. Check the backlog before assuming that new software can clear existing work.
* **Employee training.** The firm reached an estimated 185 of 273 users. Choose a unit and compare its licence coverage with the training decision. Identify a change that would improve reach.
* **Inventory discrepancies and change health.** Reconcile the recorded quantity with signed receipts before a stock count. Inspect Finance verification and recovery minutes and identify any queue remaining. Distinguish time freed from a reduction in paid overtime.

## How the six measures work

The four perspectives still carry 25% each. The available firm points below sum to 22.5 out of 100. These replace existing inputs and do not introduce bonus points.

| Measure | Zero to full credit | Available points | Evidence |
|---|---|---:|---|
| Active training | 0–100% | 5 | Named audiences, effective training share and licences. Pending purchases and rollouts set to none receive no initial coverage. |
| Change health | 50–100% | 3.75 | Per-unit workload relative to change capacity, weighted by users. Unfinished Finance work reduces readiness. |
| AP matching | 60–97% | 3 | Correct first passes over new invoices. The 50% floor is shown as a classroom comparison only. |
| Stock agreement | 97–100% | 2 | Independent document reconciliation before any correction, divided by exposed quantity. |
| Timeliness | 0–95% | 5 | Shipped quantities assessed against original promises and simulated arrivals. |
| Forecast accuracy | 70–100% | 3.75 | Smaller of committed demand and new orders divided by the larger. |

The [training and Finance notes](people-measures.md) describe the audience and workload assumptions. The [stock and delivery notes](observations.md) cover missing volume, partial dispatch, 14-day promises and simulated carrier times. Timeliness and fill remain related. Fill includes the entire order book. Delivery timing evaluates shipments when dispatch and the promise date have both occurred. A late confirmation cannot earn another attempt.

### Forecasting before the orders arrive

The opening plan uses the firm's starting segment demand. Later plans are fixed at the previous close. Planning starts with that forecast, adds the safety margin and backlog and deducts available finished stock, subject to plant capacity. New orders cannot retroactively improve the forecast. Suppliers use prior forecast accuracy in their stability signal, starting with the legacy 35% assumption.

For the next quarter, move the current forecast toward new demand by a fraction between 45% and 95%. That fraction equals 45% plus half a weighted capability index capped at one. The index combines effective budgeting (35%), materials planning (25%), integration (20%), knowledge management (10%) and collaboration (10%). It reflects actual adoption. A faster response can help in a trend and hurt when a spike reverses. Round the volume to thousandths. An empty forecast and empty order book retain the previous accuracy, initially 85%. With only one side empty, accuracy is zero.

The responsiveness coefficients, grading bounds and delivery times are case assumptions. These records represent simulated activity. Forecasting is automatic. Students influence it through implementation and adoption. Other measures including customer sentiment, staff turnover, yield, platform uptime and days to close retain their labeled models. No new attendance, employee-exit or survey datasets are implied.

## Verification and release limits

The [range panel](v8-ranges.csv) reruns the [six rotating plans](release-review.md) for 1, 3, 6 and 10 firms over ten quarters on both profiles. All 2,400 closes reconciled. Each of the 1,200 v8 training results agreed with the reviewed coverage rule. Change health dropped below full credit in 201 v8 cases. Forecast accuracy ranged from 78.53% to 99.96%. See the [managed ERP example](v8-example.csv) for an individual path. The example in the classroom exercise uses a different approval policy.

| Class size | Firm-quarters | Zero delivery credit | Average on-time rate |
|---:|---:|---:|---:|
| 1 | 60 | 54 | 6.94% |
| 3 | 180 | 30 | 53.22% |
| 6 | 360 | 10 | 62.00% |
| 10 | 600 | 0 | 63.98% |

These simulated markets have different demand and competition. Solo backlogs can absorb nearly all dispatch capacity. The instructor sees a solo warning. The simulation does not block solo scoring or grade export. Avoid cross-class grade comparisons. The [AP study](ap-review.md) found that changing the floor altered competitive rankings, particularly for teams requiring human sign-off. That is why v8 shows both point totals while grading at 60%.

A disposable PostgreSQL 16 rehearsal ran two simultaneous ten-team classes through all ten quarters, including a database restart after quarter one, recovery, deadline checks and 200 team closes. The longest concurrent advance took 8.136 seconds after locking. This excludes network and browser time. Student API tests covered instructor selection, company data, team isolation, the 16-user training case and instructor CSV exports in both grade modes. Separate browser checks covered mobile layouts, keyboard navigation, searches, pagination and CSV downloads. No production data was required.

Before deployment verify the exact commit, normal backups, rollback image and current version stamp. Keep existing sections on their current pack and profile. After deployment test a disposable new section and one unchanged existing view before enabling a graded class. On rollback preserve all new section records and pause those classes until a compatible application is running.

## Reproduce

From backend run the following commands. The staging script uses a private disposable database with no production URL.

```sh
PYTHONPATH=. python3 scripts/e7_review.py /tmp/v8-review
PYTHONPATH=. python3 -m pytest -q tests/test_measured_pilot.py tests/test_people_measures.py tests/test_observations.py
python3 scripts/review_staging.py --measured
```

From frontend run `node tests/measured-proof.mjs /tmp/v8-review/measured.json /tmp/v8-scorecard.html` and `node tests/measured-setup-proof.mjs` with Playwright Chromium installed.
