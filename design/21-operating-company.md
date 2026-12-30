# 21 · The operating company and its information systems

For the implementation status and release checks, see the [remediation record](../docs/company-lab/remediation.md).

30 December 2026 · Architecture proposal following SPEC_PROTOCOL.md · design discussion, pending independent review before implementation dispatch. Extends [Design 20](20-operational-data.md). The seven-round offline exercise below is executable today. All proposed module boundaries, event fields, workflows and tests marked NEW describe future work.

## Spec basis

[V] Targeted source extracts inspected on 30 December 2026. Recheck with `git rev-parse --short HEAD` in each project before reuse. References below are relative to the named checkout. Scope is source behavior. Live interoperability, production settings, team identity mapping and course calibration are deferred to pre-flight.

| Project and revision | Evidence from source | Reuse decision [NEW] |
|---|---|---|
| MIS-Sim 7393694 | backend/app/transformation/competition_runtime.py 388–441 rebuilds history by team, runs a section and returns state plus results. competition.py 2118–2142 derives production and sales from allocations, yield, capacity and demand. Lines 2196–2215 pass production cost into AP, then use the document match rate. Lines 2400–2410 store KPI, score and AP evidence. Lines 2498–2504 copy working state before committing a successful round. | Preserve competitive clearing and isolated close. Make procurement and goods movement precede production when activating physical inventory. Preserve the original formulas under old profiles. |
| MIS-Sim 7393694 | backend/app/transformation/competition_scoring.py 11–44 normalizes metrics, then weights each perspective and firm score. In the loaded competitive Quellis 0.9 case each perspective weighs 0.25. AP match weighs 0.12 within Internal, low 0.60 and high 0.97. | Keep score computation separate from operations. Attach evidence and review thresholds before adopting a new scoring profile. |
| GlobalStrat+ 1c0bceeb | backend/core/engine/sc_engine.py 123–155, 157–184, 203–237 computes the limiting input category, carries recovery periods forward and seeds each event template separately. talent.py 74–114 links staffing changes and pay to turnover, decays training and uses scenario headcount targets. advance_round.py 75–90 propagates failures. | Adapt shock timing, recovery, competing inputs and skill retention. Use MIS-Sim units and training history. Keep its existing market. Avoid charging a supplier event both as lost stock and a second generic capacity penalty. |
| ERPDB a9de4d2 | backend/app/services/manufacturing.py 86–122 computes component requirements, scrap and shortages after reservations. stock_valuation.py 78–96 computes weighted average cost. gl_posting_service.py 89–112 checks journal totals and assigns document numbers. | Reuse examples and verification cases first. Implement deterministic calculations locally. Keep the commercial ERP independent. Its database sessions, business dates and posting tolerances need separate decisions. |
| WorkLab 5c572b2 | app/services/operational_state.py 154–190 filters pending decisions by department and distinguishes unavailable data. nexus_adapter.py 240–299 initiates a configured browser launch and checks its response. Lines 319–344 mark the preview evidence mapping unpersisted. | Adapt department inboxes and launch handling. The adapter header describes an older blocked state. The executable method includes a launch path. Neither proves a working MIS-Sim connection. |
| AIB Study 02b35ee and AIDE c94bbcb | AIB backend/app/services/worklab.py 88–113 ties captured responses to decisions, time and digest. AIDE backend/app/services/agentops_trace.py 112–135 records parent, actor, status, source and unknown costs. | Bind student work to the exact snapshot used. Preserve agent recommendation, policy authority, human action, later correction and observed cost. Enforce authority in the process itself. |
| Nexus 662aa18 | api-server/src/routes/dataImport.ts 46–119 previews and imports into a user or team workspace. services/datasetCreation.ts 103–161 accepts typed rows and inserts scoped metadata. services/datasetRead.ts 41–68 checks dataset availability. src/pages/visualizer/VisualizerPage.tsx 145–172 requests 1,000 rows for the inspected model path. src/components/bi-workbench/MetricsTab.tsx 30–47 includes workspace and query sources. | Use Nexus for student investigations. Publish portable tables first. For larger datasets issue complete grouped queries and verify totals before charting. A limited preview cannot establish population totals. |

