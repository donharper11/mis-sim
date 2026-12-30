# How well did Finance handle supplier invoices?

In **Instructor setup → Start simulation → Technology catalogue**, choose **Invoice controls · 8 systems · v9** for a new group exercise. Use the same version across sections you intend to compare. Existing classes keep their original rules. The market changes only for a [section with one student firm](single-market.md), regardless of how many students work in that firm.

## Ask teams to explain a decision

Open **View score evidence → Invoice processing and controls**. Ask a team to find an incorrect approval, compare the signed receipt with the bill, check the decision and confidence, and explain whether they would change the policy or repair the data feed. Have them calculate the impact on Finance time. They can download the summary and invoice decisions or use the company history tables to compare quarters.

A [controlled group exercise](group-review.md) compares human sign-off, strict and delegated approval. A strict AI policy requires 95 out of 100. Delegation requires 80, so a partial delivery matching the signed quantity and agreed total can pass. A small price mismatch can also reach 85. The match score is a rule-based comparison, not a probability. Ask students to compare correct automatic approvals, incorrect approvals, and required work.

## How the score works

K15 contributes 12% of the Internal Process perspective, which contributes 25% of the standard firm score. Its maximum remains **3 out of 100 points**. The raw first-pass rate describes initial decisions including manual matches. It does not establish that Finance completed its work. The former 60% floor and 97% ceiling no longer apply to K15 in v9.

| Evidence | Calculation | Weight |
|---|---|---:|
| Correct automation | Clean invoices automatically cleared plus genuine discrepancies automatically flagged using visible evidence, divided by all new invoices | 40% |
| Safe handling to date | Distinct invoices correctly automated or safely verified by Finance through this close, divided by every invoice received through this close | 40% |
| Finance time saved | Manual benchmark minus required minutes, divided by 14 minutes per new invoice, limited to 0–100% | 20% |

An automatic flag requires a visible difference. Blanket referral for human sign-off, a missing receipt or an interruption cannot earn automation credit. A completed manual check can earn safety credit. Pending manual work receives no credit until verification. A correct automatic flag earns safety credit immediately and cannot earn a second credit later. An incorrect approval remains outside the safe count even after reversal. Actual reversal work affects effort. The error rate is shown separately and has no extra penalty.

On a quarter with no arrivals, the previous automation and time components carry forward. Completion of older tasks can still improve cumulative safety. With no invoices ever received, the starting fallback is 50%. The opening display uses the same simulated no-decision snapshot as the score bridge. This can differ by firm and market size.

The model allows 15 minutes for manual processing or one minute for automation. A genuine exception adds 12 minutes of review and 20 minutes of correction to both benchmarks. Required effort includes guide and collaboration savings and receipt retries. Capacity determines how much work is completed. With 80 clean automatic approvals and 20 visible automatic holds taking 33 minutes each, Finance needs 740 minutes against 2,140 manually. If there have been no previous invoices all three measures earn full credit. Raw first-pass matching is 80%.

Compare several quarters. Cumulative safety reduces the influence of small batches and makes the score respond more slowly later in the course. Preventing a discrepancy while maintaining perfect manual control preserves safety credit. A company that handles everything manually and correctly can earn the safety component without investing in automation.

## Verification

Run from the backend directory with the project test dependencies and PostgreSQL 16 installed.

```sh
PYTHONPATH=. python3 -m pytest -q tests/test_invoice_controls.py tests/test_measured_pilot.py tests/test_single_market.py
PYTHONPATH=. python3 scripts/group_review.py --csv /tmp/group-review.csv
PYTHONPATH=. python3 scripts/single_market_review.py --csv /tmp/single-market.csv
PYTHONPATH=. python3 scripts/review_staging.py --controls
```

The staging script checks all 20 final student reports and both grade export modes. It creates a disposable local database, starts two ten-team sections, restarts PostgreSQL after quarter one and validates every close through quarter ten. It does not touch a course database.
