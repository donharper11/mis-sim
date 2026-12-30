# Should the AP scoring floor change?

**Defer a grading change. Show a 50% floor alongside the existing 60% floor in an ungraded trial.** The 50% alternative recognized 22 additional first-pass improvements across 120 strict-policy comparisons. It also changed 23 quarterly ranks and one market leader. A more sensitive scale still misses the cost of approving incorrect invoices.

## How many improvements earn points?

The same firm faced the same demand, invoices and AI confidence readings under three approval policies. To measure the contribution of the service, each policy was also tested with AI unavailable for one quarter. The table compares correct first-pass matches with and without service under strict approval. A gain means the rate increased. An increase in points requires at least part of the change to fall within the scoring range.

| Student firms | Company-quarters | Median invoice count | Raw gains | Gains earning points at 60% | At 50% | At 40% |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 6 | 90 | 6 | 6 | 6 | 6 |
| 3 | 18 | 81.5 | 16 | 14 | 16 | 16 |
| 6 | 36 | 43.5 | 29 | 13 | 25 | 26 |
| 10 | 60 | 27.5 | 47 | 27 | 35 | 43 |
| **Total** | **120** | **38.5** | **98** | **60** | **82** | **91** |

Each floor keeps the ceiling at 97% and the maximum contribution at 3 of 100 firm points. The calculation is 3 × (rate − floor) / (0.97 − floor), bounded between 0 and 3. Only those points change. Mean AP gains across all 120 strict pairs were 0.4530, 0.6169 and 0.6297 points at the three floors respectively. Lowering the floor widens the range, which reduces the value of each percentage point above it.

## Ranking and class size

| Floor | Strict company-quarters earning zero AP points with AI available | Rank changes from current scale | Different quarterly leaders |
|---|---:|---:|---:|
| 60% | 57 | 0 | 0 |
| 50% | 25 | 23 | 1 |
| 40% | 12 | 34 | 3 |

Ranks compare the same firms within each market and quarter, using market share to break ties. There were 114 company-quarters in multi-firm markets and 18 contested first places. In Round 9 of the six-firm market, Brimstone led Cellmark 50.2040 to 50.0395. At 50%, Brimstone's 23 matches on 47 invoices still earn zero AP points. Cellmark's 30 of 44 lift its total to 50.5367, moving it into first place.

One additional correct match inside the 50% to 97% range is worth about 0.071 points on 90 invoices and 0.236 on 27. Firms with fewer invoices can move farther in either direction. Comparing grades across different class sizes needs care. The teams face different competitive conditions as well as different invoice volumes.

To check mixed classrooms, the experiment rotated the three approval policies across roster positions. Every firm used every policy once per opening. In the multi-firm markets this produced 342 ranked observations with AI available. The 50% floor changed 78 ranks and four leaders in 54 contests. Firms requiring human sign-off on AI decisions moved down 22 times and up six. The 40% floor changed 101 ranks and eight leaders. These shifts matter if a course values cautious approval as well as speed. A policy requiring sign-off rules out a first-pass match on those referrals.

## Control risk

Each uniform policy faced the same 5,289 new invoices with the service available, including 878 discrepancies. AI handled 1,762 invoices. The review policy requires human sign-off on AI referrals. Strict and delegated approval require confidence of at least 95 and 85 respectively.

| Policy | Correct first passes | Clean invoices referred | Erroneous provisional approvals | Required verification minutes |
|---|---:|---:|---:|---:|
| Human sign-off | 2,652 | 1,759 | 0 | 103,871 |
| Strict | 3,311 | 1,100 | 13 | 96,132 |
| Delegated | 3,311 | 1,100 | 43 | 96,522 |

The simulation reverses erroneous approvals before payment. They earn no first-pass credit. Delegated approval produced 30 additional reversals across 27 company-quarters and required 390 additional minutes. Strict and delegated firms paid no overtime in these healthy quarters and received identical total scores under all three floors. **An unchanged score cannot establish that controls were equally effective.** Ask students to compare reversals, work and actual overtime before recommending an approval rule.

When AI was unavailable all policies had identical invoice decisions and firm scores. Finance handled the affected work. Under strict approval, first passes fell to 2,652 and total overtime rose from $0 to $3,381.75. Under human sign-off the same 2,652 matches occurred whether AI was available or unavailable. The service still reduced overtime to $199.50 when available.

A separate full-quarter failure of the integration feed under strict approval left all 120 observations at zero matches. No candidate floor separated them. This disruption also affects warehouse and sales information, so the firm score difference cannot be attributed solely to AP.

## Reproduction and limits

From `backend`, run the [review script](../../backend/scripts/review_ap.py) and compare its output with the [paired records](ap-review.csv).

```sh
PYTHONPATH=. python3 scripts/review_ap.py --csv /tmp/ap-review.csv
diff -u ../docs/company-lab/ap-review.csv /tmp/ap-review.csv
```

The experiment extends the [E6 setup](calibration.md) for Quellis 0.9.0, productivity profile v7. It uses the first available opening companies in case order, adding four generic firms for the ten-firm market. Strategies cycle through the same four choices. The first four rounds establish the ERP, integration and AI system. Each of Rounds 5–10 begins from a copy of the healthy strict-policy history. Only that history continues. No live section, score definition or grade changes.

Each opening produces 13 outcomes. Six policy assignments run with AI available and unavailable, plus one strict feed failure. The [score audit](../../backend/app/transformation/score_evidence.py) checks every close. The script checks matched demand, invoice identity and availability controls, then recomputes the AP component and quarterly rank offline. In the CSV, `mode` describes the class assignment and `policy` the firm's rule. `service` distinguishes normal delivery, AI failure and integration failure. Scores and AP contributions are in points out of 100, rates are fractions and overtime is in cents.

The 1,560 rows reuse 120 openings. They measure sensitivity under a specific purchase path, with more observations from larger classes. They cannot establish causal differences between class sizes, persistent outages or long-run strategy performance. Before using a new scale for grades, repeat the comparison on independently chosen student portfolios and decide how students should demonstrate control quality when the first-pass score is tied.
