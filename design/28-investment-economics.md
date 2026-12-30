# W12 · IT investment economics

## Release decision

Keep the candidate available for ungraded rehearsal. Hold rank-based grading. The mixed team still won 96 of 96 final-score contests and supply led on cumulative net income in all 96. The final score improved for every investing firm in the matched comparisons, including firms whose income and cash both fell. The scorecard measures more than financial returns. Before assigning marks, review the relative value of capability adoption and realized business outcomes, and how much credit a late recovery should earn.

The score weights, grading modes, product prices, asset lives and transformation budget are unchanged. New enterprise starts use version 3. Older sections keep their earlier rules. No production data was modified.

## Findings and changes

**Pricing.** The case included a minimum operating margin of 2% in each strategy. The engine validated its presence but never used it. Cost leadership could discount using an estimate that excluded overhead, IT operating expenses and depreciation. We apply the existing target to the last four completed quarters. At takeover those are the inherited quarters. Divide total recurring operating costs by units shipped net of returns, then divide by one minus the target margin. This pools volumes over a seasonal cycle. It excludes one-time change costs, interest and income tax. With no retained units the ordinary market limits apply.

The target forms a lower bound on the strategy quote and on individual segment offers, subject to the market price ceiling. Demand responds to the resulting quote through the same market model. Old orders retain their agreed prices. The score audit reconstructs the cost and volume from previous income statements and order lines. The margin is a pricing objective. Current costs, scarcity, customer losses and market limits can still produce losses. The assumption that firms can pass costs through to customers within the market band needs classroom testing.

**Retirement.** The four inherited register workflows now each account for an assumed 5% of the base outside-services budget, calculated after payroll and the turnover provision. This is a new teaching-case assumption for contracted support and processing, not a vendor licence price. The existing overhead includes these costs from the outset. No extra charge is added. Retiring the inherited register ends the associated contract at that close. Keeping it available for rollback retains the expense. Returning to it or retiring another product yields no such saving. Supplier invoices already have a separate standby charge. Retirement of an application register does not cancel subscriptions for purchased products.

**Labor.** The existing model pays regular staff even when work takes less time. Recruitment, AP staffing, overtime and downtime are separate ledger expenses. Reducing minutes frees capacity. The new runs averaged just 0.35 additional hours saved per firm over ten quarters on the narrowly measured Finance exception tasks, with no difference in paid AP staffing and overtime. This provides little evidence on firm-wide productivity. Do not extrapolate those hours to the workforce. Assess additional work queues and realistic workloads before attaching monetary value to other productivity gains.

**Student view.** Operations → System implementation → Implementation results now shows target and quoted prices, gross profit, depreciation, change costs, capital payments, savings on retired contracts and cash before financing. The standby decision displays the contract amount before retirement. The table compares actual periods. The research runner alone uses a second company trajectory to estimate incremental payback.

## Matched investment results

Each comparison uses the prepared W11 plan against the same team making no new decisions. The other five teams pursue their usual policies and may respond to changed outcomes. We use the original seat assignment, two support settings, varied strategies and a shared cost-leadership strategy. Each of six plans has four comparisons. These are deterministic scenario checks. Version 2 reproduced the 24 W11 net income differences within five cents and score differences within 0.00001 points.

| Ten-round difference from holding | W11 | W12 |
|---|---:|---:|
| Higher final score | 24/24 | 24/24 |
| Higher net income | 2/24 | 12/24 |
| Positive cumulative cash before financing | 8/24 | 12/24 |
| Mean net income change | −$1,584,882 | −$97,676 |
| Mean cash change before financing | −$1,047,764 | −$152,024 |
| Mean additional revenue | $5,876,840 | $4,924,881 |
| Mean additional materials cost of goods sold | $3,777,722 | $1,693,259 |

The prepared plans keep the inherited registers on standby. The difference between versions therefore measures the pricing change for both investors and controls. Incremental units shipped averaged 31.87 versus 67.61 previously. The improvement came with lower incremental volume and better contribution from sales. Average new capital payments remained $2.088 million. Depreciation averaged $1.980 million, recurring IT expense $1.704 million and change expenses $201,000. Training accounts for $159,173 of the latter. Average inventory carrying expense fell by $44,732, downtime by $212,035 and recruitment by $147,907 relative to the controls. Return credits fell by $365,930 and are included in net sales.

