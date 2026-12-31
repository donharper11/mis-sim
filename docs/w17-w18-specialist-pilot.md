# Differentiation and Focus | first operating trials

**Research only.** The pilot missed both teaching thresholds. Instructor start clears the experimental setting. The runtime checks it against saved state and excludes it from the inherited year. W16 continues to govern ordinary new enterprise sessions.

## W14–16 independent review

The post-W16 tag preserves the original comparison. The follow-up fixes handle older customer records whose expired accounts were listed in a different order by another worker. Both reconciliation paths still check every row and reject duplicates. Paid priority follows the original backordered order ID, with legacy replay retained. The score evidence panel now reads CRM case work and MES minutes from the actual processes. It separates agreement reviews from other service work. Customer contribution shows account totals, labels the earliest possible review, and links to the original order. A rerun of the 24 full W16 firm trials matched all 240 rows for revenue, net income, round score and cumulative index.

## What changed in the pilot

Each firm has the same four historical quarters as W16. Eligibility uses a deployed application, trained and licensed staff, adoption, process redesign, delegated authority, live inventory, the order feed and integration availability. The model records the prior order IDs and the blocking condition. The evidence check rebuilds the policy at close. No FCLI weights or points change.

* Differentiation with Innovation uses the knowledge system to publish revised packing instructions after damage credits. Coverage reflects the share of prior shipment volume in affected segments times staff readiness. At full coverage the process consumes 5% of dispatch capacity and catches 75% of residual damage. These are trial assumptions. The implementation applies a blended inspection rate to the warehouse. It does not yet represent a redesigned product or a customer paying for certified quality.
* Focus with Customer and Supplier Intimacy uses the SCM inventory register. Among above-average strategy affinities with unmet demand, select the highest affinity, breaking ties by value of unmet orders. Move that niche forward by the trained and authorized fraction of the spot queue. Keep backorders and renewals first. Preserve intake dates, locked quotes, total stock, capacity and within-segment order. No shortage means no priority. This is automatic selection, not a student-selected niche. It generates no additional supply.

## Results

[72 firm trials](w18-trials.csv) compare six starting firms, ten closes, two strategies, three stacks and both workflow settings. Rivals follow common plans. Each stack uses Kingdee ERP and integration. The design stack adds knowledge management. SCM takes over the inventory register. Standard deployment is R5 with an opening connector delay in R8. The index is the arithmetic mean of all ten round scores times 100.

| Strategy | Knowledge | SCM | ERP and connector | Intended stack advantage over the other specialist | Winning firms |
|---|---:|---:|---:|---:|---:|
| Differentiation | 51.054 | 49.097 | 50.195 | +1.957 | 6/6 |
| Focus | 50.561 | 49.845 | 50.395 | −0.716 | 0/6 |

Relative to identical purchases with the new work disabled, inspection adds 0.011 points and $0.046M ten-round profit per firm. Average damaged quantity falls from 7.690 to 7.174 units. SCM priority adds 0.046 points and $0.055M. Only 10 of 36 deployed firm-rounds have a usable connection and qualifying shortage. Most of each cross-stack difference therefore comes from the existing systems and their dependencies.

[42 additional Focus trials](w18-connections.csv) override the focal connector in all windows from R5 on. Delay 0 means always available. Each other setting imposes one quarter of delay. R8 in this experiment differs slightly from the default schedule, which also permits interruptions within other quarters.

| Delayed round | None | R5 | R6 | R7 | R8 | R9 | R10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| SCM cumulative index | 51.122 | 51.083 | 49.447 | 49.549 | 49.808 | 49.731 | 50.807 |
| Ten-round profit ($M) | 8.793 | 8.291 | 7.021 | 7.341 | 7.383 | 7.689 | 8.456 |

A functioning connection can reverse the ranking. Even with that connection SCM trails the default ERP baseline in profit ($9.375M). These are deterministic stress tests with a common rival field.

## Next controlled tests

1. Test an assurance offer using closed lot performance, a buyer's quality preference and the remaining price ceiling. Apply the offer before customer choice. Charge for inspection and track shipped premiums and damage credits. No prior proof means no premium.
2. Test a declared niche and a replenishment commitment against prior shortages. Use existing purchase orders, plant limits, carrying cost and working capital. Compare service to the niche and displaced customers. Preserve promised dates.
3. Compare shared ERP stock, separate SCM and recovery from a delayed connection at the same required service level. Keep delay timing separate from the value of changing the application. Evaluate infrastructure continuity before selecting a default.
4. Require a three-point mean advantage and the expected direction in at least five firms out of six under balanced conditions. Compare aligned means within one point. Stress scenarios may reverse the ranking. Keep this pilot out of grading while those checks fail.

Run from backend with PYTHONPATH set to the current directory.

```sh
python3 -m scripts.w18_trials > /tmp/w18-trials.csv
python3 -m scripts.w18_connections > /tmp/w18-connections.csv
pytest -q tests/test_specialist_workflows.py tests/test_specialist_alignment.py
```
