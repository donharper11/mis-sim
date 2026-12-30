# MIS-Sim preproduction audit · 30 December 2026

**Historical audit.** See the [five remediation packages and retest results](remediation.md) for the subsequent release assessment.

**Release decision — hold.** The candidate changes full-catalogue scoring before the first close and shows stale results after the last. A graded v9 exercise also rewards some work that staff have yet to perform. Keep the current production release in place.

Three independent reviews covered the business processes, measurement and calibration, and student and instructor interfaces. A fourth pass compared the candidate at d4ca721 with release reference 28b956f, checked the runtime selection of scoring rules, exercised both migration paths and reproduced findings. All trials used synthetic data, local checkouts and disposable fixtures. No live class was inspected or changed.

## Fix before deployment

| Finding | Reproduction and impact | Acceptance check |
|---|---|---|
| A1 · Full catalogue changed silently | In a fresh three-firm cost-leadership class with no decisions, Q1 changed from 50.6008 to 50.5107 points. K15 changed from 70% to 68.89%. Both Quellis 0.9 and Northgate showed the change. The new-section constructor always sets ap_version to 1. The first close creates this state even if a class was previously started without an explicit profile. | Make invoice processing an explicit choice. Verify the default and a class with a pending first close against the reference version. Preserve the AP version already saved in existing checkpoints. |
| A2 · Final evidence stops at Q9 | In a completed two-team v9 class the dashboard showed 48.84% and nine AP periods. The Q10 record showed 48.04% and company history included ten rounds. The run holds current_round at 10, while the view excludes rows at or above current_round. | Use the last committed round consistently in the dashboard, statements, grades, AP, and exports. Suppress pending commands, new allocations and Q11 forecasts after completion. Repeat for earlier profiles. |
| A3 · Conflicting opening measures | The strategy brief shows K15 at 50%. The competitive baseline uses the no-decision opening simulation and gave the same team 28.57%. The current pilot test actually asserts the fixed figure. | Derive all opening views from the same firm snapshot. Keep 50% only for a genuinely empty opening invoice period. Test generic and named companies. |
| A4 · Manual controls earn premature credit | With lean Finance staffing in Q3, 11 of 17 credited detections were manual tasks with every minute outstanding. In a separate Q10 trial three wrong automated approvals were queued while the UI said Finance had reversed them. | Separate automatic flags, unworked manual cases, completed verification and actual reversal. Use a dated event for completed manual detections and count each event once, including work carried into a later quarter. Reconcile the grade, evidence and CSV. |
| A5 · Training coverage, effort and benefit disagree | Retraining knowledge users from 10% to 100% earned 4.5 firm points while Q2–Q7 adoption records, capabilities and AP work stayed identical. Announcement-only training moved effective knowledge from 0.0548 to 0.0695 with no training charge. Full role training covered 273 users but billed 46.82 user equivalents. At $600 per user that is $28,090.11 versus $163,800. | Use one licensed audience across preview, charge, support demand and coverage. Apply paid training to adoption once active. An announcement alone should not simulate extra training. Recheck budgets and grade ranges. |
| A6 · Receipt quantity is off by 1,000 | Interrupted receipt GR-1-07-001 displayed 4,853 in the queue versus 4.853 units on the document. Pending and recovered rows display the integer storage quantity. | Apply the same unit conversion to both rows as to the receipt. Verify on a phone and in the export. |

Relevant code at d4ca721 lives in backend/app/transformation unless a full path is given.

- A1 — competition.py lines 471 and 2203, competition_runtime.py lines 396–415. Restoring a 28b956f Q1 checkpoint gave the original Q2 and Q3 scores of 51.5004 and 52.2550.
- A2 — backend/app/simulation/service.py lines 556–559, backend/app/api/runtime_transformation.py lines 109–134 and 225–235, competition_present.py lines 349–361. Inspect frontend/src/design/Investigation.jsx for terminal predictions.
- A3 — operations.py lines 157–168, competition.py lines 635–644, backend/tests/test_measured_pilot.py.
- A4 — invoice_controls.py lines 13–48, ap_finance.py lines 91–145, people_measures.py and frontend/src/design/InvoiceOperations.jsx line 492.
- A5 — competition.py lines 1019–1025, 1100–1131, 1348, 1422, 1456 and 1482, people_measures.py lines 8–28.
- A6 — frontend/src/design/InvoiceOperations.jsx lines 77–78.

## Recalibrate before graded use

