# Group exercise · Invoice controls and scoring

**Use v9 for a new group pilot and keep earlier classes on their original scale.** In 21 company-quarters, delegated approval let more incorrect invoices through than strict approval. V8 gave the policies equal AP credit in all 21. V9 scored delegated approval lower in all 21. Version changes also shifted quarterly leaders, so comparisons of grades across versions need caution.

## Worked example

Open the [paired records](group-review.csv) and filter for three firms, Ampfield Energy, Round 9 and live service. Compare the uniform strict and delegated trials. Both processes correctly automated 18 of 71 clean invoices. Both produced the same 67.03% first-pass rate across 91 invoices.

| Measure | Strict | Delegated |
|---|---:|---:|
| Incorrect automatic approvals | 1 of 19 | 2 of 20 |
| Discrepancies detected | 17 of 20 | 16 of 20 |
| Required minutes | 1,774 | 1,787 |
| Efficiency against 2,005 manual minutes | 18.13% | 17.11% |
| V8 AP points | 0.5702 | 0.5702 |
| V9 AP points | 1.4330 | 1.3669 |

The additional reversal cost 13 minutes compared with referral. Ask the class why the two rates of incorrect approval differ when the number of clean invoices processed automatically is identical. Which policy would they use next quarter, and what evidence would change their decision?

## What changed in the group markets?

Every row below uses the same 114 company-quarters and 4,766 invoices. The two gain columns count cases where AP points were higher with the AI service available than during the paired AI interruption. Means are unweighted by invoice volume.

| Uniform policy | Correct automatic approvals | Detected discrepancies out of 786 | Incorrect approvals | Mean AP points v8 → v9 | Gains v8 → v9 |
|---|---:|---:|---:|---:|---:|
| Human sign-off | 0 | 695 | 0 | 0.0995 → 0.9578 | 0 → 107 |
| Strict | 576 | 695 | 9 | 0.5785 → 1.2384 | 65 → 113 |
| Delegated | 576 | 673 | 31 | 0.5785 → 1.2021 | 65 → 113 |

With human sign-off, referrals can still expose discrepancies and save work. AI interruptions prevent affected invoices from receiving detection credit. No policy gained AP points from an AI interruption. When the integration feed failed, all 114 strict trials received zero AP points in both versions.

Mixed classrooms test how much the version change affects rank when different students choose different policies. The table uses live service and all three rotations.

| Student firms | Rank changes | Changed quarterly leaders |
|---|---:|---:|
| 3 | 4 of 54 | 2 of 18 |
| 6 | 23 of 108 | 2 of 18 |
| 10 | 85 of 180 | 5 of 18 |
| **Total** | **112 of 342** | **9 of 54** |

The same operational records and journals produced these rank changes. All 20 other KPI values and indices agreed. The difference in total firm points equalled the AP difference within numerical tolerance. In the 114 live strict comparisons, 19 had only one or two discrepancies. Show the denominators and review several quarters before using a single result to judge a team.

## How much can one incorrect approval cost?

The review first gave detection a fixed 40% weight whenever any discrepancy existed. One missed error could then cost 1.2 of the 100 available firm points in a quarter with a single discrepancy. The revised rule gives detection eight weight units per discrepancy, capped at 40. All available weights are divided by their sum. With a single discrepancy the weight becomes 8 / (40 + 8 + 20), or 11.76%.

| Discrepancies this quarter | Fixed rule | Revised rule |
|---:|---:|---:|
| 1 | 1.2000 | 0.3529 |
| 2 | 0.6000 | 0.3158 |
| 3 | 0.4000 | 0.2857 |
| 4 | 0.3000 | 0.2609 |
| 5 | 0.2400 | 0.2400 |
| 10 | 0.1200 | 0.1200 |

The table shows firm points lost when one correctly identified discrepancy becomes an incorrect automatic approval, holding time fixed and assuming at least one clean invoice. Reversal work may also reduce efficiency. If the sole invoice is discrepant, there is no clean processing component. In that case a missed detection costs 3 × 8 / 28, or 0.8571 points before time effects. This remains an important small-sample limitation.

