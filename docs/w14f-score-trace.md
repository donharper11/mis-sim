# W14F · Where the performance gap enters the reports

## What the teams achieved

The plant investment with cost leadership averaged 53.101 points. The service investment with customer and supplier intimacy averaged 52.240. Each firm faced the same five rival decision scripts in its paired runs. Market outcomes could respond. Each index averages ten quarterly scores, excluding the four inherited quarters. The six firms receive equal weight here. These are matched simulations under one event schedule.

| Firm | Plant and cost leadership | Service and intimacy | Service and intimacy with reliable connection |
|---|---:|---:|---:|
| Ampfield Energy | 53.232 | 54.356 | 54.681 |
| Cellmark Power | 52.786 | 50.863 | 51.319 |
| Northstar Cell Works | 53.976 | 51.980 | 52.458 |
| Kestrel Batteries | 53.513 | 52.626 | 53.011 |
| Helio Storage | 54.259 | 52.079 | 52.582 |
| Brimstone Cells | 50.840 | 51.538 | 51.992 |

The earlier 24 comparisons held strategy fixed within each pair. Here both strategy and technology vary. The customer path wins two seats. Even with a reliable connection the same four firms do better on the cost path.

## From transactions to index points

Each perspective contributes up to 25 points. The [21-measure table](w14f-summary.csv) reports weighted contributions and operating values. Compute points within each quarter before averaging because the scoring scales have limits. Group and total rows are subtotals. Positive gaps favor the plant.

| Perspective | Plant | Service | Gap | Main contributions to the gap |
|---|---:|---:|---:|---|
| Financial | 18.454 | 16.998 | +1.456 | Operating margin +0.722, cost per kWh +0.423, revenue growth +0.311 |
| Customer | 12.504 | 13.108 | −0.604 | Share +0.367 offsets part of the advantages in NPS, delivery, fill and churn |
| Internal process | 12.202 | 11.773 | +0.429 | Yield +0.642, forecast accuracy −0.239, supplier fill −0.223 |
| Learning and growth | 9.941 | 10.361 | −0.421 | Trained use −0.243 |
| Cumulative index | 53.101 | 52.240 | +0.860 | Totals use full precision |

* Both start with Kingdee ERP and integration, standard tiers and 80% training. Teams order specialist systems in R2, transfer payables in R4, test in R5 and go live in R6. R1–5 account for 0.168 points of the final difference and R6–10 for 0.692.
* Siemens Opcenter and sensors improve production. During R6–10 the mean effective execution and quality capabilities are each 0.386. The yield model adds 2.47 percentage points to 88%. Once execution reaches 0.15 the entire accumulated drift also disappears. The other path loses an average 2.10 percentage points to drift. That alone accounts for 0.295 of the 0.642 direct yield points over ten rounds. This is arithmetic on the yield scale, excluding indirect effects. Yield is modeled. It determines materials per unit, which also affects cost and margin.
* With Salesforce, knowledge management and collaboration, service recovery adds 8.12 percentage points to 72.82% reliability. During R6–10, on-time delivery reaches 80.78% versus 72.11%, NPS 30.56 versus 20.81 and churn 5.96% versus 6.63%. NPS and churn are estimates. The market uses recent fulfillment and service experience in pricing and segment preference. It does not turn the reported churn percentage into individual repeat orders.
* The service path attracts more industrial demand, 40.55 versus 31.38 MWh per quarter after launch. Lower demand from volume and premium buyers outweighs that gain. The service price factor averages 1.060 versus 1.034. Shipments average 212.18 versus 240.64 MWh, cost per kWh $66.83 versus $63.05, and operating margin 10.30% versus 13.53%. These measures share underlying transactions.
* Over ten scored rounds the plant and service paths respectively earn $183.80M and $171.80M revenue, incur $1.47M and $2.12M IT operating costs and earn $12.09M and $8.50M net income per firm. Net income is a financial outcome. The index scores operating margin, revenue growth and unit cost.

## Which decision mattered?

| Investment | Cost leadership | Customer and supplier intimacy |
|---|---:|---:|
| ERP and integration | 51.264 | 51.916 |
| Add plant systems | 53.101 | 53.498 |
| Add service systems | 51.565 | 52.240 |

The aligned investments add 1.837 and 0.325 points to their own baselines. The larger concern is that even under intimacy, the plant beats the service package by 1.257. Under intimacy, service investment reduces net income from $9.32M to $8.50M. CRM alone scores 51.762. Under cost leadership, MES alone scores 53.069.

Salesforce owns orders while Kingdee owns inventory. The plant path runs both inside Kingdee. All six service runs experience a delayed connection in R8. Removing connector disruptions for the focal firm from R6 onward changes only that scheduled interruption. The service index rises by 0.434 and net income reaches $8.97M. This includes subsequent effects. The observed R8 score difference contributes 0.390 to the original gap. Those two figures overlap.

Before changing weights, vary the timing of connection problems, test gradual yield deterioration and recovery around 0.15, and trace repeat business against service quality and price. Compare both choices under both strategies, including margins and payback. Comparable chances to succeed should allow different firms to win.

## Report checks and reproduction

Dashboard → View score evidence → Cumulative performance index shows the latest points, average points and movement since the previous close. Open individual measures below for sources and calculations. Match the operating margin to the Company data income statement using operating profit and revenue. Use the market evidence under operating margin to inspect pricing. The alternative strategy runs here are instructor diagnostics. Students see their own history.

Previously the operations loop reused the last firm's contribution map for all firms. Each firm now uses its own map. The application ledger estimates direct value using configured shadow values. It cannot establish realized profit or the total contribution of an application to the index. Stored historical estimates have not been rewritten. Of 540 focal closes, 75 yield attributions changed. All exported KPI values, points, scores and income statement figures matched the pre-fix replay.

Run from backend with `python3 -m scripts.w14f_trace > ~/projects/MIS-Sim-W14F-rounds.csv`. The nine scenarios cover six firms and ten scored closes each. The script audits each close, checks the score and operating profit bridges, reconstructs yield, verifies cumulative scores and compares all 54 final income statement CSVs to the records including opening history. The browser journey separately checks the ten-round index against the dashboard and grade, the 21 rows and phone width. This does not certify every Workspace report.
