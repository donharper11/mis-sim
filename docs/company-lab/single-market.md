# A one-plant market for solo Quellis sections

**Scope.** Only a new v9 section with exactly one student firm receives the smaller market. The two simulated incumbent companies still compete for orders. Existing v8 sections retain their original economy. Sections with two or more student firms retain the full market.

## Why resize demand?

A named company in a solo section starts with 60% of the market. The original four segments total 1,374 units, so that company's opening demand is 824.4 units. Its plant starts with 420 units of nominal capacity. The warehouse can pick up to 380 manually or 520 with a working connection. Even before growth, the company faces more demand than it can serve. Older orders take priority and keep their original 14-day promises. [The v8 delivery review](observations.md) found that this could leave a working ERP connection with zero delivery credit for the entire second half of the exercise.

The [solo adjustment](../../backend/app/transformation/single_market.py) uses one plant's nominal capacity as the market's opening size. Each segment receives the same multiplier, 420 / 1,374. A named firm now opens with demand for 252 units. The market retains its segment mix, growth curves, seasonality and price rules. The plant, warehouse capacity, delivery rules, operating expenses and suppliers remain unchanged. The adjustment sets the opening market size only. Later demand can exceed capacity.

Generic names require separate attention. A generic firm with cost leadership originally opened at 18.60% market share. A uniform volume reduction alone would leave that company with about 78 units of demand. The solo block uses an incumbent affinity of 0.45. The existing named-company calculation still targets a combined incumbent share of 40%. Generic companies open between 59.76% and 61.65% student share across the four strategies. No company name is special-cased in the adjustment.

Creation and restoration both derive the same market from the configured case. Reapplying the adjustment to an already sized block leaves its values unchanged. The student dashboard reads the section's own segment volumes. The original case data remain available for other sections.

## Controlled replay

Run from `backend` with the backend test dependencies installed.

```sh
PYTHONPATH=. python3 scripts/single_market_review.py --csv /tmp/solo.csv
PYTHONPATH=. python3 -m pytest -q tests/test_single_market.py tests/test_dashboard_trend.py
```

Each of six named companies and one generic company runs alone for ten quarters under cost leadership. Each buys Kingdee with automation in Q1, runs in parallel and buys integration in Q3, then transfers and purchases AI invoice processing in Q4 with strict approval. Interruptions are disabled. One run keeps manual delivery and the other uses automatic delivery, which connects in Q4. The test runs three scenarios, including an in-memory v8 comparison changing only market inputs. That comparison is a research control and cannot be selected for a class.

The table reports averages over Q4–Q10. Each row covers 49 firm-quarters. Firm scores are points out of 100.

| Scenario | Route | On time | Fill | Zero on-time closes | Mean firm score |
|---|---|---:|---:|---:|---:|
| Original v8 | Manual | 8.23% | 25.97% | 42 | 44.34 |
| Original v8 | Connected | 11.31% | 26.82% | 42 | 47.77 |
| Resized v8 control | Manual | 65.28% | 93.21% | 0 | 55.16 |
| Resized v8 control | Connected | 88.20% | 98.89% | 0 | 60.09 |
| Solo v9 | Manual | 65.28% | 93.21% | 0 | 55.48 |
| Solo v9 | Connected | 88.20% | 98.89% | 0 | 60.26 |

The script checks all 21 score evidence rows at every close. For each path it also reloads the Q5 checkpoint and prior records from JSON, then compares every subsequent close with uninterrupted execution. All 140 operating rows in the resized control matched their v9 counterparts on the exported operating fields. The separate invoice control scoring change accounts for the remaining score differences between those two runs.

**Course implication.** Most of the change in solo scores comes from the size of the market. Keep comparisons within a common version and market setting. This deterministic exercise covers one purchasing plan and one strategy over ten quarters. It does not establish that solo and multiplayer grades are interchangeable, or that every strategy will avoid shortages.
