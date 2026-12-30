# How well did Finance handle supplier invoices?

In **Instructor setup → Start simulation → Technology catalogue**, choose **Invoice controls · 8 systems · v9** for a new group exercise. Use the same version across sections you intend to compare. Existing classes keep their original rules. The market changes only for a [section with one student firm](single-market.md), regardless of how many students work in that firm.

## Ask teams to explain a decision

Open **View score evidence → Invoice processing and controls**. Ask a team to find an incorrect approval, compare the signed receipt with the bill, check the decision and confidence, and explain whether they would change the policy or repair the data feed. Have them calculate the impact on Finance time. They can download the summary and invoice decisions or use the company history tables to compare quarters.

A [controlled group exercise](group-review.md) compares two policies on the same 91 invoices. Both achieved a 67.03% first-pass rate. Strict approval allowed one wrong payment decision through, delegated approval allowed two. Finance reversed the mistakes. The extra reversal required 13 more minutes. The AP contribution fell from 1.4330 to 1.3669 firm points. Students can explain the difference using the records.

## How the score works

K15 contributes 12% of the Internal Process perspective, which contributes 25% of the standard firm score. Its maximum remains **3 out of 100 points**. The raw first-pass rate includes correct manual decisions. The former 60% floor and 97% ceiling no longer apply to K15 in v9.

| Evidence | Calculation | Weight |
|---|---|---:|
| Clean invoices processed automatically | ERP or AI correctly cleared the invoice on first review, divided by all clean invoices | 40 if any clean invoices |
| Genuine discrepancies detected | Visible quantity or price differences held for review, divided by all actual discrepancies | 8 per discrepancy, up to 40 |
| Finance time saved | Manual benchmark minutes minus required minutes, divided by 14 minutes per new invoice, limited to 0–100% | 20 if any invoices |

Multiply each rate by its weight and divide the sum by total available weight. For one discrepancy and at least one clean invoice, detection receives 8 of 68 weight units. At five discrepancies it receives 40 of 100. Small samples reduce the reward for perfect detection as well as the loss for a miss. With no new invoices, the last index carries forward, starting at 50%.

A receipt establishes quantity and accepted value. The simulated process must have access to evidence of the difference before a hold counts as detection. A missing receipt or a stale price that hides the difference earns no detection credit. A person can detect a real discrepancy. A correct manual pass does not count as automation. The approval error rate divides incorrect automatic approvals by all automatic approvals. An incorrect approval misses detection and creates actual reversal work. There is no separate deduction for the error rate.

The model allows 15 minutes for manual processing or one minute for automation. A genuine exception adds 12 minutes of review and 20 minutes of correction to both benchmarks. Required effort includes guide and collaboration savings and retries on the receipt feed. Finance capacity determines how much work is completed. Deferring work does not generate savings. With 80 automated clean invoices and 20 correctly held exceptions taking 33 minutes each, Finance needs 740 minutes against 2,140 manually. All three measures earn full credit, even though first-pass matching is 80%.

These are teaching assumptions. A quarter with very few invoices can still be volatile. Look at the invoice counts and several rounds before drawing conclusions about a team's policy. Compare group results within a common scoring version and market size.

## Verification

Run from the backend directory with the project test dependencies and PostgreSQL 16 installed.

```sh
PYTHONPATH=. python3 -m pytest -q tests/test_invoice_controls.py tests/test_measured_pilot.py tests/test_single_market.py
PYTHONPATH=. python3 scripts/group_review.py --csv /tmp/group-review.csv
PYTHONPATH=. python3 scripts/single_market_review.py --csv /tmp/single-market.csv
PYTHONPATH=. python3 scripts/review_staging.py --controls
```

The staging script creates a disposable local database, starts two ten-team sections, restarts PostgreSQL after quarter one and validates every close through quarter ten. It does not touch a course database.
