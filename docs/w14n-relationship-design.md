# W14N · How strategy changes the value of a system

Design review against W14M (a33042c). The workbook documents the present rules and test results. The decision policies below are proposals. No changes to grading, saved games or student choices.

## What the current engine can distinguish

Open [the instructor workbook](w14n-relationship-map.xlsx). Start with **Index trace** and **Host replays**. For a particular purchase, filter **Strategy and objectives** by strategy, objective set and product. Join by product name to **Catalogue**, **Options and tiers** and **Host links**. A purchase gate is separate from a technical prerequisite, a working deployment and a measurable benefit.

* Four strategies × 14 nonempty sets of one to three objectives × 32 products give 1,792 static evaluations. The map includes blocked purchases. It does not claim every combination was played.
* There are 12 families. Only two conflicts carry explicit mismatch reductions, CRM under cost leadership and manufacturing under customer and supplier intimacy. The four shared families are hosting, ERP, integration and data infrastructure. Focus and intimacy both give their highest objective fit to intimacy. Improved decision making peaks at 0.70 under focus. Check whether students can explain the difference between a target segment and better service for all customers.
* Three hosts × 29 other products give 87 links. Only custom ERP and three databases accept a direct host choice. CRM and MES can depend on a hosted workflow indirectly. Assigning an on-premises server to a vendor's SaaS product would teach the wrong dependency.
* Eight products offer adjustable add-ons across security, AP automation and integration. Neither Salesforce nor Siemens MES offers one. Feature tiers are separate. Security can reduce outage risk, but cannot give a service representative access to a missing order history.

## Measured evidence

**W14M** used the vendor ERP comparison across six firms and ten scored rounds. CRM beats MES for intimacy by 0.36 cumulative points (52.29 vs 51.93). MES beats CRM for cost leadership by 2.29 (52.77 vs 50.48). The cumulative index is the arithmetic mean of round scores. A sustained five-point advantage starting in round 8 contributes only 1.5 points by round 10 if earlier results are identical.

Cost leadership with MES earned $13.524M in cumulative net income against $7.668M for its core ERP comparison. Net income does not enter the index dollar for dollar. The 1.91 point increase reconciles to financial +1.977, customer −0.541, internal +0.424 and learning +0.050, subject to rounding. Margin alone supplied +1.146 points. Its maximum is 8.75 points at 15% margin. MES reached that threshold in 16 of 30 firm-rounds in rounds 6–10. This explains one limit on financial sensitivity. It does not establish that changing the cap would solve the CRM problem.

**W14N** uses a different ERP and rollout schedule. Compare within each experiment. [Raw results](w14n-host-runs.csv) cover 288 focal runs across six firm positions, four strategies with one objective each, three hosts, two applications and two security levels. Each has ten scored rounds. The host is purchased in R1, specialist in R2 and custom ERP in R3. Teams test in R7 and switch in R8. CRM owns orders in one arm. In the other, ERP owns orders and MES supports manufacturing. These are workflow comparisons. Rival plans are fixed by seat and results can respond to competition.

| Strategy and system | On-premises | Cloud | Hybrid |
|---|---:|---:|---:|
| Cost leadership, MES | 46.319 | 47.386 | 47.441 |
| Cost leadership, CRM | 44.996 | 46.017 | 46.062 |
| Intimacy, MES | 45.612 | 46.683 | 46.742 |
| Intimacy, CRM | 45.588 | 46.689 | 46.753 |

These are mean cumulative points with security set to zero. Under intimacy on cloud, CRM earned $4.063M versus $4.321M for MES. There is little evidence here of an advantage to amplify. Each on-premises run recorded one offline round after cutover. At full security each recorded zero and the intimacy CRM mean rose to 46.418. Cloud and hybrid recorded zero at both settings. This is one event schedule with three rounds of exposure. It cannot establish a general ranking of hosts or the expected return on security.

## Proposed deterministic rules

Define reusable rules per business decision. Resolve each actual product through its family, supported actions, dependencies and configured options. Keep a separate record of which transactions qualify. This lets a new vendor inherit a rule while preserving actual differences in capability.

1. **Strategy** commits the firm to a market promise and a scarce resource allocation. Record the target segment, service promise, plant policy or innovation budget before the round. A strategy label by itself cannot create demand.
2. **Objective** specifies what management intends to improve. Operational excellence targets cost per conforming unit and cycle time. Intimacy targets retained contribution and supplier reliability. Innovation targets accepted new products and avoided returns. Improved decision making targets forecast error and the cost of the resulting purchasing or staffing decision. Multiple objectives compete for the same people and budget.
3. **Infrastructure** determines whether the workflow can run where and when needed. Resolve local availability, data age, capacity, recovery time and expense along actual dependencies. Charge common services once. A failed feed can leave yesterday's records usable while excluding today's changes.
4. **Application** identifies the action that can change the outcome. Apply its add-on only to eligible work. A module can increase the number of cases found or reduce handling time. Its cost and false positives can consume the benefit.
5. **Complementary assets** determine execution. Require an accountable owner, available trained hours, authority to act, a changed procedure and adequate data. Reuse existing training, migration and integration state. Expose new choices where no state exists. Never silently assume full adoption.
6. **Close** records the actual changes to orders, inventory, costs, revenue and cash. Derive KPIs from the same records. Show eligibility, failure reason, action, result and weighted points in Workspace. Reconcile to FCLI. Replace any prior shortcut rewarding the same outcome, including overlapping CRM premiums or family uplift, before enabling a new rule.

