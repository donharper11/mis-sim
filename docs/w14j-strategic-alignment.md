# W14J · Strategic use of deployed applications

New enterprise sections carry strategic_alignment_v1 in their settings, checkpoint and grade comparison group. Existing sections keep their original rules. The four inherited quarters use the previous rules. Scoring weights are unchanged.

## How the rule works

1. Start with the ordinary capability offer, including configuration, data quality, rollout and existing strategy fit. Business unit preferences and adoption determine how much is used.
2. For each selected objective multiply the application's objective weight by the strategy's fit to that same objective. Normalize application weights against 0.14, the specialist weight for Salesforce and Siemens MES. Cap them there because some catalogue entries have a weight of 1.0. Use only the strongest match and multiply by application family fit.
3. Multiply the supplying application's own adopted offer by this rate. Add the result to ordinary capability, capped at 100% effective use. A perfect match can at most double ordinary use. Hires and unrelated capabilities cannot earn a second gain. Strategy and objective transitions suspend the extra gain. Missing matches retain ordinary W14H treatment.
4. Use opening availability on the relevant route. CRM relies on the dispatch connection, production on inventory, and external reporting on current data and integration. A dispatch interruption can suspend CRM's strategic use while a plant operating on available local inventory continues. Ordinary operational consequences of failures still apply.
5. If the same application supports both a customer record and a sales pipeline, the smaller of their strategically used fractions estimates the share of accounts eligible for follow-up. The firm can secure part of the unused service premium under its strategy. Multiply that headroom by coverage, prior service evidence and the proportion of new orders shipped and kept over the previous two quarters. Price limits and market response still apply. This models negotiation, not individual customer histories.

The normalization and pricing response are simulation assumptions. The same rule applies to all competing teams. No product receives points for being purchased or matched. Dashboard → View score evidence → Strategy and application fit shows effective capability before and after the incremental gain, or a reason for its absence. Operating margin shows estimated follow-up coverage and the price component.

## Matched results

Each cell is a mean cumulative index across six companies and ten scored rounds. The [summary](w14j-summary.csv) includes each firm's results and net income. Decisions of rivals stay fixed while their outcomes can change.

| Investment | W14H cost | W14J cost | W14H intimacy | W14J intimacy |
|---|---:|---:|---:|---:|
| ERP and integration | 51.115 | 51.147 | 51.830 | 51.824 |
| Add manufacturing | 52.264 | 53.070 | 52.679 | 52.693 |
| Add CRM, collaboration and knowledge management | 51.471 | 51.517 | 52.352 | 52.754 |

Within cost leadership, manufacturing wins all six seats and leads by 1.553. Within intimacy, the CRM package wins three seats and leads by only 0.061. With reliable integration it wins four and leads by 0.483. Under intimacy, CRM alone scores 52.400. The result applies to the package and this schedule.

Subtract each strategy's own ERP baseline before comparing the same investment across strategies. Manufacturing gains 1.923 under cost leadership and 0.869 under intimacy. CRM and supporting tools gain 0.930 under intimacy and 0.370 under cost leadership. The resulting alignment differences rise from 0.300 to 1.053 for manufacturing and from 0.166 to 0.560 for service.

Post-launch NPS under intimacy averages 33.31 with service versus 23.23 with manufacturing. The service package earns $10.46M over ten rounds compared with its $9.78M ERP baseline and $11.85M with manufacturing. The R8 delay matters. With reliable integration service earns $11.05M. The customer path still has a narrow overall advantage under intimacy and lower earnings than the plant path. A separate exploratory demand increase reduced fulfillment and was discarded. These runs support a pilot. They do not establish balance across different markets or event schedules.

## Reproduction

Run from backend. Each trace includes 540 focal closes, with the income statement exports and weighted score components reconciled.

```sh
python3 -m scripts.w14f_trace --strategic-alignment > ~/projects/MIS-Sim-W14J-rounds.csv
python3 -m scripts.w14f_trace --operating-returns > /tmp/w14h-control.csv
python3 -m pytest -q tests/test_strategic_alignment.py
```
