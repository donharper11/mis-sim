# Finance staffing and migration · E2

For a new Quellis 0.9 competitive section, select **Invoice operations with Finance staffing and migration** under Technology catalogue. The choice lasts for the section. Compare teams within the same profile. The original pilot and full catalogue remain available.

## Student investigation

In Invoice operations, compare **Finance staffing** with **Invoice transfer** before saving. Buy Kingdee in Round 1. Keep Sage as the posting system through Round 3. In Round 3 inspect a trial conversion, resolve supplier aliases and units, and run a parallel comparison. Decide how much Finance time to fund before the switch. In Round 4 switch to Kingdee and give Finance extra support. Watch the difference between work waiting, goods received, amounts payable and amounts past due.

Use **Finance workload** for minutes, **Supplier accounts** for cash and liabilities, and **Company data** for a dated snapshot. Trace one queued invoice through verification, payment and transfer. Select an earlier snapshot to see what was known at that close. The document drilldown also shows subsequent payments through the latest close.

## Paired result

The reproducible test in backend/tests/test_ap_migration.py uses team 1, cost leadership, a 100% automation add-on, no delivery faults and no overtime in the first two quarters. Round 3 begins with seven incomplete invoices and brings in the same 91 receipts worth $19,543,215.98 on each branch. A parallel run takes 765 minutes. Only Round 3 staffing varies. All branches switch and use extra support in Round 4.

| Round 3 policy | Completed | Still waiting | Extra labor cost incl. overtime | Overdue at Round 4 close |
|---|---:|---:|---:|---:|
| No overtime | 47 | 51 | $0 | $5,516,026.80 |
| Standard | 69 | 29 | $360 | $3,165,967.31 |
| Extra support | 98 | 0 | $923 | $0 |

Payments run before new verifications. All three branches still show $765,589.23 overdue in Round 3. Extra support cannot recover a missed payment in the same round. The first branch clears its verification backlog in Round 5 while $1,196,391.57 remains overdue. Returning to Sage in Round 6 preserves current balances and the original due dates. These observations are specific to this run.

## Simulation assumptions

* One quarter contains 32 hours of regular Finance time allocated to this workflow. Standard permits eight additional hours at $45 per hour. No overtime removes those hours. Extra support buys 16 additional regular hours for $800 per quarter and allows the same overtime. Staffing persists until changed. These are teaching parameters for a subset of Finance work.
* Finance spends time on migration, reconciliation of recovered receipt copies, then invoices in arrival order. Partial work carries over. Receipt transmission and Finance reconciliation are separate. A recovered copy can still require staff time. A service outage affects document routing and matching. The transfer itself is an offline register conversion.
* Parallel setup costs $10,000 and 240 minutes plus three minutes per open invoice. Prior supplier cleansing halves the fee and base time. The read-only comparison repeats automatically while parallel operation continues. Only setup consumes project time. The comparison converts open items and checks supplier totals. It does not simulate two independently running ERPs.
* Switching costs $20,000, halved after cleansing, and 120 minutes plus two per open invoice. Rollback costs $10,000 and 240 minutes plus two per open invoice. Project estimates cap at 1,800 minutes. Ending parallel operation takes 30 minutes without a fee. Standby costs $1,500 each quarter starting at switch or rollback. Retirement costs $2,000 and 90 minutes and ends standby charges. Only the former AP register retires. Other applications and platform subscriptions continue.
* First-pass K15 measures initial document matches. It remains separate from completed verification, elapsed time and overdue principal. Staffing and project expenses affect the ledger. The pilot introduces no new score weights, late fees, supplier penalties or headcount model. Course calibration, individual absences and training effects on available Finance minutes remain open.
