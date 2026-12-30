# W14G · Seven-layer weighting audit

The main difference is operating margin. Keep the scorecard weights unchanged while testing the operating assumptions.

Under customer and supplier intimacy, the manufacturing package beats the service package by 1.257 points. Operating margin alone accounts for 1.237 points of that net gap. The other 20 measures largely offset one another. This is a score breakdown. Multiple decisions affect margin.

| Layer | What the enterprise case does | Assessment |
|---|---|---|
| Strategy | The combined multiplier for Siemens MES is 1.250 under cost leadership and 1.024 under intimacy. Salesforce receives 0.996 and 1.250 respectively. | Both specializations reach the same cap when aligned. |
| Objectives | Both matched objectives have perfect fit and multiply all eligible offers by 1.12 before the cap. | A shared multiplier gives no extra priority to a particular application within an aligned firm. |
| Stakeholders | Execution and quality comprise 39.3% of Operations preferences. Cases and customer records comprise 36.7% of Service preferences. R6–10 adoption averages 61.3% in Operations on the cost path and 46.2% in Service on the intimacy path. | Similar stated priorities translate into different usage. These departments also have different portfolios. |
| Applications | Execution and quality improve yield and perceived quality. Execution at 0.15 removes all yield drift. CRM recovers a fraction of failed service based on case handling (50%), customer records (30%) and portal (20%). | Plant benefits apply across production. Recovery applies only to service shortfalls. Test the abrupt yield recovery first. |
| Market | Starting segment sizes imply average preference weights of 19.5% price, 18.7% quality and 14.2% service. Perfect service maps to 0.42 before segment adjustments, below all four service ideals (0.55–0.95). | Review how service translates into demand and price. Other channels include segment affinity. Starting weights are descriptive. |
| KPI | Margin can earn 8.75 points, cost per kWh 7.50 and yield 4.50. NPS can earn 6.25 and churn 3.75. Equalizing all KPI weights within each perspective on the same results increases the plant advantage under intimacy from 1.257 to 1.739. | Equal weights would make this comparison worse. |
| FCLI | Each perspective receives 25%. Under intimacy the plant leads by 1.736 financial and 0.346 internal points. Service leads by 0.376 customer and 0.449 learning points. | Totals reconcile. The strongest difference enters through financial results. |

## Checks

Using the [W14F](w14f-score-trace.md) six firms and ten scored rounds, compare each investment with the same intimacy ERP and integration baseline. Manufacturing adds 1.582 points. Service adds 0.325, including +0.456 learning, +0.094 customer, −0.219 financial and −0.006 internal. With reliable integration service adds 0.758 and its financial contribution is almost flat against baseline (−0.004).

As a separate sensitivity check, 12 isolated plant replays zeroed only the focal firm's execution and quality inputs to the segment presence calculation. Capabilities still affected quality and costs. Mean scores rose from 53.498 to 53.579 under intimacy and from 53.101 to 53.332 under cost leadership. The extra reach granted to manufacturing does not explain its advantage in these runs.

Sources include the enterprise runtime pack, competition.py, operating_value.py and market_evidence.py in backend/app/transformation, and W14F round records. Equal weighting divides each measure's earned points by its existing within-perspective weight and then by the number of measures in that perspective. The results cover one event schedule. No simulation settings changed.