### Strategy and objective interactions to implement

Each cell names the decision affected. These are hypotheses for teaching scenarios. They require measurable constraints and costs even when the fit is strong.

| Strategy | Operational excellence | Customer and supplier intimacy | Innovation | Improved decision making |
|---|---|---|---|---|
| Cost leadership | MES sequences long runs to reduce changeovers | Supplier exchange consolidates replenishment | Quality inspection trials a lower-waste process | Forecasting resizes batches to avoid excess stock |
| Customer intimacy | Order automation frees case hours | CRM assigns at-risk accounts and SCM expedites commitments | Customer feedback guides service changes | Analytics ranks cases by expected margin at risk |
| Differentiation | MES protects premium tolerances | CRM traces complaints to product lots | Quality and knowledge systems approve a revised design | BI identifies defects worth fixing by product line |
| Focus | SCM reserves capacity for a chosen niche | CRM tailors service to named accounts in that niche | Collaboration supports a niche variant | Segment reporting directs scarce stock to target orders |

A cost leader can use CRM to lower service cost. It gets little from expensive bespoke follow-up when customers buy on price. An intimacy firm can use MES to keep delivery promises. It gets little from extra throughput if unresolved complaints are the binding constraint. Model these opportunity costs explicitly.

### Hosting and application options to implement

| Deployment | Where it can earn its cost | What can erase the gain |
|---|---|---|
| On-premises | Predictable high plant utilization, local MES work during a WAN failure if local records and equipment are available | Idle capacity, weak local support, site outage, stale external orders |
| Cloud | Variable volumes, distributed service teams and seasonal campaigns when capacity can expand | Usage charges, network loss, data residency constraints where specified by the case |
| Hybrid | Continue local production while sharing current inventory with customer service | Duplicate support cost, stale reservations, untested failover and reconciliation work |

Only apply these differences to workloads with the required capabilities. Add separate settings for local continuity, elastic capacity or tested replication if students can actually configure them. Security affects incident exposure. Integration affects record freshness and completeness. AP automation affects matching effort. Proposed CRM case prioritization and MES scheduling options should affect selection and time respectively. Use marginal benefits only on the work remaining after the base capability.

### First two rules to build and falsify

**Renewal rescue.** Generate the same eligible expiring contracts and customer response thresholds for paired runs. Preserve customer IDs. A timely linked complaint can enter the case queue. A prioritization option changes queue order. Process cases until trained minutes or authorized concessions run out. Apply the customer's response to price, issue resolution and delivery promise by the deadline. Replace the original renewal outcome once per contract. Deduct discounts, service time and fulfillment cost. Count retained customers, lost orders and contribution. Test missing IDs, an expired deadline, no owner and insufficient inventory. A promise that cannot be delivered must remain visible.

**Plant scheduling.** Use identical orders, due dates, input lots and shift hours. MES can resequence eligible jobs when operators are trained and the schedule arrives in time. Subtract changeover and downtime from shift capacity. Bound production by inputs and available minutes. Record scrap, good units, overtime, lateness and unsold inventory. Only shipped units earn sales. A longer batch may reduce unit cost and delay a priority customer. Test a material shortage, a disconnected site and weak demand.

For both, log the rule version, source IDs, eligibility count, binding constraint, changed decisions, resulting transactions and comparison with the unchanged policy. Replaying the same opening state and events must reproduce the same ledger. A comparison run must never post to the live ledger.

## Calibration gate for discussion

Start with the two rules above. Use matched firms, equal launch dates, the same rival policies and events, then repeat with realistic migration delays. Rotate incidents and demand patterns independently. Include the ERP-only baseline, remove one complementary asset at a time and test both a normal and a constrained market. Compare post-launch business outcomes, annualized costs where relevant, and the cumulative ten-round index separately.

Suggested initial teaching test for a deliberately discriminating case with six active rounds: target at least three cumulative points between matched and mismatched stacks in each direction, with the expected sign in at least five of six firms and aligned strategies within one point on average in the balanced scenario. These thresholds are proposed review criteria, never points awarded by the engine. Stress cases should allow reversals. If transactions barely differ, revisit the decision and its economic exposure. If transactions differ materially but points barely move, inspect normalization, caps, offsets and exposure time before changing weights.

## Reproduce from backend at W14M plus these scripts

Use the project Python environment with openpyxl installed. The workbook generator checks 600 W14M observations, KPI reconciliation, host group coverage and sheet sizes. The host runner checks workload assignment and cumulative score arithmetic.

```sh
python -m scripts.w14m_priorities > /tmp/w14m-rounds.csv
python -m scripts.w14n_hosts > ../docs/w14n-host-runs.csv
python -m scripts.w14n_map /tmp/w14m-rounds.csv ../docs/w14n-host-runs.csv
```
