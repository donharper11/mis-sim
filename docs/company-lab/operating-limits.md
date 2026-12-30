# IT support, migration readiness and comparable grades

Production release 596de50 went live on 30 December 2026 with the [five remediation packages](remediation.md). The public version, page, scripts and stylesheet matched the build. API health returned 200. The running competition module matched the release. The following work is separate from that deployment.

## How much support does a rollout need?

For a new section, select **Invoice controls · Limited IT support · v9**. The teaching assumption is that other IT commitments leave 60 hours per quarter for supporting these systems. This is an illustrative constraint. No employee time survey underlies it. Standard v9 keeps 2,000 hours. A support hire adds 400 hours at $20,000 each quarter. An integration specialist also adds 400 hours and has a different cost and capability benefit.

Compare actual demand in **Orders and invoices → Finance workload** with the hours available. Coverage constrains the share of staff who can use systems. If adoption is still low, extra capacity may have no immediate benefit. Have teams compare staging their rollout with paying for an extra employee.

The [matched group trials](support-review.csv) cover 380 firm-quarters in three-, six- and ten-firm markets. All firms bought knowledge management, collaboration and Kingdee in Q1 with full role training and phased cutover. Odd-numbered firms added a support hire in Q4. The receipt services were available throughout. All firms followed cost leadership.

| Q4 result | Standard | Limited | Limited with hire |
|---|---:|---:|---:|
| Required hours | 115.69 | 115.69 | 115.69 |
| Available hours | 2,000 | 60 | 460 |
| Finance adoption | 53.44% | 51.86% | 53.44% |

In Q10 the Finance adoption gap narrowed to about 0.014 percentage points. The hire cost $140,000 over seven quarters. Students should assess whether earlier adoption justified that expense. This comparison cannot establish a universally optimal staffing level.

## Can the new ERP receive stock receipts?

Each v9 parallel round reconciles balances offline and separately simulates a test receipt over the candidate host and delivery route using the opening retry window. The snapshot appears beside the switch decision and in the round report. It uses the same service conditions as normal receipt delivery. It creates no invoices, postings or retries. A manual transfer checks the file path and leaves the connector untested.

A failed check is advisory. Teams can continue the parallel run to repeat the check, cancel it, or accept the risk and switch. A successful check describes one past window. Changes to routing or availability can still interrupt transfers. Older reports without a check show that connectivity was untested.

## Which grades can I compare?

The grading screen and invoice pilot CSV exports identify a comparison group by case and version, operations profile, market size, support setting, grading mode and completed rounds. Match these fields before combining exports. Keep solo practice separate from group results. Matching labels alone do not establish that classes faced identical decisions or classroom conditions. The application does not normalize marks or prevent instructors from combining downloaded files.

## Reproduction

Run from backend with the development dependencies installed. The staging rehearsal creates two disposable PostgreSQL sections, one for each support setting.

```sh
PYTHONPATH=. python3 scripts/review_support.py > /tmp/support-review.csv
PYTHONPATH=. python3 -m pytest -q tests/test_operating_limits.py tests/test_measured_pilot.py
PYTHONPATH=. python3 scripts/review_staging.py --controls
```
