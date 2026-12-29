# 20 · Operational data, migration and application readiness

**Design v1.1 · 29 December 2026 · SPEC_PROTOCOL.md · phased implementation**

Keep all offers in the existing strategic simulation. Build a separate, opt-in purchasing and Finance exercise with six purchasable systems and an inherited estate. Give students the choice to stay on legacy tools. Require an implementation to demonstrate whose data it uses, what it changes, and what happens when the data or service is missing. No catalogue removals or scoring changes in this specification commit.

## Spec basis

[V] Reviewed the following extracts at MIS-Sim `8bcd00c` on the AP feature branch, including the [complete generated offer inventory and controlled runs](../docs/invoice-catalogue.md). Read the table and the pre-flight register together. The [invoice prototype](../docs/ap-operations.md) is the first working slice. This design specifies the next model. Production state is outside this audit.

* [V] `backend/app/transformation/catalogue.py:119–146` applies student names and inherited labels. Inventory compares the effective offers to the competitive capability maps. All 42 agree on base strengths. There are 29 application and 13 infrastructure offers, plus 10 inherited assets. See both lists of actual offer fields in the inventory. Neither defines per-product record fields, supported transformations, directional message contracts or cutover tests.
* [V] `competition.py:34–59,702–713,1049–1059,1078–1079,1242–1253,1574–1593,1616–1639` under the same directory implements live prerequisites, lead time, capability scaling, quality and adoption. The best offer normally wins and supplier collaboration accumulates. Quality dependencies adjust strengths. A scalar strength cannot establish that Finance received a particular invoice.
* [V] `map.py:374–381` draws hosting edges for integration and warehouse. `competition_runtime.py:318–324` projects one platform label. `competition.py:2155–2166` passes pooled capabilities and firm uptime to `payables.py:70–172`. The prototype creates lots and reconciles them against production cost, with a local reference per firm, period and lot. That is useful operational evidence. It does not maintain an open invoice through a system change.
* [V] `backend/app/simulation/estate.py:282–299` already checks endpoint ownership and receiver eligibility on a separate connection path. Reuse the validation principle. Its connection shape normalizes source/destination for duplicate checks. The proposed transfer contract needs direction and field versions. Do not infer competitive routing from map edges or earlier traceability check marks.
* [V] `backend/app/transformation/models.py:19–30` holds section state and results in a row keyed by instance and round. `competition.py:116–118,466,2155–2176,2181–2198,2230,2364,2482–2491` distinguishes pre-prototype firms and AP v1 and posts materials to cash. Preserve both replay paths.

Extraction sufficiency — covers the catalogue and current matching path. Implementation dependencies deferred to pre-flight rows 5–8. [NEW] All pilot roles, data fields, controls, thresholds for acceptance and workflows below are proposed simulation definitions. They make no claims about real vendor schemas or product editions.

## Pre-flight verification register

Re-run against the target tree before coding. Record revision, outputs and discrepancies in the completion table. Resolve changed assumptions before building on them.

| # | Status | Check from repository root | Expected result |
|---|---|---|---|
| 1 | [V] | `(cd backend && PYTHONPATH=. python3 scripts/audit_invoice_catalogue.py --check)` | Matches the inventory, including six synthetic runs. Reproduction of a defect is evidence only. |
| 2 | [V] | Inspect `backend/app/transformation/runtime.py:258–272`, `frontend/src/design/planModel.js:143–156` and competition add-on loop above | Eligibility by excluded need. Analytics, integration and automation apply to 42 offers. Even a low positive slider scales every included capability. |
| 3 | [V] | Compare map, platform, AP call and estate extracts above | Presentation and generic connections are distinct from AP processing. Check for a new authoritative routing implementation on the target revision. |
| 4 | [V] | `(cd backend && PYTHONPATH=. python3 -m pytest -q tests/test_invoice_operations.py tests/test_competition_runtime.py)` | Current scoring, compatibility, sheet and team projection tests green. |
| 5 | [A] | Trace `git grep -nE 'model_buy|model_ap_policy|requires_live|ap_version' -- backend/app frontend/src` through preview, close, import, strategy, training, lab, replacement and instructor views | List every writer, filter and saved-sheet consumer. Demonstrate no alternate route around the pilot allowlist. |
| 6 | [A] | On a disposable section, enumerate prerequisites, active objectives, programs, lab gates and inherited training targets after filtering. Run each visible choice from an empty plan | At least one affordable reachable path per advertised activity. Hide or adapt unreachable activities in the pilot only. Do not compare its rankings with standard sections. |
| 7 | [A] | Compare measured ten-team, ten-round storage, close latency and student payload against AP v1 using identical scripts. Inspect reset/export and retention behavior | Publish sizes, timing and agreed operating limits before rollout. No cross-team history, duplicate state or growth from copying entire histories each close. |
| 8 | [A] | Rehearse saved pre-AP, v1 and pilot sections with a reload after each close, then rollback on disposable data | Prior results and scores unchanged. Any unresolved replay or recovery failure blocks release. |

