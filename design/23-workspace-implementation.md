# Implementing systems in Workspace

## What students should experience

A team inherits a running business. In the first quarter, Finance uses Sage 300 for supplier invoices. The warehouse keeps its stock records in SQL Server. Staff use Excel for manual checks. Students should be able to follow one unpaid invoice across a change of system, explain the work required to move it and measure the consequences.

Keep the desktop, company identity, window controls and navigation familiar. Change the applications, available modules, records and work queues as the firm changes. Use representative screens for the work students need to inspect. Preserve purchasing and configuration in Decisions. Workspace reflects completed decisions and provides links back to the relevant decision.

### Target walkthrough for supplier invoices (includes future work)

1. Find a partly paid invoice in Sage. Record the supplier, amount, payment and remaining balance. Check the source receipt in Inventory.
2. Buy Kingdee Cloud Galaxy. The implementation page shows the planned availability quarter, team training, licences and invoice matching configuration. Sage continues to process invoices.
3. When available, select **Supplier invoices**. Match suppliers and receipt units, preview the conversion and assign staff time. Compare an old and new record side by side. Students choose business meanings and conversions from lists. They never type database code.
4. Run both systems for a quarter. After close, a Kingdee comparison window opens from the desktop. Show the actual count, supplier balances, discrepancies, time spent and resulting Finance backlog. Sage is the sole writer.
5. Choose **Deploy** in Decisions. Show the exact effective quarter, outstanding items, estimated work, cost, remaining warnings and fallback. The team can revise the draft until lock. Keep the old desktop until the simulation commits the switch. On return, show Kingdee supplier invoices, with Sage available on standby. Trace the original invoice or its settlement without counting it twice.
6. Verify a second business process. Payroll and sales remain in their existing tools. A company report visible inside Kingdee must identify its source and reporting period. An imported report confers no ownership of those records.
7. Compare handling time, backlog, overdue amounts and exceptions against the prior quarter, alongside document volume. Show which decisions the invoice agent actually made, which staff overruled and which waited for a receipt, wherever those events are recorded.

## Scope and delivery record

[Current desktop](22-workspace.md) · [Operating company](21-operating-company.md) · [Catalogue matrix](../docs/workspace-catalogue.md)

The classic 0.9 case offers 29 applications and 13 infrastructure products. The new **Operating company** choice offers 17 applications and 15 infrastructure products with four quarters of history. It takes 29 products from the classic catalogue and adds three relational databases. The original eight-product exercise remains available for focused invoice teaching. Ten inherited assets are separate. The [catalogue matrix](../docs/workspace-catalogue.md) tracks the included products and the 13 classic products outside this exercise.

### W1A to W1C course correction

Select Operating company in Instructor Setup. This is the default for new compatible sections. Changing the application code does not change a section that has started. Compare grades within the same catalogue, history, support and competition conditions.

- **W1A** restores competing ERP, CRM and BI choices alongside supply chain, production, HR, planning, supplier, workflow and information management systems. All four ERP products can receive supplier invoices. SAP and NetSuite use simulated managed hosting. A custom ERP accepts a live server, cloud or hybrid host. The three new relational database choices require live computing capacity. Simulated costs, lead times and capability levels belong to the case and carry no market pricing claim.
- **W1B** reuses company transactions and the existing strategy, user adoption, data quality, workload, supplier, workforce and production calculations. In the new exercise, CRM pipeline, forecasting, reporting, analytics, decision support, data storage and master data capabilities also inform next quarter's demand plan. The baseline model weights the latest orders by 45% plus up to 50 percentage points from effective capability. The extra weights in measured.PLANNING are initial teaching assumptions. A more responsive plan can overshoot following a temporary spike. No points accrue for owning a product. Review calibration across strategies before graded use.
- **W1C** projects each firm's latest committed products and effective capabilities to Workspace. Applications appear on the desktop. Hosting, databases and data exchange appear under IT services and in search. Collaboration and knowledge management have shortcuts. The product windows link to company records. For example, use CRM to find a customer and inspect their orders, use MySQL to check invoice links, or compare the new order volume with the demand plan. An ERP can present planning reports before taking over payables. The parallel comparison, active writer, standby and retirement still follow the invoice register.

These views are read-only. Product families share interfaces. A link to a report shows company data available at the close. It does not establish that an application has imported, validated or taken ownership of those records. Database views join company transactions in the simulator. They do not provision external databases or simulate individual database migrations. Quality inspection affects modeled yield without inventing inspection images or defect records. CRM covers actual customers and orders without generating fictional leads. Activity measures describe the firm. Capability levels show the model's attribution, which can favor one of several overlapping products. Existing sections retain their original deployment rules. New enterprise sections use the rollout below.

