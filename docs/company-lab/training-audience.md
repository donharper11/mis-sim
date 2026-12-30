# V9 · How training affects performance

The [v8 coverage exercise](people-measures.md) uses the original pricing and adoption rules. In v9, Finance, the training report and the adoption model use the same licensed audience for purchased systems.

## What a training decision buys

The knowledge system spans nine departments with 614 employees and 273 system users. The rollout serves users. With 50% licence coverage and training planned for 20% of those licensed, the estimated class size is 27.3 users. Fractional counts reflect estimated shares of a population.

| Course | Cost per user | Charge |
|---|---:|---:|
| Announcement only | $0 | $0 |
| Basic | $200 | $5,460 |
| Role-based | $600 | $16,380 |

These examples use standard classroom training and in-house trainers. Format, provider, contact hours, practice and coaching can change the cost and effective reach. The amount charged uses the planned class size and cost multiplier. K19 uses the effective training share, capped at 100% of the licensed audience. Each department contributes its user count once. Its proportion of the product's overall audience influences adoption and change load separately.

The budget preview and the ledger use the purchase round for rollout costs. The system contributes to coverage and adoption from go-live. A later course for a previously purchased system costs $200 per planned trainee before cost adjustments and uses the same licence limit. A course during installation can prepare users for go-live. Existing inherited systems use the named departments in the case. They can contribute to coverage but have no purchased-system adoption curve.

## What changes in operations

For a purchased system, the strongest effective course so far sets the share of licensed users prepared to use it. Additional classes still cost money. Their audiences are assumed to overlap, and a smaller refresher cannot erase earlier coverage. The active training share contributes to ease of use, adoption speed and the share of work users can perform with the system. These channels feed through to effective capabilities, including lookup and handoff time for invoice exceptions. An announcement can promote the system but provides zero initial training. Changing its training slider has no effect on operating results.

For the company-wide K19 measure, use the largest estimated trained audience in each department across live systems, then divide by total system users. A trained employee with access to several systems counts once. This measure estimates coverage. It cannot verify an individual's attendance or mastery.

**Class comparison.** Use the role-based rollout above. At go-live, let one firm retrain 80% of licensed users at standard rates and another leave the plan unchanged. The retraining costs $21,840. Coverage rises from 10% to 40% of all system users. Compare Finance adoption, knowledge capability and required minutes over several rounds. Rounding, data quality and the types of invoice exceptions can delay a visible difference in minutes.

## Support assumptions

Support hours depend on the previous round's realized work share for each department. It already represents the fraction of the whole department using systems. Cap that share at the product's licensed fraction and apply a minimum allowance of 15% of licensed seats in the first two live rounds, then 5%. Multiply by one hour per supported user initially and 0.3 thereafter. For the example above the minimum on first use is 20.475 hours.

Quellis supplies 2,000 base support hours. The eight pilot products together cover at most 946 user-system seats, even with every licence purchased. Under the current parameters support demand alone cannot exhaust that capacity. Use the Finance staffing exercise to demonstrate a binding workload limit. Teaching a comparable IT support shortage would require separate capacity calibration.

## Verification

From the backend directory run the following tests for charge reconciliation, training effectiveness, adoption, the support estimate, restored history and earlier-version behavior.

```sh
PYTHONPATH=. python3 -m pytest -q tests/test_training_audience.py tests/test_people_measures.py tests/test_measured_pilot.py
```