### External schema check [V]

ERPDB revision `a9de4d2`, 2026-12-29. Run from its root. Narrow reference for relationships only.

```sh
git rev-parse --short HEAD
grep -nE '^class (PurchaseOrder|GoodsReceipt|VendorInvoice|Payment)\(' backend/app/models/{purchasing,goods_receipt}.py
grep -nE '^    (po_id|invoice_id) =' backend/app/models/goods_receipt.py | cut -d= -f1
```

```text
a9de4d2
backend/app/models/purchasing.py:24:class PurchaseOrder(Base):
backend/app/models/goods_receipt.py:14:class GoodsReceipt(Base):
backend/app/models/goods_receipt.py:57:class VendorInvoice(Base):
backend/app/models/goods_receipt.py:136:class Payment(Base):
24:    po_id
67:    po_id
122:    invoice_id
146:    invoice_id
```

Borrow the linked document structure. Keep simulation writes and rollback local. No remote connector, credential sharing or dependency on another class's company state.

## Settled design for the proposed pilot [NEW]

### Which systems earn a place

One offer per distinct job, with two competing ERP approaches and two hosting choices. Keep IDs, names, costs, lead times, training and adoption inputs. Use one versioned profile per behavior, with explicit product bindings. Require evidence before another offer can inherit a profile.

| Inherited item or purchase | Role, fields and permitted connections | What must be added or proved |
|---|---|---|
| Microsoft Excel and Access (`spreadsheets`) | Finance register and manual matching. Reads order and stock extracts. | Import, ambiguous terms, duplicate checks, archived workbook and manual fallback. |
| Sage 300 (`erp`) | Supplier, PO, payment and opening accounting authority | Preserve external IDs and open commitments. Post once even under parallel operation. |
| SQL Server 2016 (`stock_database`) | Receipt and item records on inherited Dell servers | Link receipt lines to orders. Surface missing and delayed updates. Keep running if receipt ownership stays here. |
| Dell PowerEdge and Windows Server (`server_room`, `server_os`) | Inherited execution environment | Explicit dependencies and outage scope. Other inherited assets remain contextual in this exercise. |
| Kingdee Cloud Galaxy (`kingdee`) | Managed ERP route for suppliers, orders, invoices, payments and optional receipts | Import and validate the common records. Managed service availability. No mandatory EC2 purchase. |
| Custom ERP (`custom_erp`) | Same document contract with customer-managed placement | Require a compatible live host, storage, recovery and capacity before accepting writes. |
| Lenovo ThinkSystem (`onprem`) or Amazon EC2 (`cloud`) | Place the custom service on one selected host | Availability, workload budget, cost, recovery and isolation. No invoice matching rights. |
| MuleSoft Anypoint Platform (`integration`) | Scheduled feed from stock to ERP or ERP to agent | Explicit endpoints, supported operations, mapping, freshness and retry. A manual file route remains possible. No master ownership. |
| Basware AP Automation (`ai_invoice`) | Read authorized invoice, order and receipt evidence from an active ERP. Return recommendation and decision log. | Live ERP prerequisite plus a tested native interface or connector. Escalate absent, stale or conflicting evidence. Never post cash directly. |