| Package | Delivery and acceptance | Status |
|---|---|---|
| W1 | Map all offers and inherited assets to a role, screen and evidence or future scope. Detect omissions, duplicate assignments and profile drift in tests. | Implemented |
| W1A–C | Enterprise catalogue, operational capabilities, product views and evidence | Implemented |
| W2 | Define ownership, fields, hosts, read paths and period boundaries. Read committed state for each team. | Independent owners and layouts for four additional registers |
| W3 | Provide one implementation page in Decisions. Combine existing configuration, prerequisites, readiness, staffing, testing and deployment. | Operations handles rollout, staffing costs and readiness. Purchasing and configuration stay in Applications |
| W4 | Persist mapping choices, validate actual records, show exceptions and rerun controls at cutover. | Four student mappings with automatic conversions and reconciled parallel runs. AP keeps its own automatic checks |
| W5 | Generate desktop entries from the committed module list, including parallel, standby, archive and rollback. | Committed desktop, active registers and frozen standby copies. Parallel review lives in Operations |
| W6 | Build representative screens for active modules and enabled services. | Read-only register layouts, product screens and company reports |
| W7 | Enforce record scope, provenance, freshness and interruption rules on the server and across all views and exports. | Server-scoped register, standby and product downloads. Shared reports retain company access |
| W8 | Explain costs, effort, failures, adoption and measured outcomes. Verify the scorecard bridge across strategies and team counts. | [Matched replays and student comparison implemented](24-workspace-calibration.md) |
| W9 | Exercise full student journeys on desktop and phone, including replay, isolation, historical access and upgrade. | [Rehearsed. Hold graded competition for balance review](25-workspace-readiness.md) |
| W10 | Calibrate customer experience, fulfillment, recruitment and collections. Replay the competition with unchanged score weights. | [Implemented and rehearsed. Recommend an ungraded group pilot](26-operating-value.md) |
| W11 | Rehearse group competition, failed migrations, recovery and investment returns. | [Completed. Hold graded rollout for financial review](27-classroom-pilot.md) |
| W12 | Reconcile investment cash flows and earnings, calibrate pricing and measure handling of legacy contracts. | [Implemented. Hold rank-based grading](28-investment-economics.md) |
| W13 | Connect departmental work and staffing to payroll, service delays and historical evidence. | [Implemented and rehearsed. Hold rank-based grading](29-workforce-capacity.md) |

## W2–W7 implementation v1

Use a **new Operating company** with the enterprise catalogue and four quarters of history. The server pins the version at start. Prior sections keep their previous behavior. The focused AP exercise stays available.

| Register | Inherited | Eligible destination | Control |
|---|---|---|---|
| Open customer orders | Excel | Salesforce, HubSpot or ERP | Unfilled units |
| Outstanding customer invoices | Sage 300 | ERP | Net amount |
| Inventory | SQL Server 2016 | Oracle SCM or ERP | Recorded quantities and value |
| Employees | Excel | Workday | Active positions and quarterly employment cost |

The four ERP products can take individual registers independently. Moving orders does not move invoices. Supplier invoices retain the existing separate parallel and transfer decisions. The first walkthrough above describes a teaching goal. Manual supplier matching, staffing assignment and a separate desktop comparison window are still outside this release.

1. Buy and configure a system. Availability marks technical readiness. Ownership and operational use require a separate decision. Technical costs, training and support can begin before transfer. Hosts follow their commissioning dates. Other services such as databases and BI require deployment without taking over a register.
2. In **Operations → System implementation**, choose a register and destination. Match the three or four required fields using the sample. Stable references and remaining columns carry forward automatically. The simulator converts dollars and units to cents and thousandths exactly. Layouts represent simulated business fields. This exercise does not provision vendor software.
3. Run a parallel test. The source keeps posting. Compare the closed records, count and control total. Wrong field meanings generate an exception even for an empty register. Correct them and retest. A clean trial refreshes each close until cancelled or deployed.
4. Deploy in a subsequent decision round. The engine checks the last trial against current opening records. It transfers the records before operations run. A deployment in round N appears on the desktop after N closes. The simulator verifies the owner’s stored rows on reload. It preserves unobserved stock discrepancies and outstanding references.
5. Open **Workspace → Registers**. Compare the active layout to the standby snapshot through N−1. Rollback transfers the current balances and records to the previous writer. Retiring a standby removes that fallback for the register. Historical company reports remain available.
6. Open a reporting product and inspect its period. Failed integrated delivery freezes the reporting copy at the last successful close until recovery. File delivery refreshes each quarter. The current model uses a shared feed and catalogue prerequisites. Independent network paths and host selection for each module are outside this version. Company reports in shared files and ERP summaries remain available separately.

Project effort is a case assumption at $90 per hour. Testing takes 90 minutes plus two per opening row. Deployment takes 60 plus one per row and rollback takes 120 plus one per row. Cancellation takes 15 minutes, retirement 30 and service deployment 60. Commands consume IT support capacity and charge cash, change expense and the IT budget once. An automatic refresh adds no second fee. See W8 for the measured effects and assumptions to revisit in classroom rehearsal.

### Verification

