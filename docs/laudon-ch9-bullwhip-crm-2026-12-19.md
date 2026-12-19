# Laudon Ch 9 Bullwhip Index, signal sharing and CRM roles — pack 0.8.0 (CURRIC-04)

Date: 2026-12-19. Scope: design/16 slice **C16-3** (Chapter 9): a supporting Bullwhip
Index with lagged deterministic effects, a compact supply-chain demand-signal decision,
SCM visibility/dampening effects, operational vs analytical CRM derivation, role tags and
new diagnostic UI. The live **0.7.0** pack stays byte-identical.

## Calibration decision (design/16 open item 6)

Cross-cutting principle 2 requires pack 0.8.0 neutral state to reproduce 0.7.0 exactly,
including the B6 rehearsal (**81.7% / 49.6% / 24.8%**, grades **0.8173 / 0.4958 / 0.2483**).
The Bullwhip Index is therefore **always computed and displayed** as a supporting
diagnostic (never in `scoring.kpis` or firm-score weights), and its **causal effects only
activate from an explicit Chapter 9 decision** (`model_supply_chain`). With the default
`none` choice there is no cost, no penalty and no change to any calibrated output; 0.7.0
and neutral 0.8.0 both stay exact. The user's “turnover” is treated as **business
sales/revenue**; staff turnover `K20` is deliberately unchanged.

## What is implemented

### Bullwhip Index (`K23_bullwhip`)

- **Formula (pack-driven):** at each round close, raw amplification is population
  `Var(ordered) / Var(demand)` over cumulative history (if demand variance is zero:
  `1.0` when order variance is zero, otherwise the pack `raw_cap = 10.0`). Round 1 is the
  baseline `1.0`.
- **Dampening:** `damp` is the capped weighted sum (cap `0.8`) of capability use
  `supplier_collaboration` (0.35), `supplier_visibility` (0.18), `edi_customer` (0.10),
  `demand_forecasting` (0.22) and forecast accuracy `K17_fc_acc` (0.15), plus the chosen
  signal-sharing policy bonus (0.10 forecast / 0.20 collaborative). Forecast accuracy only
  contributes when a shared supplier channel or policy exists, so **no SCM = raw
  amplification**.
- `Bullwhip Index = 1 + (raw - 1) × (1 - damp)`, clamped at zero.
- **Lagged causality:** prior-round settled BW is used for this round's effects; the current
  round's index is computed at close and displayed with raw ratio, dampening and each
  contributing component.
- **Supporting diagnostic:** not in `scoring.kpis`, not in `kpis.rules`, not in firm score;
  exposed on Applications, Dashboard, Enterprise map, Debrief and round records, with
  `why["K23_bullwhip"]` inputs and a deterministic explanation.

### Supply-chain demand signals (`model_supply_chain`)

One compact field `signal_sharing`:

| Option | Cost/round | Prerequisite | Effect |
|---|---|---|---|
| `none` — Separate forecasts | $0 | none | Neutral: index is a warning only; no causal effect. |
| `forecast` — Share demand forecasts | $15,000 | A supplier collaboration channel live: supply chain suite, supplier extranet, EDI service or supplier collaboration exchange | Policy bonus damp +10%, visibility +0.04, supplier collaboration +0.04; enables the lagged BW effects. |
| `collaborative` — Collaborative planning | $35,000 | Same channel **and** integration live | Policy bonus damp +20%, visibility +0.08, supplier collaboration +0.06; enables the lagged BW effects. |

The choice persists in `Team.supply_chain_policy`, is validated on save and at round close,
and is charged every round while active. Missing-channel choices are refused with a plain
sentence and no state change.

### Real causal effects (active only when a non-neutral signal policy is selected)

Using prior-round settled BW, threshold `1.05`, scale `1.5` and bounded intensity
`min(1, max(0, (prior - 1.05) / 1.5))`:

- **Forecast accuracy / decision effectiveness:** `forecast_q` is reduced by up to 0.20
  (20 points); this flows into the forecast, `K17_fc_acc` and the next order pattern.
- **Supplier reliability and allocation:** supplier preference `B` gets a stability
  penalty up to 0.08 (pack floor 0.02), reducing allocation/fill (`K14`) to teams with
  unstable demand signals; supplier capacity scarcity makes the difference visible.
- **Business turnover / revenue and margin:** extra safety stock up to 8% of forecast
  (cap 15%) is added to the plan, changing orders, inventory, carrying cost and stockout
  mismatch through the existing supply/inventory chain. No artificial direct KPI constant.
- **Staff turnover:** `K20_turnover` is explicitly unchanged; the pack coefficient is 0.

### Operational vs analytical CRM

- **Operational CRM** is derived from live capabilities `sales_pipeline`,
  `service_case_mgmt`, `customer_360` and `customer_portal`, with live source products
  (for example Salesforce) and the existing operational KPI effects. It works without a
  data foundation.
- **Analytical CRM** is derived only when all four prerequisites pass:
  1. clean customer data (customer master error ≤ 5%);
  2. a live data store (warehouse, lake or NoSQL store);
  3. live analytics (BI/OLAP, demand forecasting, analytics add-on or data-mining
     workbench);
  4. a live customer-insight capability (churn prediction or `customer_analytics`).
