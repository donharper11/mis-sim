# W14D · Strategy and commercial performance

## Decision and scope

Use market_evidence_v1 for newly started enterprise sections. Preserve existing sections, the inherited year, the four perspective weights, KPI scales, margin target and cumulative mean. Store the version in the instance and checkpoint. Separate the comparison group for grades. Existing sections keep the [previous model](w14c-strategy.md). An instructor's starting strategy still shapes the inherited year. The tests below start all firms under cost leadership and change student decisions in round 1.

Dashboard → View score evidence → Financial → Operating margin explains the team's pricing, returns, service recovery, innovation and customer preference by segment. At each close, the engine stores the evidence. The score audit recomputes the evidence from earlier records and reconciles the quotes, current segment terms and demand-weighted average. A preference factor multiplies customer utility before competition and inertia. A 1.05 factor does not guarantee 5% more sales.

## Commercial assumptions

These are teaching assumptions for Quellis. They are adjustable through the model and have not been estimated from observed real-world purchases.

* Use the two previous closed quarters, including inherited records. For each segment count new units shipped and kept within the order quarter divided by new units ordered. Exclude earlier orders from this measure so late fulfillment cannot count twice. Damage includes all shipments, including backlog. Empty segments have a neutral performance term.
* Scale same-quarter fulfillment from 70% to 100%. Volume buyers use this alone. Other segments give equal weight to fulfillment and their priority. Premium buyers value low damage, industrial buyers value service, and EV buyers value innovation. The specialty signals are firm-wide estimates. Damage ranges from 1% to 0.2% using the manual and integrated dispatch benchmarks. Service ranges from 50% to 80% using prior reliable deliveries and estimated recovery from capabilities in use at each close. Innovation ranges from 0.15 to 0.40 using the existing modeled customer attribute. Clip these scales to zero through one.
* Center the strategy's segment fit on its own mean. The preference multiplier is 1 + 0.30 × [0.25 × (fit − mean fit) + 0.75 × fit × (performance − 0.5)]. Strong strategic emphasis raises the stakes for poor service as well as good service. Brand offsets and segment terms remain in the market model.
* Preserve 25% of the strategy's premium on each prior quality, service and innovation attribute. Scale the remaining 75% with the corresponding evidence. A trained workforce or a software purchase has no direct price bonus. Adoption and realized outcomes supply the evidence.
* Use the audited four-quarter minimum price to estimate room for discounts against the market reference. Multiply positive room by the policy's pass-through rate. Subtract the average scheduled segment discount weighted by recent new order quantities, with a lower bound of zero on the additional discount. Scheduled concessions can differ from realized discounts when price limits bind. Segment terms and existing price limits still determine final quotes. Backlog retains its original price.

## Experiments

The primary comparison comprises 3 rival fields × 3 portfolios × 4 aligned strategies × 6 focal firms × 10 scored rounds. A further three controls against cost rivals add 720 observations for a total of 2,880. Rivals follow fixed decisions while sales and operational outcomes respond. Each focal firm changes independently. These replays use the same inherited companies and incident schedule. They are not independent samples or a forecast of student play.

An initial trial that retained a fixed part of positive segment fit and discounted from the floor left a 3.36 point advantage for differentiation with the reference rollout against cost rivals. Centering fit and allowing for existing discounts reduced that gap to 1.79. The selected model uses order-weighted scheduled terms and distinguishes segment priorities. These successive trials changed multiple assumptions. They cannot isolate the contribution of any one coefficient.

| Focal portfolio | Rivals | Cost | Differentiation | Intimacy | Focus |
|---|---|---:|---:|---:|---:|
| No purchases | Cost | 44.47 | 44.32 | 44.44 | 44.44 |
| ERP + CRM + integration | Cost | 48.93 | 49.50 | 49.50 | 49.63 |
| ERP + CRM + integration | Differentiation | 49.28 | 50.44 | 50.15 | 50.37 |
| ERP + CRM + integration | Mixed | 49.09 | 49.97 | 49.79 | 50.03 |
| ERP + SCM + integration | Cost | 46.46 | 45.62 | 46.25 | 45.96 |

The original W14C differentiation advantage against cost rivals fell from 4.19 to 0.57 points for the CRM rollout. The gap without purchases moved from +4.02 to −0.15. Cost leadership with the CRM rollout beat differentiation without purchases in all 18 company and field comparisons. Differentiation led 9 of 18 CRM comparisons, focus 6 and intimacy 3. With SCM, intimacy led 9, cost leadership 7 and differentiation 2.

## Tradeoffs and remaining work

* Against cost rivals, purchasing the reference stack without testing or activating it lowered the index in all 24 comparisons with no purchases. The mean change was −1.00 point and −$2.71M in ten-round net income.
* Across 72 comparisons with no purchases, the CRM rollout gained 4.78 points on average and improved net income in 58. The SCM rollout gained 1.73 points and improved income in only 3.
* The CRM rollout outscored the SCM alternative in all 72 matched comparisons. These rollouts change different registers. Integrated dispatch requires a deployed order register. The CRM path enables that feed and changes damage rates, which also affect reputation. The SCM path implements inventory and routing. This comparison does not establish an inherent advantage of CRM products.
* Against cost rivals, adding SCM to ERP and integration increased the index and income in all 24 matched comparisons. Adding SCM to the CRM rollout gained 0.73 points on average and improved net income in 19 of 24. Review the dispatch dependency, damage assumptions and supply-side constraints before graded rollout. Test another demand and outage schedule before generalizing.

## Reproduce from backend

```sh
python3 -m scripts.w14d_market > fields.csv
python3 -m scripts.w14d_market controls > controls.csv
python3 -m scripts.w14d_summary fields.csv controls.csv > summary.csv
```

The [summary](w14d-summary.csv) contains final cumulative indices by company, the mean score, ten-round net income in millions of USD and shipped units per company, mean quarterly margin and price as percentages, mean perspectives and the count of highest-scoring seats within each field and portfolio. The baseline strategy is cost leadership. Standard uses the [W14 reference schedule](w14-diagnostics.md). Supply replaces Salesforce with SCM and deploys inventory in round 6. Hold makes no purchases. Stalled buys the stack without implementing it. ERP deploys supplier invoices and integration only. Both deploys CRM and SCM alongside ERP and integration. Each firm has an aligned objective. The mixed field rotates rival strategies by seat.
