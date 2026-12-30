# W14C · Strategy economics and competitive balance

## Decision

Keep the score weights and current price floor for now. Test whether firms should need to demonstrate value to sustain a segment preference or price premium. A strategy choice currently buys much of the commercial advantage before implementation. In four of six firms, differentiation with no purchases beats cost leadership with the full reference rollout. Kestrel and Helio are the exceptions. This is a comparison within each seat against fixed rival plans.

## Results

Six seeded Quellis companies, four inherited quarters and ten scored rounds under W14B. Each row compares the focal company under two plans. Rivals follow the [reference](w14-diagnostics.md) and respond through the market. All figures are simulation results. Scores average completed rounds on a 100-point scale.

| Focal portfolio or market test | Cost leadership | Differentiation | Difference |
|---|---:|---:|---:|
| Kingdee, Salesforce and integration | 47.47 | 51.66 | +4.19 |
| No new purchases | 43.64 | 47.66 | +4.02 |
| Supply chain suite in place of Salesforce | 45.65 | 48.76 | +3.11 |
| Reference with break-even margin target | 46.97 | 51.46 | +4.49 |
| Reference with 5% margin target | 48.46 | 51.97 | +3.51 |
| Reference with discounts beyond ideal receiving flat utility | 47.25 | 51.24 | +3.99 |

Implementing the reference rollout raises the index by 3.83 points for cost leadership and 4.00 for differentiation compared with each strategy's own no-purchase case. The simulation rewards implementation. The advantage from the strategy choice is comparable in size. Under the supply chain plan, Kestrel earns 0.44 more with cost leadership. The other five firms still prefer differentiation.

## Where the 4.19 points come from

We switched three parts of the model separately and together, then averaged the marginal effect of each switch over all six possible orders (Shapley decomposition). This allocates interactions once. Results apply to the reference technology portfolio and rival field.

| Switch from cost leadership to differentiation | Index points | Ten-round net income change per firm | Units shipped change |
|---|---:|---:|---:|
| Pricing policy | +2.131 | +$4.84M | −129.65 |
| Segment affinity | +1.892 | +$2.81M | +38.77 |
| Technology family weights and aligned objective | +0.163 | +$0.16M | +7.32 |
| Total | +4.186 | +$7.81M | −83.56 |

The last row of inputs measures the difference between two aligned strategies using the same technology. It does not measure the entire value of technology, training or stakeholder fit.

The same gap can also be traced through the scorecard. Operating margin alone contributes 3.047 of the 4.186 points. This is an alternative accounting of the same effect. Do not add it to the strategy decomposition. Average quarterly operating margin rises from 5.15% to 10.63%. Over ten rounds, average shipments fall from 1,730.54 to 1,646.98 units and net income rises from $2.10M to $9.91M. Lower volume can help delivery and supplier fill under capacity constraints. The margin calculation uses quarterly results, so it differs from a ratio of ten-round totals.

### Model mechanics

* In competition.py, strategy_affinity multiplies the utility of a firm's offer by 0.85 plus 0.30 times the strategy's segment affinity. For Innovation and EV the multiplier moves from 0.955 to 1.120 immediately. Customer choice then raises utility to a segment-specific power and includes prior share inertia. This preference exists even without a deployment.
* Price policy applies premiums to absolute quality, service and innovation levels, including inherited strengths. Cost leadership passes through 65% of positive estimated cost advantage. Differentiation passes through 10%. The quoted average price factor is 102.44% versus 107.68% of the market reference after segment adjustments and demand weighting.
* economics.quote uses four quarters of operating costs and kept shipments. The 2% margin target raised 235 of 240 cost-leadership offers and 50 of 240 differentiation offers above the prices implied by the policy, offsets and ordinary market limits. Segment offers are counted equally. The target cannot guarantee a realized margin. An exploratory attempt to bypass the floor failed the score evidence check and was excluded. The reported tests retain the audited formula with 0%, 2% and 5% targets.
* segment_utility uses absolute distance from an ideal. Discounts beyond the ideal reduce utility for 81 cost-leadership offers and zero differentiation offers. Flattening that penalty across the market reduces the gap by only 0.19 points. The model represents preferences rather than an independently estimated willingness-to-pay curve.

## Next experiment

Keep the inherited firm and competitive field intact. Compare immediate positioning with a smaller initial preference that grows or erodes with prior delivery, returns, service recovery and demonstrated segment capabilities. Compare premiums based on inherited strengths with premiums sustained by recent outcomes relative to competitors. First test these independently. Protect the value of an established brand and avoid rewarding an application purchase twice.

Check whether a cost leader with efficient operations can outperform a poorly executed differentiation strategy, and whether a well-executed differentiator can still profit from better service. Repeat across all four strategies, alternative rival fields and underinvestment. Inspect profit, demand, service and the cumulative index for every firm. Equal scores are not the objective. No runtime settings changed in W14C.

## Reproduction and checks

From backend run

```sh
python3 -m scripts.w14c_strategy > strategy.csv
python3 -m scripts.w14c_summary < strategy.csv > summary.csv
python3 -m pytest -q tests/test_w14c_strategy.py tests/test_economics.py tests/test_score_evidence.py
```

The [summary](w14c-summary.csv) contains 18 cases × six focal companies × ten rounds. The standard masks add 1 for differentiation pricing, 2 for its segment affinity and 4 for its family weights, objective fit and innovation objective. Mask 0 is cost leadership with operational excellence and 7 is aligned differentiation. Intermediate masks are offline diagnostic cases. The supply alternative purchases in round 2, tests inventory in round 5 and deploys in round 6. Other investment choices remain the same. The margin and discount tests change the entire market after handover. Each run starts from a private copy.

Company columns contain final cumulative scores. Demand, segment volumes, shipments, net income and revenue are ten-round totals averaged across companies. Financial amounts use millions of USD. Price and margin are percentages. Counts sum all active segment offers. Other measures average quarters and seats. The points columns are weighted KPI contributions. Every round reconciled to those contributions and the cumulative mean. Four overlapping cases matched W14B across 240 company-round observations for scores, perspectives, shipments and net income to reported precision. These deterministic comparisons are not independent samples.