## Pre-flight verification register

| Check | Procedure and rejection condition | State |
|---|---|---|
| P1 source and pack | Run the exercise and tests below on the pinned pack. Verify all 21 KPI definitions and denominators against the loaded competition block before replacing any inputs. Reject profile mismatches. | [V] AP checked. Remaining KPI lineage review open. |
| P2 import | Parse the four files with Nexus services/tabularImport.ts. Compare ID types, all cells, row counts, cents and dates. A deliberately hyphenated invoice key was inferred as TIMESTAMPTZ because lines 38 and 240–241 recognize parseable date strings. The synthetic export reversibly substitutes underscores. | [V] All four passed local parsing. For arbitrary IDs, require explicit text typing or a collision-free encoding. |
| P3 integration | In a disposable Nexus course, prove the same two local firm IDs in different sections map to separate workspaces. Try a wrong team, retired membership, stale round and duplicate publish. Verify SQL, chart, row counts and artifact return. Disconnect Nexus during close. | [A] Live deployment compatibility unverified. Keep file exercise available. |
| P4 production accounting | Trace every current production cost, flex purchase, COGS, inventory balance and cash movement across ten rounds. Compare cents and units before and after enabling each proposed owner. Inject a duplicate inventory debit. | [A] Full substitution audit required before physical stock is authoritative. |
| P5 capacity and time | Benchmark ten teams, ten quarters, three internal months each, with retries and restart. Measure history size, close latency and report latency. Compare a failed database commit with replay. | [A] Select storage and limits after measurements. |
| P6 downstream review | Search backend, frontend, packs and exports for every changed command, score key and label. Verify all other profiles, instructor and student views, grade exports, coach and lab projections. Review commercial component reuse before importing any code. | [A] No cross-repository runtime change proposed for this exercise. |

## Settled design recommendations [NEW]

**Each firm continues to operate when students make no IT purchases.** Retain one MIS-Sim backend and the existing round clock. Modules are separately testable business functions within it. An instructor chooses a compatible versioned bundle at section start. If a detailed module is off, its existing aggregate predecessor owns the result. A module cannot quietly take over halfway through a scored class.

| Module | Owns | Decisions and business effects |
|---|---|---|
| Company and market | Opening balances, customers, employees, suppliers, facilities, operating calendar, external demand and shocks | Strategy and market competition supply demand. Stakeholders supply priorities, tolerances and adoption feedback. Neither invents completed transactions. |
| Business processes | Orders, shipments, receipts, production, reservations, payments, collections and unfinished tasks | Physical availability, process policies and available labor determine what happens. |
| People and work | Skills, staffing hours, task queues, learning and handoffs | Automation changes task minutes. Rework, absences and finite overtime can leave work overdue. Collaboration affects search and handoff time only where required by a task. |
| Technology and information | Application copies, field mappings, permissions, message queues, host placement, data freshness and agent decisions | A capability applies to an eligible live path with required inputs and actual adoption. Preserve what was known at decision time. |
| Finance | Journal, subledgers, accruals, cash, wages, taxes and inventory values | One posting per economic event. Distinguish when something happened from when it became known and posted. |
| Student data and BI | Versioned views of the firm's observed records, exceptions, data dictionary, assignments and evidence | Students investigate their own data and change the next plan. Nexus is an optional analysis client. A failed export can be retried independently. |
| Performance and learning | KPI inputs, normalization, FCLI, comparisons and assignment assessment | Firm outcomes and the student's quality of analysis are separate results. A submitted chart cannot change the underlying company's financial result. |

### Business time and data ownership [NEW]

One compliant route is a small deterministic function for each module under the current section close. Preserve the quarterly decision deadline. Start with three internal monthly periods for detailed operations. Settle market demand once per quarter, split quantities across months with deterministic residual allocation and make earlier backlogs consume later capacity. Do not draw demand again in the order module. Make data available after each committed close. Continuous wall-clock execution and mid-round decisions remain separate product choices.