The reduced weight applied in 35 of the 114 live strict cases. Eight occurred in the six-firm market and 27 in the ten-firm market. The adjustment also reduces the credit for finding every discrepancy in a small batch. Among those 35 cases the revised rule lowered AP credit by 0.3625 points on average compared with the fixed rule. For example, Northstar detected its sole discrepancy in Round 8 of the six-firm market. With no clean automation or time savings, it earned 0.3529 points instead of 1.2.

Relative to the fixed rule, the revised rule changed 10 strict ranks and 35 mixed-policy ranks with live service. Neither comparison changed a leader. The independent fixed-rule calculation reproduced the original simulation's AP points, total points and ranks on all 1,482 paired records. Review the effect on small invoice batches before using v9 for graded comparisons across class sizes.

## Reconstruct the score

Start with the signed receipt and the supplier invoice. Check both quantity and amount. An accurate invoice counts as clean even if Finance needs to review it. The v8 first-pass measure includes correct manual first passes and scales the result from 60% to 97%. In v9 that rate remains available for comparison.

| v9 measure | Weight units | Calculation |
|---|---:|---|
| Clean invoices processed automatically | 40 | Correct ERP or AI clearances divided by all clean invoices |
| Discrepancies detected | 8 per case, up to 40 | Visible discrepancies held for review divided by all discrepancies |
| Time saved | 20 | Manual minutes less required minutes, divided by 14 minutes per new invoice, bounded between 0% and 100% |

A discrepancy earns detection credit only when the invoice stays uncleared, the service is online, the receipt is available and the visible quantities or amounts differ. A human reviewer can detect an error. An automatic approval subsequently reversed earns no detection credit. An unavailable feed can hide a discrepancy even if staff eventually resolve it.

The manual comparison allows 15 minutes per clean invoice and 47 per discrepancy. Required work includes verification and receipt retries. The efficiency denominator allows 14 minutes of potential savings per document, leaving one minute of routine processing. Missing rates are excluded and the available weights are normalized. The error rate divides incorrect automatic approvals by all automatic approvals. With no automatic approvals this rate is undefined. It earns no separate points.

The three components together contribute up to three firm points. With no new invoices, the previous index carries forward, starting at 50%. The AP index enters Internal with 12% weight. Internal contributes 25% of the total. Multiply the change in AP index by three to obtain the change in firm points out of 100.

## Matched trials

The [script](../../backend/scripts/group_review.py) uses the Quellis 0.9.0 student catalogue. Three markets have 3, 6 and 10 firms. The first six roster positions use the case companies and the remaining positions use generic firms. Strategies cycle through cost leadership, differentiation, customer and supplier intimacy, and focus.

Both versions follow the [same purchase plan](calibration.md) through Round 4. Each later round starts from the healthy strict-policy opening for that version. Parallel trials use human sign-off, strict approval at confidence 95 and delegated approval at 85. Three further trials rotate these policies across firms so each firm faces all three choices with different classmates. Each assignment runs with the AI service available and with it interrupted. A separate strict-policy trial interrupts the integration feed, which also affects sales operations. Demand is held fixed. Only the healthy strict close advances the shared history.

The [comparison file](group-review.csv) contains one row per paired company-quarter and scenario in Rounds 5–10. The 114 opening positions generate 1,482 version pairs. The script also checks 76 paired closes in Rounds 1–4, before AI rollout. Separate one-document cases verify missing weights and visible versus unavailable errors. A quarter without invoices carries the previous index. Each CSV row is a controlled comparison. The rows reuse decisions and company histories and cannot establish how often a classroom will experience an outage. The simulation assumes temporary interruptions and a specific software portfolio.

Reproduce from the backend directory.

```sh
PYTHONPATH=. python3 scripts/group_review.py --csv /tmp/group-review.csv
diff -u ../docs/company-lab/group-review.csv /tmp/group-review.csv
```

The columns `mode` and `policy` distinguish the class assignment from the firm's policy. The `service` field identifies availability. Rates and the composite `score` are fractions. `ap_v8` and `ap_v9` are AP points out of three. `points_v8` and `points_v9` are firm points out of 100. Ranks compare quarterly results within the same market, with market share breaking score ties. The suffix `_fixed` shows the original 40-unit detection comparison on the same records. The column `points_per_detection` isolates the detection effect under the revised rule.
