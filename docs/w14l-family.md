# W14L · Does a system belong to the strategy's family?

This diagnostic isolates Salesforce CRM and Siemens MES. Earlier service and plant bundles also included knowledge management, collaboration or sensors. Each firm uses Kingdee ERP, the same connector, standard tiers, full licensing, 80% training and the same migration schedule. CRM owns orders, whereas MES leaves them in Kingdee. This creates different exposure to the R8 delay. The connected check removes integration disruptions for the focal firm after deployment. Six seats, four inherited quarters and ten scored rounds per scenario. The rival decision scripts are fixed, and the family rules apply to all competing firms.

## Existing rule

In competition.py, _option_strategy_fit divides the weighted sum of application family shares by the largest family weight for the firm's strategy. A pure customer product under customer and supplier intimacy gets 0.30 / 0.35. A pure operations product under cost leadership gets 0.45 / 0.45.

_combined_option_multiplier applies (0.80 + 0.40 × fit) × objective multiplier, bounded to 0.75–1.25 outside strategy transitions. Both chosen objectives give 1.12. Thus a product with zero fit still receives 0.896 before configuration and adoption. Under the existing formula MES under intimacy even receives 1.024. In strategic_alignment.py the additional gain requires a matching objective, family fit, adoption and working dependencies. Neither mismatch receives that gain here. A mismatch still has operating effects.

## What changes when membership is explicit?

| Diagnostic | CL + MES | CL + CRM | CI + CRM | CI + MES |
|---|---:|---:|---:|---:|
| Current W14J | 53.039 | 51.145 | 52.399 | 52.684 |
| Binary family fit | 53.040 | 51.104 | 52.459 | 52.517 |
| Binary with stronger mismatch penalty | 53.073 | 50.888 | 52.482 | 52.174 |
| Binary with reliable integration | 53.042 | 51.420 | 52.893 | 52.517 |

Binary sets fit to one or zero for pure customer and operations products under these two strategies. Mixed products retain their existing treatment. The penalty test independently replaces 0.80 with 0.50 for mismatches and bypasses the usual lower bound, producing 0.56 after objective fit. This tests sensitivity, without recommending a particular number. The reliable variant uses the normal binary coefficient.

Under binary fit, CI + CRM gains 0.628 over its ERP baseline. CL + MES gains 1.883. Penalizing the alternative can change which one wins, but cannot by itself increase the value of a good match. The reliable variant raises CI + CRM's lift to 1.062. The index also averages five rounds before deployment into ten scored rounds.

Keep ordinary operating capability distinct from eligibility for strategic gains. For a clean family test, declare which families qualify under each strategy, allow more than one primary family, and give a mismatch no additional strategic gain. Compare matched investments against their own ERP baselines as well as each other.

The [summary](w14l-summary.csv) includes company results, perspective points and deployment-period means. Reproduce the 1,440 focal closes from backend with `python3 -m scripts.w14l_family > ~/projects/MIS-Sim-W14L-rounds.csv`. Only replay workers override rules. No live scoring rule was changed.