1. Restore each firm's compact balances, open documents, staff, selected systems, copy versions and undelivered messages. Initialize new firms from case definitions and financial control totals. Zero AP means no invented opening invoices. Generate any required history by simulating a reconciled opening period.
2. Apply locked strategy, purchases, training, staffing and migration policy. Compute shared market pressure and independent service conditions. Availability of a receiving system cannot alter a truck's physical contents.
3. Process due work in business-time order. Employees and agents decide using information available to them. Physical execution enforces real constraints. A stale display can prompt an infeasible plan, which should generate a shortfall and rework.
4. Record a business event, any resulting application observations, tasks and posting requests. One writer per entity and period. A failed receipt message may coexist with a completed delivery. Financial recognition follows the documented evidence policy. Hold unverified items or use a documented fallback within capacity.
5. Reconcile quantity, money, staffing minutes, queue transitions and duplicate IDs before committing. Compute KPI inputs and FCLI from the committed close candidate. Persist the state, event history, evidence and publication request together. Retry external delivery after commit using the same snapshot identity.

Proposed event identity combines section, run, firm, process, document, line, event type and revision. Include an event ID, parent ID, effective time, recorded time, actor, quantity and unit, amount in minor units, currency and posting reference as applicable. A system copy adds source version, local key, mapping version, observed time, status and authority. A correction appends a linked adjustment. Reopening a saved report resolves its original snapshot. The ledger owns financial balances. The operational register owns physical quantities. Derived reports reconcile to them by scope and time.

### One end-to-end acceptance case [NEW]

The supplier accepts an order for 1,000 units at $20. Receiving physically accepts 980, the spreadsheet shows 1,000 and the supplier bills 1,000. Production actually issues 700. The warehouse has 280 left while the spreadsheet shows 300. A planner requests 290 using the spreadsheet. In a controlled run with no alternatives, 10 units of the request cannot be filled. An accurate system can flag that shortfall earlier. It cannot manufacture the missing units.

Finance independently verifies the signed receipt, recognizes $19,600 and holds $400 for correction. Of the raw materials, $14,000 moves to work in process and $5,600 remains. A $5,000 payment leaves $14,600 payable at cutover. These are acceptance inputs for a future joined scenario. Current automatic AP terms use half then the remainder. Never feed the hidden 980 to a student before evidence becomes visible. A stock count later exposes the difference. Correcting a spreadsheet copy leaves the physical quantity untouched.

### Migration is an operating decision [NEW]

Carry forward Design 20's fixed AP trial, payment refresh, verified mapping and single writer. Add an estimate showing document counts, mapping gaps, unavailable fields, training time, staff diverted, IT spend and expected interruption. Distinguish a new application from a host move. Students choose scope, archive, staged or immediate transfer, and fallback. One permissible experiment compares two firms buying the same ERP but preparing differently.

* During preparation, account for cleansing, testing and ordinary work competing for the same staff hours. Open discrepancies remain assigned to an owner. A duplicate vendor, wrong currency or missing receipt prevents automatic acceptance.
* During parallel operation, the destination runs a read-only comparison. The source takes all real payments. Apply the final change log once, prove balances and compare counts by disposition before switching. A second import cannot recognize income, issue stock, pay an invoice or earn KPI credit.
* On failure before switching, keep the source active. After switching, recover from a checkpoint plus subsequent confirmed entries. Reversing ownership requires reconciliation. Block retirement with outstanding work, active dependencies or unreadable required history. Continue legacy running costs until retirement.
* Report migration labor, backlog, delay, duplicated operating costs, mapping exceptions, reconciled value and eventual benefit separately. Use missed work, actual spending and errors as consequences. A flat score penalty for purchasing an ERP is unnecessary.

### Student work and score provenance [NEW]

