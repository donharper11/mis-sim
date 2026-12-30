# What happens when Finance delegates approval?

Start from the same quarter, with the same invoices, workload and systems. Change only the approval policy. On the [paired data](group-review.csv) filter **service** to **live** and compare **mode** strict with delegated. Pair rows by firms, period and team.

## Results for v9

Each policy saw 4,769 invoices across 114 firm-quarters, including 791 discrepancies. Detection counts include completed manual investigation of a new invoice. Wrong approvals remain errors even if corrected before payment.

| Policy | Clean automatic approvals | Incorrect approvals | New discrepancies caught | Required minutes | Mean AP points out of 3 |
|---|---:|---:|---:|---:|---:|
| Human sign-off | 0 | 0 | 791 | 93,457 | 1.232 |
| Strict | 605 | 9 | 782 | 86,314 | 1.519 |
| Delegated | 1,207 | 37 | 754 | 79,454 | 1.709 |

Delegated approval saved 6,860 required minutes relative to strict and made 28 more errors. It earned more points in 67 comparisons, fewer in 20 and the same in 27. With AI unavailable, policy alone made no difference to the AP score. A failed receipt connection removed all automatic approvals and automatic holds. Finance could still verify original documents.

**Class exercise.** In the three-firm market find Ampfield Energy in Q9. Both policies correctly automated 18 clean invoices. Delegation let a second incorrect approval through. AP points fell from 1.5842 to 1.5634. Find a quarter where the policies reverse order. Explain the workload, risk and cash consequences before making a recommendation.

## What changes across versions?

V8 and v9 have different operating rules. The script repeats the same decision schedule on each. It also applies the v8 AP scale to the raw v9 first-pass rate, holding v9 operations fixed. The latter is an illustration, never a second grade.

| Policy | Actual v8 AP points | V8 scale on v9 documents | Actual v9 AP points |
|---|---:|---:|---:|
| Human sign-off | 0.0995 | 0.0851 | 1.2319 |
| Strict | 0.5785 | 0.5638 | 1.5185 |
| Delegated | 0.5785 | 1.1812 | 1.7088 |

In mixed-policy classrooms with live service, 144 of 342 ranks and 14 of 54 quarterly leaders differed between versions. The comparison includes changes in supplier payment standing, segment pricing, training and AP. Keep every graded cohort on a consistent version and market size.

| Student firms | Rank changes | Changed quarterly leaders |
|---|---:|---:|
| 3 | 4 of 54 | 2 of 18 |
| 6 | 35 of 108 | 6 of 18 |
| 10 | 105 of 180 | 6 of 18 |

## Reproduce the exercise

Run from backend with the project dependencies installed.

```sh
PYTHONPATH=. python3 scripts/group_review.py --csv /tmp/group-review.csv
diff -u ../docs/company-lab/group-review.csv /tmp/group-review.csv
```

Every firm purchases Kingdee with automation in Q1, starts parallel running and buys integration in Q3, then switches and buys AI in Q4. Quarters 5–10 each start from a healthy strict-policy path within that version. The script forks three uniform policies and three rotations with AI available and interrupted, plus a strict feed outage. It checks 1,482 paired firm-quarters across two versions. These repeated controlled scenarios do not estimate the frequency of outages in class.

The independent calculation reconstructs the safe population from documents and unfinished work, then checks it against the engine's incremental recognition of completions. It also checks invoice inputs, sales, scores and ranks within the controlled comparisons. The columns mode and policy distinguish the classroom assignment from each firm's choice. The two actual scores are points out of 100, ap_v8 and ap_v9 are points out of three, and old_scale_on_v9 is the illustration above. Rates are fractions. Details are in the [instructor guide](invoice-controls.md).