The other 36 purchases remain in the full catalogue. Use built-in operational reports for this exercise. Power BI and master data management are later candidates once a report can demonstrate missing history and a steward can resolve duplicate keys. Further ERP vendors need distinct costs, constraints or outcomes and contract tests. Do not implement 42 bespoke schemas.

### Eligibility and attribution

[V] In the AP v1 negative controls, Workday alone routed zero invoices to ERP or AI. With two generic add-ons it routed three to ERP and one to AI. EC2 routed four and two. Microsoft 365 routed two and one. See the generated run table. These counts apply to the tested schedules only.

[NEW] Pilot capability use requires **all** of the following before applying existing realized strength.

1. The purchased profile explicitly supports the activity and selected module at that level. An add-on can improve an eligible function. It cannot grant a new business role to an unrelated product.
2. The instance is live, placed, available and authorized for this department, record type and operation. Staff, data cleanup and programs may improve performance only after these conditions hold.
3. Evidence arrives via a validated route or documented manual capture. Missing mandatory inputs force human investigation. A high match score cannot override a failed control.
4. Record the actual application, host or managed service, data versions, mapping rule, policy, employee or agent and decision for each event. Count one execution even if two systems offer the capability.

Keep the same eligibility function for catalogue, plan estimate, saved sheet and close. Reject invalid commands without spend. Omit unsupported combinations from the pilot UI with a business explanation. Do not silently discard already saved choices.

### Data ownership and minimum field dictionary [NEW]

Store a stable business identity independently of product keys. Scope every key, reference, query, mutation, audit and export by `instance_id` and team, with effective round and version. Keep immutable simulated events, the records each system actually knows and the student-visible projection distinct. No global lookup by supplier number. No direct access to hidden truth for student tools or agents. Expose discrepancies only when evidence, audit or reconciliation reveals them.

| Record | Minimum fields and relationships | Validation |
|---|---|---|
| Supplier | ID, legal name, currency, terms, status, local aliases | Unique source key within system and version. Names alone cannot merge suppliers. |
| Item | ID, description, unit, conversion factor | Positive declared conversion, retained precision |
| Order and line | PO ID, supplier, issue date, currency, line ID, item, ordered quantity, unit price | Positive quantities and prices. No orphaned lines. |
| Receipt line | Receipt ID, PO line ID, date, accepted quantity, unit | Support multiple receipts. Sum only accepted quantities. Excess creates a review. |
| Invoice and line | Invoice ID, supplier reference, PO line, billed quantity, unit price, net, tax, gross, currency, due date, status | Check supplier and reference duplicates, price basis and totals. Do not infer a match from amount alone. |
| Payment allocation | Payment ID, invoice ID, date, applied amount, currency, posting reference | Support partial payments. Sum allocations once. Block overpayment and replay. |
| System record | Business ID, local ID, owner, snapshot version, captured time, effective time, provenance and quality flags | One writer per record scope and time. Read replicas retain last successful sync. |
| Activity and decision | Event ID, parent, round, activity, actor, evidence versions, rule, authority, recommendation, action, minutes, outcome and journal reference where applicable | Distinguish referral, pending, confirmed and reversed. No edits to closed evidence. |

Initialize from the firm's supplier mix, accounting balances and opening systems. Seed only the business history needed to explain opening obligations. If opening AP is zero, start with no unpaid liabilities and generate outstanding invoices through actual round activity. Do not invent payable balances to make a report interesting. Money uses integer minor units with explicit currency and tax basis. Use the existing thousandth material unit scale for AP quantities. Round once at the documented posting boundary and allocate residual cents deterministically.

### Mapping and integration contract [NEW]

One common definition per business field. For each supported system version declare inbound and outbound entities, required fields, types, keys, units, currency, transformations, access, direction and freshness. A field can be copied, translated, derived, deliberately archived or held for review. Record the selected rule and reject unknown required mappings. Bind an immutable mapping version to each transfer. Migration is a bounded transfer. Live integration applies the rules to subsequent changes and tracks a last-successful position.