Make the path bidirectional. Start at a KPI and drill to numerator, denominator, affected documents, system version, actor and response. Start at a transaction and show its workload, postings and KPI contribution. Expose role-appropriate operational records and discrepancies discovered by the reporting date. Keep true simulated state, future shocks, hidden error labels and rivals' documents outside student extracts. A later debrief may disclose verified differences with dates.

A snapshot manifest should bind run, firm, period, schema version, source close, row counts and reconciliation totals. Publish each authorized version once. Map MIS-Sim identity to Nexus on the server, never by matching a display name. Attach a saved query, chart, interpretation and action to the specific snapshot. Record the next round's outcome alongside the original prediction. No BI service participates in the accounting commit.

For each metric specify owner, grain, numerator, denominator, missing-data rule, direction, bounds, perspective, weight and source evidence. Compare zero-volume and stale periods separately. Preserve K15's existing no-invoice carry-forward and show the denominator. Track both raw performance and normalized score. Score technology through observed effects. Retire a direct capability proxy when an operational measure takes over the same effect. Keep financial cost and service quality separately visible and audit their combined sensitivity.

## Open decisions [NEW]

* Course designer chooses the number of internal periods, interventions and evidence available before close. Compare workload and student ability to act on information. Start with quarterly submissions.
* Finance and simulation designer define the accounting calendar, tax, wage, credit, lost-sale and backlog assumptions. Model finite task capacity before adding delayed-payment penalties.
* Product and engineering decide file import versus managed Nexus publishing after P3. ERPDB remains a separate product. Extract a shared package only after two equivalent implementations pass the same contract fixtures.
* Course owner approves thresholds and strategy weights after paired runs on unchanged demand and a distribution study. In the seven-round lab, 32/90 and 44/90 both produce zero AP index. Automatic reweighting would undermine class comparability.

## Build phases and definition of done [NEW except E0]

| Phase | Deliverable | Verify and deliberately break |
|---|---|---|
| E0 [V] | Offline company data exercise | Run the commands below. Six planted defects reject wrong firm, duplicate payment, changed invoice, wrong migration value, broken queue and inconsistent match rate. |
| E1 | Common event history, role-filtered copies and student views over v3 | Replay a close twice and compare IDs and totals. Inject a cross-firm reference, a future receipt and an undisclosed count. Reject all three. Reproduce the exercise totals without exposing hidden fields. |
| E2 | Shared staff capacity, preparation work, parallel run, retirement and rollback | Cap regular plus overtime minutes. Confirm excess work carries forward. Interrupt both sides of cutover and retry a late payment. Reject two writers and premature retirement. |
| E3 | Purchasing, physical stock, production and valuation | Run the 980-unit case. Withhold the count until reconciliation. Reject an extra material posting, negative stock and an incorrect unit. Validate P4. |
| E4 | Order to cash | Demand becomes orders, reservations, picks, shipment, sales invoice, collection, returns and aging. Reconcile ordered to shipped, cancelled and open. Reject duplicate invoices and cash applied twice. Remove immediate cash sale for credit orders. |
| E5 | Workforce, collaboration and BI investigations | Join tasks to staff capacity, labor expense, handoffs and evidence. Remove access to one knowledge source and measure affected work. Test a disconnected Nexus, a second team and a 1,001-row aggregate. |
| E6 | FCLI review and release | Reproduce all perspectives from source evidence. Disable one measured system and confirm the expected operational path changes. Plant a duplicate benefit and fail the comparison. Test deadlines, lock, zero activity, full class replay, restart, accessibility and mobile use before rollout. |

Existing profiles, released packs, commands, grades and stored results stay frozen. New behavior requires a new explicit version. Missing required inputs or unknown versions stop the proposed close before writes. No discretionary plan continues prior policy. Inaccessible information shows unavailable. A BI timeout preserves the previous snapshot with its date. Late edits and stale revisions leave the sheet unchanged. No new production API, schema or screen is defined by this draft. Each phase requires a reviewed contract, negative tests and UI acceptance material before dispatch.

## Reproduce E0 [V]