Run pytest from backend with PYTHONPATH=. against tests/test_module_implementation.py and tests/test_enterprise_portfolio.py. The latter checks six firms over ten rounds, both versions, and a separate two-team API exercise. To capture disposable browser fixtures set WORKSPACE_FIXTURES to an existing absolute temporary directory during the API test. From frontend, build with npm run build, then run the following with the same directory and Playwright Chromium installed.

```sh
for t in 5 6 9
do
  node tests/workspace-proof.mjs "$WORKSPACE_FIXTURES/imp$t.json" embedded dist
done
```

The browser checks use recorded reads and inspect submitted decisions. The API test exercises actual saves, locks and round advances. The W9 browser journey also uses the application API and an isolated database.

## Rules for the implementation

### Operating company and application records

The company owns the economic event. A register owns its local representation. A delivery can create a copy or update evidence. Only the active register can post. A comparison, retry, export or page visit must never create a second transaction. Identify each record by firm, document type and stable reference. Retain original period, allocation references and provenance across switches. Use the existing register, ledger, historical records and delivery queues.

The first ownership boundary is supplier invoices, including outstanding balances and payment allocations. Suppliers, order lines, items and receipts are referenced by the invoice. Moving invoices does not transfer the whole warehouse or every supplier record. Completed periods stay reproducible. Later registers require their own owner, controls and cutover. Start with sales and collections, then inventory and purchasing, based on the existing company data.

### Readiness and deployment

- Preserve purchase lead time, project slippage and prerequisites. Readiness means available for implementation. A custom ERP must stay bound to the selected live host. Kingdee includes hosting.
- Reuse the existing parallel, transfer, cancel, rollback and retirement commands for AP. A Deploy decision in quarter N requests a switch for operations in N, visible in the committed desktop after close when planning N+1. Label both quarters. Do not charge an extra round or create a second toggle. Existing settlement ordering applies, so recheck the remaining balance after scheduled payments.
- Allow one secondary register. Comparison reads the actual closing items. Standby incurs retention cost. Rollback converts current outstanding items back to the previous system. Retirement requires resolving pre-switch work and pending copies. Retain history after retirement.
- Separate hosting readiness from use. Hosting affects dependent services. A connection changes data routes. Neither gets a generic desktop icon. An invoice agent gets an exception view when enabled. Knowledge and collaboration tools show relevant work only where recorded.
- For services currently activated automatically, introduce explicit deployment under a versioned exercise setting before changing timing or scoring. Existing runs retain their rules. Gate operational effects and screen availability from the same effective state. Never let a draft change a completed period.

### Mapping and reconciliation

| Business field | Sage 300 | Kingdee | Custom ERP | Validation |
|---|---|---|---|---|
| Supplier | Vendor | SupplierCode | supplier_id | Resolve alias to exactly one supplier code. Retain leading zeros |
| Invoice | Invoice | BillNo | invoice_ref | Preserve unique reference and order and receipt links |
| Gross amount | AmountUSD | TotalCents | gross_cents | Convert dollars to integer cents exactly |
| Quantity received | Received | ReceivedMilli | qty_milli | Convert units to thousandths and compare with ordered quantity |

Store a mapping revision with source, target, host and rules. Recheck when any of those change. Apply the approved rules to new records at close. A changed volume alone should not invalidate a correct mapping. Present real failing records with affected amount, responsible department and corrective action. Show an explicit empty-register result. Test conversions in both directions, including ERP to ERP.

Block deployment for missing prerequisites, unresolved identities, duplicates, broken allocations, invalid units, failed required comparisons or differences by supplier or against the ledger. Keep the prior owner on failure. Surface capacity pressure, incomplete training and recoverable delivery delays as warnings with consequences. A technical outage can interrupt operations after a valid switch. Never lose pending work. Reuse existing fees, staff minutes and retry costs once.

### Access, evidence and scoring

Apply team and period checks before projecting records. Distinguish native records, imported copies, manual files and approved company reports. Display source, as-of quarter and stale or missing status. Enforce equivalent restrictions for drill-down, global search, Excel, Shared files, CSV and ZIP. Preserve legitimate historical reporting. The current broad company download could otherwise bypass a missing connection.

Compare matched runs with identical opening history, strategy, competitors and conditions. Vary one decision at a time. Track invoice volume, valid matches, errors, rework, minutes per completed invoice, backlog, payment timing, cost and service interruptions. Show unavailable measures when denominators are zero. Separate directly measured changes from modeled scorecard effects. Use the existing score bridge and avoid awarding points for buying a product or opening a window.

### Release checks

Exercise inherited history, purchase without deployment, postponed readiness, bad mapping, corrected trial, cancelled trial, successful transfer, interrupted receipts, recovery, rollback, retirement, a second ERP and repeat close from saved state. Confirm unchanged control totals, no duplicate posting, and no change to another team's desktop. Include two different teams in the same round, a single-firm regression and a full group run. Verify both phone and desktop. Preserve prior profiles, saved decisions and registered content. Use disposable firms for tests.
