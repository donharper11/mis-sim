# Why did our score change?

In a Quellis productivity pilot, finish one quarter. On the Dashboard under Balanced Scorecard or in Reports under Score, choose **View score evidence**. Pick a perspective and open a measure. The values describe your firm's latest closed quarter. If a submitted plan is still open, its effects belong to a future close.

## Exercise for Finance

1. Open Internal process → AP match rate. Write down the correct first passes and the number of new invoices. Find a successful match and a referral in Invoice operations. Explain why both count toward the denominator. A reprocessed invoice does not earn a second attempt.
2. Compare the same quarter in Company history. Use the invoice rows and work summary to check the match rate, minutes used, unfinished work and overtime expense. An empty invoice quarter retains the prior rate, initially 70%. Identify the zero denominator before explaining a trend.
3. Locate 60% and 97% on the scoring scale. The first earns zero credit and the second earns full credit. This measure can contribute at most three points out of 100. Predict what will happen to the score if the next quarter improves from 45% to 59%.
4. In the [paired exercise](calibration.md), compare Ampfield and Northstar in the six-firm market. Switch to the one-firm market and find the overtime expense. Explain why a profit gain can coexist with an unchanged Financial score. Recommend one change and record your forecast before closing the next quarter.

## How decisions reach the score

The competitive engine combines alignment between strategy and objectives with the fit of live investments. Option levels and add-ons contribute capabilities. Tier, redesign, rights, programmes and data quality affect how much the firm can use. The business units' preferences, scope and actual adoption weight those capabilities. Support, training and change load affect adoption. Multiple offers generally use the strongest source, with a special aggregation rule for supplier collaboration. Some derived effects also enter directly. See the offer and adoption calculations in [competition.py](../../backend/app/transformation/competition.py).

Technical dependencies vary by process. AP posting authority, host and integration availability can reroute or delay evidence. Scoring every purchase as an improvement would miss these failures. Stakeholder preferences enter through fit and adoption. A student answering a stakeholder question does not by itself create a sale or award points. The final scorer uses the same four 25% weights for every strategy.

| Perspective | Evidence entering the 21 measures |
| --- | --- |
| Financial | Net sales against opening revenue, operating profit as a share of sales, plant and material cost per kWh shipped. One-time change expense appears below operating profit. |
| Customer | Market demand won against opening share and shipments against orders due. Delivery timeliness, churn and NPS are estimates. |
| Internal process | Invoice matches, supplier receipts and finished stock turns use operating records. Yield, time to close, forecast accuracy, uptime and inventory accuracy are modeled. |
| Learning and growth | Training coverage, turnover, trust, data quality and change health use training decisions, unit state, error rates and assumptions. Training can include purchases awaiting go-live. |

The [independent check](../../backend/app/transformation/score_evidence.py) begins with closed documents, accounting entries, operational totals, effective capabilities and business unit state. It checks raw values, indices, perspectives and firm totals. It does not re-simulate the entire market or infer a unique causal contribution for each investment. Models can be internally consistent and still need calibration. In particular, a stock count does not directly set the inventory accuracy score, and the delivery score does not count dated shipments.

## Release recommendation

Keep the feature in the opt-in v7 pilot. The [calibration](calibration.md) and [replay](replay.md) support a classroom trial. Preserve current grades. Test a 50% AP floor separately across more class sizes and policies. Consider measured inventory accuracy and delivery timeliness only with agreed denominators, due dates and removal of overlapping estimates. Do not add a second direct reward for hours saved.

The browser exercise uses synthetic paired cases. The live student screen shows only the team's actual result. From backend run `PYTHONPATH=. python3 scripts/e6_calibration.py --preview /tmp/pairs.json`. From frontend run `node tests/score-evidence-proof.mjs /tmp/pairs.json /tmp/score-lab.html` with Chromium installed for Playwright. The proof exercises all 21 rows, touch and keyboard controls, unavailable results and horizontal fit. A mobile-sized WebKit check also opened the invoice calculation. These checks do not cover physical phones or a full screen-reader audit.

Before wider rollout, test the scheduled write guard, restart and concurrent closes against the production database configuration on staging. Local SQLite replay covers quarterly closes. Monthly accounting, managed BI publication and production concurrency remain outside this evidence. No score recalibration or production deployment is included.
