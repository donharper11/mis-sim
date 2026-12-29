# Applications · Supplier invoice operations v1

**Next design · 2026-12-29.** [Operational continuity and migration](../design/20-operational-data.md) tracks open work, including the [catalogue eligibility finding](invoice-catalogue.md). This document describes the same-round AP prototype.

Authored under SPEC_PROTOCOL.md. Base revision 28b956f. Scope is a playable purchasing and Finance cycle for competitive Quellis. Hypothesis — replacing the AP proxy with reconciled documents lets students explain an investment's effects without turning them into clerks.

## Spec basis and pre-flight verification register

Reviewed the following source extracts before design.

| Source | Verified behavior | Reuse decision |
|---|---|---|
| ERPDB backend/app/services/autonomous/chains/invoice_matching.py, _match_lines | PO, receipt and invoice checks separately weight quantity and price. Partial receipts and small price differences lower confidence. | Adapt the single-line comparison locally using integer money. ERPDB's session, event router and tenant writes would compete with round rollback. |
| Worklab app/services/operational_state.py and AIB Study backend/app/api/decision_bindings.py | The state owner supplies department evidence and a brief points to actual decisions by ID. | Store a single team-round evidence record. Bind the list and drill-down by document ID. No external student identity, grades or tenant needed. |
| AIDE backend/app/services/agentops_trace.py and operational_workflows.py | Project safe evidence, condition, control gate, handoff and outcome separately. | Show observed evidence and final reconciled facts. Human control is distinct from the agent's recommendation. |
| MIS-Sim backend/app/transformation/competition.py, competition_present.py and frontend/src/design/DesignScreen.jsx | Supplier clearing, costed production, realized capabilities and scored rounds exist. The student view reads closed records. | Run inside atomic close. Use the existing sheet revision and team selection. Keep planning screens compact. |

## Settled and open decisions

Start with one process. Each firm inherits the pack's supplier mix and opening capabilities. An order is generated for each purchasing lot from supplier demand, actual allocation and material use. Allocate the existing production material posting to receipts in cents, including separately identified flex purchases when needed. Unfulfilled quantities have no invoice. Existing immediate cash settlement remains. No second material posting. Price, quantity and data capture errors arise from repeatable workload rules. Individual invoices are simulated, not historical source documents.

| Driver | Work affected | Measurement |
|---|---|---|
| Supplier collaboration and data quality | Price and quantity discrepancy risk | Invoice against accepted delivery |
| ERP matching, integration, automation | Record capture and comparison | First-pass clearances, review minutes |
| Platform uptime | Access to automated comparison | Manual fallback |
| AI invoice capability and delegated authority | Recommendation, review or provisional clearance | Wrong clearances and unnecessary reviews |
| Finance review and reconciliation | All exceptions corrected before settlement | Actual minutes and overtime expense |

Use the same workload with manual handling as the productivity reference. Hours released do not reduce salaried payroll. Only overtime above the quarterly AP allowance is charged. K15 is the fraction correctly cleared on first pass. Carry the previous value for zero invoices and disclose the missing denominator. Apply relevant external AP adjustments to work quality upstream. AI is a simulated policy, with every invoice reconciled before payment. An incorrect clearance is a control failure, not a realized loss. Threshold scores are heuristics, not calibrated probabilities.

New competition sections use v1. Preserve the original rules when restoring previously closed sections without a version. Frozen packs and old results stay intact. A future read-only Worklab adapter would require explicit section, team and round bindings plus a decision-ID namespace. Do not call remote services during round close.

Open for later work — other processes, raw stock, dated credit terms, unpaid balances, cross-quarter queues, per-host placement and failures, audit sampling, employee reassignment and a live integration. Validate time, error and overtime assumptions against classroom play before release.

## Build phases and definition of done

