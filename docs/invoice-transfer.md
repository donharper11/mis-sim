# Supplier credit and ERP transfer

This guide describes v2. New pilot sections retain these credit rules and add [v3 receipt delivery](receipt-delivery.md). Keep existing sections on their original settings. This exercise uses simulated systems and transactions. It makes no calls to vendors.

## Instructor walkthrough

1. Order Kingdee Cloud Galaxy in Round 1 with a phased rollout. Leave another team on the same purchase schedule as a comparison.
2. Open **Applications → Invoice operations → Invoice transfer**. Before the first close there are no invented debts. After close, inspect the open register and search for a supplier or invoice. Sage keeps the financial records, Excel represents the manual checks and stock receipts support the checks.
3. In Round 2 try the direct copy. Inspect the example with a supplier alias. Select **Link supplier codes** to use the verified mapping. The trial is free and changes no operating data. A system that is still being installed cannot take ownership.
4. When Kingdee is live, usually Round 3, save **Plan transfer**. The comparison team can leave its register with Finance. A team may cancel a saved transfer before lock. Compare the IT cost, work per invoice and matching rate across the teams. Adoption and workload can differ.
5. After close, compare the trial amount with the imported total. Find the difference in the payment history. Inspect a Round 2 invoice again after Round 4. It should show payments through both systems. The original document reference is unchanged.
6. A custom ERP follows the same rules after its hosting and rollout prerequisites are met. The active ERP can also transfer to the other live ERP. A connector or AI agent cannot own the register.

## Five-round rehearsal

One disposable section used Kingdee ordered in Round 1 and Basware ordered in Round 3. USD figures below come from its saved round responses.

| Round | Opening AP | Recognized | Cash paid | Closing AP | Writer after close |
|---|---:|---:|---:|---:|---|
| 1 | 0.00 | 15,431,413.80 | 0.00 | 15,431,413.80 | Sage |
| 2 | 15,431,413.80 | 17,467,061.28 | 7,715,706.79 | 25,182,768.29 | Sage |
| 3 | 25,182,768.29 | 19,730,187.34 | 16,449,237.54 | 28,463,718.09 | Kingdee |
| 4 | 28,463,718.09 | 18,300,698.82 | 18,598,624.08 | 28,165,792.83 | Kingdee |
| 5 | 28,165,792.83 | 21,011,463.30 | 19,015,443.27 | 30,161,812.86 | Kingdee |

The trial inspected 140 open invoices. The old system paid the final instalment of 66 and the first instalment of 74. Those 74 moved with $8,733,530.75 outstanding. Adding Round 3 receipts gives the closing balance. Moving the records creates no second purchase, approval, payment or scoring event.

## Implementation and assumptions

* The v2 profile starts each firm's register from its supplier list plus the flex route and a common material. Opening AP is zero. Closed periods retain the original lot, reported discrepancy, reviewer, time, decisions and payment history. The working register retains masters and open obligations with their order, receipt, recognized value, source fields and payment allocations. This is a compact representation of the business records. It does not maintain independent vendor databases.
* Simulation dates begin 1 January 2026 with one quarter per round. The exercise assumes single-line, USD, zero-tax invoices. Recognize the accepted lot cost once, in cents, after the existing Finance correction. Pay half next quarter rounded down per invoice and the exact remainder the following quarter. Unpaid amounts remain liabilities at the end of play. There is no artificial final cash sweep.
* Receipt debits inventory and credits goods received awaiting invoice. Recognition clears the accrual to supplier payables in the same quarter. Payment debits payables and credits cash. Payment allocations point to the AP journal for the quarter. The existing ledger stores millions and the opening and closing checks compare back to cents. The ordinary immediate materials payment is disabled for this profile.
* The shared mapping version is open-usd-1. The simulated legacy fields are Vendor, Invoice, AmountUSD and Received. Preserve text references, resolve aliases through the supplier master, convert decimal dollars to integer cents and decimal units to thousandths. Each destination has its own field names. Other attributes including order and receipt links, due dates, currency and prior payment allocations travel unchanged. The scope is always masters and open items. Past periods stay readable.
* The transfer uses the current section, team, saved sheet revision, profile and live destination. Saving the transfer authorizes the verified mapping. The preview compares totals by supplier and checks required fields, aliases, stock units, currency, terms, amounts and payment keys. The final pass repeats conversion after scheduled payments. Only then can the destination handle new work. A failed close discards all working changes. A repeated transfer to the current owner is refused. The fee is $20,000 per switch, reduced to $10,000 if supplier cleansing was already active at the start of the round. Trials incur no charge. These prices and payment terms are provisional teaching assumptions.
* Invalid source data fails closed. The interface resolves normal legacy format differences. Arbitrary corrupted saved state needs administrative recovery. No live feed, mixed currencies, outstanding dispute queue, custom field editor, parallel operation, host outage, system retirement or live-class conversion is modeled here. Keep retrospective and live course calibration separate.

## Verification

From backend run `PYTHONPATH=. python3 -m pytest -q tests/test_invoice_register.py tests/test_operations_pilot.py tests/test_competition*.py tests/test_invoice_operations.py tests/test_transformation_lab.py`. The worked $19,600 acceptance fixture uses a specified $5,000 partial payment to exercise late changes independently of the automatic instalment schedule. It checks both the unchanged and transferred cases. Tests also cover team isolation, JSON restore, invalid inputs, duplicate refusal, failed close and retry, early transfer refusal, stale saves, locked sheets and both hosting routes.

From frontend run `node --test tests/*.test.mjs`, `npm run lint` and `npm run build`. A read-only browser rehearsal at 375 and 1280 pixels used captured disposable API views before and after transfer and after final payment. Save, lock and advance were exercised separately through the API. This is feature-branch evidence only.
