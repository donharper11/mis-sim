# E3 · Purchasing, inventory and Finance

Select **Purchasing, inventory and Finance** when starting a new Quellis 0.9 competitive section. All teams share the same rules. Use Decisions → Operations → Warehouse stock to schedule or cancel a count before lock. A count costs $2,500 in operating expense, takes place after production and affects the next purchase plan. Teams can use the existing route, ERP, integration, staffing and migration controls.

## Student investigation

1. Order Kingdee with full invoice automation in Round 1. Keep the manual warehouse process. Compare in parallel in Round 3 and switch in Round 4. What does the change of AP owner do to warehouse entries?
2. In Round 5 select Warehouse differences under Documents and exceptions. Identify the order, signed receipt, supplier bill and warehouse entry for one delivery. Which amounts should Finance recognize? Which quantity will purchasing use?
3. Count in Round 6. In Company data, select Inventory movements. Reconstruct the closing record from opening, warehouse receipts, issues and the correction. Compare with the earlier snapshot.
4. Explain what changes in Round 7. Repeat with a working ERP connection, then interrupt the connection. Compare identical dispatches before comparing the following orders.

In the seven-round example, the Round 6 warehouse calculation is 22.111 + 441.831 − 441.850 = 22.092 units. The count finds 4.226 and corrects the record by −17.866. Inventory already reflects the signed receipts. The correction changes no physical goods or material value. The Round 7 opening record is 4.226. A connected feed prevents new dispatch-copy errors on delivered messages. It does not clean up old errors.

## Model assumptions

* One material, one product and one quarterly production cycle. Planning uses the case safety-stock ratio (5%) for a raw material reserve, in addition to the existing finished goods target. It subtracts recorded raw stock from gross requirements before supplier allocation.
* The deterministic classroom scenario rotates one short dispatch among suppliers each quarter. Two percent of that supplier's dispatch is missing on arrival, rounded down to thousandths. The missing amount is concentrated in one lot per ten, rounded up. The supplier bills dispatched units for those lots. Physical arrivals are independent of system uptime. Manual entry and interrupted messages copy dispatched quantity. A working connector uses signed receipts. Receipt recovery restores evidence. A scheduled count reconciles the raw balance.
* Raw materials and finished goods use separate weighted-average pools. Only physically available materials may be issued. The existing production flex limit bounds spot replenishment. Purchased materials enter inventory once through Finance. A production issue transfers value to finished goods within the inventory account. Conversion completes in the same quarter. There is no separate closing work-in-process balance. The existing model expenses conversion costs, inventory carrying costs and spot premiums separately.
* Orders and signed receipts can be reviewed at close. Students see the warehouse record and financial valuation. The simulation withholds the physical on-hand field. A count publishes the signed correction. Students may independently infer discrepancies from available evidence.
* Score weights and the existing capability-based inventory accuracy KPI remain unchanged. Actual receipt discrepancies, shortage, carrying cost and stock movements are visible separately. The pilot has no standalone procurement department, SKU catalogue, monthly work orders or customer receivables.

## Accounting audit

[Ten-quarter comparison](inventory-audit.csv) uses team 1, Firm1, cost leadership, no purchases of new IT, and uninterrupted services in the Quellis 0.9 competitive case. Values are cents and quantities are thousandths. The v4 issue quantity is blank because that profile derives invoices from production. Spot principal is included in receipts. The two runs share starting conditions. Subsequent financial and market states can diverge.

| Ten-quarter total in USD | Finance pilot v4 | Stock pilot v5 |
|---|---:|---:|
| Receipts | 195,561,049.78 | 195,703,660.62 |
| Supplier payments | 163,797,328.78 | 164,809,110.59 |
| Spot principal within receipts | 2,027,336.36 | 890,598.15 |
| Flex expense | 671,991.78 | 565,761.92 |
| Carrying cost | 0.00 | 181,250.36 |

Both runs end with zero inventory in this particular case. Intermediate balances matter. The three-firm overforecast test also carries finished goods into a later sale. Run the tests from backend with `PYTHONPATH=. python3 -m pytest -q tests/test_purchasing.py tests/test_physical_stock.py tests/test_stock_history.py tests/test_stock_pilot.py`.

The controlled 1,000-unit test bills $20,000 against 980 signed units worth $19,600. A 700-unit issue transfers $14,000 and leaves $5,600 in raw materials. A request for 290 units exceeds the 280 physically available by 10. The count corrects the record of 300 to 280. The independent AP example of a discretionary $5,000 payment remains outside the automatic half-and-remainder terms.
