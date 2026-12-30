# Operating company release review · 30 December 2026

All twelve findings from the [original audit](preproduction-audit.md) have been addressed on the feature branch. The candidate is ready for a controlled rollout to new sections. Production remains unchanged.

## What changed

| Package | Findings | Change and acceptance evidence |
|---|---|---|
| P1 · Class continuity and reports | A1–A3 | Full catalogue defaults to version 0. Fresh and restored three-firm no-decision histories for Quellis 0.9 and Northgate matched 28b956f through Q3, including Q1 at 50.60081183389441 points. The brief and baseline agreed on opening K15. At Q10 reports read the committed close, with ten invoice periods and ten history periods. |
| P2 · Invoice controls | A4, A7, A8 | Only observed flags and completed checks count as detections. The lean Finance example credited seven eligible detections and excluded all eleven untouched tasks. Both perfect manual checks earned 1.2 points with four or three discrepancies. Strict approval requires 95 and delegation requires 80 in v9. |
| P3 · Training | A5 | The quote and charge use the licensed audience. Announcements give no training coverage. Paid retraining changes adoption and work. The Finance example reduced Q3 verification from 1,749 to 1,736 minutes. |
| P4 · Suppliers and customers | A9, A10 | Prior due principal drives payment standing. With $1,547,251.86 overdue, standing fell to 0.92017 versus 1.0 when current. Segment prices follow orders through partial shipments, backlog and invoicing. |
| P5 · Student evidence | A6, A11, A12, part of A4 | Queued and recovered receipts use document units. Search accepts exported underscores and native hyphens. Standard collections show no charge. The follow-up amount is a quote until selected. Students can distinguish queued corrections from completed reversals. |

## What the scores mean

[Invoice controls](invoice-controls.md) retain the standard three-point maximum. Correct automation earns 40%, safe handling to date earns 40% and time saved earns 20%. Cumulative safety smooths the effect of a late error. Inspect the quarter's errors alongside the grade. The thresholds are teaching choices.

In the [group trials](group-review.md), delegation cleared 602 more clean invoices and saved 6,860 minutes but approved 28 more incorrect invoices than strict approval across 114 matched firm-quarters. The delegated AP grade rose in 67 comparisons, fell in 20 and tied in 27. Across versions, 14 of 54 mixed-policy comparisons changed leader. Use the same version for sections graded together.

## Verification

- 1,507 backend tests passed across batches and targeted reruns, including 49 on isolated PostgreSQL 16. All 14 focused audit checks passed. Managed and custom rollback recovered 59 and 75 receipts respectively, each exactly once.
- Browser checks covered v8 and v9 at 360 and 1,280 pixels. Frontend lint and build passed.
- Two concurrent ten-team PostgreSQL sections completed ten rounds with deadlines and restart. All 200 team closes, 20 final student views and 40 final and average grades passed. Independent score reconstruction differed by at most 5.55 × 10⁻¹⁷ against a 10⁻¹² tolerance. This rehearsal establishes correctness at the tested size only.

Reproduce the focused checks from backend with development dependencies and disposable PostgreSQL available.

```sh
PYTHONPATH=.:tests python3 scripts/audit_v9.py
PYTHONPATH=. python3 scripts/review_staging.py --controls
```

## Rollout boundaries

- Select Invoice controls v9 explicitly for new classes. Leave existing sections on their saved profiles. Start fresh for pre-release v9 trials because mid-course conversion of experimental v9 saves was outside this review.
- [Single-firm demand](single-market.md) changes only for one competing student firm. Keep solo and group marks separate.
- The parallel migration check reconciles mapped records and balances offline. Verify host availability separately. Failed connections and queued receipts can still affect work after switching.
- [Training](training-audience.md) uses the existing 2,000-hour support allowance. The eight-product pilot cannot exhaust it with its current audience alone. Avoid using this exercise to infer an optimal IT headcount. See also [customer fulfilment and cash](order-to-cash.md).
