# E4 · Order to cash

Start a new Quellis 0.9 competitive section with **Purchasing, inventory and order to cash**. Students open **Applications → Orders and invoices → Order to cash** to select Standard or Follow-up collections. Choose a closed round to investigate shipments, returns, invoices, overdue balances and actual payments. Company data provides a dated snapshot and CSVs. Older classes retain their existing rules.

## Class investigation

1. Explain why Round 1 has sales but no customer cash receipts. Reconcile gross invoice amounts to sales after credits. Compare goods shipped with the finished stock movement.
2. Find a partially shipped order. Search its order ID in the next round. Identify the original price and show how much eventually shipped or was cancelled.
3. Find an overdue invoice in Round 5. Locate its customer payment in Round 6. Explain the impact on sales, cash and receivables separately.
4. Use the [paired simulation results](sales-comparison.csv) to estimate the effect of fixing the ERP connection. Hold collections constant. Then hold the connection constant and change only collections. Which result would justify spending more on software? Which result would justify a change in working practices?

## Worked comparison

The example uses firm 1, cost leadership, Kingdee with invoice automation and no Finance overtime in Round 1. The team runs parallel processing and orders integration in Round 3. It switches in Round 4 and funds extra Finance support. Round 6 starts from the same Round 5 checkpoint for each trial. The working connection and follow-up branch continues through Round 7 in the exercise.

| Round 6 | Units shipped | Net sales | Cash collected | Overdue at close |
|---|---:|---:|---:|---:|
| Working, standard | 382.200 | $30,520,071.39 | $32,094,781.66 | $6,330,660.46 |
| Working, follow-up | 382.200 | $30,520,071.39 | $38,425,442.12 | $0 |
| Interrupted, standard | 380.000 | $30,101,120.08 | $32,094,781.66 | $6,330,660.46 |
| Interrupted, follow-up | 380.000 | $30,101,120.08 | $38,425,442.12 | $0 |

The additional $6,330,660.46 is accelerated cash. Standard collections would recover it one quarter later. Compare the value of earlier access to that cash with the $2,500 follow-up fee. Net sales differ by $418,951.31 between the two connection conditions because throughput and damage credits differ. These are controlled simulation results. They do not estimate a vendor's real-world performance.

## Model assumptions and limits

* The existing market supplies customer demand by segment. Split each segment into orders of up to ten units. Opening orders go first at their original price. Reserve available stock, pick within capacity and dispatch picked goods. Unshipped units wait one round and then expire. Remaining orders enter the next production plan separately from fresh demand.
* A live ERP owning the register with an automatic integration feed and a successful dispatch check can pick 520 units. Manual or interrupted processing picks 94% of work up to 380 units. The dispatch check uses the opening service window. Later receipt interruptions appear separately. Delivery damage is 0.2% connected and 1% manual. These are teaching parameters. Packing is implicit in dispatch. The model credits damaged goods at delivery and does not return them to saleable inventory.
* All orders use credit. Payment is due the next quarter. Under Standard, every fourth customer within a segment pays one quarter late. Follow-up collects all currently due balances for $2,500 each round with opening receivables. The policy persists. There are no defaults, partial collections, resalable returns or discretionary credit terms. Customer and supplier accounts remain separate. AP migration changes the ERP connection while customer documents retain their IDs and due dates.
* The existing score weights are unchanged. Actual shipments drive inventory issues and fill. Net sales, credit collections and collection expense flow through the existing financial statements. The original on-time KPI remains capability-based. This pilot needs classroom calibration before adoption.
* In the ten-table export use customer_orders, sales_invoices, collections and sales_results for the customer side. Existing invoices and payments refer to suppliers. Join a shipment to its invoice by shipment_id, then match invoice_id to collections. Repeated order IDs represent carried work. Count new demand only where origin equals period. Amounts are USD cents and quantities are thousandths. A missing payment can mean an invoice is still current. Check due_period before calling it overdue.
