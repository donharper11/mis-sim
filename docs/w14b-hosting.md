# W14B · Hosting and operating results

New enterprise sections use `workload_hosts_v1`. Existing simulations retain their original rules. The checkpoint records the setting and grading separates the cohorts. Score weights and price rules are unchanged.

## Student decisions

* Purchase a server, cloud or hybrid platform. Once available it costs money and requires maintenance. In Workspace → IT services, check which workloads actually run on it. An idle platform has no adoption or plant benefit.
* In System implementation choose the host when testing a custom ERP register or deploying MySQL, SQL Server or Oracle Database. A single eligible host is selected automatically. With multiple hosts the team must select one. Managed products include hosting. Supplier invoices retain the separate parallel run and transfer controls.
* A successful test reserves the choice through deployment. The previous system keeps processing during testing. Cancel removes the proposed assignment. Rollback restores the previous assignment with current records. Retirement removes the standby assignment. Database placement is fixed on activation.
* The platform running the inventory register supplies monitoring and redundancy to production. Dashboard score evidence identifies the platform for uptime. The other applications can affect operations through their own capabilities, service interruptions and adoption.

## Model boundaries

The inventory register is a proxy for production's IT dependency. Only a deployed custom ERP inventory register can connect a team-managed host to plant uptime in this catalogue. The operating company continues to transact during interruptions. Supplier invoices use the existing receipt windows and retries. Other hosted capabilities use the opening window as a quarterly approximation. A host outage can remove inventory or receivables capabilities, disrupt integrated dispatch, or leave a database showing its last successful refresh. Before its first refresh the database displays inherited records. The company archive remains independent. A shared integration failure can still affect several systems.

These rules do not simulate network topology, capacity contention or automatic failover. A second host requires a workload to provide value. Security reduces host incident risk on the existing schedule. It cannot prevent every outage or guarantee a positive financial return.

## Matched evidence

See [W14 design](w14-diagnostics.md), [W14A](w14a-summary.csv) and [W14B](w14b-summary.csv). The same 48 cases cover six focal companies and ten scored rounds. Each cumulative index equals the mean of all completed scored rounds. All recorded outcomes in the 40 cases without host purchases matched W14A within 1e-9.

| Measure | W14A | W14B |
|---|---:|---:|
| Reference index | 47.47 | 47.47 |
| Reference plus unused standard cloud | 49.33 | 47.27 |
| Reference uptime in rounds 6–10 | 90.20% | 90.20% |
| Uptime with unused cloud in rounds 6–10 | 95.88% | 90.20% |

All 60 company-round uptime observations for each unused cloud variant matched the reference. Buying the standard cloud lowered ten-round net income by $661,390 per firm on average. Two firms still gained 0.002 and 0.057 index points in the competitive market. There is no forced score penalty for idle equipment.

In a separate hosted custom ERP comparison, maximum host security prevented ten interrupted supplier invoice rows per firm in round 9. The ten-round average index change was −0.013 points. Counts denote affected invoice rows, not distinct incidents.

An additional six-company comparison uses the same custom ERP and cloud with and without the inventory migration. The teams test in round 7 and deploy in round 8. This measures the combined effect of inventory capabilities and hosting. The controlled outage and rollback tests isolate the host dependency.

| Mean across companies | Invoices only | Invoices and inventory |
|---|---:|---:|
| Round 7 uptime during testing | 90.60% | 90.60% |
| Round 8 uptime | 90.20% | 90.78% |
| Round 9 uptime | 89.80% | 94.31% |
| Round 10 uptime | 89.40% | 95.12% |
| Round 10 units shipped | 178.05 | 207.17 |
| Final cumulative index | 43.22 | 44.47 |

These are deterministic seeded comparisons. They establish the direction of the dependency for this market and incident schedule. They do not establish that the return is well calibrated across markets.

## Reproduction

From backend run the following commands. The final command produces the supplementary comparison separately to retain the original 48-case summary format.

```sh
export W14_TRAINED_USE=1 W14_WORKLOAD_HOSTS=1
python -m scripts.w14_diagnostics > rounds.csv
python -m scripts.w14_summary < rounds.csv > summary.csv
python -m scripts.w14_diagnostics host host_inventory > inventory.csv
```
