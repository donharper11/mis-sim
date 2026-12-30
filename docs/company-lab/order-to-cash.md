# E4 · Order to cash

Start a new Quellis 0.9 competitive section with **Purchasing, inventory and order to cash**. Students open **Decisions → Operations → Order to cash** to select Standard or Follow-up collections. In Workspace, choose a closed round to investigate shipments, returns, invoices, overdue balances and actual payments. Company data provides a dated snapshot and CSVs. Older classes retain their existing rules.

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

## V9 · Commercial terms

**Customer prices.** Starting with the invoice controls profile, every new customer order uses its own market segment's quote, rounded to cents at order entry. A partially shipped order keeps that unit price when the rest ships next quarter. The price for a new order from the same customer can change. The firm-wide price remains the demand-weighted average quote. Multiplying it by units shipped can give the wrong revenue when fulfillment differs across segments, a prior order ships or a customer receives a damage credit. Earlier profiles retain the average price on new orders.

To verify one shipment, find its sales order and multiply price_cents by shipped_milli, divide by 1,000 and round half up to whole cents. Apply the same calculation separately to returned_milli. Subtract the credit from the gross invoice and trace the net amount through the collections table. The company history export replays each quarter using the original quotes and checks the sales journals against the resulting invoices and collections.

**Supplier payments.** In v9 a firm's payment standing starts at 0.25. Each quarter, suppliers use the previous close's cash paid divided by the sum of cash paid and overdue principal. If nothing fell due the opening assumption of 0.25 applies. This signal measures how much of the amount due was paid by close. A late balance that gets paid in full next quarter counts toward that quarter's payments. The model uses one payment history for the firm, with different suppliers placing different weights on it. The signal affects purchasing terms and competition for scarce materials. Buying software earns no direct payment credit.

Use paid_cents and late_cents in round_results to calculate the next quarter's signal. The denominator includes earlier arrears plus installments falling due during the quarter. The first installment is half the prior quarter's receipt value rounded down per receipt. The second installment covers the remainder from two quarters ago. Verification delays do not postpone these obligations. For example, if $10 remains unpaid and new installments of $51 and $100 fall due, paying $140 gives payment standing of 140 / 161, or 86.96%, for the following quarter. Both student teams and instructors can revisit the original receipts and payments to explain the result.
