# Can warehouse and sales records replace two score estimates?

**Keep the current v7 grade rules.** Use count differences and dispatch outcomes as student diagnostics. A team can correct a warehouse error or ship more orders without changing the two estimates we examined. Stock counts are optional, and the sales records contain no customer delivery dates. Both limitations matter for grading.

## Reproduce the comparison

From `backend`, run the [review script](../../backend/scripts/review_stock_sales.py) with the backend test dependencies installed.

```sh
PYTHONPATH=. python3 scripts/review_stock_sales.py --csv /tmp/stock-sales.csv
```

The [paired results](stock-sales-review.csv) cover both class sizes. The script builds fresh Quellis 0.9 v7 sections in memory. One section has one student firm, the other has six. The named opening companies rotate across the four [calibration strategies](../../backend/scripts/e6_calibration.py). Each orders Kingdee with automation in Q1, runs in parallel and orders integration in Q3, then switches in Q4 and orders AI invoice processing. Service interruptions are off.

For each of ten quarters, copy the entire opening market and close it three ways.

1. Automatic route, no count.
2. Automatic route, paid count.
3. Manual route, paid count.

Only the automatic branch continues, with counts in Q3 and Q7. The other counts are observations made on disposable copies. They cost $2,500 each in those copies. This design isolates a single change at a time and excludes the cumulative effects of running a manual warehouse for ten consecutive quarters.

The script checks identical demand, customer order inputs, price, suppliers, signed receipts, opening balances, production, live investments and capabilities. It checks the stock and order roll-forwards, the published fill rate when demand exists, and absence of count observations when no count took place. Synthetic checks cover empty activity, skipped counts, phantom stock and a corrupt closing balance. Two runs produced identical CSVs and summaries.

The 70 firm-quarters include 21 negative controls in Q1–Q3 before integration. The two counted routes produced identical warehouse and sales reports in those controls. The remaining 49 compare a connected ERP with the manual route. Current `inventory_accuracy` and `on_time` were unchanged across all three branches in every comparison. Other outcomes, including fill, sales and expenses, can change.

## Results under the existing scales

Means below give equal weight to eligible firm-quarters in Q4–Q10. Points are the direct contribution to a 100-point firm score if the candidate replaced the named measure, keeping its current scale and weight. These are sensitivity calculations only. They exclude any resulting changes in costs, other KPIs, ranks or future decisions.

| Six-firm market | Paired observations | Manual | Connected | Change in direct points |
|---|---:|---:|---:|---:|
| Current inventory estimate | 42 | 86.70% | 86.70% | 0 |
| Raw stock agreement before correction | 12 | 77.35% | 100.00% | +1.291 |
| Warehouse receipt agreement | 42 | 99.39% | 100.00% | 0 |
| Current on-time estimate | 42 | 83.02% | 83.02% | 0 |
| New units shipped in the order quarter | 42 | 80.60% | 85.62% | +0.605 |
| New orders shipped in full in the order quarter | 42 | 77.89% | 83.45% | +0.831 |
| Existing order fill rate, including prior backlog | 42 | 86.72% | 91.69% | +0.373 |

The one-firm comparison gives a different result. In all seven connected quarters, shipments went to older orders and **zero new units shipped during the order quarter** under either route. The current on-time estimate averaged 84.25%, worth 2.545 points. Both dispatch alternatives would earn zero. Connected fill averaged 17.90% versus 17.61% manually. Pre-correction stock agreement rose from 86.46% to 100% on seven eligible pairs, worth an additional 0.865 points. These are deterministic outcomes for two particular market and demand profiles. They cannot isolate a general effect of class size.

## Inventory accuracy

[Warehouse accounting](../../backend/app/transformation/physical_stock.py) uses one aggregate raw material balance. Reconstruct the uncorrected book quantity as opening record plus warehouse receipts minus issues. On a counted close, adding the signed correction gives the physical count. Agreement is one minus the absolute difference divided by the larger quantity. A positive book balance against zero physical stock earns zero agreement. No count or two empty balances yield a missing observation. The CSV leaves missing values blank. Quantity columns use thousandths of a unit.

In 30 of 42 connected six-firm observations **both balances were zero**. The manual branch had positive book stock against physical zero in those same cases. The table uses the 12 pairs with defined agreement on both sides. For example, in Q4 firm 1 had 1.153 recorded units and a correction of −1.153 manually. The connected count found zero against a zero record. A perfect score for two empty balances would reward depletion. A zero grade would penalize a correct record.

* **Count incentives.** A score based on the corrected balance makes every successful count appear perfect whenever stock remains. A voluntary pre-correction count lets students choose which quarters to expose. Carrying forward a favorable old score would reward avoiding counts.
* **Alternative evidence.** For warehouse receipt agreement, subtract total absolute discrepancies between warehouse and signed quantities from signed volume, divide by signed volume and floor at zero. No signed volume gives no observation. This captures entry quality and misses inherited balance errors. Both routes reached the existing 99% ceiling in all 49 connected comparisons despite a measurable difference in every pair.
* **Grade dependency.** The internal-process measure is worth up to two points, with a 70% floor and 99% ceiling. [The operating engine](../../backend/app/transformation/competition.py) also uses estimated accuracy in unit running cost. Count fees, corrected purchase plans and resulting material shortages already have economic consequences. Replacing the proxy requires a separate decision about the unit cost adjustment, capability attribution and external KPI adjustments.

Before grading, trial common independent audits scheduled for all firms. Keep the pre-correction observation and quantity exposure. Report missed counts and empty inventory separately. Test a multi-quarter rule with minimum exposure and review how depletion, lot size and changes in purchase volume affect it. An aggregate balance cannot establish SKU or location accuracy.

## On-time delivery

[Order fulfillment](../../backend/app/transformation/fulfillment.py) records origin quarter, quantities reserved, picked, shipped, carried, cancelled and damaged. It has no committed delivery deadline or confirmed arrival. The two candidates use only orders originating this quarter. One divides their shipped units by their ordered units. The other counts orders fully shipped divided by all new orders. Both keep unshipped demand in the denominator and return missing with no new orders. Damage returns still count as shipments. Neither establishes when goods reached customers.

* **Overlap.** In 28 of 42 six-firm connected closes, new-unit dispatch equaled the existing fill rate. Both improved together in 35 of 42 comparisons. Adding the two mean gains would credit roughly 0.98 firm points across the two measures for the same route change. Current on-time credit spans 70–98% and contributes up to five points. Fill already contributes up to 3.75.
* **Incentives.** A new-order metric favors serving current demand ahead of overdue customers if priority becomes configurable. The current first-in, first-out rule prevents that tactic. A whole-order metric is sensitive to the simulator's ten-unit lot splitting. A shipped-only denominator would hide cancellations and products that never left the warehouse.
* **Required evidence.** Record the original promised date at acceptance, planned and actual dispatch, customer arrival, quantities accepted, returns and cancellations linked to each order line. Retain partial deliveries and late confirmations across closes. Assess orders due in the period and publish missing confirmations and prior backlog separately. Preserve original commitments to prevent resetting deadlines. Test the metric alongside fill across demand and capacity profiles before allocating score weight.

For a student exercise, compare [inventory corrections](inventory.md) with [order fulfillment](order-to-cash.md) and open [score evidence](scorecard.md). Ask which effects the documents establish, which are modeled, and what extra information would support a delivery promise.
