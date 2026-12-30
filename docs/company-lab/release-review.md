# Quellis operating company · grading and release review

**Decision for the course owner.** The current v7 candidate is suitable for a fresh, explicitly ungraded instructor pilot. Hold the wider graded release. Fix the training calculation in a new scoring profile first. Keep the existing AP threshold for grades while comparing alternatives in feedback. Existing classes retain their original rules and results.

## The largest grading error

Two firms purchased the same cloud host and initially trained 20% of its 16 IT users. In Q2 one firm paid $3,200 to train its full IT audience. The [student API reproduction](../../backend/tests/test_v7_training_review.py) confirmed that the order names only Technology, yet the engine reported 100% coverage across 273 users. The other firm remained at 1.17%. The first firm gained 4.94 points relative to that peer. Full training of those 16 staff represents 5.86% of the company and would contribute 0.29 points in total, an increase of 0.23.

[Competition logic](../../backend/app/transformation/competition.py) stores the highest existing-system training share on the firm and then applies that maximum to every unit. It also counts pending purchases and ignores licence coverage when scoring training. Training a quarter of the workforce on a knowledge system at full intensity can therefore receive maximum credit. A separate engine control received full credit with rollout set to none and zero training expenditure. The inherited server-room and email examples in the [control file](training-controls.csv) are engine comparisons. The student picker focuses on owned and planned systems.

### Consequence for grades

The alternative calculation uses named training audiences, counts purchases at go-live, multiplies rollout training share by the licensed fraction and excludes the no-rollout setting. Retraining on an owned system cannot cover more users than its licensed fraction. It takes the best coverage within each unit to avoid claiming distinct trainees without identities. It uses a user-weighted average across units and excludes the separate knowledge-tool bonus. This estimates coverage. It cannot certify individual attendance or proficiency. If course policy rewards pre-launch readiness, report that separately.

| Course calculation | Team grades affected out of 114 | Positions affected out of 114 | Leaders replaced out of 18 |
| --- | ---: | ---: | ---: |
| Final quarter | 38 | 54 | 1 |
| Ten-quarter average | 76 | 57 | 2 |

[Grade comparison](grade-review.csv) applies the alternative only to the five training points. It leaves all other business and adoption effects unchanged. Positions compare grade values rounded to six decimals within each simulated section. Ties share a position. No instructor overrides are assumed. These are sensitivity results for scripted portfolios, not expected frequencies in real courses.

## What the 21 measures tell us

The [range study](score-ranges.csv) covers 24 ten-quarter sections at sizes 1, 3, 6 and 10. Six plans rotate through roster positions, covering no purchase, cloud with IT retraining, managed ERP with integration and invoice AI, partial knowledge and collaboration licences, a monitored cloud host with sponsorship, and data cleansing with governance. Strategies cycle by roster position. The 1,200 firm-quarters include the solo sections. Each measure was reconciled against the stored result. Only multiplayer classes enter the grade comparison. Extremes below reflect this design and the restricted eight-system catalogue. Other decisions, programmes, labs or events may extend the range.

