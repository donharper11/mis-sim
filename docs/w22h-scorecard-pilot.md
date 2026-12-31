# W22H | Outcome scorecard pilot

**Decision. Retain the experiment alongside the official score.** The coordinated launch now leads CRM on average. The four intended single-specialist strategies are closer together, but only Cost Leadership meets the predeclared teaching threshold. No grades, standings, operating rules or production settings changed.

[Seven-sheet workbook](MIS-Sim-W22H.xlsx) · [Full paired results](w22h-paired-results.csv) · [Business outcomes](w22h-business-outcomes.csv) · [Strategic comparisons](w22h-strategic-outcomes.csv) · [Prior audit](w22g-scoring-audit.md)

## H1 and H2 | Common index

Each perspective still contributes 25 points. All four financial measures now have 6.25 points. Their scales are linear between the two endpoints and stop at zero and full credit. These are trial assumptions, not empirically validated benchmarks.

| Financial measure | Zero | Full |
|---|---:|---:|
| Sales divided by handover-quarter sales | 70% | 200% |
| Operating margin | 0% | 25% |
| Quarterly net income divided by handover-quarter sales | −5% | 20% |
| Cost per good kWh | $90 | $58 |

The profit denominator is fixed per company. Net income captures change spending, interest and tax in addition to recurring costs. A break-even quarter earns 20% of the profit allocation. Profit and margin share inputs. Check them for overlap before replacing the official formula. The staged Knowledge, SCM and MES portfolio reached the revenue ceiling in 33% of active firm-rounds, down from 78%. It reached the margin ceiling in 0%, down from 58%. The new income measure still saturated in 44%.

Customer keeps share, fill, on-time delivery and NPS. Actual renewed volume replaces modeled churn for 3.75 points. Add renewed units over the current and preceding three scored rounds, then divide by total offered units over the same window. The window grows during startup. A 60% rate earns zero and 100% earns full credit. Below one offered unit, report insufficient evidence and apply half credit. No offers never qualify as perfect retention. The measure describes volume retained among offers, not the fraction of all previous customers retained. Selective offers and the opportunity denominator merit monitoring. Each contract enters the rolling window once. Adjacent quarterly observations share data.

Internal processes and learning are unchanged. The experimental index averages all completed course rounds, including implementation and excluding inherited history. Absolute levels on the new and old scales differ. Compare portfolio gaps within a version.

## H3 | Strategic evidence alongside the index

The pilot computes every outcome for every firm. The strategy label, objectives and target selection do not change the weights or generate points. The target label highlights a row. The workbook compares the same segment for both firms, including undeclared controls. The following are R5–10 averages across six starting positions, with money summed over the six active quarters per firm. Positive changes favor the first portfolio except for unit cost.

| Comparison | First outcome | Second outcome | Both improved |
|---|---|---|---:|
| Cost Leadership, MES over CRM | Unit cost −$4.75 | Yield +5.91 percentage points | 6/6 |
| Differentiation, Knowledge over SCM | Innovation premium +$0.207M | Margin on qualifying shipments +$15.188M | 5/6 |
| Customer Intimacy, CRM over MES | Rolling renewals +7.79 percentage points | Renewed account contribution +$2.242M | 6/6 |
| Focus, SCM over Knowledge | Premium ESS penetration +0.905 percentage points | Segment contribution +$0.797M | 6/6 |

Interpret the metrics carefully.

- Product release evidence links assessed on-time shipments back to the order's original segment quote. It excludes renewals, late deliveries and returned units from premium recognition. Shipment margin uses invoice revenue net of credits less material, flex and run costs allocated by shipped volume. A release must have been available in the quote. The simulation does not track individual product variants. This is margin associated with qualifying shipments, **not incremental profit caused by innovation**. The same portfolio with Knowledge removed provides a more credible incremental test. For the staged combination that change is +$2.124M net income and +0.537 pilot points.
- Renewed account contribution is the customer subledger's net sales less materials, flex and account service for buyers renewing that quarter. Segment contribution also deducts production run costs. The two views have different scopes and should not be added together.
- A company can improve its target business while sacrificing other sales. Focus with SCM gained $0.797M in target contribution against Knowledge but lost $0.303M of company net income over ten rounds. Declaring Premium ESS versus leaving the SCM target open instead gained $0.916M in target contribution and $0.580M of company income. The latter changed the pilot index by only +0.180 points.

