# Invoice operations pilot · Phase 1

**New sections now use [v3 receipt delivery and hosting](receipt-delivery.md) alongside [supplier credit and explicit ERP transfer](invoice-transfer.md).** This page records the original v1 behavior and catalogue.

This branch adds an optional six-system exercise and an enterprise data dictionary. It does not change an existing class. Use an isolated new section to try it. The full catalogue remains the default.

## Instructor walkthrough

1. In Instructor setup, select a compatible competitive section in setup. Choose **Technology catalogue → Invoice operations pilot · 6 systems**. Pick team strategies and review the confirmation. All teams use the same rules until the section ends. Keep pilot standings separate from full-catalogue classes.
2. Open **Applications → Invoice operations → Data dictionary**. Look up Supplier invoice. Find the links to the supplier and purchase order line. Ask which source would confirm the delivered quantity. A system listed as supporting a record may still be unpurchased.
3. Choose Kingdee in round 1 with role training and phased cutover. Compare the first two rounds with round 3. Early purchase is not sufficient for automation. Both go-live and realized adoption matter.
4. In round 3, add Basware and keep human sign-off. Compare AI recommendations with Finance reviews. Approval policy does not buy a system. An invoice handled by AI appears once under AI even if Finance also signs off.
5. In a separate run, choose an owned server or EC2, wait until live, then build the custom ERP. Compare implementation delay and cost. Try ordering it before the host is ready. The failed order should leave the sheet unchanged.

| Purchase | Requires | Available add-on | Operational purpose |
|---|---|---|---|
| Amazon EC2 | None | Monitoring and redundancy | Custom ERP hosting prerequisite |
| Lenovo ThinkSystem | None | Monitoring and redundancy | Custom ERP hosting prerequisite |
| Kingdee Cloud Galaxy | None | Invoice matching | Managed ERP |
| Custom ERP | Either host live | Invoice matching | Company-managed ERP |
| MuleSoft Anypoint Platform | Either ERP live | Data exchange | Support purchasing and receiving information exchange |
| Basware AP Automation | Either ERP live | None | Route invoices to the simulated agent |

The connector and agent depend on an active ERP in this exercise. The connector is optional. These are simulation design decisions. They do not certify any vendor interface. The legacy subtotal represents manual Finance work. A live host prerequisite does not simulate per-host placement or failover.

## Dictionary and continuity

The reference exposes eight record types with stable text IDs, dates, integer monetary amounts in cents, quantities in thousandths and explicit references. It covers suppliers, materials, order lines, receipts, single-line invoices, payment allocations, application copies and decisions. The backend snapshot validator accepts a single team's current records. It checks types, foreign references, stock units, cumulative receipts, supplier invoice duplicates, totals, allocated payments and ownership of represented copies. It preserves leading zeros. It does not persist, convert currencies, build aliases or run a migration. The three-letter currency check validates format only.

The operating engine still uses AP v1 lots and same-round reconciliation. The data dictionary describes the intended enterprise records and is not a browser for live database rows. No historical Sage or spreadsheet balances are transferred. The next step is to materialize these records in each team's scoped state, keep the ledger authoritative and prove carry-forward before attempting a cutover.

## Evidence on the feature branch

* Backend exercise tests are in `backend/tests/test_operations_pilot.py`. From backend, run `PYTHONPATH=. python3 -m pytest -q tests/test_operations_pilot.py tests/test_invoice_operations.py tests/test_competition_runtime.py`. These check the start API, refused direct submissions, valid budgets, five real lock/advance cycles, positive ERP and AI sources, two ten-round custom paths, section version pinning, rejection without spend, bonus isolation, schema validation and add-on eligibility across the 42 original options. The zero level represents omission in saved plans.
* Browser rehearsal used an isolated API fixture and mocked HTTP transport at widths 375 and 1280. Verified full default, pilot confirmation and submitted choice, three application cards, the Kingdee slider, three infrastructure products with only their designated add-ons, and the eight-entry dictionary. API round trips were tested separately against a disposable SQLite database.
* The five-round single-team rehearsal counted Finance / ERP / AI assignments of 66 / 0 / 0, 74 / 0 / 0, 79 / 4 / 0, 67 / 0 / 9 and 56 / 0 / 34. AI takes precedence over ERP for overlapping coverage in AP v1. This is one workload, not a product ranking.
* Ten-team smoke comparison with identical Kingdee, Basware and MuleSoft purchases in rounds 1, 3 and 5, respectively. Total in-memory close time for ten rounds was 0.84 s full and 0.71 s pilot in one run. Compact JSON state plus results across all ten rounds measured 5,648,272 and 5,648,722 bytes, respectively. These exclude HTTP and database time. They are a sizing check, not a performance guarantee or a release threshold.
* Run `PYTHONPATH=. python3 scripts/audit_invoice_catalogue.py --check` to verify that standard-mode evidence is unchanged. The full model still allows the generic capability combinations documented in the [catalogue audit](invoice-catalogue.md). The pilot prevents them. Never use the full-mode audit as the pilot acceptance test.

## Release boundaries

[Design 20](../design/20-operational-data.md) remains the phase checklist. Before wider use, review objectives, coach, learning materials and remaining program recommendations against the smaller catalogue. The edge equipment lab and its dependent project are excluded in this pilot. The rest of the course is not recalibrated for the exercise. Test recovery, cross-team persistence, data transfer, application-specific outages and migration costs in the appropriate downstream phases. No production rollout is part of this change.
