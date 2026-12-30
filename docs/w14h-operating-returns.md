# W14H · Manufacturing and customer service returns

New enterprise simulations use operating_returns_v1. Existing sections retain their original rules. The grade comparison group identifies the version and the engine refuses to load a checkpoint with different rules. All KPI weights, perspective weights, segment weights, strategy multipliers and integration events remain unchanged.

## What students can observe

* Previously, reaching 15% effective production execution cleared all accumulated yield deterioration. Now each elapsed round reduces yield by 0.3 percentage points multiplied by the fraction of execution capability still missing. At 40% effective execution, five elapsed rounds cost 0.90 points of yield. Process and quality improvements still add their own benefits.
* Previous orders, returns and delivery performance establish reliability. Actual adopted capabilities for handling cases, customer records and portals determine the estimated fraction of problems recovered. Service experience from 50% to 100% now maps to the full market scale. Previously perfect experience reached just 0.42. This affects demand through preference and pricing through the existing evidence from closed rounds. There is no new premium or automatic sale.
* A buyer stops giving extra preference when the service target is met. Previously exceeding the target reduced preference. The same rule covers all competing firms including incumbents from R1. The four inherited quarters remain unchanged.
* In Dashboard → View score evidence, inspect Production yield and Operating margin. The latter explains customer preference and the pricing evidence. Recovery remains an estimate. Individual repeat orders are not modeled.

## Ten-round results

Six seeded firms each face the same five rival plans in matched comparisons. Each firm's index averages ten closes. Totals below average the six firms. The [summary](w14h-summary.csv) includes individual indices and operating outcomes.

| Strategy and portfolio | Prior index | New index | New net income over ten rounds |
|---|---:|---:|---:|
| Cost leadership, ERP and integration | 51.263 | 51.115 | $7.93M |
| Cost leadership, plant package | 53.101 | 52.264 | $10.85M |
| Cost leadership, service package | 51.565 | 51.471 | $7.23M |
| Intimacy, ERP and integration | 51.916 | 51.830 | $9.82M |
| Intimacy, plant package | 53.498 | 52.679 | $11.89M |
| Intimacy, service package | 52.240 | 52.352 | $9.44M |
| Intimacy, service package with reliable integration | 52.674 | 52.720 | $10.02M |

The aligned comparison splits three wins each. Service wins Ampfield, Kestrel and Brimstone. Manufacturing wins Cellmark, Northstar and Helio. The original 0.860-point lead for manufacturing becomes a 0.088-point lead for service. Within intimacy, the plant lead falls from 1.257 to 0.327. Removing the focal service firm's scheduled R8 connection delay reverses this to a 0.041-point service lead. Even then, the plant still makes more money. The service package beats its own core on the index but loses $0.38M in net income with the interruption. These comparisons describe one schedule and one set of portfolios.

## Candidate checks

The numbered rows in the summary are exploratory replays, each comprising six portfolios, six firms and ten rounds. The original and selected versions also include the reliable connection, MES alone and CRM alone.

1. Proportional yield deterioration alone reduced the within-intimacy gap to 0.682.
2. Adding a separate service pricing formula that scaled from zero at 75% experience to the full rate at 95% reduced service net income from $8.50M to $8.24M.
3. Adding the wider service preference scale to candidate 2 improved that result to $8.89M.
4. Using the wider scale with the existing price rule instead raised service net income to $9.69M. Retain the existing pricing rule.
5. Removing the penalty for exceeding service needs for student firms changed little. Apply the same rule to incumbents for a fair comparison.
6. A steeper 60–90% service scale for student firms widened the within-intimacy gap. Discard it.

The selected version uses candidate 5 with the same target treatment for incumbents. Reproduce the final and prior versions from backend with the commands below. Each run verifies cumulative indices, weighted points, operating profit and score bridges, yield attribution and downloaded income statements.

```sh
python3 -m scripts.w14f_trace --operating-returns > ~/projects/MIS-Sim-W14H-rounds.csv
python3 -m scripts.w14f_trace > /tmp/w14h-original.csv
```
