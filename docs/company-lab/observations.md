# V8 delivery timing and inventory evidence

These two measures replay the firm's closed operating records through the selected quarter. The underlying invoice documents retain version 7. [The observer](../../backend/app/transformation/observations.py) returns the measure, numerator, denominator, status and supporting records. Both quantities in a fraction use whole model units with up to three decimals. The engine does the arithmetic in thousandths.

## Inventory accuracy before correction

Compare two raw material balances. One starts from the opening warehouse record and adds the warehouse entries. The other starts at zero at launch and rolls forward the quantities on signed receipts. Both deduct the same material issues. The second balance is a reconstruction from documents. It cannot establish theft, spoilage or a physical discrepancy absent from those records.

* **Exposure** is the larger of the two balances available before issues. This keeps a busy quarter measurable even if production consumes all physical stock.
* **Error** is the absolute difference between the two closing balances before any count adjustment.
* **Accuracy** is (exposure − error) / exposure. With zero exposure, retain the last rate, initially 98.5%. The zero denominator and carry appear in the evidence. The scale runs from 97% to 100%.

For example, the warehouse records 100 units. Finance signs for 98 and production uses 98. The record shows two units left while the reconstructed balance is zero. The score input is 98/100. A paid count corrects the warehouse by −2 units for future planning. It cannot erase the discrepancy from this quarter's evidence. Without that count the difference follows the opening record into the next quarter.

The measure covers one aggregate raw material pool. A large receipt volume can dilute an old error. Users should inspect the absolute difference alongside the rate. The independent reconciliation reports evidence and never adjusts a journal or edits a warehouse record.

## Delivery timing

Dates are simulated calendar dates. Actual quantities come from the [order and shipment process](../../backend/app/transformation/fulfillment.py). The following assumptions supply timing within a quarterly engine.

1. Schedule new orders in their existing sequence, at equal interval midpoints across the quarter excluding the final four days. Each promise is **14 calendar days after acceptance**. A carried order keeps its original date and promise.
2. For shipped quantities, dispatch two days after intake with a working ERP feed or four days with manual processing. For carried orders start processing at the new quarter's opening. An interruption uses the actual route recorded for dispatch.
3. Add a deterministic 4–13 day transit time. The lane offset is the sum of the segment's character codes, seven times the customer lot and three times the dispatch quarter, modulo ten. This produces the same lane for equivalent lots across firms. It is a classroom assumption, with no real carrier data. The arrival date stays blank until observed by the quarter close.
4. Each shipment enters the denominator once, in the quarter containing the later of its dispatch and promise dates. Units arriving on or before the promise earn credit. An elapsed promise with no arrival is late. A later confirmation can appear in another quarter, with zero additional eligible units. A shipment whose promise falls next quarter waits for that close even if already delivered.
5. Divide on-time units by eligible units. The scale runs from 0% to 95%. With no eligible shipments and overdue open or cancelled demand, award zero. Otherwise an empty denominator retains the last rate, initially 82%. The status distinguishes the two rules.

For a partial shipment, every dispatched portion gets its own shipment ID and the same original promise. Pending and cancelled balances remain visible. Fill measures the quantity shipped against orders due. Timeliness assesses the dispatches themselves. Damaged returns affect credits separately. Across snapshots, sum **Eligible units** and **On-time units** for this calculation. A shipment can appear twice while its arrival is pending.

## Capacity and calibration

The [earlier review](stock-sales-review.md) found that same-quarter dispatch shared much of its behavior with fill. This pilot adds explicit simulated dates. It does not remove capacity constraints. Manual picking handles up to 94% of work capped at 380 units and the working feed caps picking at 520. Stock availability can bind first. Older orders take priority. Customers who wait a full quarter generally miss a 14-day promise.

The following sensitivity check applies the observer to the prior v7 operating stream from revision `2ada6c0`. It isolates the input measures before any v8 score feedback. Reuse the [calibration purchase schedule](../../backend/scripts/e6_calibration.py), disable service faults, skip counts, and continue on automatic delivery. At each opening copy the section, force the manual route for one quarter, then discard that copy. Use the first six named companies, then generic firms for additional seats, cycling the four calibration strategies. These are unweighted means over quarters 4–10.

| Student firms | Paired firm-quarters | Inventory manual | Inventory connected | Delivery manual | Delivery connected |
|---|---:|---:|---:|---:|---:|
| 1 | 7 | 97.41% | 98.04% | 0% | 0% |
| 6 | 42 | 98.01% | 98.59% | 60.50% | 75.61% |
| 10 | 70 | 98.04% | 98.61% | 63.42% | 79.21% |

**Solo grading risk.** In the one-firm run, prior orders consumed available shipments in every paired quarter. No eligible unit met its original promise. Even a working feed earned zero delivery points. Test demand, supply, backlog and pick capacity together before grading different market sizes on a shared scale. A selective dispatcher could also protect timeliness by avoiding difficult customers. The current FIFO allocation and the independent fill rate constrain that incentive. These results describe a deterministic scenario and do not establish fairness across courses.

Run `PYTHONPATH=. python3 -m pytest -q tests/test_observations.py` from `backend` to check the count boundary, missing observations, partial orders, late confirmations, cancellations, equal-fill comparisons and malformed evidence.
