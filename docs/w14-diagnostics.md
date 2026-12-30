# W14 performance diagnostics

Measured on the W13 enterprise engine with cumulative standings at 9117d04. No production data or coefficients changed. The [summary](w14-summary.csv) records all 48 cases.

## Design

Six named Quellis firms start with four inherited quarters, cost leadership and standard support. The common reference uses operational excellence, Kingdee in R1, Salesforce in R2, integration and an AP parallel run in R3, AP transfer and integration activation in R4, customer order mapping in R5 and deployment in R6. Standard tiers, 80% training, full licences and full invoice and integration add-ons. Inventory and receivables stay on their inherited systems. This uniform plan isolates differences from the previous run with different firms following different investment plans.

For each variant, replay the entire competitive market for ten rounds, changing the focal firm in turn. Keep rivals' decisions fixed and allow market responses. Each case has 60 retained observations across six firms, including the shared reference and one shared preference sensitivity. The 2,880 focal observations represent deterministic comparisons, not independent draws. Rank values for different focal replays do not form a single leaderboard. Opening differences remain. This tests the competition engine, not which controls the browser exposes.

## Decisions and outcomes

The table shows average differences for the first choice relative to the second. Income is the ten-round total per firm. The index averages R1 through R10 on a 100-point scale.

| Choice | Index change | Net income change |
|---|---:|---:|
| Reference rollout vs no purchases | +5.624 | −$116,777 |
| Email training alone vs no purchases | +5.000 | −$43,680 |
| Email training added to reference | +2.222 | −$43,680 |
| Timely CRM deployment vs tested only | +3.147 | +$1,790,942 |
| Correct mapping vs error repaired one round later | +0.622 | +$385,137 |
| Data exchange 100 vs 0 with service active | +1.397 | +$508,054 |
| ERP Premium vs Standard | −0.094 | −$543,977 |
| CRM Premium vs Standard | +0.047 | −$192,698 |
| ERP invoice matching 100 vs 0 | −0.009 | −$49,597 |
| Cloud host added alongside managed ERP | +1.861 | +$934,537 |

### Findings and priorities

1. **Training measurement needs redesign.** In competition.py, trained coverage uses the best training share per department, including existing tools and purchases before deployment. Email alone counts all staff. Each quarter Learning rises 20 points, adding five overall. All recorded unit adoption measures, shipments, invoice matches and the other perspectives are unchanged. Ampfield and Kestrel beat their own full rollout scores with email alone. Purchasing and testing CRM without deployment also beats omitting it by 0.481 points on average despite $568,541 less net income. Separate general literacy, project readiness and effective use. Test that each earns credit for its own outcome.
2. **Strategy economics deserve review before changing weights.** Compare four strategies paired with their highest-fit objective, holding technology fixed. Differentiation gives the highest own score in 15 of 18 company and rival combinations. Helio prefers intimacy in all three. Against cost rivals, changing strategy alone gains 3.971 points. Switching its objective from operational excellence to innovation adds 0.213. For cost leadership the switch loses 0.186. In a private pricing sensitivity, assigning cost pricing to differentiation removes 1.702 points and $4.36M on average, concentrated in three firms. Investigate segment willingness to pay, margin floors and alternative portfolios before changing price rules. With no CRM, aligned differentiation still beats aligned cost by 3.694 points.
3. **Stakeholder preferences work but their effect can be small.** All nine unit fits reconcile to offered capabilities times department weights. The synthetic sales_preferences case swaps four pairs of Sales weights toward analytics and collaboration across the entire market after handover. In R6–10 mean Sales fit falls from 33.17% to 15.01% and adoption from 42.29% to 37.54%. The overall index falls only 0.031. Fit contributes to appeal and preference weights also affect capability use. Check operational consequences of unmet needs across more departments before adding any direct score bonus.
4. **Review infrastructure scope.** Cloud boosts plant uptime from 90.2% to about 95.9% in R6–10 even with managed ERP and no custom ERP on that host. competition.py uses monitoring and redundancy in plant uptime, capacity and conversion cost. receipt_delivery.py uses the bound host for incident risk. Decide whether buying infrastructure alone should confer plant-wide protection. A separate custom ERP path buys cloud R1 and ERP R3, runs parallel R7 and transfers R8. Maximum host security avoids ten interrupted invoice rows per firm in R9. Half security avoids none on this schedule.
5. **Retain migration consequences and investigate marginal add-on value.** Every firm benefits from timely deployment. Full integration reduces interrupted invoice rows by 46.83 and adds 43.17 matches per firm against level zero. Half integration avoids 8.17 interrupted rows yet differs from zero by only −0.004 index points. Full ERP automation improves the AP controls index by about 0.3 percentage points with no average gain in matches. Inspect threshold behavior under different incident schedules and invoice volumes. Do not assume every upgrade should pay off.

| Rival plans | Cost | Differentiation | Intimacy | Focus |
|---|---:|---:|---:|---:|
| Cost | 49.27 | 53.45 | 51.88 | 51.80 |
| Differentiation | 46.95 | 53.55 | 49.57 | 50.73 |
| Mixed | 48.17 | 53.78 | 50.90 | 51.60 |

## Reproduction

From backend run

```sh
python -m scripts.w14_diagnostics > rounds.csv
python -m scripts.w14_summary < rounds.csv > summary.csv
```

The summary names each comparison reference. Company columns show paired index changes. Total changes sum ten quarters then average across companies. Mean changes average quarters and companies. AP and uptime are fractions. Fit, adoption, trained and perspective values are on 100-point scales. Cash is operating plus investing cash flow. Interruptions count affected invoice rows, not separate outages. The field suffixes 0–3 follow the strategy table column order. Mixed rivals cycle through those strategies by seat. Only sales_preferences and diff_cost_price change private case parameters. Host is a separate control. Other cases use the authored engine settings.
