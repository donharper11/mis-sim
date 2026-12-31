# W22E–F | Launch capacity and Focus economics

**Decision. Keep the commercial pilot out of graded play.** The operating data show benefits from coordinated investments. The cumulative index still gives little credit for the extra profit from product development or for concentrating on a profitable segment. The FCLI scoring rules, weights, market sizes, budgets and firm profiles were left unchanged.

[Six-sheet workbook](MIS-Sim-W22EF.xlsx) · [Previous review](w22ad-commercial-execution.md)

## W22E | Supporting a launch

The pilot accepts an optional Differentiation command with `assurance_launch="capacity"`. It requires the commercial pilot. Full and staged choices retain their prior behavior. The pilot's score evidence shows the forecast plus backlog, extra units requested, units approved and limiting resource. Launch and niche choices are still engine commands. Ordinary classroom starts have no new controls.

Before quoting, the capacity review uses the last recorded raw stock plus the previous quarter's receipts at the previous yield, the previous effective plant limit, finished goods and the connected or manual dispatch ceiling. Connected inspection consumes dispatch time. It subtracts the committed forecast and open orders, then caps the extra stock request by the smallest available allowance and affordable units. The approved fraction scales the quality claim, related premium and design release. A zero request makes no new claim. Inspection work continues. The reserve still has to be purchased and produced. A lost connection or missing authorization can block a launch.

This is a conservative planning estimate. Receipts are an estimate of repeat supply, not a supplier guarantee. The stock request is based on the existing quality gap and demonstrated volume. It does not estimate all demand that innovation might generate. The warehouse limit is distinct from transit time. Late deliveries are possible even with unused dispatch capacity.

All portfolios include Kingdee ERP, Power BI and premium integration. Extra applications did not fit together in the original purchasing window. SCM is purchased in round 2 and MES in round 3. The additional portfolios purchase BI in round 4 with deployment in round 5. The timing control buys BI in round 4 without adding a specialist. Inventory ownership changes to SCM when present. MES contributes production and quality capabilities. The specialized Cost Leadership scheduling workflow remains exclusive to that strategy.

| Differentiation plan | Index | Net income $M | Fill % | On time % | Supplier fill % |
|---|---:|---:|---:|---:|---:|
| Knowledge, full | 52.141 | 12.692 | 93.37 | 76.07 | 82.69 |
| Knowledge, capacity | 52.544 | 12.404 | 95.33 | 77.22 | 85.98 |
| Knowledge, full with BI purchased R4 | 52.166 | 12.729 | 93.37 | 76.07 | 82.69 |
| Knowledge + SCM, staged | 52.721 | 11.499 | 96.11 | 81.06 | 90.00 |
| Knowledge + MES, full | 52.829 | 16.963 | 90.37 | 67.92 | 79.21 |
| Knowledge + SCM + MES, staged | 53.546 | 15.324 | 93.53 | 76.07 | 85.98 |
| Knowledge + SCM + MES, capacity | 53.499 | 14.948 | 93.83 | 76.43 | 86.40 |
| CRM, W22A–D reference | 53.884 | 11.686 | 97.32 | 81.76 | 88.95 |

Index and net income cover ten rounds. Percentages average rounds 5–10. The highest index and highest profit came from different launch decisions. The best index among the tested launch plans still trails the CRM reference by 0.338 points despite earning $3.638M more. The portfolios have different investment costs.

- The capacity rule raised the original Knowledge index by 0.403 and lowered net income by $0.288M. Materials limited 14 of 30 potential launch reviews in rounds 6–10 for that plan. Dispatch and plant ceilings never bound a positive launch request in this trial set. No reserved volume remained unshipped at dispatch. Regular production still fell short of plan because materials were scarce, with flex production absorbing part of the gap.
- Removing Knowledge from the staged three-specialist portfolio while preserving all other purchases produced an index of 53.403 and $13.199M net income. The marginal contribution of Knowledge was +0.143 points and +$2.125M. Assigning the entire stack benefit to innovation would overstate its score impact.
- The full Knowledge and MES combination was the most profitable. It also had the lowest on-time performance of the 15 launch choices. SCM improved sourcing and service but carried real costs.