From backend, run `PYTHONPATH=. python3 scripts/company_lab.py /tmp/mis-lab-new` with a new output directory. Then run `PYTHONPATH=. python3 -m pytest -q tests/test_company_lab.py tests/test_invoice_register.py tests/test_receipt_delivery.py`. The exercise uses the v3 competitive runtime with a disposable firm, JSON state round trips and no live database. Copy [the questions and queries](../docs/company-lab/) alongside the four CSVs and SQLite file. SQL uses the same grains as the files.

From Nexus api-server, run `node_modules/.bin/tsx ~/projects/mis-sim/backend/scripts/check_nexus_import.cjs /tmp/mis-lab-new`. This local check reads the fixture files without publishing.

Observed on 30 December 2026: 30 tests passed. 569 invoices, 868 allocations, 130 receipt status observations and seven close summaries. All 74 Round 2 invoices split payment across two systems, with $8,733,530.75 transferred and $0 remaining on those invoices. The seven closing liabilities all reconcile. Nexus parse only, with 10,000-row and 100-column test limits, compared IDs as text, dates as calendar days and numbers by value. No workspace write or live-data authorization tested.

## Student playthrough

Run E0 now. Start with the CFO's questions in the lab. Identify one split payment, compare the Round 5 and 6 receipt IDs, explain the unchanged waiting count and connect first-pass rate to the score. For E1–E6 repeat from inside the firm. Commit a recommendation using the available evidence, observe the next close and compare it with the forecast. Finish by explaining what the firm did, what its systems recorded, what employees knew and which consequences reached FCLI.

## E1 delivery and sequencing · 30 December 2026

