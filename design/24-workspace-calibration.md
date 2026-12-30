# W8 · Implementation and operating results

## Student walkthrough

After the first student close, open **Operations → System implementation → Implementation results**. Compare the latest round with an earlier close. Start with changed decisions and the work required. Check delivery, completed work and payment timing before drawing conclusions from scores. A comparison within a firm includes changes in demand and competition. Only the offline experiment below holds the starting point and competing decisions fixed.

* New enterprise sections start application adoption and the first two rollout quarters of support and change pressure on operational use. Before deployment or while inactive, technically ready products still incur costs and the existing maintenance floor of 5% of licensed users at 0.30 hours each. Hosts follow technical readiness. A product serving several registers starts its adoption cycle once. Each migration consumes its own project time.
* IT project effort and AP Finance work are separate. Project fees reconcile to cash. Expenses reduce the IT budget and profit after change costs. The scorecard uses operating margin before change expenses. Recurring operating expenses and depreciation can affect that margin. Deployment has no independent score bonus.
* Department training reach uses the largest trained audience within each department and can count training before deployment. The new diagnostic divides trained licences by all deployed non-host licences. Someone using two products counts twice. The adoption estimate weights the simulated work share by department headcount. These are distinct from each other and from transaction counts.
* Supplier invoice controls combine correct automation, cumulative safety and effort saved. The comparison includes incorrect approvals, reversals, retries, overdue amounts and uncompleted work. Processing minutes per completion includes time spent on partial tasks and excludes recovery and project minutes. The share paid divides settlements by settlements plus overdue principal. Empty denominators display N/A.
* The score bridge checks the existing KPI sources, normalization and four equal perspective weights. The new comparison reads committed closes. It never recalculates past training from today's purchases.

## Controlled replay

From backend run `PYTHONPATH=. python3 scripts/w8_calibration.py > /tmp/w8.csv`. Money columns ending in cents are USD cents. Scores and shares are fractions. Run the module implementation and enterprise portfolio tests for lifecycle, reload, historical comparisons and team isolation.

Four strategies × one or six firms × standard or limited support give 16 starts. The focal firm buys Kingdee, Salesforce with 20% training, integration, Workday, knowledge and collaboration tools. It moves supplier invoices to Kingdee, activates the connector and tests all four other registers by round 6. Other student firms hold their decisions fixed. Each start forks into nine paths for rounds 7 and 8. All 288 reported closes and the 96 common lead-in closes pass the independent score bridge for the focal firm. The connection fault lasts one quarter. Other receipt faults for that firm are suppressed. The six-system rollout is a stress test.

Mean differences in overall points out of 100, equally weighted across strategies and staffing settings. Each comparison changes one decision or service condition. The first four compare deployment with continued parallel testing.

| Round 7 change | One firm R7 | Six firms R7 | One firm R8 | Six firms R8 |
|---|---:|---:|---:|---:|
| Salesforce orders | +4.44 | +5.03 | +5.64 | +6.27 |
| Kingdee receivables | +0.85 | +0.94 | +0.88 | +0.88 |
| Kingdee inventory | +0.19 | +1.56 | +0.95 | +1.92 |
| Workday employees | +0.09 | +0.13 | +0.32 | +0.33 |
| Connection fails during parallel testing | −0.57 | −0.39 | −0.23 | −0.05 |
| Connection fails with Salesforce orders vs connected Salesforce | −4.47 | −4.45 | +0.76 | +1.59 |
| Additional training vs Salesforce at 20% | +0.08 | +0.12 | +0.46 | +0.63 |

## Interpretation and calibration decisions

1. **Dispatch dominates these comparisons.** Moving orders with a working connector raised fill by 4.92 percentage points on average in round 7. The manual process delays about 6% of orders, caps output at 380 units and damages more deliveries. Connected dispatch has a 520-unit ceiling. This is a scenario assumption shared by eligible order systems. The gain cannot be attributed to the Salesforce brand. The model does not scale the automated dispatch ceiling continuously with staff adoption.
2. **Recovery takes time.** Losing the connection with migrated orders reduced fill by 5.21 percentage points and added 15.38 invoices to backlog on average. After reconnection, the mean score rebounded above the uninterrupted comparison while 12 extra invoices still waited and the share of principal paid was 9.00 percentage points lower. Inspect both periods. A single score can hide the outstanding work.
3. **Training can be masked.** Additional CRM training cost $10,800. Trained deployed licences rose from 81.92% to 100% despite department reach already being 100%. Estimated adoption rose by 0.48 percentage points immediately and 1.20 the following round. Keep the diagnostic separate from the existing score to avoid double counting.
4. **Staffing matters under simultaneous rollout.** Deploying all four registers and two services together required 263.87 IT hours on average in round 7, including about 11 project hours. The 60-hour case covered 22.74% of work and adoption averaged 19.90%. The 2,000-hour case covered all work and adoption averaged 43.46%. Use limited support for a classroom exercise about sequencing.
5. **Fees are modest.** The four isolated cutovers averaged $93 to $481.50 each, excluding earlier tests, purchases and continuing expenses. They represent incremental conversion labor at $90/hour. Delays and support shortages create more pressure than these fees. Retain the existing rate and score weights for rehearsal. Neither these assumptions nor the unequal impacts have been validated against live classroom behavior.

W9 should include competing teams making different purchases, the impact of a working connector on alternative order products, and a two-round recovery debrief. This calibration uses deterministic paths and passive rival decisions. It cannot establish that every competitive strategy is equally viable.
