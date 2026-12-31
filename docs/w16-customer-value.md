# W16 · Customer relationships and lifetime value

New enterprise sections use customer_agreements_v1. The rule is pinned on creation. Saved W15 sections and the inherited four-quarter transaction history retain their original economics. The first student close can renew buyers from the inherited order book. Customer contribution tracking starts in round 1.

## What students can do

Choose a strategy and objectives. For a managed service program, select Customer and Supplier Intimacy as both strategy and objective, deploy Salesforce or HubSpot on the order register, deploy inventory and activate integration. The specialists need trained and licensed users, adoption, process redesign and delegated authority. Existing host dependencies and data delays apply. Other firms still make sales and can renew ordinary orders. Service assignments are automatic under the firm's rollout decisions.

After a close open **Workspace → Operating review → Customer value**. The same view appears in the deployed CRM. Expand a buyer to see the old and new order IDs, agreed units, pricing, cash received, contribution and estimated future value. Follow Account history to the buyer's records. The Customer contribution table is available for CSV download and in the full company export. Churn on the scorecard is the W15 estimate across the wider eligible order book. Renewed and lost agreements are discrete outcomes in a smaller cohort.

## The business rules

1. Every segment has a repeat market equal to the existing inertia fraction (25–30%) times the firm's prior share times current market units. Use only closed promise evidence. Wait for pending shipments. Favor customers with more orders, then stable customer ID. Reserve at most the prior quantity within the remaining pool, with a one-unit minimum. Customers outside that pool are spot buyers. They can exit without being reported as failed agreements.
2. CRM ranks cases by estimated future contribution exposed. Without a prior account estimate it uses the original exposed sales value. A negative-value case receives no specialist minutes. Existing staff time, case effort and decision rights bound recoveries. No service intervention can ship missing units.
3. A buyer's modeled nonrenewal risk is 2% plus the unresolved fraction times 0.25 plus the segment service weight applied to that same fraction. Compare this with a reproducible threshold based on segment, buyer number and period. Unshipped orders fail. Lost volume returns to competition once. Market clearing replaces the W15 aggregate release for this cohort. No extra demand is created. The standard segment market model still accounts for price preferences.
4. Renewals retain the original customer ID, receive a new order, and follow carried backlog ahead of new spot orders. New spot IDs use a distinct round-specific number range. The quarterly quote is locked, including carried quantities. Service-sensitive customers can buy priority carriage after a clean record or effective response. The fee depends on segment service preference and trained coverage, redesign and authority. It cannot raise the quote above the case price ceiling. The service is offered only when the fee covers the priority cost. Recovery concessions reach 2% of base price on the resolved fraction. Priority shortens modeled transit by two days. Stock limits still apply.
5. Recognize revenue only on shipments, net of damage credits. The ledger charges 1.5% of initial order value for onboarding or 2% of priority renewal value for service, plus $125 outside verification per specialist case. These are new teaching assumptions, charged on acceptance or case work even when sales are delayed. Ordinary renewals avoid onboarding. The charges appear once in operating overhead.
6. Customer contribution equals net invoices less issued cost of goods sold, flex costs and account costs. Materials and flex are allocated by shipment quantity to the cent. Flex costs with zero shipments stay at firm level. Fixed overhead, general payroll, depreciation, interest and tax stay in the company statements. Payments affect cash and receivables without creating new revenue.
7. Estimated lifetime value uses a four-round horizon. Divide realized contribution to date by the number of orders. Multiply by the sum of ((1 − risk) / 1.02) raised to powers 1 through 4. The 2% quarterly discount and 10% initial risk for an untested buyer are scenario assumptions. Lost and closed accounts have zero future value. This estimate is conditional on continued eligibility for repeat business. Capacity and future changes in market size are not forecast. It is never posted to the ledger or awarded as points.

## Calibration and cost reconciliation

[108 matched firm runs](w16-rounds.csv) and [48 sensitivity runs](w16-sensitivity.csv) each span ten scored rounds. These are deterministic comparisons with six seeded positions and common rival plans. They are not independent samples of a real market. In the standard run the specialist and registers activate in R5 and integration is delayed in R8. FCLI weights and the cumulative ten-round average remain unchanged.

| Strategy | CRM index | MES index | Matched advantage | Matched wins | Mean advantage R5–10 |
|---|---:|---:|---:|---:|---:|
| Cost Leadership | 48.441 | 52.291 | 3.851 | 6/6 | 6.374 |
| Customer and Supplier Intimacy | 53.237 | 49.850 | 3.387 | 6/6 | 5.691 |

The matched strategies finish 0.946 points apart. Differences use unrounded values. Both mean gaps exceed three points. Individual gaps range from 1.338 to 6.191 under intimacy and 2.374 to 5.203 under cost leadership. CRM earned more than MES in five of six intimacy positions. Northstar's net income was $0.506M lower despite a better balanced score.

| Customer Intimacy measure | CRM | MES |
|---|---:|---:|
| R5–10 renewals per firm | 66.5 | 53.0 |
| R5–10 lost agreements | 3.5 | 9.5 |
| R5–10 repeat units booked | 309.69 | 257.19 |
| R5–10 net sales | $126.997M | $118.033M |
| R5–10 account expenses | $1.653M | $1.394M |
| R5–10 contribution | $46.533M | $43.943M |
| R5–10 mean operating margin | 12.19% | 10.48% |
| R5–10 order fill | 93.08% | 95.19% |
| Ten-round net income | $11.384M | $9.080M |

During active rounds incremental sales of $8.964M yield $2.590M of incremental contribution after materials, flex and account costs. The ten-round profit advantage rises from $1.012M in W15 to $2.304M. Both stacks earn less in absolute terms than in W15 ($12.857M and $11.845M respectively). Both the cost base and customer mix changed. Stronger alignment does not eliminate supply constraints. The new difference cannot be attributed entirely to the CRM service fee.

Under intimacy, removing redesign and delegated authority drops the CRM index to 50.775. Training only 10% drops it to 50.789. Failed integration throughout R5–10 yields 48.309, below ERP and connector alone at 49.622. With priority fees, express transport and associated support costs removed together, the CRM index is 53.037 and profit is $10.987M. Thus the paid service package accounts for about 0.20 points and $0.398M of net income under this schedule.

The available-connector control yields 53.977 for CRM. A single delay moved across R5–10 yields 52.899 to 53.810. Against the 49.850 native MES comparison that gives a 3.049 to 3.960 point lead. The R8 control reproduces the baseline. Only the focal connector schedule changed. Further testing with alternative demand and competition scenarios is warranted before high-stakes grading.

## Verification

From backend, run these in the project's Python environment. CSV money columns ending in _M are USD millions. Company exports use cents and thousandths. The review script reports the same predeclared W15 teaching gates.

```sh
python -m scripts.w16_customers > /tmp/w16-rounds.csv
python -m scripts.w15_review /tmp/w16-rounds.csv
python -m scripts.w16_sensitivity > /tmp/w16-sensitivity.csv
pytest -q tests/test_customer_value.py tests/test_process_rules.py
```

The Workspace journey also requires Playwright Chromium and WORKSPACE_DIST pointing at a frontend build. Reconciliation checks cover firm isolation, saved state, market shares, order and invoice identity, cash, expense allocation, agreement terms, contribution and the cumulative score.