[V] [E1 guide and browser evidence](../docs/company-lab/history.md), [schema 1](../CONTRACTS.md#company-history--schema-1), [independent consistency review](../docs/company-lab/e1-review.md). E1 covers v3 student-visible activity derived from committed team results. Each stored close remains the source of truth. The first pass split projection, student interface and independent API checks into parallel packages. The integration owner linked these using the snapshot contract. No operational formulas changed.

### Proposed E2 work packages [NEW]

Use a single integration owner for the close sequence and postings. Freeze identifiers, units, queue ordering and the decision contract before assigning implementation. Run the following independent tracks against the same fixtures.

| Track | Can start in parallel | Boundary and dependency |
|---|---|---|
| Staff capacity | Regular minutes, overtime ceiling, work priority, unfinished queue, training and absence fixtures | Own task allocation only. Publish minutes used, completed work and overdue tasks. Finance owns their effects. |
| Transfer preparation | Map validation, trial comparison, staff estimates, read-only shadow results and retirement blockers | Use a capacity stub until the first track lands. No direct postings. Publish proposed owner change and remaining work. |
| Financial controls | Fixture for pending verification, accrual, recognized AP, late payment, duplicate protection and rollback | Model expected journals independently of the allocator. Agree recognition and fallback policy before connecting to the ledger. |
| Student experience | Mock the migration decision, time budget, backlog and exception reports | Read fixed example contracts first. Recheck against the integrated API, including mobile and current role scope. |
| Independent verification | Paired identical workloads, adverse data, replay, late-payment and no-purchase controls | Build expected outputs independently and test a deliberately doubled cost and premature retirement. |

Join in order. First link staffing and preparation so the same minute cannot be used twice. Next connect tasks and journal entries under one atomic close. Then add ownership changes, history projections and UI. Reconcile before permitting retirement. Do not implement physical inventory and order-to-cash postings concurrently against changing accounting rules. Their source reviews, fixture design and data dictionaries can proceed independently.

## E2 delivery · 30 December 2026

[Implemented pilot and paired experiment](../docs/workforce-pilot.md) · [schema 2](../CONTRACTS.md#finance-staffing-and-migration--schema-2). The v4 pilot joins the five packages under quarterly close. Verification includes interrupted receipt delivery on both sides of a switch, delayed recognition, partial processing, payment replay, blocked retirement, host binding, rollback, two-team isolation and earlier snapshots. The comparison uses a read-only conversion. Human absence and training adjustments, independently simulated shadow operations, monthly processing and score calibration remain outside this pilot. E3 starts with physical unit controls and the 980-unit reconciliation case.

## E3 delivery · 30 December 2026

[Student scenario, assumptions and accounting audit](../docs/company-lab/inventory.md) · [schema 3](../CONTRACTS.md#purchasing-and-stock--schema-3). V5 applies recorded-stock planning before supplier clearing, constrains production by physical receipts and available flex, carries raw and finished balances, and reconciles material movements to Finance. The P4 comparison covers ten quarters of v4 and v5, a restart, and additional adverse and overproduction cases. Production completes within the quarter. Individual monthly work orders, longitudinal work in process and KPI recalibration remain open. E4 will address customer orders and collections.

## E4 delivery · 30 December 2026

[Order-to-cash exercise and paired runs](../docs/company-lab/order-to-cash.md) · [schema 4](../CONTRACTS.md#order-to-cash--schema-4). V6 joins competition demand to customer orders, available stock, picking capacity, shipments, damage credits, credit invoices, aging and collections. Ten quarters of quantity and receivable controls include a checkpoint restart. Paired runs separate the effect of service availability from collection policy. The sales register persists through AP ownership changes. Calibration, a separate packing process and discretionary customer credit remain open. E5 covers workforce, collaboration and BI investigations.

## E5 delivery · 30 December 2026

[Investigation guide](../docs/company-lab/productivity.md) · [controlled runs](../docs/company-lab/productivity-comparison.csv) · [schema 5](../CONTRACTS.md#finance-productivity--schema-5). V7 uses two existing catalogue capabilities to change measured invoice exception work. Department summaries reconcile to complete task histories, staff capacity, payroll increments and overtime postings. Tests cover guide removal, disconnected close and export, isolated teams, reloads, a 1,001-task boundary and the 1,037-row lab. Nexus file parsing was tested locally. P3 managed workspace isolation and publication remain open. E6 covers FCLI evidence, calibration and release readiness.

### E6 · Score evidence and release review

[Student exercise and release assessment](../docs/company-lab/scorecard.md) · [paired AI experiments](../docs/company-lab/calibration.md) · [quarterly class replay](../docs/company-lab/replay.md) · [contract](../CONTRACTS.md#fcli-evidence-review--e6).

P1 is checked for all 21 competitive Quellis 0.9 measures on v7. P5 covers the implemented quarterly clock and local SQLite recovery. P6 includes grading, debrief, instructor monitoring, round controls, legacy transformation tests and the competitive score display. The pilot preserves the original results. A separate scoring profile would be required to change the AP floor or substitute new measures. Managed Nexus publication, three internal monthly cycles, production database load and live classroom validation remain unproven.

### Post-E6 calibration and rollout review

[Release assessment and 21-measure review](../docs/company-lab/release-review.md) covers training scope, grading modes, AP controls, warehouse and sales observations, and concurrent PostgreSQL closes. Existing scores are preserved. The recommended next graded profile must correct the training audience and distinguish active coverage from implementation preparation.

### E7 · Measured performance

[Implementation, assumptions and classroom evidence](../docs/company-lab/measured-performance.md) · [interface](../CONTRACTS.md#measured-company-performance--e7). New sections can opt into v8 for active training coverage, change and Finance workload, AP risk and threshold comparison, pre-correction inventory evidence, delivery dates and forecasts committed before demand is known. The v7 review is retained as historical evidence. Earlier sections remain on their original rules.

### Post-E7 calibration · Invoice controls and one-firm demand

[Teaching guide](../docs/company-lab/invoice-controls.md) · [Group comparison](../docs/company-lab/group-review.md) · [One-firm comparison](../docs/company-lab/single-market.md). V9 is an instructor choice for new sections. Teams can inspect automated decisions, evidence for withheld approvals and processing effort. Only one-firm sections receive a resized market. Individual exercises and quizzes remain future work.