**A7 · The AI policy offers no upside for delegation.** With the current document generator, clean invoices score 0, 80 or 100 for confidence. Both the 95 and 85 cutoffs clear exactly the same clean cases. Across 114 comparisons they cleared 576 clean invoices apiece. Delegation added 22 errors. This explains why the earlier paired study consistently favored strict approval. Test a policy that can clear additional legitimate partial receipts and additional errors. Compare savings against reversals, overdue work and payment errors before selecting the threshold. See payables.py lines 8–18 and 123–146.

**A8 · Cleaner inputs can lower the AP grade.** In a controlled Q3 replay for Northstar Cell Works, improving source data reduced discrepancies from four to three on the same 18 invoices. Every discrepancy was detected, no wrong approvals occurred and required effort fell from 422 to 390 minutes. AP credit fell from 1.0435 to 0.8571 of three points. The detection weight depends on the number of errors the firm generates. The test changed source error rates directly to isolate this effect. It does not estimate its frequency in class. Test an error measure based on missed discrepancies per invoice, compare across multiple quarters and require that preventing a correctly handled error cannot lower the score when other outcomes are unchanged. See invoice_controls.py lines 51–61.

**A9 · Suppliers ignore overdue payments.** Paired lean and support staffing left $1,547,251.86 versus $0 overdue. Both firms had Q4 payment standing of 0.3574285674 and the same supplier allocation and pricing. The calculation in competition.py lines 1904–1907 uses software capabilities. Feed actual prior payment performance into the supplier decision, including unverified obligations when overdue. Distinguish this measure from system readiness.

**A10 · Customer prices are blended.** One firm's two segment offers were $105,624.75 and $115,000. Both segments received orders at $113,041.92. The average can distort segment analysis and partial shipment revenue. Preserve the offered price on each order through backlog, shipment, return and collection. If a common price is intentional, disclose the approximation on the reports. See competition.py lines 2081–2084 and 2214 and sales.py.

## Student workflow

- **A11 · Document search.** Score and company exports use INV_1_08_046. Invoice, transfer and task searches expect hyphens. Accept both formats and prove that copying an exported reference opens the same source document. See InvoiceOperations.jsx lines 247, 367 and 509.
- **A12 · Collections fee.** Standard collections display the $2,500 follow-up quote whenever there are outstanding invoices. Only follow-up incurs a charge. Show the selected policy's cost and label the alternative as a quote. See sales.py, receivables.py line 127 and InvoiceOperations.jsx line 100.

## What survived the sweep

Managed and custom ERP trials each ran three companies for ten rounds with JSON reloads, reconciling history for every firm. Every restored close matched uninterrupted execution. During a forced outage and return to the previous register, the example firm recovered all 59 managed-host receipts and all 74 custom-host receipts once. The parallel comparison is a field conversion and balance check. It succeeded even when the target host was forced offline. Describe this as an offline reconciliation, or add a separate live readiness check before switch.

The single-firm adjustment is limited to one student firm. The [market replay](single-market.md) distinguishes it from group markets. No evidence from these trials justifies equating solo grades with multiplayer grades. The [paired group trials](group-review.md) verify arithmetic under the selected assumptions. Findings A4, A7 and A8 show why that alone is insufficient.

## Reproduction and release criteria

Across 1,488 existing backend tests, 1,487 passed and one failed. The count combines disjoint test batches and includes 49 initially skipped cases rerun successfully against an isolated PostgreSQL 16 cluster. The original full run was interrupted during a large assertion comparison. Separate runs completed coverage of the remaining tests.

The existing Northgate six-round persistence test passed on 28b956f and failed on d4ca721. The test excludes the two top-level firm identifiers before comparing equivalent teams. Inspection of both disposable databases showed that 494 invoice reference fields still embedded the different team IDs. All other record fields matched after excluding firm identity. Restore full-catalogue behavior first. In invoice-enabled tests, validate document ownership separately and compare the normalized business records. Keep real team IDs on stored documents.

The additional focused audit recorded ten comparisons requiring review and four passing migration checks. These probes cover the intended business behavior and are separate from the existing suite. Run from backend with the development dependencies installed.

```sh
PYTHONPATH=.:tests python3 scripts/audit_v9.py
```

The script prints REVIEW for an unresolved comparison and exits with status 1 when any remain. A policy change requires a revised acceptance criterion and a documented reason. The two-team completion test uses the existing disposable SQLite classroom fixture. The fee, ID search, receipt rendering and segment pricing require separate UI or document checks. No changes to runtime behavior are included in this audit.

First protect the full catalogue and reconcile final and opening reports. Next repair the timing of detection and the training path. Then rerun the policy, supplier, pricing and small-sample studies. Check the classroom UI with actual document IDs and restore old checkpoints. Before release repeat the two-section PostgreSQL rehearsal through the last student-facing GET and grade export, including final and average grading. Keep version choices explicit for all classes.
