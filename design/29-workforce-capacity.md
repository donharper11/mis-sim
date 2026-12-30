# W13 · Workforce productivity and capacity

## Student journey

At takeover, open Workspace → HR → Department workload or browse the company files. Four inherited quarters give 24 records. Download the table to compare volume, effort and paid costs. After a close, use Operations → System implementation → Implementation results. Choose a department and an earlier round. Identify which tasks changed, whether backlog fell, and whether the firm paid less overtime. Compare the income statement and delivery records before attributing the change to IT.

The new rules apply to enterprise starts on version 4. They keep the W12 margin policy, original score weights and the separate supplier invoice queue. Older sections keep their existing checkpoints. The classroom software calculates these outcomes at close. The controls for activation, training, integration and guides remain in their existing locations.

## Work estimates

The firm sells aggregate production units and processes consolidated documents. The following are teaching-case estimates. They cover selected work within a quarter. The time estimates and capacity limits remain to be validated with an instructor. Each exception adds two hours of follow-up. Exception counts refer to work for the named team. One discrepancy can require both purchasing follow-up and a management review.

| Work queue | Recorded volume and manual effort | Exceptions | Quarterly capacity per regular seat |
|---|---|---|---|
| Sales | 3 hours per unit newly ordered and 1 hour per order row including carried orders | Open or cancelled order | 15 hours in sales and marketing |
| Purchasing | 8 hours per supplier receipt lot | Price or quantity discrepancy | 22 hours in procurement |
| Warehouse | 3.5 hours per unit shipped and 1 hour per receipt | Recorded versus signed quantity differs | 30 hours in outbound logistics |
| Finance | 7 hours per customer invoice and 5 per collection | One overdue balance review if applicable | 7 hours in finance |
| HR | 30 minutes per regular employee and 26 hours per replacement | None | 40 hours in HR |
| Management | 2.5 hours per supplier receipt, order row, customer invoice and collection | Purchasing and warehouse differences | 3 hours per operations employee for oversight |

The effective capability after deployment and adoption determines time saved. The strongest relevant specialist capability covers up to 35% of routine time. Examples include CRM in Sales, supplier collaboration in Purchasing, inventory tracking or AI quality inspection in Warehouse, consolidation in Finance, recruiting in HR and analytics in Management. Workflow automation can cover another 10%. Knowledge tools can reduce lookup by up to 12% of manual time and collaboration can reduce handoffs by up to 13%. The components apply to different parts of new work. Prior backlog retains the effort originally assessed. Finance invoice guide permissions govern only the original supplier exception tasks.

## Operating consequences and limits

* Opening minutes plus new effort equal completed minutes plus closing minutes. Work cannot transfer across departments. These are aggregate effort balances. The system does not assign each open task to a named worker or reverse transactions that already closed.
* Every 40 hours of opening backlog books a one-week agency assignment, up to two per department. The case assumes a 480-hour quarter. Agency rates use 125% of loaded hourly cost. Overtime is capped at 20% of the allocated regular hours and uses 150% of hourly wages. The firm distributes overtime pay across the regular staff in the relevant payroll group, with cents assigned deterministically. Existing supplier invoice overtime stays with the Finance duty officer.
* Overtime appears on payslips and posts once to overhead. Agency staff are contractors and stay outside employee headcount. Regular salaries remain payable. Staff replacement follows observed departures. Temporary staffing is automatic. Teams have no additional permanent hiring or firing controls in this version.
* Each of Sales and Warehouse carrying at least eight hours of work delays the following quarter's dispatch by one day. These delays affect shipment dates, on-time measures and subsequent customer experience. The other queues affect available time, backlog and expense. The model uses recorded errors and differences, with no additional random error rate or direct scoring bonus.
* Each close rebuilds these queues from orders, receipts, payroll, hires and deployed capabilities, checks the carried balances, and reconciles pay against the ledger. The export uses minutes and cents. The comparison screen uses hours and USD.

## Calibration

The [24 matched investment comparisons](29-capacity.csv) repeat the W12 prepared policies and one-firm holdouts. Each team has four comparisons covering both support settings and both strategy assignments. Figures below are ten-quarter means per firm. Hours saved estimate manual effort avoided on the actual workload. Overtime and cost changes compare two companies whose activity can differ.

| Plan | Hours saved | Overtime change in hours | Overtime and agency cost change |
|---|---:|---:|---:|
| Cost | 120 | +83 | +$1,684 |
| Customer | 227 | −177 | −$3,699 |
| Supply | 534 | +50 | +$1,036 |
| People | 604 | −216 | −$4,510 |
| Mixed | 993 | −81 | −$2,081 |
| Rollout | 719 | −250 | −$5,203 |

Across all comparisons, firms saved an estimated 533 hours and paid $2,129 less for overtime and temporary help on average. The earlier 0.35-hour finding concerned a different task set, supplier invoice exceptions alone. The two estimates cannot be interpreted as a productivity growth rate. Paid labor fell in 18 cases, net income increased in 12 and cumulative cash before financing improved in 10. All 24 improved their final scores. A negative change in delay means fewer days of dispatch delay across the observed quarters.

In the [tool exercise](29-tools.csv), the cost team chooses operational excellence and improved decision making and buys the same four tools in round four. Deployment varies in round five. During rounds five to ten the all-tools branch saved an estimated 2,467 hours against its own manual workload and paid $20,965 in overtime and agency costs. The purchased-but-idle branch saved 147 hours from its other systems and paid $25,612. Work volume differed between branches. Tests also hold transactions and payroll fixed while varying capability. Disabling Finance guide access reduced supplier exception savings from 528 to 264 minutes without disabling collaboration or unrelated work.

In the [96 classroom contests](29-pilot.csv), mixed portfolios won 66 final scores and supply won 30. Ten-round mean wins split 48 each. Supply still led on cumulative income in every contest. The rollout team's final score averaged 47.07 when the mapping error went unresolved, 54.64 after correcting mapping, 59.76 after full recovery and 59.99 with preparation. Shared case inputs and seat rotations make these deterministic checks. They do not establish competitive fairness or student understanding.

**Recommendation** Keep rank-based grading on hold. Rehearse with instructors and groups, especially cases where rising demand absorbs the time saved. Verify the assumed work rates and whether students can explain the score versus income difference before adjusting weights.

## Reproduction

Run from backend with a fresh frontend build and WORKSPACE_DIST set for the Chromium journey.

```sh
export PYTHONPATH=.
python3 scripts/w13_capacity.py > /tmp/work.csv
python3 scripts/w13_capacity.py --summary < /tmp/work.csv | diff -u ../design/29-capacity.csv -
python3 scripts/w13_capacity.py --tools | diff -u ../design/29-tools.csv -
python3 scripts/w13_capacity.py --pilot > /tmp/pilot.csv
python3 scripts/w12_economics.py --pilot-summary < /tmp/pilot.csv | diff -u ../design/29-pilot.csv -
python3 -m pytest -q tests/test_department_work.py tests/test_workspace_journey.py
```

Targeted suites passed 117 and 108 tests, plus nine isolated PostgreSQL checks. A final 14-test rerun included the Chromium journey with the inherited records and phone-width comparison. Version 3 reproduced the W12 financial comparison file exactly. Frontend lint, five frontend tests and the production build passed with the existing bundle-size warning. Classroom concurrency and physical devices were outside this exercise.