| W12 plan | Mean incremental income | Mean incremental cash | Sustained cash recovery |
|---|---:|---:|---|
| Cost | +$343,455 | +$2,803,682 | R5 or R7 |
| Supply | +$538,808 | +$1,041,785 | R10 |
| Mixed | +$381,340 | +$264,845 | R10 |
| Customer | −$475,741 | −$1,143,963 | Beyond observed window or never |
| People | −$958,977 | −$1,706,167 | Beyond observed window or never |
| Rollout | −$414,943 | −$2,172,327 | Beyond observed window or never |

Cash includes collections, supplier payments, other operating flows and investing cash. It excludes financing. Payback is the first positive cumulative difference that stays nonnegative through round ten. Eight of twelve recoveries first occurred in the last round. Unsettled invoices and inventory affect that date. No terminal asset sale or future collections are assumed. Earlier collections can improve cash without changing revenue. Depreciation reduces income while capital installments reduce cash.

## Alternatives and competition

* In a separate retirement comparison all firms retire eligible inherited registers in round seven. All 24 firms gained income relative to retaining standby. This scenario includes market responses to changes in costs as well as the saved contracts. It does not test the value of rollback during a failure.
* For the mixed team alone, postponing register deployment one quarter reduced ten-round net income by $608,000–$714,000. Using standard integration reduced connected dispatch from four quarters to two. Omitting Workday increased net income by roughly $95,000–$122,000 and reduced final scores by 0.43–0.63 points. The retraining target also changes in that branch.
* In the 96 main contests the mean-score rule split wins equally between supply and mixed. The rollout team's mean final score was 46.75 with a neglected error, 54.44 after mapping repair alone, 59.62 with full recovery and 59.86 when prepared. The ten-round averages for full recovery and preparation were 49.42 and 50.97.

## Evidence and reproduction

[Financial comparisons](28-economics.csv) use USD for money. Expenses are positive when they increase. The first eleven income lines reconcile to net income using revenue less costs. Detail columns overlap those lines. Shipped units, hours saved, final score points and rounds are separate measures. The base rows compare investing with holding. Retirement rows compare retiring with the prepared plan. Cash columns accumulate quarterly differences. A blank payback means no sustained recovery in the observed window. Floor quarters count strategy quotes raised by the pricing rule.

[Deployment and scope](28-scope.csv) reports absolute outcomes for the mixed firm. [Classroom replay](28-pilot.csv) reports leaders and rollout scores by contest. Common means everyone chooses cost leadership. Limited denotes constrained support. Seat rotations repeat case assumptions. These results cannot establish student behavior or a universally optimal strategy.

Run from backend. Raw files include individual quarterly decisions, cash and income data for the matched runs.

```sh
export PYTHONPATH=.
python3 scripts/w12_economics.py 2 > /tmp/v2.csv
python3 scripts/w12_economics.py 3 > /tmp/v3.csv
python3 scripts/w12_economics.py --bridge /tmp/v2.csv /tmp/v3.csv | diff -u ../design/28-economics.csv -
python3 scripts/w12_economics.py --scope | diff -u ../design/28-scope.csv -
python3 scripts/w12_economics.py --pilot > /tmp/classroom.csv
python3 scripts/w12_economics.py --pilot-summary < /tmp/classroom.csv | diff -u ../design/28-pilot.csv -
python3 -m pytest -q tests/test_economics.py tests/test_operating_value.py tests/test_w11_pilot.py
```

## Verification

Targeted backend suites passed 117 and 104 tests plus nine PostgreSQL instructor-start checks. The retirement tamper test initially called the transaction projection. It passed after directing the assertion to the administration subledger that validates these contracts at close. The final Chromium journey verified the investment results, phone-width layout and grade export. Five frontend tests, lint and the production build passed. The bundle-size warning remains. This was a targeted regression run and did not test classroom concurrency.
