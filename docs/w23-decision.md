# W23 | Stop weight calibration

**Decision recommendation** — Freeze the operating model for an ungraded classroom pilot. Before grading, use one instructor-fixed set of weights across the class for comparative rank and grades. Keep the team's own Balanced Scorecard for setting priorities and explaining results. A single set of KPI observations supports both calculations. No new business model or strategy bonus is needed. The original W23 tables below describe the previous scoring rules.

## Exit test passed

The engine now uses the shared 25% allocation for the four perspectives on new competitive closes. The same 21 KPI observations also produce the company scorecard using the team’s saved weights. Students can see both results and the contributions by round under Decisions → Balanced scorecard. Existing closed scores, instructor overrides and the instructor’s average or final grading setting are preserved. Use a fresh competition for graded comparisons if earlier rounds closed with different team weights.

The replay covered all four weighting modes in 12 markets. Across 288 histories and 2,880 firm-rounds, changing team weights alone caused zero differences in official round scores, cumulative scores, ranks or derived grades. The company averages reproduced the original W23 weighted results. The ten-round browser journey verified both student results, the instructor grade, the lock and the cumulative breakdown. Calibration stops here.

Run this check from backend without rewriting the historical W23 files.

```sh
python3 -c 'from scripts.w23 import league; league(verify_only=True)'
```

## What a student could do before the correction

Using only round 1 results, assign 40% each to the two strongest perspectives and 10% to each remaining perspective in round 2. The existing lock then applies. All 72 simulated positions picked Financial 40%, Customer 10%, Internal 40%, Learning 10%. All gained points over equal weights, averaging +2.84. The same choice could be made in advance once students know the pattern.

* Changing one team at a time against equal-weight rivals moved 52 of 72 up and turned 24 into first-place finishers. These are separate comparisons, not 24 winners in 12 contests.
* Against peers using their strategy suggestions, 31 of 72 improved rank by switching alone from their own suggested weights.
* When everyone followed the round 1 rule, 44 positions changed rank and three of 12 markets changed winner compared with equal weighting.
* Ampfield Energy in field 0, rotation 0 moved from 51.19 to 57.59 and fourth to first against equal-weight peers. Both paths earned $10.519M net income over ten rounds. All 21 KPI values and the entire income statement matched in every round across the four modes for every league seat.

## Strategic performance

Ten-round mean advantages on the 100-point index, using the same strategy for both investments. Swapped exchanges the two strategy suggestions within each pair. Opportunistic uses the rule above separately for each firm. The last column shows the aligned comparison in rotated markets.

| Comparison | Equal | Suggested | Swapped | Opportunistic | Suggested league |
|---|---:|---:|---:|---:|---:|
| Cost Leadership, MES over CRM | 3.46 | 4.73 | 3.20 | 4.88 | 5.35 |
| Customer Intimacy, CRM over MES | 3.28 | 4.94 | 2.27 | 1.49 | 4.19 |
| Differentiation, Knowledge over SCM | 0.10 | 0.31 | −0.37 | 0.74 | −0.74 |
| Focus, SCM over Knowledge | 0.15 | 0.40 | 0.05 | 0.07 | 0.51 |

The existing benchmark requires at least three points and five wins in six positions. Only Cost Leadership and Customer Intimacy pass with suggested weights, both winning all six starts in each test. Their intended focal scores are 58.99 and 56.44. Across all four strategies intended scores span 7.05 points versus 3.23 with equal weights, exceeding the prior one-point parity target. Suggestions can improve the advantage within a strategy while worsening comparability across strategies.

For fixed weights common to both alternatives, the exact maximum gap is obtained by starting at 10% each and allocating the remaining 60 points to the two largest mean perspective differences. Even choosing with hindsight produces only 2.01 for Differentiation and 0.82 for Focus on these focal histories. Further changes within these limits cannot meet the benchmark.

* Differentiation earned $3.51M more with Knowledge than SCM. Financial performance rose 5.19 perspective points, but Customer fell 3.30 and Internal fell 2.87. Knowledge lost all six paired league comparisons with suggested weights.
* Focus earned $0.30M less with SCM than Knowledge. CRM led the single-specialist focal table under Focus and Differentiation. Treat these choices as business trade-offs. There is no evidence to teach either proposed pairing as uniquely correct.
* Preparation still matters. Higher training won all 24 aligned focal comparisons. Average gains were 3.48 for Cost Leadership, 3.61 for Customer Intimacy, 0.89 for Differentiation and 1.02 for Focus.

## Exit criterion

For a graded competition, replay the same 12 markets after fixing the common grading basis. With operating decisions held constant, team weight changes must produce zero differences in comparative grades and ranks. Team score explanations should still reconcile. Then stop. Reopen the operating assumptions only if the course explicitly requires four equally competitive prescribed paths or a pilot identifies a concrete issue.

## Evidence and reproduction

Run python3 -m scripts.w23 from backend with assertions enabled. The script reads pinned W22 commercial pilot evidence, not student sessions. It reconstructs 534 ten-round histories from stored KPI indices, checks equal scores, cumulative scores and profit against saved references, then rescores each history four ways. Separately, it runs the engine in two six-company fields with six rotations each, four modes and ten rounds (2,880 firm-rounds). It verifies the 720 equal-weight firm-rounds against W22 and checks cumulative scores, bridges and unchanged operations. Solo rank tests rescore one position against frozen peers. Opening companies repeat and rivals rotate. Results are deterministic scenario tests, not a sample of independent student behavior or a forecast for every production configuration.

See MIS-Sim-W23.xlsx and the w23 CSV tables. The review changes no runtime settings or production records.
