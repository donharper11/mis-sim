# E6 · When does better invoice processing change the score?

**Keep the current course settings while reviewing the 60% first-pass floor.** In the six-firm Quellis exercise, 29 of 36 comparisons showed more correct first-pass matches with AI available. Only 13 earned additional points. In 16 comparisons the rate improved but remained at or below the floor. Students should see the invoice counts, verification time and score together.

## Three examples from Round 5

Each comparison starts from the same saved company position. Values run from a quarter with the AI invoice service unavailable to the same quarter with it available. The firm keeps its subscription in both cases.

| Company and market | Correct first-pass matches | New verification work | Overtime paid | Firm score change out of 100 |
|---|---:|---:|---:|---:|
| Ampfield Energy, six student firms | 25 → 33 of 56 | 1,441 → 954 min | $0 → $0 | 0 |
| Northstar Cell Works, six student firms | 17 → 27 of 36 | 927 → 586 min | $0 → $0 | +1.2162 |
| Ampfield Energy, one student firm | 37 → 68 of 90 | 2,360 → 1,355 min | $360 → $0 | +1.2613 |

Ampfield in the six-firm market freed 487 minutes. At 58.93% it still earned zero points for AP match. Northstar reached 75%. Its AP index rose from zero to (0.75 − 0.60) / (0.97 − 0.60), or 0.4054. AP match accounts for 12% of Internal, which accounts for 25% of the firm score. On a 100-point scale, that gives Northstar 3 × 0.4054 additional points.

Higher volume changed the business consequence. Ampfield in the one-firm market also had 402 minutes of unfinished work at opening. The outage consumed all 2,400 available verification minutes and left 16 invoices unfinished. With the service available Finance completed all work in 1,757 minutes. The $360 saving raised operating profit by $360. Operating margin rose from 23.5314% to 23.5326%. Both values exceed the 15% ceiling for full margin credit, so all of the point gain came through Internal.

## Controlled experiment

The [paired records](calibration.csv) contain 70 comparisons over ten rounds. The script builds two separate Quellis Energy Systems 0.9.0 markets using the v7 productivity profile. The larger market has the six named opening companies. In catalogue order they cycle through cost leadership, differentiation, customer and supplier intimacy, and focus. The smaller market has Ampfield using cost leadership. Both include the case's incumbent competitors.

All student firms buy Kingdee with 100% automation in Round 1. They run it in parallel and buy the integration system at 100% integration in Round 3. They switch registers, buy the AI invoice system and choose strict review in Round 4. The strict threshold is 95. Finance keeps standard staffing. Other decisions use the engine defaults.

Before each close the script copies the opening section and disables the AI invoice service in one copy. All other receipt services stay available. Finance handles invoices that would have gone to AI. Both branches must have identical segment demand, prices, supplier allocations, invoice inputs, live costs, capabilities, sales and stock. Only the healthy branch carries forward. The first four quarters supply 28 comparisons before launch. They produced identical measured outcomes. The remaining 42 compare a one-quarter interruption with normal operation.

The design measures the effect of service availability at the installed configuration. It cannot estimate purchase payback, sustained outage effects or the relative merits of strategies. Repeated quarters share company history. The observations describe these scenarios and do not represent an independent sample of classes.

## What reached the scorecard

| Market and service | Active company-quarters | Lowest / median / highest first-pass rate | At or below 60% | At or above 97% |
|---|---:|---:|---:|---:|
| Six firms, available | 36 | 34.78 / 58.04 / 81.58% | 22 | 0 |
| Six firms, unavailable | 36 | 31.25 / 50.97 / 76.19% | 30 | 0 |
| One firm, available | 6 | 66.29 / 76.67 / 83.33% | 0 | 0 |
| One firm, unavailable | 6 | 41.11 / 52.78 / 65.56% | 4 | 0 |

In the six-firm market, AI handled 533 of 1,630 invoices. Availability reduced required verification time in every active comparison. Seven had unchanged match counts. No comparison changed paid overtime or the closing backlog. In the one-firm market AI handled 163 of 539 invoices. Availability improved match counts and reduced overtime in all six comparisons. All six margins already earned full credit. Customer and Learning scores stayed unchanged in both markets.

The audit rebuilt all 21 KPI indices, the four perspectives and the weighted firm score in each of 140 closes. That verifies the calculation against the simulation's evidence, including model estimates. For example, inventory accuracy still comes from a capability estimate. A successful calculation audit cannot establish whether that estimate predicts real inventory accuracy.

An independent comparison counted a correct first pass only when the invoice cleared and billed quantity and amount agreed with the receipt. It also checked that the operating profit difference equalled the overtime expense difference. AP matching earned no additional direct capability credit. Two deliberately altered copies tested this control in each market. One restored a direct AI contribution to AP match. The other added the measured Internal gain a second time and raised the total consistently. Both the paired comparison and the score audit rejected each alteration.

## Sensitivity for the course owner

The following calculation rescales only the observed first-pass rates. It holds the 97% ceiling and the three available firm points fixed. Each mean includes ties and gives every active company-quarter equal weight.

| Hypothetical AP floor | Six firms gaining points | Mean gain out of 100 | One firm gaining points | Mean gain out of 100 |
|---|---:|---:|---:|---:|
| 60% (current) | 13 / 36 | 0.2421 | 6 / 6 | 1.2262 |
| 50% | 25 / 36 | 0.4369 | 6 / 6 | 1.3317 |
| 40% | 26 / 36 | 0.4385 | 6 / 6 | 1.2105 |

A 50% floor merits a separate classroom trial. Lowering it another ten percentage points detects just one more improvement in the six-firm market and reduces the mean gain in the one-firm market. A wider range gives less credit per percentage point above the floor. Before adopting any new scale, compare additional class sizes, invoice policies and outage patterns, then obtain course-owner approval for a future profile. The experiment changes no pack, score weight, threshold or stored grade.

## Reproduction

From the backend directory, run the [calibration script](../../backend/scripts/e6_calibration.py) offline.

```sh
PYTHONPATH=. python3 scripts/e6_calibration.py --csv /tmp/e6-calibration.csv
diff -u ../docs/company-lab/calibration.csv /tmp/e6-calibration.csv
```

Each CSV row is one paired close. The suffixes `_live` and `_down` describe AI availability. Rates, indices, perspectives and scores use fractions. The column `score_points` is the live score minus the outage score multiplied by 100. Required minutes describe new invoices. Worked minutes include carried verification work and exclude migration and receipt recovery. Backlog counts unfinished invoices. Overtime uses USD cents. Each pair here has a positive invoice denominator. A no-invoice quarter requires a separate carry-forward check.