| Example source | Common meaning | Destination action | Failure exercise |
|---|---|---|---|
| Sage vendor V001 and workbook vendor 001 | Same supplier only after confirmed cross-reference | Assign SUP-0001, rewrite order, invoice and payment references and retain both aliases | Two suppliers claim 001. Block ambiguous links. |
| Terms “30 DAYS” | Net 30 calendar days | Translate to NET30 | “Monthly” requires Finance review. Do not assume 30 days. |
| Receipt in packs | Accepted quantity in item units | Apply approved item conversion | Missing conversion holds receipt and prevents automatic approval. |
| Spreadsheet Amount | Gross or net unknown | Require recorded tax basis before conversion | A successful text match cannot authorize payment. |
| Invoice reference 0007 | Local text key | Preserve leading zeros | Duplicate import creates no extra liability. |

Use source system, entity, local key and source version for repeatable import within the scoped firm. Reapplying a transfer does not recreate records or payments. Late arrivals update the next open period with a link to the original. A disabled or overdue feed retains the last known snapshot and shows its age. No silently current data. Host relocation with an unchanged schema requires backup, transfer, restore and verification. A compatible in-place capacity upgrade requires no field remapping. A read-only reporting link does not transfer ownership.

### Quarter sequence and financial continuity [NEW]

1. **Plan.** Identify source, destination, departments and host. Choose opening balances plus a retained operating register, master data and open items, recent history, or full supported history. Document where excluded history remains readable. No migration decision means legacy remains authoritative.
2. **Prepare.** Assess required mappings, anomalies, costs and estimated completion. Reuse cleansing already purchased. Assign owners, trial import, verify access, take a restore point and keep new source activity in a change log. Unknown effort or unaffordable work cannot be approved as free.
3. **Validate.** Reconcile distinct source keys to accepted, merged, archived or held dispositions. Compare quantities, invoice totals, payments, open balances by supplier and currency, missing references and duplicates. A signed mapping cannot waive a financial imbalance. An unresolved open obligation stays on a staffed legacy route or blocks cutover.
4. **Switch.** At the boundary apply the final changes, recheck readiness, then atomically transfer write authority. Parallel operation means shadow comparison with only one posting owner. A failed import leaves the prior route active and records the cause. Failure after switch requires controlled recovery and replay of intervening writes. Never rewind posted history.
5. **Operate.** Generate orders from material demand, receipts from deliveries and invoices from accepted lots plus simulated errors. Process through the assigned systems. Reconcile agent decisions and carry open work, due dates and staff backlog. Keep v1 immediate settlement as a compatibility mode. For the new credit path replace immediate cash expenditure with inventory against a receipt accrual, clear accrual to AP on invoice recognition, then reduce AP and cash at payment. Trace disputed differences separately. Never charge materials twice.
6. **Retire.** Continue legacy operating costs while still servicing its records. Permit read-only archive only after open obligations have another owner or are settled. Block retirement while required history, dependent interfaces or pending work would be lost. Retain audit provenance after retirement.

Worked acceptance fixture in USD, no tax. Order 1,000 at $20, receive 980 and receive an invoice for 1,000. Hold the $400 excess for correction. Recognize $19,600 once, apply $5,000 in Q2 and migrate the $14,600 balance to Q3. Replaying the import twice leaves $14,600 outstanding. A Q3 payment of $14,600 clears it. Combined cash outflow is $19,600. Closing AP equals opening AP plus recognized invoices less payments and credits. No additional revenue, income or KPI reward arises from copying data.

### Student experience, scoring and interfaces [NEW]

