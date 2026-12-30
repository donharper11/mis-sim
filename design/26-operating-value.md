# W10 · Competitive balance and operating value

## Decision

Use the candidate for an ungraded group pilot. Keep the four scorecard perspectives, KPI weights and grading modes unchanged. The six investment paths can all win. Customer relationship management (CRM) still wins every final-round comparison in the assigned-register-only scenario. Before counting rank toward grades, rehearse the intended class size with teams free to combine modules and vary training, staffing and timing. Check whether students can explain a change using their own registers. Review mixed portfolios, cash constraints and delayed adoption if teams consistently converge on CRM.

## What students can verify

Open Operations → System implementation → Implementation results after a close. Compare a quarter before deployment with a later quarter. The three additional groups report customer experience, delivery and collections, and staffing and plant operations. The comparison includes changes in demand, staffing and competitors. It cannot isolate the effect of a purchase by itself.

The following paired examples start from the same inherited company and successful mapping test. One branch deploys and one continues on the previous system. These are simulated examples from the first deployment quarter of each test. Go-live dates differ.

| Deployment | Example of operational evidence |
|---|---|
| Salesforce orders | Estimated service recovery covered 2.75% of prior demand. Modeled churn moved from 6.72% to 6.61%. |
| Oracle SCM inventory | Damaged units fell from 2.833 to 2.664. Stocks, shipments and returns remain in the physical flow. |
| Workday employees | Screening saved $13,941.53 in recruitment expense. The net expense posts once. |
| Kingdee receivables | One invoice collected a quarter sooner reduced overdue balances by $789,434.97. This changes cash timing without a second sale. |

## Operating assumptions

These coefficients describe the teaching case. They are estimates and make no claims about real vendors. Capabilities use the existing deployment, configuration and adoption rules. No product earns a fixed score bonus.

* Customer experience uses the previous quarter. Reliability is the on-time fraction multiplied by shipments net of returns divided by opening backlog plus new demand. The two rates estimate overlap across different shipment cohorts. With no demand use 80% and zero recovery. Case handling, customer records and portal access recover 50%, 30% and 20% of the unreliable share at full effectiveness. Recovery changes the estimated experience only. It leaves returns and missed promises intact.
* The market service attribute centers on 30% at 80% experience with slope 0.60. Portal convenience has weight 0.10. The separate segment signal excludes customer records, cases and customer analytics. NPS starts at 12 and adds 60 times the positive difference between experience and 50%. Base churn is 6% plus 0.04 times the gap below 80% experience, plus 0.008 times fatigue, less up to 1.6 percentage points for predictive retention. Existing bounds and external effects still apply. Customer records enter retention once through service recovery.
* Route planning combines transportation capability and half of inventory tracking, capped at one. It recovers a fraction of manual dispatch losses within capacity, checks selected manual discrepancies against signed receipts and shortens selected routes by one day. Selection is deterministic. The damage interval scales by one plus routing plus half the learning share. Learning combines learning management and half of core HR, capped at one.
* Recruiting plus half of core HR, capped at one, can save up to half of actual replacement expense. No vacancies means no screening savings. Existing uptime and downtime measures appear alongside the labor outcomes.
* Financial consolidation and half of planning capability proxy for reminder coverage, capped at one. Standard collections use cumulative rounding over invoices that would otherwise pay late. Each accelerated invoice ID links to its receipt. Explicit follow-up already collects these balances and receives no additional benefit. A future catalogue could model collections automation separately.

New enterprise sections use version 2. Inherited operating quarters supply the opening evidence. Earlier sections retain their original rules. Stored work shares are checked during transaction replay. The score audit reconstructs experience from prior order lines. The grading comparison group distinguishes versions. No database schema or production data changed.

## Results

The [six-firm data](26-operating-value.csv) repeat the [W9 design](25-workspace-readiness.md) with six seat rotations, two support settings and five variants. The [four-firm check](26-four-firms.csv) rotates four consecutive paths from the same six, shares ERP orders for non-order teams and uses strategy shifts one and three. Each path appears 16 times across 24 competitions. Four-firm opponent combinations are limited by the rotation. Cases share a disruption schedule and are deterministic sensitivity checks.

| Investment | Six firms, final wins | Six firms, ten-round mean wins | Mean final score / 100 | Four firms, final wins |
|---|---:|---:|---:|---:|
| Salesforce orders | 20 | 18 | 56.73 | 8 |
| HubSpot orders | 16 | 16 | 56.15 | 4 |
| Kingdee orders | 2 | 6 | 54.25 | 0 |
| Oracle SCM inventory | 10 | 8 | 54.98 | 8 |
| Workday employees | 8 | 8 | 53.79 | 4 |
| Kingdee receivables | 4 | 4 | 54.13 | 0 |

CRM final wins fell from 60 to 36 of 60. Mean-score wins fell from 52 to 34. With shared order automation and standard strategies, the Salesforce lead over Kingdee orders narrowed from 7.39 to 2.61 final points. When teams deploy only the assigned register, three teams remain on spreadsheet dispatch and CRM wins 12 of 12. With shared orders and late specialist purchases, all six paths win twice each. Changing the grading mode alone leaves an advantage.

Across the six-firm cases, SCM averaged 77.3% on-time delivery, Workday averaged 53.3 departures and Kingdee receivables averaged $1.55 million overdue. Other paths averaged $2.50–2.69 million overdue. These are portfolio comparisons. The paired tests above isolate deployment more closely.

CSV points decompose final scores. Net income sums ten quarters in USD millions. Departures, recruitment expense in USD, returned units and corrected discrepancies sum rounds 6–10. Delivery and overdue balances in USD average those rounds. Late deployments include pre-deployment quarters in this window.

## Reproduction

Run from backend with PYTHONPATH set as below. For the browser test set WORKSPACE_DIST to the absolute path of a fresh frontend build with Playwright Chromium available.

```sh
export PYTHONPATH=.
python3 -m pytest -q tests/test_operating_value.py tests/test_workspace_journey.py
python3 scripts/w9_competition.py --calibrated > /tmp/w10.csv
python3 scripts/w9_competition.py --summary < /tmp/w10.csv | diff -u ../design/26-operating-value.csv -
python3 scripts/w9_competition.py --four-firm > /tmp/four.csv
python3 scripts/w9_competition.py --summary-four < /tmp/four.csv | diff -u ../design/26-four-firms.csv -
python3 scripts/w9_competition.py > /tmp/legacy.csv
python3 scripts/w9_competition.py --summary < /tmp/legacy.csv | diff -u ../design/25-workspace-competition.csv -
```

The two calibrated matrices checked 4,560 firm-rounds, including score reconciliation and checkpoint replay at cutover. The v1 aggregate CSV reproduced W9 exactly. Both older V9 continuations from 5fa3935 matched. Targeted backend runs passed 117 and 113 tests, with nine additional PostgreSQL instructor-start checks. The browser test covered 1,280 and 390 CSS pixels and grade export. Five frontend tests, lint and the production build passed. Vite warned about bundle size. W10 did not repeat the complete W9 regression suite or test classroom load.