## H4 | Competitive review

The original focal test requires a mean advantage of at least three cumulative points and five wins in six positions. Intended portfolio scores should span at most one point. The league rotates six prepared competitors through each seat in two fields. Rotation changes the other firms' positions. It is a robustness check using the same companies.

| Intended portfolio and alternative | Official gap | Pilot gap | Pilot wins | Pilot league gap | League wins |
|---|---:|---:|---:|---:|---:|
| Cost Leadership, MES vs CRM | +3.461 | +4.127 | 6 | +3.830 | 6 |
| Differentiation, Knowledge vs SCM | +0.098 | +0.719 | 5 | −0.474 | 1 |
| Customer Intimacy, CRM vs MES | +3.275 | +2.881 | 6 | +2.302 | 6 |
| Focus, SCM vs Knowledge | +0.146 | +0.098 | 3 | −0.005 | 2 |

The four intended scores span 2.376 points versus 3.227 previously. The Cost Leadership and Customer Intimacy scores are 52.410 and 52.497. MES leads three of four strategies among the four single-specialist portfolios. The redesign shifted the general advantage from CRM toward manufacturing.

The coordinated staged launch versus CRM moves from −0.338 to +0.648. Financial changes contribute +0.402 and renewal changes add +0.583. It wins five positions. Against rotating prepared rivals it moves from −0.366 to +0.408, winning 16 of 24 paired positions. SCM plus CRM under Focus leads CRM by 0.626 with either rubric, despite $0.171M lower ten-round profit. It leads by 1.166 under rotating Premium ESS competition.

Training at 80% versus 10% helped all 24 matched cases. Mean pilot gains were 3.853, 1.111, 3.205 and 1.363 points respectively in table order. Full process redesign and decision rights versus neither produced +2.807, −0.346, +2.440 and +0.277. Under Differentiation the more prepared team earned $1.250M more net income, yet the index fell in five positions. Fixed decisions cannot establish that more organizational preparation will always pay off.

**Next decision.** Keep a common company score and show strategic execution separately. Before considering a graded strategic component, define independent targets for incremental launch margin and profitable niche growth, including opportunity cost elsewhere in the company. Test those on held-out market conditions and require evidence against a fixed baseline. In particular, check whether net income and margin overreward MES, and whether firms could improve renewal rates by offering fewer agreements. Do not grant points for the application name or strategy declaration.

## Activation, validation and reproduction

The new setting is outcome_scorecard_v1. It requires the commercial execution pilot and is pinned at handover. Normal instructor starts remove the setting. Pilot sections show **View score evidence → Experimental scorecard · Ungraded**. No production enablement or existing-session conversion is included.

The replay checks 606 ten-round histories. These comprise 222 focal W22E–F cases, 144 rotated W22E–F histories, 168 W22A–D matrix and readiness histories and 72 league histories. Some reference portfolios deliberately repeat. All 6,060 official scores, cumulative scores and net incomes matched their saved references. A separate test rebuilt the experimental changes on 5,340 overlapping W22G observations from the raw financial and churn inputs and measured renewal rates. Results describe deterministic simulations, not a live student trial.

Run from backend with the prior checked-in baselines.

```sh
python3 -m scripts.w22h_trials
python3 -m scripts.w22h_results
python3 -m pytest -q tests/test_shadow_score.py tests/test_score_evidence.py tests/test_w22g.py
```

For the optional browser test, build the frontend into a temporary directory and set WORKSPACE_DIST to its absolute path. Set WORKSPACE_PLANNING, WORKSPACE_COMMERCIAL and WORKSPACE_SHADOW to 1 and run tests/test_workspace_journey.py. This exercises only the disposable test instance.