| Measure | Evidence and recommended treatment |
|---|---|
| Revenue growth | Keep net invoice sales relative to opening revenue. Show sales credits and distinguish cash receipts. |
| Operating margin | Keep reported profit. 634 observations earned zero and 211 full credit. Review the distribution by opening company and market before moving the bounds. Preserve losses in the display. |
| Cost per kWh | Keep material costs and plant conversion per unit shipped. Keep zero-volume fallback visible. |
| Market share | Keep relative demand won. It measures competitive choice before fulfillment. |
| Order fill | Keep shipments divided by opening and new demand. Use as the main measured service outcome. |
| On-time delivery | Label as an estimate. Record customer promise and actual receipt dates before replacing it. Same-quarter shipment overlaps with fill. |
| Net Promoter Score | Label as modeled customer sentiment. Only 0.18 points separated extremes. Require a sampled customer response mechanism and response counts before claiming a survey. |
| Churn | Keep as modeled risk. Customer IDs alone cannot distinguish customers lost from customers who had no buying opportunity. Define a renewal or repeat-order cohort. |
| Production yield | Keep as a process assumption. The engine uses yield to determine material issues. Reversing that division would reproduce the assumption. Capture independent scrap and rework first. |
| Invoice matching | Keep the document numerator and denominator. Compare a 50% floor without changing grades. Display incorrect approvals and subsequent reversals alongside speed. |
| Days to close | Keep estimated. A close duration needs start, completion and unresolved accounting tasks, beyond invoice workload. |
| Forecast accuracy | Treat as planning capability. Only 0.034 firm points separated extremes. The current forecast blends current demand with past demand. Freeze an earlier prediction before demand is revealed and compare against new orders, excluding backlog. |
| Platform uptime | Keep estimated plant availability separate from receipt-route failures. Count affected invoices as evidence of disruption. Time availability requires duration and a defined service window. |
| Inventory turns | Keep physical shipments and average finished stock. 532 reached the cap. Examine shortages alongside turns before rewarding leaner stock. |
| Supplier fill | Keep signed regular receipts against requested volume. Report no requests explicitly. |
| Inventory accuracy | Preserve the estimate label. Report pre-correction differences for counts and agreement for receipts separately. Empty and uncounted stock cannot demonstrate accurate records. |
| Trained users | Correct the audience and licensing error before grading. Record completion by unit, system and period in a future version. |
| Turnover | Keep a workforce risk estimate. The 0.23-point spread does not support claims about observed departures. Departures and exposed headcount are needed. |
| Trust | Treat as a unit response model. Sponsorship moved it slightly. Retain explanatory use and test targeted trust interventions before increasing weight. |
| Data quality | Keep modeled entity error rates distinct from actual missing or mismatched records. Show audited defect counts with sample size. |
| Change health | All 1,200 observations received 3.75 of 3.75 points. A separate simultaneous-host control produced a small reduction. Review unit capacity and overlap under heavier coursework before retaining the weight in the next profile. |

## AP, warehouse and delivery

The [AP study](ap-review.md) used 120 fixed openings and 1,560 outcomes. The 50% floor recognized 82 of 98 strict-policy match improvements, compared with 60 currently. It also changed four of 54 mixed-policy leaders. Strict and delegated approval produced 13 and 43 erroneous provisional approvals respectively with equal first-pass credit. Reversals protected payment. Students should explain this control risk even when total scores tie. Avoid a second automatic penalty where the same work already affects costs.

In the [stock and sales study](stock-sales-review.md), six-firm connected operations improved order fill from 86.72% to 91.69%. The modeled delivery and stock estimates stayed unchanged. Thirty of 42 connected counts had no exposure. Substitution would reward an optional count or duplicate fulfillment effects. Use observed exceptions in feedback first.

## Release sequence

1. For an ungraded rehearsal, use a new competitive Quellis section and select **Company operations and employee productivity · 8 systems**. Use synthetic firms. Make clear that ranks are experimental. Keep grade exports out of course marks. The current software still calculates scores and permits exports.
2. Before a production release, take the normal database and frontend backups, verify a clean candidate and rollback image, and check the deployed stamp. Current review adds offline tools, tests and documentation. No new migration or pack change was found from production stamp 28b956f through E6. Do not convert active classes. A rollback to the earlier application would not understand v7 progress, so stop new pilot activity and preserve its data before rollback.
3. For graded classes, implement the revised coverage rule in a new opt-in profile. Recheck the two-team case, pending installs, no rollout, partial licences, repeat trainees and both grade modes. Demonstrate unchanged results for old sections. Confirm the AP threshold and assessment rubric with the course owner. Test a small end-to-end student and instructor run including export before widening access.
4. Track response time during later quarters. The [PostgreSQL rehearsal](staging.md) and [SQLite recovery test](replay.md) describe controlled environments. They do not establish production latency. Managed Nexus publishing and monthly processing are outside this pilot.

## Reproduction

From backend run `PYTHONPATH=. python3 scripts/review_measures.py /tmp/score-review`. Compare score-ranges.csv, training-controls.csv and grade-review.csv with this directory. The generated training-panel.csv contains all 1,200 per-firm training comparisons. Run `PYTHONPATH=. python3 -m pytest -q tests/test_v7_training_review.py tests/test_score_evidence.py tests/test_grading_api.py` for the frozen behavior, source checks and export regressions. The linked reports provide the separate AP, warehouse and database commands.
