# W15A · Where Customer Intimacy earns its return

Audit of 7541b10. No runtime, scoring or saved section changes. The [round data](w15a-returns.csv) cover 96 ten-round focal simulations, 16 conditions across six seeded positions. The baseline uses W15 full rollout and the combined Customer and Supplier Intimacy objective. Kingdee ERP and integration are common. Salesforce owns orders in CRM runs. ERP owns orders in MES runs. Technology activates in round 5. Rival decisions are held fixed by seat and their outcomes respond to the simulation.

## The return

| Stack | Ten-round net income ($M) | Cumulative index | R5–10 net sales ($M) | Mean R5–10 margin | R5–10 fill |
|---|---:|---:|---:|---:|---:|
| Core ERP and integration | 10.865 | 51.340 | 115.332 | 11.54% | 97.72% |
| MES | 11.845 | 51.464 | 121.420 | 12.35% | 96.26% |
| CRM | 12.857 | 53.675 | 125.820 | 12.80% | 93.14% |
| CRM and MES | 13.701 | 53.591 | 131.080 | 13.51% | 90.46% |

These are means per firm. Margins are averaged across firm-rounds, not ratios of summed statements. CRM earned more than MES in five of six seats over the ten rounds. Cellmark earned $0.222M less. CRM beat core in every seat. Net income includes change expenses, financing, depreciation and tax. It is not a discounted investment return. The combined stack has ordinary MES capabilities, with the specialized scheduling workflow still reserved for Cost Leadership.

### Reconciliation from sales to earnings

During R5–10 CRM won 35.86 additional units of new orders versus MES. It shipped 32.30 extra units, had 1.37 more returned and ended with 3.55 more units open. No orders were cancelled. Small opening backlog differences also apply.

| CRM minus MES during R5–10 | Effect ($M) |
|---|---:|
| More volume kept by customers | +3.214 |
| Higher realized net prices and sales mix | +1.185 |
| **Additional revenue** | **+4.399** |
| Additional material cost of sales | −3.213 |
| Spot supply and overtime expense | −0.253 |
| Fixed conversion, carrying and unit expenses combined | −0.064 |
| Lower depreciation | +0.413 |
| **Additional operating profit** | **+1.281** |
| Tax and small change expense difference | −0.256 |
| **Additional net income** | **+1.025** |

The ten-round profit difference is $1.012M after earlier expenses. Additional collections during R5–10 were $3.567M. Closing receivables were $0.831M higher. The balance includes opening receivables. Cash collections and sales are different periods of the same business cycle.

The sales split uses the midpoint method within each matched seat and quarter. Multiply the change in kept units by mean realized revenue per kept unit. Multiply the change in that price by mean kept units. The two sum exactly to the revenue difference. Material costs consumed 73% of extra revenue. About $1.797M of that cost difference is volume and $1.416M is higher material expense per kept unit, including mix and inventory effects.

**Score implication.** The financial perspective averaged 83.89 for CRM versus 83.56 for MES during active rounds. That contributes only 0.05 points to the cumulative gap (0.333 × 25% × 6/10). Lower unit costs favor MES. The 15% margin ceiling applied to 10 of 36 CRM quarters and 7 of 36 MES quarters. Profit dollars do not directly determine the score.

## What the isolated runs show

Each comparison changes one path for the focal firm. Subsequent market, inventory and financial responses remain enabled. Effects interact and cannot be summed.