* **Rollout** owns scope, trial, cutover, fallback and retirement decisions. **Data quality & governance** shows field exceptions, owners, origin, last update, counts and dollars at risk. Business students choose policies, escalate and inspect examples. Detailed field editing remains optional.
* **Applications → Invoice operations** shows prior and current systems, invoice documents, agent evidence and reasons, held value, backlog, staff minutes per comparable invoice and actual paid overtime. **Infrastructure** shows affected services. **Enterprise map** distinguishes planned links from active data flow. **Finance and scorecard** drill down to the same event IDs. Stakeholder summaries use disclosed unit evidence only.
* Traceability to [design 02](02-traceability-matrix.md) rows 42, 44, 56 and 101 covers integration, freshness, adoption and connection count. A purchased connector alone earns no operational improvement. Preserve K15 as correct first-pass clearances over new invoice attempts, including referrals in the denominator. Identify a carried rate in an empty quarter. Never rescore an imported invoice. Count overtime once in operating costs. Cash settlement affects liquidity. Hours released are capacity, not assumed payroll reductions.
* Freeze published packs, existing commands, legacy scores and AP v1 records. Use a versioned, opt-in operations profile for new sections only. Pin the profile and mapping versions at initialization. Read existing `competition.options`, `addons`, `data.cap_entity`, `suppliers`, `unit_groups`, `kpis` and inherited `baseline.assets`. Dispatch by validated feature support, with no new case-name or vendor-name branches. Unknown versions fail visibly. Absent profile follows existing behavior.
* Proposed command and response contracts are versioned. Use the existing team sheet revision and lock checks. Save plan identity, endpoints, scope, rules, cutover and retirement choices. Return readiness, unresolved records, financial exposure, source references and correction actions for the authorized team. Missing access, stale revision, late submission or locked plan produces no write. Retry after timeout reads prior outcome by operation ID before attempting another write. Avoid student-facing terms such as canonical, foreign key and idempotency.
* One compliant route is a profile-driven activity executor inside atomic section close with compact per-team working state, immutable per-period evidence, and authorized read projections. Derive UI totals and KPI inputs from the same document events. Use the ledger for financial balances. Never duplicate full prior histories into new working state.

## Open decisions and scope limits

| Decision to record before build | Criterion and responsible reviewer |
|---|---|
| Release profile, accessible investments, costs and lead reductions | Course owner confirms a ten-round route with affordable alternatives, including doing nothing. Record excluded objectives and alternative paths. |
| Opening history length, staffing allowance, payment terms, migration cost, delay and error assumptions | Simulation designer publishes calibration cases and sensitivity results. Compare identical workloads and rival decisions. |
| Which systems support native exchange, acceptable data age and outage recovery | Product and engineering document each simulated interface, controls, availability and failure mode. Reject unspecified links. |
| Storage and performance limits, recovery and archive rules | Engineering records disposable-instance measurements and restoration results. No silent retention or production migration. |

Further processes use the same prerequisites. Sequence order-to-cash and receivables, inventory and manufacturing, workforce queues and knowledge work, then analytics on real simulated records. Keep separate follow-ups for the lab's post-close benefit adjustments, scripted replay wording and inventory-turn saturation. Do not count shared uptime as proof of app-specific failure. External service integration, unrestricted SQL, live AI, full payroll, a replica of vendor software and per-field homework are outside this pilot. Revisit only after the first process closes and reconciles across a switch.

## Build phases and definition of done

See the [Phase 1 implementation](../docs/invoice-pilot.md) and [v2 credit and transfer evidence](../docs/invoice-transfer.md). Update each row with commit, command or browser evidence and PASS, FAIL or DEVIATION when implemented. No milestone closes on a screenshot alone.

