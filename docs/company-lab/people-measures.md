# Quellis v8 · Training, change capacity and Finance controls

Open **View score evidence** after a quarter closes. The three measures below use the same 273-user company and quarterly clock. Earlier sections retain their scoring rules.

## Which employees did training reach?

Open **Employee training** and find the unit with the largest increase. Suppose two firms each trained 20% of Technology on a cloud host. One paid to retrain its full Technology audience after go-live. The other made no further change.

| Quarter 2 | Estimated users covered | Company coverage | Points out of 5 |
|---|---:|---:|---:|
| Initial rollout only | 3.2 of 273 | 1.17% | 0.059 |
| Full Technology retraining | 16 of 273 | 5.86% | 0.293 |

The fractional user count is an estimate from the training share. For each active purchase, multiply training share by licence coverage. At 80% training and 25% licences the estimated reach is 20%. A pending system contributes nothing. A rollout set to none contributes no initial training. A later, separate training decision on an active system can cover up to its licensed audience. Inherited systems use their named business units.

Use the largest covered share within each unit. This assumes overlap when the same unit receives training on multiple systems. Multiply by unit headcount, sum across the company and divide by total users. Training intensity, attendance and mastery cannot be inferred individually. A knowledge tool can shorten a lookup but its purchase adds no automatic training credit.

## Can the company absorb the change?

Open **Change health**. For each unit divide change capacity by the sum of capacity and active rollout load. A unit with capacity 20 and load 10 has 66.67% readiness. Equal capacity and load gives 50%. With no rollout load the unit starts at 100%. The engine assigns load during the first two live quarters and applies existing rollout support and capacity adjustments.

Finance also shows work done and carried forward. Add verification and receipt-recovery minutes worked. Divide that sum by worked plus unfinished minutes, including carried tasks and unprocessed retries. Multiply Finance readiness by this completion fraction. With no invoice work the adjustment is neutral. Migration activity consumes staff time before invoice work. It cannot inflate the completion numerator.

For example, if Finance uses 1,920 minutes and leaves 480 unfinished, it completed 80% of the required work. With no rollout pressure elsewhere or in Finance, the company records (238 + 35 × 0.80) / 273, or 97.44% change health. The company measure weights each unit's readiness by users. The scale awards zero points at 50% and all 3.75 at 100%. This is a model of operating pressure. It cannot establish how any individual employee feels.

Compare **Invoices per verification hour** with **Waiting invoices** and **Minutes saved on new invoices**. A partly worked invoice contributes time this quarter and counts as completed only once, when finished. Faster work may clear a queue, avoid overtime or leave capacity unused. The score gives no separate bonus for saved minutes, overtime or throughput. Incremental labor expenses already enter the income statement.

## Did AI authorize the right invoices?

Open **Invoice matching and AI control risk**. Count new invoices cleared on the first pass with both quantity and value correct. Divide by all new invoices, including referrals. The same invoice cannot earn another attempt when carried forward. A quarter with no invoices retains the prior rate, initially 70%. The displayed counts remain zero.

The error percentage divides incorrect provisional AI approvals by all AI approvals. When there are no approvals, the percentage is unavailable. The exercise reverses incorrect approvals before payment. Those decisions receive no first-pass credit and consume corrective work. Check the reversal count even when two approval policies earn identical points.

A 55% first-pass rate earns zero points under the 60% floor. The 50% comparison shows 0.3191 points. Both calculations cap at three points at 97%. Only the 60% calculation contributes to the score. The [AP study](ap-review.md) explains the ranking and control risks of changing the scale.

## Pilot checks

The six plans in the [release review](release-review.md) were rotated across 1, 3, 6 and 10 student firms over ten rounds using the v8 profile. All 1,200 company-quarter training fractions matched the reviewed audience formula. Change health ranged from 90.79% to 100% and fell below full credit in 201 cases. These scripts cover a limited set of purchases and loads. Retain the pilot bounds while checking heavier concurrent rollouts and persistent backlogs.

The [measurement code](../../backend/app/transformation/people_measures.py) computes all three measures from closed evidence. From `backend`, run `python3 -m pytest -q tests/test_people_measures.py` for the two-firm score check and targeted controls.