* **Case work.** Set the available service users to zero only for specialized follow-up. Keep CRM capabilities, staffing costs, training and deployment. Full follow-up adds $4.802M sales, $1.228M net income and 1.010 index points. Profit rises in all six positions. Volume supplies $4.470M of these incremental sales.
* **Repeat demand alone.** Keep the reported case outcomes and experience. For market clearing only, calculate the released share as if cases had remained unresolved. Restoring the direct retention effect adds $0.183M revenue but reduces net income by $0.012M on average. Materials rise $0.128M and flex costs rise $0.064M. Only one position earns more from this channel. Measured churn can improve without profitable extra business.
* **Pricing.** Removing the service component of the focal firm's quote starting in R5 reduces net income by $1.406M. The price benefit is concentrated in four positions. Two show zero change. The cost-based floor exceeded the CRM base proposal in 15 of 36 active firm-rounds. Segment adjustments can bind separately.
* **Service evidence.** The quotation engine recalculates service from two recent quarters of deliveries and capabilities. It separately uses historical service attributes that already include the response to case work. Substituting the recorded operating experience for the recalculation from R5 records onward adds $0.163M net income but loses 0.052 cumulative points. This also changes the timing of the evidence. It does not establish a pricing fix.

### Why retention is weak

In process_rules.clear the direct amount protected in one round is segment demand × previous share × repeat fraction × reduction in release rate × probability the firm would have lost the re-contested sale. Only 25–30% of prior share repeats. The release rate is capped at 12%. The original supplier can win a lost order back. The direct benefit sums to 5.82 modeled units over six active rounds against 1,307.44 new units per firm. After later market feedback, additional orders in the paired test total 3.14 units. The direct estimate and replay difference answer different questions.

Fulfillment generates customer IDs from the firm, segment and lot position. Those IDs support order tracing. Clearing reallocates segment volume without linking a resolved account to a specific next order, contract value, renewal deadline or lifetime margin. Stable-looking IDs alone cannot demonstrate customer lifetime value. Payments follow invoice age and collection policy.

## The integration effect

Both comparison stacks have the integration add-on set to 100%. The residual link risk is 5.5% per window. The shared R8 opening draw of 2.97% falls in the delay band. CRM orders need the connector to reach ERP inventory. MES in this comparison uses native ERP dispatch. A delay blocks the specialized CRM queue and interrupts automated dispatch. Removing connector incidents in the active rounds leaves the MES results unchanged and raises CRM net income by $0.685M. This is a diagnostic override, unavailable as a guaranteed student choice.

| Connector condition for CRM | Ten-round profit ($M) | Cumulative index | Lead over MES |
|---|---:|---:|---:|
| Available throughout R5–10 | 13.542 | 54.513 | 3.049 |
| Delay R5 | 12.371 | 53.888 | 2.424 |
| Delay R6 | 13.050 | 54.489 | 3.025 |
| Delay R7 | 12.842 | 54.068 | 2.604 |
| Delay R8, identical to baseline | 12.857 | 53.675 | 2.212 |
| Delay R9 | 13.209 | 54.077 | 2.613 |
| Delay R10 | 13.013 | 54.037 | 2.573 |

Rotations force the focal connector to be delayed for the selected round and available in the other active rounds. All other incidents follow the original schedule. The mean lead across the six placements is 2.575. This is a sensitivity check, not a probability-weighted expectation. Results are specific to this case, rival behavior and deployment timing.

## Recommendation

Keep the current weights and realistic connection risk. Separate notice of a resolved service case from evidence of a renewal. Pilot a small cohort of renewable service agreements with persistent account identities, contract units, due dates, service commitments and contribution after support, concessions, materials and fulfillment. Reserve those units within the existing market, release lost business once, and count revenue only through invoices. Expose renewed, lost, unfulfilled and collected amounts by cohort in Workspace. Use paired tests with and without capacity pressure and rotated outages before evaluating the three-point teaching criterion again.

## Reproduction

Run from backend with the project environment. The review verifies the W15 baselines, the rotated R8 replay, the native MES control, cumulative scores and the sales split. Individual simulations check order conservation, invoice and collection reconciliation, operating profit, share bridges and the trial balance. Currency in the CSV is millions of dollars. Volumes are units. Rates are fractions. Scores are points. The direct repeat estimate is the same-round effect holding market choices fixed.

```sh
python -m scripts.w15_returns > ../docs/w15a-returns.csv
python -m scripts.w15_returns_review
```
