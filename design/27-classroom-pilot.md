# W11 · Automated classroom pilot

## Release decision

Hold rank-based grading. In 24 comparisons against a firm that kept its inherited systems while all five rivals invested, the prepared investment plan lifted the final score every time, by 10.30–17.51 points. Only the two supply-chain cases with varied strategies improved cumulative net income. Scores reward several nonfinancial outcomes and ten rounds can miss longer-term benefits. The size and consistency of this divergence warrant a review of costs, benefits and the grading horizon before using rank for marks.

No grading, product or engine rules changed. These runs used isolated in-memory sections. No student accounts, production writes or human participants were involved.

## Design

Each section starts with four inherited quarters under W10 enterprise rules. Six teams compete for ten rounds with the normal disruption schedule. Each round checks the score against its evidence. Round seven replays from a serialized checkpoint. At the end, the company registers must reconcile for each firm.

The main pilot crosses six seat rotations, two support settings, two strategy assignments and four rollout policies for 96 contests. In the varied assignment each team uses the strategy below. In the common assignment all choose cost leadership. Seat rotations repeat deterministic conditions and confer no statistical independence. The policies have fixed purchase plans and conditional actions using only the firm's previous close. They do not optimize against rivals or imitate human comprehension.

All investing teams purchase Kingdee with automation, test and transfer AP, then activate integration. The following plans add to that foundation.

| Team | Varied assignment | Additional decisions |
|---|---|---|
| Cost | Cost leadership | Cloud with security, ERP orders and receivables, follow up overdue balances |
| Customer | Customer and supplier intimacy | Salesforce orders |
| Supply | Differentiation | Oracle SCM inventory, ERP orders and receivables, upgraded integration |
| People | Focus | Workday employees, collaboration and ERP orders |
| Mixed | Customer and supplier intimacy | HubSpot orders, Oracle SCM, Workday, ERP receivables and upgraded integration |
| Rollout | Customer and supplier intimacy | Salesforce orders and Oracle SCM, with four implementation policies |

Teams deploy only after clean trials. The first five teams retrain a target in round eight if adoption is below 85%. Every one triggered this rule. Cost teams activated follow-up after overdue balances appeared. No AP backlog triggered the conditional support rule. This pilot gives limited evidence about staffing pressure. The rollout team receives explicit support in the full repair case.

## Recovery

The first three branches share identical reported histories through round five, verified across all six firms. The rushed team trains 10%, starts with lean AP staffing and maps the order reference to the customer field. Inventory can still deploy. The following averages cover both assignments and support settings.

| Rollout policy | Orders switch | Final / 100 | Ten-round mean | Final adoption | On-time delivery R6–10 |
|---|---|---:|---:|---:|---:|
| Ignore failed trial | Remain on Excel | 44.75 | 43.92 | 33.3% | 66.8% |
| Fix mapping only | R7 | 51.65 | 45.26 | 42.9% | 76.7% |
| Fix mapping, retrain and add AP support | R7 | 56.59 | 47.65 | 52.7% | 77.8% |
| Full initial training, ordinary staffing and correct mapping | R6 | 56.85 | 49.14 | 52.7% | 78.2% |

Repair recovers most of the final score. The ten-round mean preserves more of the disruption. Full repair includes $61,000 of existing-system training. Its incremental gain combines staffing and training effects.

## Competition and financial outcomes

The mixed team took all 96 main final-score wins. Supply led on cumulative net income in all 96. Under ten-round mean grading supply won the 48 varied-strategy contests and mixed won the 48 common-strategy contests. In the prepared, varied case, mixed averaged 61.30 final points and $1.50 million cumulative net income. Supply averaged 60.41 points and $5.25 million. Mixed led on learning and customer scores while supply led on financial and internal scores.

Two further 24-contest comparisons changed only the mixed plan with the rollout team prepared. Standard integration reduced connected dispatch from four to two quarters out of five. Mixed and supply split final wins 12 each and supply swept ten-round mean scores. Omitting Workday left mixed with all 24 final wins. Its average final score fell 0.62 points and net income improved about $293,000. The retraining target also changed from HR to SCM under the policy. These results cannot establish a universally dominant portfolio.

In 24 further classrooms everyone maintained the inherited business with no new decisions. With varied strategies average cumulative net income per firm moved from +$1.21 million under that baseline to −$0.29 million with the prepared plans. When everyone pursued cost leadership it moved from −$7.24 million to −$11.20 million. The common-strategy losses begin even without new purchases.

The final 24 comparisons hold one team back at a time in seat rotation zero. The five rivals follow prepared policies and may respond to changed results. Each control involves no new decisions, so this compares the whole program including operating decisions. See [individual comparisons](27-unilateral.csv). The first three measures are control results. Gains are prepared minus control. The only positive net gains were about $274,500 each for supply under varied strategies.

## Evidence and next review

The [classroom summary](27-classroom-pilot.csv) averages six rotations per row and sums wins with fractional ties. Common means all teams use cost leadership. Limited selects constrained support. Monetary columns are USD. Training covers existing-system retraining only. Project costs cover implementation fees. Coverage uses zero when there are no deployed seats. Connected counts integrated dispatch rounds, and fill, timely delivery and overdue balances average rounds 6–10. Net income covers all ten rounds.

Across 192 ten-round classrooms the runner checked 11,520 firm-rounds and 1,152 company histories. Five policy tests passed. A second run of the limited-support, varied-strategy rotation zero reproduced 240 main rows. This is an engine exercise. Classroom load, usability and student learning remain untested.

Next review the income bridge by quarter against the matched controls. Separate implementation and recurring costs, price competition, volume, returns, workforce savings and downtime. Check whether the simulation rewards adoption before operational returns appear. Vary purchase timing and scope before considering score weights. Keep grade export and the existing section rules stable during this analysis.

## Reproduce from backend

The runner uses six worker processes. Raw files include each team's submitted decisions, reasons, owners and observed outcomes.

```sh
export PYTHONPATH=.
python3 -m pytest -q tests/test_w11_pilot.py
python3 scripts/w11_pilot.py > /tmp/main.csv
python3 scripts/w11_pilot.py --sensitivity > /tmp/extra.csv
python3 scripts/w11_pilot.py --hold > /tmp/hold.csv
python3 scripts/w11_pilot.py --unilateral > /tmp/individual.csv
python3 scripts/w11_pilot.py --summary /tmp/main.csv /tmp/extra.csv /tmp/hold.csv | diff -u ../design/27-classroom-pilot.csv -
python3 scripts/w11_pilot.py --compare /tmp/main.csv /tmp/individual.csv | diff -u ../design/27-unilateral.csv -
```
