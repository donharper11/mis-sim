# W14M · Which systems support our strategy?

New enterprise sections use family_priorities_v1. Previously started sections and their inherited history keep their original rules. The comparison group and saved state identify the rule set.

The engine reads the firm's strategy, looks up each product's family and assigns a role. Family membership comes from the product. Tiers, features, data quality, adoption and outages still determine what the business can accomplish.

| Family | Cost leadership | Customer and supplier intimacy | Differentiation | Focus |
|---|---|---|---|---|
| Hosting, ERP, integration and data infrastructure | Shared | Shared | Shared | Shared |
| CRM | Mismatch | Primary | Primary | Primary |
| Manufacturing and plant monitoring | Primary | Mismatch | Supporting | Supporting |
| Supply chain and supplier exchange | Primary | Primary | Supporting | Primary |
| Analytics | Supporting | Primary | Primary | Primary |
| Quality | Supporting | Supporting | Primary | Supporting |
| Automation | Primary | Supporting | Supporting | Supporting |
| Knowledge and collaboration | Supporting | Primary | Primary | Supporting |
| Human resources | Supporting | Supporting | Supporting | Supporting |

These are course design assumptions. Only the CRM and manufacturing conflicts receive the penalty. See backend/app/transformation/family_priorities.py for product membership.

* Shared and supporting families get a 1.00× offer and no extra strategic gain.
* Primary families get 1.20 times the objective multiplier, capped at 1.25. Additional strategic use after adoption requires a matching application objective and functioning dependencies under W14J.
* A mismatch gets 0.50 times the objective multiplier and no extra strategic gain. With the tested objective multiplier of 1.12 this gives 0.56×. During a strategy transition the offer multiplier stays at 1.00 and strategic gain is suspended.

These multipliers apply to capabilities. All teams still use the same FCLI scales and weights. Dashboard → View score evidence → Strategy and application fit lists the role and offer multiplier for deployed systems.

## Test results

Six firms, four inherited quarters, ten scored rounds and ten scenarios give 600 focal closes. Each investment uses the same Kingdee and integration baseline, full licensing, standard tiers and 80% training. Specialists go live in R6. CRM owns customer orders and relies on a connector for inventory. Manufacturing leaves orders and inventory in Kingdee. The seeded R8 delay therefore affects CRM differently.

| Addition to baseline | Cost leadership | Customer and supplier intimacy |
|---|---:|---:|
| None | 50.862 | 51.597 |
| Salesforce CRM | 50.478 | 52.289 |
| Siemens MES | 52.772 | 51.926 |
| CRM, knowledge and collaboration | 50.821 | 52.720 |
| MES and sensors | 52.806 | 51.899 |

MES leads CRM by 2.294 under cost leadership. CRM leads MES by 0.364 under intimacy. Each wins all six comparisons under its priority strategy, though Cellmark's intimacy difference is only 0.007. With the larger packages, the two aligned averages differ by 0.086. These results cover one market schedule and do not validate the other strategies.

The application test uses vendor hosting. A separate test runs the same custom ERP inventory workload on cloud under each strategy at two security levels. At each level, both strategies obtain identical monitoring, redundancy and uptime. A forced cloud outage lowers uptime. The simulator allows direct team-selected hosting for custom ERP and relational databases. Salesforce and Siemens MES do not have a direct host selector.

[Company-level results and weighted contributions](w14m-summary.csv) include net income and changes against the same strategy's baseline. From backend, run the following commands.

```sh
python3 -m scripts.w14m_priorities > ~/projects/MIS-Sim-W14M-rounds.csv
python3 -m pytest -q tests/test_family_priorities.py
```
