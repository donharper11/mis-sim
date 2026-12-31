# W15 · Customer retention and plant scheduling

**Decision for instructors.** Both aligned systems win in all six firm positions. The three-point cumulative teaching target passes for Cost Leadership and remains open for Customer and Supplier Intimacy. Use for a pilot. Hold graded rollout pending a review of the second result and tests across additional market and incident schedules.

## Ten-round comparison

The [round export](w15-rounds.csv) contains 108 focal runs and 1,080 closes. Four inherited quarters are excluded from grading. All teams compete in a six-firm simulation. Each focal firm faces the same rival decision scripts for that seat. Competitor results respond to the market.

| Strategy | Matched | Other | Matched index | Other index | Advantage | Mean advantage during R5–10 |
|---|---|---|---:|---:|---:|---:|
| Cost Leadership | Siemens MES | Salesforce CRM | 53.350 | 50.119 | 3.232 | 5.363 |
| Customer and Supplier Intimacy | Salesforce CRM | Siemens MES | 53.675 | 51.464 | 2.212 | 3.699 |

Differences use unrounded scores. The two aligned strategies finish 0.325 points apart. Each index averages ten equally weighted rounds. Before activation the intimacy CRM stack trails MES by 0.0195 points on average. The six active rounds contribute 0.60 × 3.699 and the first four contribute 0.40 × −0.0195. A cumulative lead of three would require a sustained advantage of about five points during the active rounds. The four FCLI perspective weights and the cumulative formula are unchanged.

**Cost Leadership.** During R5–10, plant scheduling eliminated 8.83 planned changeovers per quarter on average. MES vs CRM yielded 91.61% vs 86.05%, with cost per kWh of $61.97 vs $66.79. Ten-round profit was $14.86M vs $7.74M. The trade-off was a 91.7% order fill rate vs 95.9%.

**Customer and Supplier Intimacy.** CRM worked 13.19 cases per active quarter. Estimated churn was 4.15% vs 7.08% with MES. Estimated NPS was 53.9 vs 20.9. Profit reached $12.86M vs $11.85M. Fill fell to 93.1% vs 96.3%. More demand did not guarantee fulfillment. The operating margin difference averaged only about 0.45 percentage points. Review the cost and capacity of keeping service commitments before increasing the financial value of retention.

| Matched investment | Full | No redesign or delegated authority | 10% training | Connection failed R5–10 | ERP and connector alone |
|---|---:|---:|---:|---:|---:|
| Cost Leadership + MES | 53.350 | 51.086 | 50.988 | 51.407 | 50.520 |
| Intimacy + CRM | 53.675 | 52.225 | 52.361 | 49.355 | 51.340 |

The full case uses the standard tier, all seats, 80% training, 100% process redesign and 100% decision rights for the specialist. The ERP and connector are common to both arms. Purchase Kingdee in R1, the specialist in R2 and integration in R3. Test register mapping in R4 and switch in R5. CRM owns orders in its arm. The MES arm keeps orders in ERP and deploys MES as a service. Each stack has its own implementation cost. Connection failure is a stress test affecting other connected work too. Full means configured, with normal incidents still in effect. These runs differ from W14N in both timing and ERP choice.

## What students can inspect

New enterprise sections start with operating_processes_v1. Settings are checked on resume. Existing sections and inherited quarters keep their original terms. After a student round closes, open **Workspace → Operating review**. Inspect prior order IDs, exposure, worked cases, time available, setup counts, planned production sequence and the latest results. Follow the links to customer orders and inventory movements. Score evidence explains the measurement assumptions.

## Rules and assumptions

* The specialized workflows require the corresponding strategy and objective, deployed ownership or service, a deployed inventory system, working integration, trained users, process redesign and decision rights. Customer intimacy uses the combined customer and supplier objective. Cost leadership uses operational excellence. An outage, integration delay or strategic transition can block the specialized work. The usual configured product capabilities remain available subject to existing rules. These two workflows replace the previous extra strategic capability multiplier for Salesforce, HubSpot and Siemens MES. They do not produce a second CRM negotiation bonus.
* Order exposure uses actual modeled promise dates and returns. Pending shipments enter when assessed. Backlog cannot generate a second renewal for the original order. A missing delivery cannot be resolved through a phone call. Rank remaining late and damaged volume by its original sales value after ordinary handling. Allow 120 minutes per trained active user times redesign, with one hour per case. Decision rights limit the recoverable fraction. No change to previously invoiced quantities.
* Segment churn is modeled at 2% plus 20% of unresolved volume share, capped at 12%. Churn is weighted by eligible volume. The previous experience model supplies a fallback for empty cohorts. Only the repeat-purchase portion of market demand is exposed. Firms compete for released volume with the existing segment choice rule. The share bridge includes net renewal movement in own changes. Recovered cases can still lose a sale. New demand flows through the usual orders, physical fulfillment, receivables and income statement. These are modeled repeat purchases, not a signed contract register.
* Estimated NPS uses the full existing upper bound of 72. The former estimate could reach only 42. The new assumption classifies 72% of satisfied volume as promoters, the remaining satisfied volume as passive and unresolved volume as detractors. This is a teaching assumption, not a customer survey. The existing aggregate service experience estimate and the case queue use different denominators because the former also covers backlog.
* The plant uses last quarter's order mix as a template. Segments stand in for product families. A planner can regroup a fraction of lots equal to the smaller of decision rights and redesign times trained active coverage, with full scheduling reach at 50% trained active coverage. Reject changes that increase setup counts. Each avoided switch frees 90 minutes within a 65-shift quarter. Full avoidance can recover half the gap to 97% material yield. Capacity remains bounded by installed capacity. Only time left after extra production can advance dispatch by up to two shifts. Actual shipment dates determine the delivery KPI. Material issues and sales remain subject to purchasing, inventory and dispatch constraints.
* This experiment does not establish that a particular host is best. CRM and MES use existing infrastructure and integration dependencies. The scenario uses one event schedule and one matched objective per strategy. Differentiation, Focus and additional vendor-specific options remain outside these two specialized workflows.

## Reproduce

From the backend directory with the project Python environment, run the following commands.

```sh
python -m scripts.w15_processes > /tmp/w15-rounds.csv
python -m scripts.w15_review /tmp/w15-rounds.csv
pytest -q tests/test_process_rules.py
```

The review verifies all perspective totals, every cumulative close and the absence of specialized activity before activation or under the blocked controls. The additional Workspace journey test requires a built frontend and Playwright Chromium with WORKSPACE_DIST set to the build path.
