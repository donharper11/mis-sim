# W14E · An integrated ERP benchmark

## Starting hypothesis

Ampfield Energy needs to improve yield and conversion cost under cost leadership. Its operations group gives production execution and statistical quality control the largest capability weights. Give it one ERP for orders, inventory, receivables and supplier invoices. Add production execution, measurement and sensors. Compare with the same firm, starting books and rival decisions under a customer and supplier intimacy strategy. Repeat with a stack designed around customer service, then repeat in every company seat. An ideal stack is a hypothesis to test. The simulation does not award points for selecting a particular bundle.

| Strategy and aligned objective | Candidate additions to ERP and integration | Intended operational test |
|---|---|---|
| Cost leadership and operational excellence | Siemens Opcenter and edge sensors | Operations adoption, yield, unit cost, uptime |
| Differentiation and innovation | Siemens Opcenter and Salesforce | Manufacturing quality, service recovery and margin |
| Customer and supplier intimacy | Salesforce, knowledge management and collaboration | Customer records, case handling, adoption and recovery |
| Focus and customer and supplier intimacy | HubSpot and supply chain suite | Industrial customer support, supplier fill and transport reliability |

The focus candidate emphasizes industrial accounts through the choice of systems. The experiment does not change the firm's inherited segment terms. The intimacy candidate tests the customer side of that strategy. These are feasible designs, not a search over every configuration.

## What changed

New enterprise sections use erp_sharing_v1. Existing sections and previously closed periods retain their rules, and the grade comparison group identifies the version. No score weights or price rules changed. Managed ERP includes vendor hosting. A custom ERP must use the same host for two registers to count as a shared installation.

* Inventory and supplier invoices in one ERP share receipts directly in automatic mode. Finance can still choose a file. Native matching uses realized inventory tracking capability for the shared data. Mismatched quantities, supplier errors, review policies and adoption still matter.
* Inventory and orders in one ERP share dispatch data directly. A separate order application or separate inventory application requires an active integration service for automated exchange. Excel orders retain manual dispatch. Receipt mode and order dispatch are independent.
* ERP service, host and stock database outages still interrupt shared work. Integration failures apply to connector traffic. Retries synchronize existing receipt copies. Rollback changes routing at the same close. Reporting products outside the ERP still use files or integration.
* Students see these paths under System implementation and Receipt delivery. Shared receipts are recorded as native in company history. The connector service can still affect other model capabilities such as closing the books. This change only addresses the two data exchanges described above. It does not implement every possible ERP interface.

## Repeatable plan

Use the four inherited quarters from the W14D market rules and the six seeded companies. Rotate the focal decision through every firm. Other teams follow the mixed W14D field with their reference rollouts. Every matched pair shares rivals' decisions, initial state and disruption schedule. Rivals' outcomes respond to the market. Run 10 scored quarters.

1. Choose the strategy and objective. Buy managed Kingdee with 100% automation. All purchases use standard tier, full licensing, 80% role training and phased cutover.
2. Buy the selected specialist products, if any.
3. Begin a supplier invoice comparison. Buy the integration platform with its integration add-on at 100% except in the standalone ERP case.
4. Transfer supplier invoices and activate the connector if purchased.
5. Map and test orders, inventory and receivables. ERP owns all three unless CRM takes orders or SCM takes inventory.
6. Deploy these registers together and activate the remaining specialist services. Continue operations through round 10.

The legacy control makes no purchases. The core control adds a connector to the integrated ERP. CRM, SCM and MES controls add one specialist product to core. The four candidate designs use the same core. Thus the ERP-only comparison includes the connector cost when comparing with specialist packages. The core comparison isolates that extra purchase. Spending differs across designs. Within each design the summary validates identical technology commands across strategies and objectives.

## Matched ten-round indices

| Deployment | Cost | Differentiation | Intimacy | Focus |
|---|---:|---:|---:|---:|
| Inherited systems | 44.87 | 44.90 | 45.00 | 45.03 |
| ERP alone | 50.99 | 51.92 | 51.75 | 51.98 |
| ERP with connector | 51.26 | 51.98 | 51.92 | 52.07 |
| Plant | 53.10 | 53.42 | 53.50 | 53.64 |
| Service | 51.56 | 52.29 | 52.24 | 52.42 |
| Quality | 53.10 | 53.48 | 53.56 | 53.70 |
| Industrial | 50.88 | 51.05 | 51.30 | 51.24 |

Across the 24 aligned seat and strategy pairs, ERP alone rose from 47.52 under the previous rules to 51.66 with sharing. The legacy control was unchanged. ERP-only automated dispatch rose from zero to five quarters after the round 6 deployment on this incident schedule. Average cumulative ERP-only net income rose from $6.07M to $9.50M. Buying the connector alongside that ERP raised the average index by 0.15 and lowered ten-round net income by $0.33M.

### Does strategy matter?

During rounds 6–10 the same plant stack delivered an effective production execution capability of 38.56% under aligned cost leadership versus 30.84% under aligned intimacy. The service stack delivered effective case management of 31.85% under aligned intimacy versus 24.63% under aligned cost leadership. These are modeled capability strengths, not percentages of transactions. Under the intimacy strategy alone, replacing the intimacy objective with operational excellence lowered service-stack case management from 31.85% to 27.16% and the final index from 52.24 to 51.70.

Relative to the same strategy's ERP plus connector, the plant investment gained 1.84 points under cost leadership and 1.58 under intimacy. The service investment gained 0.30 under cost and 0.32 under intimacy. Raw scores also reflect market positioning. Compare the incremental gains to isolate investment value.

### What remains unresolved

The plant stack beat the service stack in all 24 aligned comparisons. MES alone with the connector also beat standalone ERP in all 24. Its higher production yield and lower unit costs coincided with weaker on-time performance. The service stack improved estimated customer experience but averaged $8.33M net income against $9.50M for ERP alone. Review production economics and the commercial consequences of service quality before tuning coefficients. A single mixed field, one vendor, fixed training levels and one outage schedule cannot establish a universally best stack. The role of the connector for production equipment needs separate assessment.

## Reproduction

Run from backend with the same pack.

```sh
python3 -m scripts.w14e_stacks previous > previous.csv
python3 -m scripts.w14e_stacks > native.csv
python3 -m scripts.w14e_summary previous.csv native.csv > summary.csv
python3 -m pytest -q tests/test_erp_routes.py
```

The [summary](w14e-summary.csv) covers 276 ten-round focal replays per version. Each version includes 10 designs × 4 strategies × 6 companies plus 3 designs × 2 crossed objective choices × 6 companies. The crossed objective cases keep strategy constant while changing its objective. Every cumulative score is checked against the running mean. Company columns are final indices. Wins count improvements over the named reference within the same strategy, objective and firm. Net income and ending IT budget are in millions of USD. Connected counts successful automated dispatch quarters. Late measures average rounds 6–10. The previous model is retained for reproducibility.