- `customer_analytics` is the authored capability (provided by the gated
  `customer_value_platform` specialized option) and has a `customer` data dependency; the
  engine zeroes it when the analytical prerequisites fail. Its existing KPI weights
  (`K6_churn` 10%, `service` 5%, `K10_warranty` 5%) and `ai_churn_prediction`'s 40% churn
  weight remain separate, so there is **no duplicate counting**; the view reports the
  existing capability contributions and says so explicitly.
- Operational and analytical status, prerequisites, actual values, source products and
  contributions appear in the Applications CRM card and Debrief. Product role tags
  (`Operational CRM`, `Analytical CRM`, `Analytics for CRM`) appear in Marketplace and the
  plan cards.

## Novice-friendly UX and navigation

No new top-level navigation. On **Applications**, below the plan workspace, an 0.8.0
section shows two compact cards:

- **Bullwhip Index** — supporting-diagnostic label, current value badge, deterministic
  explanation, component breakdown (order vs demand swing, dampening, collaboration,
  visibility, EDI, forecasting, forecast accuracy), the signal-sharing select with
  cost/prerequisite notes, a live per-option effect preview, one save button and plain
  validation alerts.
- **CRM capabilities** — Operational CRM status/sources/effects and Analytical CRM
  status, four prerequisite lines with actual values (customer error %, live store, live
  analytics, insight), contribution list and the no-double-count note.

Dashboard adds compact Bullwhip and CRM-role lines next to the existing diagnostics; the
Enterprise map adds a diagnostics strip; Debrief adds “Bullwhip diagnostic” and “CRM
capabilities” panels. Saving any plan screen preserves the saved signal-sharing command.

## Verification

- New backend suite: `backend/tests/test_transformation_ch9.py` — **11 passed**: pack
  schema/0.7.0 isolation, exact neutral parity and B6 invariant, command validation,
  prerequisites, costs and persistence, BWI math (baseline, stable, zero demand variance,
  amplified, dampened, capped), lagged effects (forecast penalty, safety stock,
  supplier stability, operating-profit/revenue flow, unchanged K20), multi-team per-team
  capability isolation, CRM operational/analytical derivation with data gating and no
  double counting, student view/refusals/history/map diagnostics, and service
  save/refuse/advance persistence.
- Existing transformation suites (objectives, golden, calibration, fields, screens,
  company, asset classes, play, enterprise map, governance) **plus Ch 9**: **82 passed**.
- Frontend browser proof `frontend/scripts/prove_ch9.py` on a fresh Section O — **13
  checks, 9 responsive measurements, clean diagnostics**: Applications baseline card,
  prerequisite guidance, real purchases + clean customer data across rounds, operational
  and analytical CRM derivation (with `customer_analytics` contributions and no-double-count
  note), signal policy save/reload, plan save preserving the choice, round close, settled
  Bullwhip components/explanation, Marketplace CRM tags, Dashboard, Enterprise map and
  Debrief diagnostics.
- Regression proofs passed: objectives proof (9 checks, 9 responsive), governance proof
  (10 checks, 6 responsive), 0.7.0 company, decision-screen, enterprise-map, 96-check
  responsive, B4 and B6 ten-round rehearsal (exact 81.7% / 49.6% / 24.8%, grades
  0.8173 / 0.4958 / 0.2483).
- `npm run lint` and `npm run build` passed; pack build validates all four packs exit 0.
- Full local backend gate (`make check`): **exit 0 — 1000 passed, 49 skipped, 297 warnings,
  all guards green**. The skipped tests are the Postgres-targeted fixtures that need the
  disposable Postgres URLs; no schema/migration changed in this work. Evidence logs are in
  [`findings/laudon-ch9-2026-12-19/`](../findings/laudon-ch9-2026-12-19/).

## Deployment record (2026-12-19)

- Code release **`8f8e727`** was deployed with `deploy/deploy.sh`; `deploy/deploy.sh
  --check` reported local/production/public in sync and public `/api/health` returned
  `{"status":"ok"}`. Live stamps are verified with `deploy/deploy.sh --check` and
  `/version.json` rather than hard-coded here.
- Because no section is bound to `quellis_transformation@0.8.0`, the unbound registry row
  was refreshed from the Ch 1 + Ch 6 digest `6a73370a6b89…` to the Ch 1 + Ch 6 + Ch 9
  digest `85bda8f38686518f104a2a201f00c2d7dbe39d235ec5bf4f9d94de36f62dccf9`.
  `quellis_transformation@0.7.0` stayed at
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.
- Production Sections A/B/C remain on 0.7.0, round 1, active, transformation results 0.
  Evidence: [`findings/laudon-ch9-2026-12-19/production-verify.log`](../findings/laudon-ch9-2026-12-19/production-verify.log).

## Boundaries and next slices

- **C16-4 / CURRIC-05** next: Ch 2 TPS/MIS/DSS/ESS system roles, derived DSS/ESS from
  data/AI/portal configuration, Power BI and Tableau named products.
- Remaining after that: Ch 2 personas/Inbox (C16-5), IT Powerhouse (C16-6), IT Lab
  (C16-7), Ch 4 ethics challenges (C16-8).
- No independent audit/re-audit claim is made for 0.8.0.
