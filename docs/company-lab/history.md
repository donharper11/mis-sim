# Company data · E1

30 December 2026 · [Design 21](../../design/21-operating-company.md) · [API contract](../../CONTRACTS.md#company-history--schema-1) · [Independent review](e1-review.md)

## Student exercise

Open **Workspace → Company data**. Round 0 contains inherited systems, departments, known data problems, supplier and material registers, market position and the opening ledger. The four benchmark tables use the same no-decision calculation as the dashboard. Use the Snapshot menu to return to the handover after later closes. Set policies under **Decisions → Operations**. After close, select a snapshot and table. Search by document ID to follow a transaction through the operating systems that handled it. You can also select an invoice ID from the invoices or payments table. Use the scrollable table on a phone. The two downloads contain either the full selected table or every table through the chosen round. Search narrows the display only.

1. Use Transaction history. In the seven-round example search for **INV-1-02-001**. A different firm should pick one of its own second-round invoices.
2. Select **Through round 2**. Identify the order, receipt, invoice recognition and matching decision. What has Finance actually paid?
3. Repeat through Round 3 and the latest close. Explain why the transfer and the first payment have the same amount. Identify which events moved cash. Compare the systems that paid the instalments.
4. Select **Receipt history**. Find the receipts awaiting delivery in Round 5. Which ones recovered in Round 6? Were the same receipts still waiting? Reconcile these results to **Round results**.
5. Download the ZIP. Import each CSV as a separate table. Follow the [company lab questions](README.md) and [SQL queries](investigate.sql) and check your answers against the snapshot controls. Use the entire dataset when computing totals. A chart preview can be limited to a subset of rows.

| Table | Grain and interpretation |
|---|---|
| Transaction history | One observed order, receipt, recognized invoice, matching decision, allocation, transferred open balance or recovered copy. A partial delivery may have different ordered, received and billed quantities. Unfilled orders can have no invoice. |
| Invoices | One original supplier bill with recognized amount and first-pass outcome. Staff minutes include that invoice's processing and receipt handling. |
| Payments | One payment allocation per invoice and payment round. The journal reference can cover many invoices. Group allocations before joining. |
| Receipt history | One waiting or recovered copy at a close. A still-waiting receipt can appear in multiple rounds. |
| Round results | One quarter of financial controls, recovery work, performance and scoring. Add recovery minutes once to new invoice work. The score reflects other metrics as well as AP. |

The event key is stable within one firm and run. Use invoice_id for related activity. Round is when the event appears. Original round is the originating lot's period. Event amounts have different meanings. Sum invoice events to measure recognition, payment events to measure cash paid, and transfer events to measure the reassigned balance. Adding all of them together overstates purchasing. A blank system, time, quantity or amount means the source supplied no such observation.

## Instructor answer and limits

In the example, Finance recognized $237,104.74 in Round 2. Sage paid $118,552.37 before the switch in Round 3. The remaining $118,552.37 moved into Kingdee and was paid in Round 4. The transfer created no new liability. The original round has four linked events and the later snapshot has seven. The 20 missing receipt copies in Round 5 recovered in Round 6. A separate stock database outage left 20 new copies waiting.

History is reconstructed from the firm's committed v3 evidence. Orders and receipts refer to the existing AP model's material lots. No second journal, simulated intraday clock or independently observed stock count was introduced. Students in a firm share this view. Department-level permissions, external workspace publishing and later physical inventory events remain separate work.

## Verification

* From backend run `PYTHONPATH=. python3 -m pytest -q tests/test_company*.py tests/test_receipt_delivery.py tests/test_invoice_register.py tests/test_operations_pilot.py tests/test_competition*.py tests/test_invoice_operations.py tests/test_transformation_lab.py`. The targeted run passed 113 tests. The API test uses a disposable SQLite section and two real team closes, including staggered advance and earlier snapshot replay.
* From frontend run `npm run lint`, `npm run build` and `node --test tests/*.test.mjs`. Four frontend tests passed. Browser checks used the actual component with captured disposable API responses and offline download transport. Verified pagination, ID search, invoice links, snapshot changes and all five tables in Chromium at [375](company375.png) and [1280](company1280.png) and WebKit at [390](company390.png) CSS pixels. Chromium CSV and ZIP downloads matched the captured response bytes.
* In a separate disposable single-firm run, round 7 produced 3,248 events, 569 invoices, 868 allocations and 130 receipt observations. Round 10 produced 4,946 events, 837 invoices, 1,404 allocations and 340 receipt observations. The latter snapshot was 1,780,471 JSON bytes. This is a sizing sample. The panel fetches on opening and pages locally. Benchmark larger sections before increasing the scope.
* Extract a seven- or ten-round sample ZIP, then from Nexus api-server run `node_modules/.bin/tsx ~/projects/mis-sim/backend/scripts/check_nexus_import.cjs /path/to/extracted-folder`. Every CSV passed the local parser for both samples, including text IDs. The fixture checker assumes simple CSV cells and nonempty tables. No live workspace write or deployment.