| Phase | Deliverable and check | Status and evidence |
|---|---|---|
| D0 | Compare all offers and inherited assets. Run six schedules. Change one recorded total in a scratch copy to verify drift detection. | PASS · [inventory](../docs/invoice-catalogue.md), 29 + 13, ten inherited, six ten-round runs |
| D1 | Run register row 4 against the branch | PASS · 12 tests passed. Negative controls expose an open eligibility defect. |
| 0 | Freeze pilot/version and run pre-flight 5–8. Record choices above. Change a legacy replay result to prove the comparison fails. | Partial · version and baseline tests, storage sample complete. Release and recovery review pending. |
| 1 | Define system profiles and add-on permissions. Run every offer against all add-ons at 0, 1, 25, 26, 50, 51 and 100. Test both UI and direct submissions, tiers, in-flight systems and role gates. | PASS for pilot · tests/test_operations_pilot.py and browser rehearsal. Full-mode behavior remains a separate finding. |
| 2 | Create the dictionary, inherited registers and scoped event history. Create two teams with vendor V001 and query each before and after reload. | PASS for compact register · test_reload_cutover_retry_and_isolation and five-round API reload. Shared masters and joined open items, no separate vendor databases. |
| 3 | Implement carry-forward and ledger changes before migration. Run the worked fixture without migration, then reverse a duplicate payment attempt. | PASS · test_partial_payment_late_change_and_replay with and without transfer, duplicate blocked before posting. |
| 4 | Implement mapping, simulation of a trial, validation and final changes. Inject duplicate supplier, wrong unit, ambiguous terms, missing receipt and a late payment. | PASS for fixed open-item scope · test_trial_holds_bad_source, partial payment and API rehearsal. DEVIATION · direct copy exposes an actual alias mismatch. Duplicate supplier corruption is test-only. No arbitrary field editing. |
| 5 | Run managed ERP and self-hosted alternatives. Disable only the chosen host, delay the receipt feed and switch to manual. Restore twice. | PASS for AP · [v3 scenarios and rates](../docs/receipt-delivery.md), tests/test_receipt_delivery.py and seven-round API rehearsal. Isolated host, manual bypass, delayed and failed copies, retry, replay and payment reconciliation. Capacity and relocation remain separate. |
| 6 | Switch ownership, run parallel comparison, fail before switch, fail after switch and attempt premature retirement. Retry each close. | Partial · one writer, failed close rollback, replay and preserved history tested. Parallel operation and retirement pending. |
| 7 | Wire AP, review policy, financial trace and stakeholder evidence. Change approval authority while holding the workload fixed. | Pending · rates, times and overtime recompute from rows. Imported records earn no new credit. Stale inputs force review. |
| 8 | Browser playthrough below on phone and desktop. Try a locked sheet, stale save, deadline expiry, wrong team and interrupted submission. | Partial · 375 and 1280 read-only browser rehearsal, API stale and locked saves refused. Deadline and interrupted network checks pending. |
| 9 | Run existing backend competition, invoice and lab suites plus new migration cases. Run frontend lint/build and profile calibration. Refresh contracts, traceability, course guide and handoff together. | Pending · publish test counts, performance deltas, outstanding issues, review and rollback results before deployment. |

## Student playthrough [NEW]

Use a disposable pilot, standard lead times and no accelerators. Run a second team as a legacy comparison.

1. **Q1 — inspect Finance, Purchasing and stock records.** EXPECT Sage holds purchasing records, Excel handles invoice comparison and SQL Server holds receipts. Record current workload and outstanding amounts.
2. **Q1 — order Kingdee for Q3.** EXPECT two rounds of lead time. Legacy employees still process Q1 and Q2 work. A purchase first made in Q3 would normally become technically ready in Q5.
3. **Q2 — try moving the records without cleaning them.** EXPECT a duplicate supplier and unresolved amount in the trial fixture. No payments move. Choose to defer and observe the old system continuing to operate.
4. **Repeat from the Q2 checkpoint.** Resolve the supplier alias, check net versus gross, retain history read-only and import open documents. Post a partial payment after the trial. EXPECT the final transfer includes that payment and the fixture balance is $14,600.
5. **Q3 — switch the operating system of record.** EXPECT the old register to stop accepting new invoices for the transferred scope. Inspect the Q2 document through its original reference. Repeat import and pay once. EXPECT no second liability or duplicated expense.
6. **After the ERP is live, add invoice automation.** Wait for operational readiness. Compare human review with delegated approval. Interrupt the receipt feed. EXPECT an explanation of which documents were available, who reviewed the exception and the effect on Finance time.
7. **Separate team — build the custom ERP on a selected host.** Budget for its four-round base lead. Interrupt that host. EXPECT only its dependent work to queue or use a recorded fallback. Try retiring the source while an obligation remains. EXPECT a block and an instruction identifying the unresolved record.
8. **Trace the results.** From the scorecard find one first-pass success, one referral and the invoice behind overtime. EXPECT the invoice totals, workload and accounting to agree across screens. Compare with the unchanged team without claiming that different workloads represent savings.
