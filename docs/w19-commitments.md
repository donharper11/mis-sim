# Quality assurance, niche commitments and connector recovery

## Decision

Keep W17B, W18B and W19 in the research pilot. Neither specialist clears the three-point teaching threshold. No FCLI weights changed. Each ten-round index is the arithmetic mean of the ten scored closes. Every perspective contributes one quarter. The inherited four quarters supply operating history only.

The [144 trials](w19-trials.csv) cover 24 schedules in six starting positions, with common rival decisions. The [summary](w19-summary.csv) reports means across those positions. These are deterministic comparisons. The two application stacks are hypotheses about strategic fit. Different costs, workflow ownership and integration dependencies are part of their results.

| Strategy | Connector | Knowledge | SCM | ERP with connector | Intended advantage | Wins |
|---|---|---:|---:|---:|---:|---:|
| Differentiation | Standard | 49.894 | 49.097 | 50.195 | +0.797 | 5/6 |
| Focus | Standard | 50.561 | 49.923 | 50.395 | −0.638 | 1/6 |
| Differentiation | Premium | 50.326 | 50.411 | 50.159 | −0.085 | 3/6 |
| Focus | Premium | 50.564 | 51.137 | 50.359 | +0.573 | 5/6 |

Intended advantage compares knowledge management with SCM for Differentiation and SCM with knowledge management for Focus. All four rows use the ordinary case incident schedule. Focus declares Premium ESS. Every stack includes Kingdee and integration. The specialist applications start operating in R5. Premium here describes the integration tier only.

## W17B · Quality assurance

A knowledge system with the Innovation objective can publish revised packing instructions after prior damage. The existing inspection model consumes dispatch time. The new offer requires both current coverage and connected inspection in the last close. For each segment, estimate inspected quantity as net shipments times the previous blended coverage. This is a volume estimate, not an individually logged inspection.

The demonstrated share is limited by that evidence, current readiness and prior damage performance. Damage of 1% or more gives no proof and 0.2% or less gives full proof. Only the demonstrated share can close the gap to buyer quality expectations. Price the assurance with the unused portion of the strategy's quality premium, the buyer's quality weight and demonstrated quality. Deduct the quality component already present in the two-quarter price policy. Respect the case ceiling and recalculate buyer price preference before market clearing. Existing orders retain their original quotes.

With standard integration the additional spot premium averaged $0.081M per firm on shipped quantities after returns. This estimate excludes negotiated renewals and uses original terms on carryovers. It is a component of sales, never a second ledger posting. Compared with the W18 inspection-only control, total ten-round profit fell from $10.184M to $9.694M. Additional flex expense was $0.251M. The remaining difference includes changes in sales mix, unit costs and subsequent demand.

| Standard integration | W18 inspection only | W17B with assurance |
|---|---:|---:|
| R6 new orders in units | 214.48 | 226.39 |
| R6 shipments in units | 191.40 | 191.40 |
| R6 mean order fill | 88.2% | 83.6% |
| R7 on-time delivery | 72.2% | 66.6% |
| Financial score, ten-round mean | 68.52 | 67.68 |
| Customer score | 49.19 | 46.69 |
| Internal process score | 45.64 | 44.33 |
| Learning score | 40.87 | 40.87 |
| Cumulative index | 51.054 | 49.894 |

The commercial offer changes before buyers select suppliers. The production forecast is already committed from earlier orders. Stronger demand therefore increases backlog when the firm cannot flex production. The R8 integration delay also interrupts the offer. Premium recovery raises the mean index to 50.326 and net income to $10.265M. This does not establish that every firm should buy premium integration.

## W18B · Focus

A pilot strategy command may declare a reachable focus_segment. Changing the segment uses the same lock, costs and disruption window as changing strategy. No declaration leaves specialized allocation inactive. The instructor and student interfaces do not enable these experiments.

SCM needs live inventory ownership, the Customer and Supplier Intimacy objective, usable integration and trained staff with process authority. Prior orders for the chosen segment determine the available service evidence. The covered share of buyers sees prior shipments net of returns divided by due quantity, capped at its desired availability. A poor record can reduce confidence. Only prior shortfalls enable dispatch priority. Backlog and renewals retain precedence and original dates.

The buffer covers a possible repeat of the previous stock shortfall. It excludes quantities already reserved, applies readiness and the strategy's material margin screen, and limits the request by prior cash at prior material cost. This is a planning limit, not a cash reservation or a full profitability test. Existing procurement, supplier scarcity, production capacity, inventory and carrying charges still apply.

With standard SCM, selecting Premium ESS instead of leaving the target blank moved the index from 49.799 to 49.923 and mean ten-round net income from $7.332M to $7.904M. The other three targets scored 49.784–49.857. Premium ESS is the strongest of these four in the tested field, not universally optimal.

## W19 · Infrastructure continuity

Recovery requires a deployed premium connector with its integration add-on at 100%. A delayed exchange succeeds on one modeled retry per affected window. A failed connection, host outage or database outage stays unavailable. The assumed retry always resolves a delay within its window. There is no second random draw. The existing tier price pays for recovery. Under this schedule premium costs $0.154M more upfront and $0.0253M more per active quarter, totaling $0.3311M extra cash through R10. The tier changes ordinary capabilities too, so the causal control keeps the paid tier identical while switching recovery off.

| Focus with Premium ESS and premium integration | Recovery off | Recovery on |
|---|---:|---:|
| Default case schedule | 49.887 | 51.137 |
| Available throughout R5–10 | 51.143 | 51.143 |
| R8 delay only | 49.848 | 51.143 |
| R8 failure only | 49.848 | 49.848 |

The default schedule includes interruptions within other quarters. The controlled schedules override all focal integration windows from R5 on. A shared ERP dispatch can continue locally while a separate report feed is delayed. An external reporting refresh now preserves its last successful delivery in that situation. The simulator checks each close against the recorded retry windows, declared market, prior shipment evidence and planned production.

## Reproduction and next decision

From backend with PYTHONPATH set to the current directory, run the following commands. The CSV uses native for the default incident schedule, w18 for inspection only, premium for the connector purchase and recovery for whether the retry rule is enabled. Money ending in _M is USD millions. Quantity fields use thousandths of a unit. Summary target fill pools shipments and due quantities across ten rounds, including the predeployment period.

```sh
python3 -m scripts.w19_trials > /tmp/w19-trials.csv
python3 -m scripts.w19_review /tmp/w19-trials.csv > /tmp/w19-summary.csv
pytest -q tests/test_commitments.py tests/test_assurance.py tests/test_niche.py tests/test_continuity.py
```

Next test the value of application configuration and complementary planning. Compare a staged assurance launch and a full launch with and without advance production planning. Plan only from closed data and the firm's own announced launch. Charge for inputs and idle stock. For Focus compare a niche-specific service commitment against identical inventory and connectivity. Retain the ability to fail when supply or demand disappoints. Keep the three-point and five-of-six thresholds as diagnostics.
