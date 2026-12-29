# Receipt delivery and infrastructure reliability

New six-system pilot sections use v3. Existing sections keep their original profile. The exercise follows one business process from the stock database through invoice matching to Finance. Vendor names identify simulated purchases. All rates, service dependencies and minutes below are teaching assumptions.

## Walkthrough

1. **Choose a deployment.** In Applications → Invoice operations → Invoice transfer, select a live ERP. Kingdee includes hosting. Custom ERP needs a live Lenovo server or Amazon EC2 instance. Choose the host before saving the transfer. If only one is live it is selected automatically. A second host does not take over on its own. The inherited register uses the server room.
2. **Choose how receipts travel.** Open Receipt delivery. Automatic delivery uses MuleSoft once it and an ERP are active on the invoice process. Otherwise Finance imports a file. Manual file bypasses the connector until the team changes back. It still requires the stock database, host and ERP. Saving follows the standard sheet revision, deadline and lock rules.
3. **Diagnose an interruption.** After close select the round. Check the active host, route and number of invoices referred to Finance. Filter Documents and exceptions by Interruptions. Inspect the specific receipt, batch, reason, actor and staff minutes. Compare the first-pass match rate, total Finance time and overtime with earlier rounds. Other changes to workloads and systems can affect that comparison.
4. **Recover.** Inspect Receipt history. If the connection remains unreliable, try manual file for one round. Compare the last complete ERP records with the last complete MuleSoft delivery. A file can update the ERP while the connector remains stale. Switch back when appropriate. Verify that old receipt references appear once in recovery and that payment dates and balances still reconcile.

## Controlled exercise

Take a one-team cost-leadership section. Buy Kingdee with 100% invoice matching in Round 1, transfer and buy MuleSoft in Round 3, buy Basware in Round 4. Keep human sign-off. Run five rounds without incidents. Compare three copies of that same checkpoint in Round 6, varying only the receipt connection for all batches.

| Condition | First-pass matches | Finance minutes | Overtime | Copies waiting |
|---|---:|---:|---:|---:|
| Available | 59 of 90 | 1,642 | $511.50 | 0 |
| Late receipts | 0 of 90 | 3,080 | $1,590.00 | 90 |
| Connection failed | 0 of 90 | 3,530 | $1,927.50 | 90 |

Closing supplier liabilities were $28,969,782.44 in every case. Finance could still confirm source documents. Switching the failed case to a file in Round 7 recovered all 90 copies with 540 minutes of recovery work. That round also had 90 new invoices, of which 56 passed first review. The recovery work is included in the 2,572 minutes of Finance time. These are controlled engine scenarios. Ordinary classes see individual batches affected by simulated conditions.

## Rules and boundaries

* A round groups consecutive lot positions into batches of ten. Batch zero is a retry of previously missing copies. A reproducible draw by service, round and batch gives equivalent teams comparable incidents, independent of roster order. Normal course play uses these draws. The test harness can set conditions through the engine's external effects for controlled comparisons. Students cannot request an outage through the sheet.
* Baseline interruption probabilities per batch are 6% for the server room, 8% for Lenovo, 4.5% for EC2, 3% for managed Kingdee, 2.5% each for the custom ERP service and stock database and 4% for Basware when assigned work. Monitoring and redundancy on the chosen host reduce its exposure linearly by up to 75%. The connector starts at 22% per batch, one third failures and two thirds delays. Data exchange configuration reduces this risk by up to 75%. These are deliberately visible exercise rates, unsuitable as estimates of vendor reliability.
* A host, ERP, stock database or feed interruption sends matching to Finance. Finance checks originals, bypassing automated approval. An agent outage affects only work assigned to Basware. An available receipt already delivered to the ERP needs no retry when only Basware fails. Earlier versions retain company-wide uptime for AP. Other business activities still use the competitive model.
* File import adds four minutes per new ERP receipt. On interruption the delivery allowance is instead five minutes for a late feed, ten for a failed link, three for an agent handoff or eight for a system outage. Normal review and correction minutes apply separately. Successful retry adds two minutes per receipt by feed or six by file. Minutes over the 960-minute quarterly allowance cost $0.75 each through the existing operating cost journal. The first-pass KPI uses new invoices only.
* Each missing copy retains its reference, original round, received quantity, destination and latest failure. One retry per round either retains it or records recovery in that round. Cutover redirects outstanding copies. Opening queue plus new missing copies equals recovered plus closing queue. A retry has no invoice or payment posting path. Old rounds stay readable. The ledger and register still reconcile on close.
* The fallback assumes staff can always verify the originals and record financial obligations by quarter end. The queue represents outstanding electronic evidence. It does not delay scheduled cash payments. Separate host capacity, automatic failover, host relocation, retirement, full parallel operation, and outages across unrelated applications are outside this version.

## Verification

From backend run `PYTHONPATH=. python3 -m pytest -q tests/test_receipt_delivery.py tests/test_invoice_register.py tests/test_operations_pilot.py tests/test_competition*.py tests/test_invoice_operations.py tests/test_transformation_lab.py`. Tests include both hosting choices, isolation, security and connector configuration, agent failure, delayed and failed transfers, repeated recovery, a pending queue during migration, replay with history, corrupt duplicates and older profiles. The disposable seven-round API run exercises buying, routing, locking, advancing and reading back saved decisions.

From frontend run `npm run lint`, `npm run build` and `node --test tests/*.test.mjs`. Browser rehearsal used six read-only engine snapshots at widths 375 and 1280, including selection of the host, failure filtering and manual recovery history. API writes were tested separately.