| Phase | Verification |
|---|---|
| Documents and matching | Repeatable IDs and exact cents. Test partial delivery, no delivery and flex. |
| Policy and costs | Recompute match rate and time from rows. Exercise false clearance, review and disabled automation. Reconcile the ledger. |
| Persistence and student view | Reload the same section. Check own-team records, locked plans and older rules. |
| Interface | Open Applications, compare rounds, inspect an exception and save a policy. Check phone width, lint, production build and competition calibration. |

## Playthrough

Close one round without purchases. Open Applications → Invoice operations. Inspect the PO, receipt and invoice behind a review. Compare the same volume of manual work. Buy and roll out an ERP, then Basware after the ERP is live. Compare provisional decisions under human review and delegated authority. Check the recorded policy after closing. Trace a correction to K15 and reconcile total approved materials against the production posting. Compare overtime with the income statement's unit running cost. Distinguish reduced workload from cash savings.

## V1 operating assumptions and evidence

These are instructional parameters for the simulation. No vendor performance claim is implied.

* Prices and quantities come from the existing round. The engine splits each supplier's allocated material used in production into lots of approximately five model units. Remaining demand may create unfilled orders. When production draws more than the allocation, a flex purchase closes the gap. The production materials charge is the control total. Costs are allocated by quantity and price multiplier with a cumulative rounding adjustment. This is a subledger for same-round settlement. It does not independently set supplier prices or model trade credit.
* The same round, supplier and lot position draw the same simulated risks across firms. Quality and collaboration reduce invoice errors. Integration and adoption reduce missing receipts. A separate availability draw routes offline work to Finance. Uptime is shared across the firm and taken before post-close lab adjustments.
* The highest effective source for each capability comes from the existing model. Supplier collaboration can combine multiple products, with the largest contributor named. Invoice AI can come from an analytics add-on as well as a dedicated product. The first version assigns relevant lots to AI first, then ERP, then employees. AI and ERP coverage overlap. Realized capability already includes training, adoption, configuration and data quality.
* A clean manual match takes 15 minutes. Automated processing takes one minute of staff time. Referral adds 12 minutes. Discrepancies take 20 minutes to correct and a wrong preliminary approval adds 25 minutes for reversal. Regular capacity is 16 hours for this task. Additional minutes cost $0.75 each. Manual reference time assumes access to all source records. This small capacity represents a share of the department's time.
* The simulated agent uses an ERPDB-style match score. Quantity contributes 50 for agreement, 30 for valid partial billing and 10 otherwise. Price contributes 50 within 0.1%, 35 within 2% and 10 otherwise. Missing evidence forces review. An outdated price may make a bad invoice appear valid. The policy starts with human sign-off and can change each open round. The manager can instead authorize approvals at 95 or 85. Finance reconciles every decision before posting.
* K15 counts correct first-pass clearances divided by all supplier invoices. It includes successful manual matching. Human referrals require a second pass. Each completed period preserves its own policy and evidence. The API returns the current team's closed periods. The scorecard uses the existing normalization and perspective weights. New rules start at the first close. Previously saved firms without ap_version continue under the original rules and do not get synthetic history.

## Controlled playthrough

Run six firms with cost leadership, default role-based rollout and full training. Ampfield Energy buys Kingdee in round 1 and Basware in round 3. The five rivals make no new purchases. Hold the approval policy fixed within each run.

| Round 9 | Human sign-off | Threshold 95 | Threshold 85 |
|---|---:|---:|---:|
| AI examinations | 11 | 11 | 11 |
| AI clearances | 0 | 8 | 9 |
| Incorrect clearances | 0 | 1 | 2 |
| Finance minutes | 1,316 | 1,245 | 1,258 |
| Overtime | $267.00 | $213.75 | $223.50 |

Inspect INV-1-09-006 under threshold 85. A 1.5% price variance scored 85. Finance removed $3,368.14 before settlement. The extra approval required 13 more minutes than routing the discrepancy directly to review. These outcomes illustrate the control tradeoff in this company and round. They do not establish an optimal policy across firms.