## W22F | Choosing a target

Every company could reach all four segments. The table reports ten-round SCM results with ERP, BI and integration. Winners below use hindsight.

| Firm | Highest index target | Highest net income target |
|---|---|---|
| Ampfield Energy | Innovation & EV | Volume OEM |
| Cellmark Power | Premium ESS | Premium ESS |
| Northstar Cell Works | Volume OEM | Premium ESS |
| Kestrel Batteries | Volume OEM | Volume OEM |
| Helio Storage | Innovation & EV | Premium ESS |
| Brimstone Cells | Volume OEM | Volume OEM |

For SCM, selecting the segment with the largest inherited order volume added just 0.043 points and $0.103M on average versus always targeting Premium ESS. Even knowing the highest-scoring target in advance would add only 0.292 points. Choosing the most profitable target instead would add $0.207M. The workbook separates these policies.

Across 24 firm and target combinations, declaring a niche with SCM increased target contribution by $0.503M and penetration by 0.713 percentage points during rounds 5–10 versus leaving the niche undeclared. Company profit increased by $0.282M over ten rounds while the index **fell 0.075 points**. The same comparisons with SCM and CRM produced +$0.574M target contribution, +0.760 percentage points of penetration, +$0.474M company profit and +0.093 index points. These averages include positive and negative firm outcomes. Segment contribution excludes shared costs.

SCM plus CRM targeting Premium ESS scored 54.411 against CRM's 53.786 but earned $10.762M against $10.933M. MES alone produced identical results for all four target declarations. It lacks the target-specific supply and account workflows. A segment label alone confers no bonus.

## Robustness and decision

The additional competition puts three Differentiation teams and three Focus teams in one market. Each of four fields gives the Focus firms a common segment. Six rotations per field put every role in each company once. Each rotation changes all opponents' positions. The strongest focal portfolios were selected after the first comparison, so this is a robustness check, not an independent validation.

| Strategy | Portfolio | Index | Net income $M |
|---|---|---:|---:|
| Differentiation | Knowledge + SCM + MES, staged | 52.805 | 11.518 |
| Differentiation | Knowledge, full | 50.634 | 8.936 |
| Differentiation | CRM | 53.171 | 8.811 |
| Focus | SCM + CRM | 53.977 | 8.095 |
| Focus | SCM | 52.152 | 7.284 |
| Focus | CRM | 52.627 | 7.866 |

The coordinated portfolios differ by 1.172 points here. The Differentiation portfolio trails CRM by 0.366 points and Focus leads CRM by 1.350. These comparisons test strong alternatives and differ from the original W22 paired comparisons. Neither shows a three-point lead.

**Next review.** Trace the incremental index from the same paired portfolios through all 21 measures, including normalized values at their ceilings. Compare the exposure of company-wide service KPIs with the coverage of realized profit growth and target contribution. Test whether a customer failure is effectively counted several times before changing any weights. Keep real supply, delivery and financial trade-offs visible.

## Verification and reproduction

There are 90 launch histories, 24 controls that remove Knowledge, 108 Focus histories and 144 competitive histories. Together these represent 3,660 scored firm-rounds. The fixed-opponent trials reuse W22A–D rival decision schedules. Each score reconciles to the four perspectives, each cumulative result to the arithmetic mean since round 1, with checks of trial balance and market share bridges. The workbook verifies ten-round score, sales and profit against six overlapping W22A–D portfolios in all six companies. Results are deterministic case comparisons.

Run from the backend directory with the existing W22A–D CSVs present.

```sh
python3 -m scripts.w22ef E
python3 -m scripts.w22ef F
python3 -m scripts.w22ef controls
python3 -m scripts.w22ef rivals
python3 -m scripts.w22ef_results
```

Raw outputs are w22e-rounds.csv, w22e-controls.csv, w22f-rounds.csv and w22ef-rivals.csv. In the controls file the stack column identifies the portfolio being tested with Knowledge removed. Money is in millions of dollars except columns explicitly in cents. Volumes ending in milli are thousandths of a unit. Rates are fractions except the cumulative and quarterly scores which use the 100-point scale.
