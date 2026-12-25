# 17 — Competitive Causal Model (prototype spec)

Date: 2026-12-20
Status: **released 2026-12-25** — `quellis_transformation@0.9.0` was deployed at the exact
audited commit `010e957` (independent audit PASS, no findings open), accepted by the user
(model semantics, plant constants `conversion_fixed = 1.4` / `unit_run_base = 2.9`, 41/41
calibration), and is live on fresh demo/observation **Section E** (round 1 of 10); old
unplayed Section D is archived. See
`docs/competitive-0.9.0-release-record-2026-12-25.md` and
`docs/launch-readiness-2026-12-25.md`. Original prototype files remain under
`backend/prototype/competitive_model/`.

This spec captures the agreement reached in the 2026-12-20 design discussion. It is the
trail for a runnable prototype and for later wiring agents. The goal is a single
deterministic rules engine in which:

1. **No decision is cosmetic.** Every saved decision/field must resolve to a term used
   in the engine and change an outcome (capability, adoption, share, cost, KPI, score,
   or unlock) or be removed.
2. **Strategy is upstream of everything.** Strategy → objectives → infrastructure →
   applications → internal adoption → operational KPIs → market response → statements
   → balanced scorecard.
3. **Competition is closed.** Customer demand, supplier capacity and an internal unit's
   work are finite pools; one firm's gain in a pool is another firm's loss (subject to
   explicit pool growth via Bass/season). No stockout spillover: a firm's shortfall is
   lost, not handed to rivals.
4. **Operating decisions are deterministic policy agents, not student tasks.** Pricing,
   promotion, production/procurement, staffing and accounting are rule-based and
   inspectable; students make IS transformation choices only.
5. **Statements are derived, not decided.** A double-entry ledger is projected from
   engine events; income statement, balance sheet and cash flow always tie.
6. **Every movement can be explained.** For any KPI or score change the engine emits a
   driver bridge separating own decisions, adoption/multiplier effects, supply/operations
   constraints, competitor moves, pool/exogenous effects and lag.

---

## 1. Actors and pools

### Customer market
Four segments with segment-level Bass potential and closed share clearing:

| Segment | Base MWh (R1) | Bass p | Bass q | Market growth max | Share sensitivity β | Inertia λ |
|---|---|---|---|---|---|---|
| Volume OEM | 522 | 0.12 | 0.35 | 0.40 | 2.4 | 0.25 |
| Premium ESS | 357 | 0.10 | 0.42 | 0.48 | 2.6 | 0.25 |
| Service & Industrial | 275 | 0.08 | 0.38 | 0.36 | 2.2 | 0.30 |
| Innovation & EV | 220 | 0.14 | 0.45 | 0.55 | 2.6 | 0.25 |

- Bass shapes **monotonic market potential**, not a one-off new-adopter collapse (the market
  buys every round):
  `progress(t) = (F(t) - F(1)) / (1 - F(1))`,
  `potential(t) = base_units × (1 + market_growth_max × progress(t)) × season[(t-1) % 4]`,
  with the standard Bass cumulative `F(t) = (1 - e^{-(p+q)t}) / (1 + (q/p) e^{-(p+q)t})`.
  Round 1 equals `base_units`; it saturates at `base_units × (1 + market_growth_max)`.
  (An incremental-adopter Bass curve was tested and collapses demand after the peak; the
  monotonic form keeps a viable 10-round market while retaining Bass shape.)
- Seasonality: `[1.00, 1.03, 1.07, 0.90]`.
- Segment attraction uses **ideal-point fit** over six customer value attributes:

  `U[i,s] = strategy_affinity[strategy_i, s] × Σ_f w[s,f] × (1 - |attr[i,f] - ideal[s,f]|)`

  with an incumbent factor (brand/installed base) applied to non-player incumbents.
- Choice share: `choice[i,s] = U[i,s]^β / Σ_k U[k,s]^β` over teams + 2 incumbents.
- Actual share: `share[i,s,t] = λ_s × share[i,s,t-1] + (1-λ_s) × choice[i,s,t]`.
  Round 0 baseline share is the R1-pool choice share from baseline offerings.
- Potential demand: `demand[i,s] = potential_units[s,t] × share[i,s]`.
- Two deterministically evolving incumbents (Meridian Energy Group, Atlas Power Cells)
  participate in the same clearing with fixed authored offerings and slow drift.
  They are not student firms, have no student decisions, and are shown on the industry
  board. Team-vs-team ranking uses the common BSC yardstick.

### Supplier market
Three supplier archetypes with finite, shared capacity and firm-standing allocation:

| Supplier | Capacity share (R1 total = 840 MWh-eq, growth 5%/round) | Visibility weight | Payment weight | Stability weight |
|---|---|---|---|---|
| Northfield Cathode | 40% | 0.6 | 0.2 | 0.2 |
| Baylin Materials | 35% | 0.2 | 0.6 | 0.2 |
| Corrow Chemicals | 25% | 0.2 | 0.2 | 0.6 |

- Capacity grows deterministically (`cap_growth`) and deterministic scarcity events
  reduce it (R4 Corrow ×0.75; R8 Northfield ×0.85).
- Firm standing for supplier *c*:
  `B[i,c] = 0.05 + Σ_k weight[c,k] × supplier_evidence[i,k]`.
- Firm material order is split across suppliers by their capacity shares.
- **Closed clearing:** for each supplier, if total firm want ≤ capacity, alloc = want;
  otherwise capacity is allocated in proportion to `B^γ` (γ = 2.0), capped by each
  firm's want and redistributed iteratively. `Σ_i alloc[i,c] = min(capacity, Σ want)`.
- Supplier terms are deterministic: price multiplier
  `p[i,c] = clamp(1 - 0.10 × (w_vis×visibility + w_pay×payment + w_stab×stability) + scarcity_premium[c,t], 0.88, 1.15)`
  using the supplier's own weights; scarcity premium is the event premium plus `0.06` when
  total want exceeds capacity; material cost uses the allocation-weighted multiplier.
  Supply fill = received/ordered.
- One firm's standing gain shifts finite capacity from rivals. Capacity is never
  conjured by visibility (the old additive "dedicated capacity" behavior is removed).

### Internal units (capability consumers)
Four unit groups over the 273 system users:

| Unit group | Users | Change capacity / round | Workaround baseline | Primary KPI ownership |
|---|---|---|---|---|
| Operations | 90 | 120 | 0.50 | yield, uptime, cost/kWh |
| Commercial | 54 | 90 | 0.55 | service, NPS, ease, churn |
| Supply & Logistics | 66 | 100 | 0.48 | on-time, inventory accuracy, supplier fill |
| Finance & Corporate | 63 | 85 | 0.50 | AP match, close days, trained, turnover |

- Each option serves units through authored `unit_scope` relevance (0–1).
- **Internal product:** a live bundle of capability products for unit *u*. Bundle
  attributes:
  - `fit`: relevance-weighted effective capability for that unit;
  - `ease`: training, rollout promotion, cutover and change fatigue;
  - `support`: support ratio;
  - `trust`: change/trust index;
  - `switching_cost`: redesign/cutover burden (utility uses `1 - switching_cost`).
- Appeal: `appeal = (0.40×fit + 0.25×ease + 0.15×trust + 0.20×(1-switching)) × has_product`.
- Legacy workaround is the incumbent product with utility `workaround_baseline[u]`.
- Attraction share of the unit's work:
  `target[u] = appeal^β_u / (appeal^β_u + workaround^β_u)` (β_u = 2.5).
- **Bass adoption** for the unit's work share:
  `A[t] = min(target, A[t-1] + diffusion_scale × (p + q×A[t-1]) × (1 - A[t-1]))`,
  where p/q come from the best rollout approach among live systems serving the unit
  (role 0.15/0.55, basic 0.08/0.35, none 0.03/0.30) and `diffusion_scale` is adjusted
  by training and change fatigue. `A` is the unit's new-capability work share;
  `1 - A` is the workaround share (closed, sums to 1).
- **Potential vs available adoption:** available capacity share =
  `min(1, support_ratio × licence_factor)`, where `licence_factor` is the scope-weighted
  average over live options serving the unit of `(0.50 + 0.50×training share)`.
  Realised adoption = `min(A, available)`; `stalled = A - realised` (adoption demand not
  supported); `unused = max(0, available - A)` (paid capacity not used).
- Support ratio uses previous-round realised adoption (one-round planning lag), so new
  systems can initially outrun support and show stalled adoption until hiring/training catches up.
- **Change credits (unit-side currency):** each live option in its first two live
  rounds consumes change credits per unit = `unit_scope × option.change_load ×
  (1 - relief)` with `relief = min(0.30, 0.12×power_users/100 + 0.08×sponsor/100 +
  0.05×incentives/100)`; the change-sprint program raises unit capacity by 25% in its active
  round. If load > capacity, fatigue = (load/cap - 1); adoption diffusion and trust are penalised.
- **Support tokens (firm-side currency):** support hours = 2000 + 400 per support hire
  (+ project teams not modelled in v1). Support need = Σ live option pools × adoption ×
  (1.0 first two live rounds, 0.3 settled). `support_ratio = min(1, hours / need)`; a
  shortfall caps adoption and bundle support.

---

## 2. Decision vocabulary (prototype)

Round decision input per team:

| Decision | Fields | Effect contract |
|---|---|---|
| `strategy` | key (one of four) | Sets segment affinity, objective fit, capability family weights, commercial price policy; drives coherence. Change after round 2 costs 0.48M and 2-round disruption. |
| `objectives` | list (1–3) | Mean strategy-fit of selected objectives minus distraction penalty for >1 objective; gates specialized options; objective coherence multiplier on E. |
| `buy` | option, train (0–1), rollout (none/basic/role), cutover (bigbang/phased), redesign/rights/sponsor/power_users/incentives (0–100), addons `{integration, analytics, automation, security}` (0–100) | Costs capex/amortised over lead, training, rollout assets, aux capex/opex; live at go-live (lead reduced 1 by technical-college program); adoption/appeal via all fields; capture multiplier 1+0.20×redesign+0.05×rights (cap 1.25); initial/Bass adoption from sponsor/power/incentives; addons add capability bonuses; `strategy_fit` multiplier from option family mix; objective gate enforced. |
| `data` | action (govern/cleanse/audit), entity | `govern`: free, stops 0.005/rnd drift. `cleanse`: $0.04M/round while error>0.02 and persists; error ×0.60 per round. `audit`: $0.03M, error −0.005 and compliance/trust +0.01. |
| `train_existing` | target (email), train (0–1) | $200/user × 273 users × train; raises trained coverage to train for all unit groups (K19). |
| `hire` | kind (support), units | $0.02M per person per round recurring; +400 support hours. |
| `program` | program (`change_sprint`), active next round | $0.08M one-off; next round change capacity +25% and trust +0.03. |
| `technical_college` | program (`technical_college_partnership`) | $0.10M one-off; reduces lead time by 1 round for purchases made in the next two rounds (floor 1); turnover −0.0015 for those rounds. |

Every field above is covered by a paired-run test (`tests/test_competitive_model.py`)
asserting a nonzero outcome delta.

---

## 3. Strategy → objective → option causality

### Strategies
Each strategy authors:
- `segment_affinity` (0–1 per customer segment) — utility multiplier `0.85 + 0.30×affinity`
  and commercial targeting;
- `objective_fit` (0–1 per IS objective) — objective coherence;
- `family_weights` over capability families `{ops, customer, supply, data_ai, innovation}`
  — option fit;
- price policy coefficients (`pass_through`, `quality_premium`, `service_premium`,
  `innovation_premium`, `min_margin`).

| Strategy | ops | customer | supply | data_ai | innovation | Pass-through | Quality prem. | Service prem. | Innov. prem. |
|---|---|---|---|---|---|---|---|---|---|
| Cost leadership | 0.45 | 0.10 | 0.20 | 0.20 | 0.05 | 0.65 | 0.00 | 0.00 | 0.00 |
| Differentiation | 0.15 | 0.35 | 0.05 | 0.15 | 0.30 | 0.10 | 0.10 | 0.08 | 0.05 |
| Customer & supplier intimacy | 0.10 | 0.30 | 0.35 | 0.20 | 0.05 | 0.20 | 0.02 | 0.06 | 0.00 |
| Focus strategy | 0.20 | 0.35 | 0.10 | 0.25 | 0.10 | 0.25 | 0.06 | 0.06 | 0.02 |

### Objective coherence
Objective strategy fit is authored per strategy (0–1). For a selected set of *n*
objectives: `objective_coherence = mean(fit_selected) - 0.12 × (n-1) × mean(fit_selected)`,
clamped 0–1. Selecting one strongly aligned objective ≈ 1.0; adding unrelated objectives
dilutes coherence.

### Option strategy fit
Each option has a `family_mix` summing to 1. `option_strategy_fit = (Σ_family mix ×
strategy.family_weights) / max(strategy.family_weights)`, clamp 0–1.
Option multiplier `strategy_mult = clamp(0.80 + 0.40 × option_strategy_fit, 0.80, 1.20)`.
Objective multiplier `objective_mult = 0.88 + 0.24 × objective_coherence` (0.88–1.12).
Combined multiplier is clamped to 0.75–1.25 and applied to every capability the option
provides. A cost leader buying an innovation lab gets both a poor family fit and a
mismatched capability path, so its spend does not move cost/yield KPIs.

### Effective capability
For each live option *o* and capability *c* (0–1 levels):
```
capture = min(1.25, 1 + 0.20×redesign/100 + 0.05×rights/100)
offer = option_cap_level
        × addon_bonus[option, c]
        × strategy_mult[option]
        × objective_mult
        × capture
        × unit_realised_adoption[unit, weighted by unit_scope]
        × staff_or_support_ratio
        × data_quality_factor[c]
E[c] = max over live options (sum for supplier_collaboration)
```
- `data_quality_factor[c] = max(0.30, 1 - 2×err[entity(c)])` (`ALL` caps use mean error).
- `support_ratio = min(1, support_hours / support_need)`.
- `unit_realised_adoption` comes from the internal unit consumer model.
- `strategy/objective multipliers` are the causal strategy veins.

---

## 4. Evidence layer

### Customer-facing value attributes (0–1)
| Attribute | Formula (capability terms; clamps 0–1) |
|---|---|
| `quality` | 0.42 + 0.24×E(prod_exec) + 0.34×E(quality_control) + 0.15×E(ai_vision) + 0.08×E(digital_twin) |
| `availability` | 0.40 + 0.18×E(inventory_tracking) + 0.20×E(mrp_planning) + 0.14×E(transport) + 0.12×E(uptime_proxy from E platform) + 0.10×E(supply_visibility) |
| `ease` | 0.30 + 0.32×E(customer_portal) + 0.26×E(edi_customer) + 0.12×E(process_automation) |
| `service` | 0.30 + 0.32×E(service_case) + 0.26×E(customer_360) + 0.16×E(customer_portal) + 0.10×E(customer_analytics) + 0.08×E(servitization) |
| `innovation` | 0.15 + 0.36×E(digital_twin) + 0.30×E(innovation_pipeline) + 0.24×E(servitization) + 0.10×E(customer_analytics) |
| `price_value` | `clamp(0.50 + (1 - price_factor) × 2.5, 0, 1)` where price_factor is set by the commercial agent |

Baseline (no live options) values: price_value 0.50, quality 0.42, availability 0.40,
ease 0.30, service 0.30, innovation 0.15. Incumbents carry authored feature vectors.

### Supplier-facing evidence
- `visibility = clamp(0.05 + 0.35×E(supplier_collaboration) + 0.25×E(supplier_visibility) + 0.20×E(demand_forecasting) + 0.10×E(edi_customer) + 0.05×E(inventory_tracking), 0, 1)`
- `payment = clamp(0.25 + 0.50×E(ap_three_way_match) + 0.15×E(ai_invoice_matching) + 0.10×E(gl_consolidation), 0, 1)`
- `stability = clamp(0.10 + 0.50×forecast_accuracy + 0.20×E(inventory_tracking) + 0.20×E(mrp_planning), 0, 1)`
- `compliance = clamp(0.20 + 0.40×governance_ratio + 0.25×E(master_data_mgmt) + 0.15×audit_ratio, 0, 1)`
  (governance_ratio = governed entities/6; audit_ratio = audited entities/6; both move
  with `data` decisions).

### Internal unit evidence
Per unit, bundle appeal from cap-weighted fit, ease, support, trust, switching cost
(see §1 internal units).

---

## 5. Round sequence

1. **Apply decisions** — strategy/objectives updates, purchases (capex commitments,
   training, rollout assets, pending installments), data actions, existing training,
   support hires, programs. Budget check (transformation envelope).
2. **Data quality update** — cleansing factor (0.60) for cleansing entities with
   error > 0.02; governed entities do not drift; ungoverned drift +0.005; audit −0.005.
3. **Internal unit market** — compute change load/fatigue, support ratio, bundle
   appeal, target work share, Bass adoption, potential vs available adoption, realised
   work share and trust.
4. **Effective capabilities** — compute E[c] with data quality, support, unit adoption,
   strategy/objective multipliers, capture, addons, option addon/cap logic.
5. **KPIs & provisional operations** — compute yield, uptime, AP match, close days,
   forecast accuracy, inventory accuracy, service, on-time, DQ, trained, turnover,
   trust, change health.
6. **Commercial agent** — estimate cost per unit from provisional yield/uptime/material
   price; set price per strategy policy; compute price_value; clamp price to
   `[0.85, 1.15] × market reference` and margin floor.
7. **Customer clearing** — segment Bass potential; ideal-point utility; closed choice
   shares; inertia blend; potential demand per firm/segment.
8. **Supplier clearing** — material requirement from forecast/ops plan; closed capacity
   clearing by firm standing; price multipliers; received materials; supply fill.
9. **Operations agent & flex band** — forecast blend from forecast accuracy;
   production plan; capacity/supply limited base production; then ±20% flex band
   (widened by operational capabilities to max 35%) against potential demand; sales,
   lost sales, ending inventory; flex costs; inventory carry.
10. **Final KPIs** — fill rate, revenue, cost/kWh, inventory turns, margins,
    supplier fill, etc.
11. **Ledger & statements** — double-entry postings; income statement, balance sheet,
    cash flow; viability flags.
12. **BSC, ranks, shadow prices, attribution** — normalize KPIs, compute perspectives
    and firm score, peer ranks and leader/contender/follower, capability value ledger,
    explanation bridges.

### Flex band rule (no spillover)
Base flex band = 20% of planned production; widened by
`+0.10 × (0.5×E(process_automation) + 0.5×E(mrp_planning))`, capped at 35%.
Worked cases (no capabilities, band 20%):
- Planned 300, potential 400 → flex up 60 → produce 360 → sells 360 → **lost 40**
  (fill 0.90; customer disappointment via fill/NPS/churn; lost contribution margin).
- Planned 300, potential 200 → flex down 60 → produce 240 → sells 200 → **inventory
  40** (carry cost, lower turns, cash tied up).
- No spillover: a firm's lost sales never transfer to a rival's potential.

---

## 6. Operations, plant and accounting

### Plant / operations constants (v1)
- Reference price `$0.10M/MWh`, declines 1.5%/round; market seasonality as above.
- Material cost `$0.05M/MWh` (before supplier price multiplier), yield baseline 0.88,
  conversion fixed `$2.40M/round`, downtime cost `$4.00M × (1 - uptime)`.
- Unit run cost `$3.02M/round` with KPI savings (same signs as 0.8.0):
  AP match 0.5×(AP−0.7); close days +0.015×(close−12); inventory accuracy
  2.0×(inv−0.85); turnover +4.912×(turnover−0.045); uptime in conversion.
- Capacity 420 MWh/round × uptime; carry rate 0.03/round.
- Variable conversion is 0 in the prototype; production cost is materials only and fixed conversion is expensed in the period.
- Flex-up extra units carry 15% spot material premium + $0.01M/MWh overtime.

### Double-entry ledger
Chart of accounts:
- Assets: `cash`, `inventory`, `systems_gross`, `accum_depreciation` (contra).
- Liabilities: `capex_payable`, `emergency_debt`.
- Equity: `contributed_capital` (board grants), `retained_earnings`.
- Income statement: `revenue`, `materials_cogs`, `fixed_conversion`, `unit_run_cost`,
  `it_opex`, `inventory_carry`, `flex_cost`, `depreciation`, `change_expense`,
  `interest_expense`, `tax_expense`. Recurring **operating profit** excludes the one-time
  transformation/change lines (training, rollout assets, programs, data actions, strategy/
  objective change charges), which are shown separately below it (then interest, tax, net income).
  BSC operating margin uses recurring operating profit / revenue.

Posting rules (every event emits balanced entries):
- Board grant: Dr Cash / Cr Contributed Capital (transformation envelope += $1.5M).
- Capex commitment: Dr Systems Gross (full capex + addon capex) / Cr Capex Payable;
  installments: Dr Capex Payable / Cr Cash (lead-time equal parts, starting commitment
  round). Depreciation begins at go-live, straight-line over service life (default 8
  rounds): Dr Depreciation / Cr Accumulated Depreciation.
- Training, rollout assets, data, programs, hires, IT opex: Dr expense / Cr Cash.
  IT opex (licence + addons) charged each round from go-live while live.
- Production: Dr Inventory / Cr Cash for standard variable production cost
  (materials + variable conversion) of units produced; sale: Dr Cash / Cr Revenue and
  Dr COGS (materials + var conversion) / Cr Inventory; fixed conversion and unit run
  cost expensed in period; flex-up premium and carry cost expensed.
- Tax: 20% of positive pre-tax income: Dr Tax Expense / Cr Cash.
- Emergency liquidity: if cash would go below 0, borrow the shortfall as debt at 10%
  per round and set `survival_warning = True` (prototype safety net; a calibrated
  survival model replaces this later).

Statements per round: income statement, balance sheet, cash flow (CFO/CFI/CFF from cash
postings). Invariants: `Assets = Liabilities + Equity`; `ΔCash = CFO + CFI + CFF`;
`Inventory_end = Inventory_begin + ProductionCost − COGS`; retained earnings roll
forward by net income.

### Transformation envelope
Board grants `$1.5M` per round, cumulative and carry-forward. Transformation spend
(capex installments, addon capex, training, rollout assets, data actions, audit,
programs, support hires, IT opex) must stay within the envelope (`budget_left >= 0`);
operations cash flows change Cash but do not top up the ring-fenced envelope.

---

## 7. BSC and competitive standing

Common yardstick for all firms (no strategy-specific weights; strategy acts causally).
Each KPI normalizes to 0–1 between authored floor and target; relative KPIs (revenue,
share) normalize to each firm's own baseline so size is neutral.

Draft KPI table (weights sum to 1 within each perspective; floors/targets in pack):

| Perspective (25%) | KPIs and weights |
|---|---|
| Financial | revenue growth vs own baseline (.35), operating margin (.35), cost/kWh (.30) |
| Customer | market share vs own baseline (.25), fill rate (.15), on-time (.20), NPS (.25), churn (.15) |
| Internal | yield (.18), AP match (.12), close days (.12), forecast accuracy (.15), uptime (.13), inventory turns (.12), supplier fill (.10), inventory accuracy (.08) |
| Learning | trained coverage (.20), turnover (.20), trust (.25), DQ index (.20), change health (.15) |

- `firm_score = 0.25×Financial + 0.25×Customer + 0.25×Internal + 0.25×Learning`.
- **Relative standing:** each perspective has a peer rank; `competitive_advantage`
  derives leader/contender/follower from peer percentiles of firm score, share and
  operating margin (same logic as 0.8.0 objectives).
- **Shadow prices:** marginal $M value of each KPI derived analytically from the same
  P&L formulas (e.g., yield point -> material saving; AP/close/inv/turnover -> unit-run
  savings; uptime -> downtime/capacity; fill/share -> contribution margin). Stored per
  round; capability value ledger = realised KPI contribution × shadow price vs cost.
  Shadow values are managerial/decision-support only; statements stay real dollars.

---

## 8. Explanation contract

Each firm/round record carries structured bridges:

1. **Share bridge (per segment, exact):**
   `Δshare = own_feature_effect + rival_effect + pool/incumbent_drift + inertia_term`,
   computed from counterfactual clearings at the same segment pool:
   - `choice_current` (all current offerings),
   - `choice_own_only` (this firm's current offering against rivals' previous offerings),
   - `choice_prev_feat` (all previous offerings at current pool).
   `own = choice_current - choice_own_only`;
   `rival = choice_own_only - choice_prev_feat`;
   `pool/drift = choice_prev_feat - choice_prev`;
   `inertia = λΔshare[t-1]`; all multiplied by `(1-λ)` where applicable. Sum = actual
   Δshare.
2. **Demand bridge:** pool growth effect + share effect -> Δpotential sales.
3. **Flex/availability bridge:** potential sales -> base production -> flex up/down ->
   available -> sold/lost/inventory. Records `flex_band`, `flex_up`, `flex_down`,
   `lost_sales`, `ending_inventory`, `inventory_turns`.
4. **Supplier bridge:** for each supplier: capacity, total want, allocation,
   allocation share, scarcity event, standing utility, price multiplier, fill.
5. **Internal bridge (per unit):** appeal components, target share, Bass adoption,
   potential vs available adoption, stalled/unused, change load vs capacity,
   fatigue multiplier, trust, support ratio.
6. **P&L bridge:** Δ each income-statement line vs prior round, summing to
   Δoperating profit.
7. **Score bridge:** `Δfirm_score = Σ_perspective 0.25 × Σ_kpi w × Δindex`; each KPI
   lists its driver changes; plus peer comparison (own change vs peer median/leader
   change) and diagnostics:
   - decisions in flight (not live yet),
   - low adoption / coherence / strategy fit,
   - change overload, support constraint,
   - stockout/lost sales or excess inventory,
   - supplier allocation/fill constraint,
   - own gain outpaced by rivals (absolute up, share down),
   - KPI floor/ceiling clipping or small weight.
8. **Decision trace:** every saved decision appears with its cost, effect chain and
   whether it has transmitted to an outcome yet ("no cosmetic decisions" audit).

---

## 9. Prototype test plan and invariants

Tests in `backend/prototype/competitive_model/tests/test_competitive_model.py`:

1. Conservation: per-segment shares sum to 1 each round; supplier allocations sum to
   min(capacity, want); internal work shares new+workaround = 1 per unit.
2. Zero-sum: improving one firm's customer evidence raises its share and lowers rivals'
   (fixed pool); improving a rival lowers mine; supplier capacity reallocates when
   capacity binds.
3. No spillover / flex band: Firm A (plan 300, potential 400, band 20%) produces 360
   and loses 40; Firm B (plan 300, potential 200) produces 240, sells 200, ends with
   inventory 40; both record the respective KPI/statement hits.
4. Strategy veins: for each strategy, aligned objective/portfolio beats a deliberately
   mismatched portfolio on the same scripted budget; strategy declaration affects
   outcomes (not cosmetic); objective change affects coherence/multipliers; option
   strategy fit affects E.
5. No cosmetic decisions: paired runs differing only in each decision field (rollout,
   training, cutover, rich sliders, addons, data actions, train_existing, hire,
   program, strategy, objectives) produce a nonzero difference in at least one outcome.
6. Ledger: statements balance every round; cash flow reconciles; inventory and
   retained earnings roll forward; no NaN; budget envelope respected.
7. Explanation: share bridge sums to actual Δshare; score bridge sums to actual
   Δfirm_score within 1e-6; P&L bridge sums to Δop_profit; diagnostics fire correctly
   for in-flight, stockout, inventory, change overload, support shortfall and rival
   outpace.
8. Calibration smoke: baseline team index equal; aligned scripts end above misaligned;
   no strategy dominates in a small matrix.

---

## 10. File layout and later wiring

```
backend/prototype/competitive_model/
  pack.yaml                 authored tables (strategies, objectives, options, segments,
                            suppliers, units, incumbents, KPI scales, constants)
  loader.py                 YAML loading + normalization
  model.py                  firm/section state, round sequence, agents, evidence, clearing
  ledger.py                 double-entry ledger + statements + viability
  scoring.py                KPI normalization, BSC, ranks, shadow prices
  explain.py                bridges, diagnostics, text report
  demo.py                   10-round demo with aligned/misaligned scripts + Firm A/B
  tests/test_competitive_model.py
```

Later wiring maps:
- `pack.yaml` tables → `quellis_transformation` pack content (new `competition.yaml`
  or extension of `transformation.yaml`).
- `model.py` agents/clearing/evidence → `app/transformation/model.py` (new round steps
  and state fields on `Team`/`Section`).
- `ledger.py` → `app/transformation/accounting.py`; statements exposed in
  transformation records and Debrief/Dashboard.
- `scoring.py` → replacement of `transformation/score.py` with common normalized
  scales + relative standings.
- `explain.py` → structured `why` payload for Dashboard/Debrief drawers.

Non-goals for prototype: UI, persistence, AI narration, full 42-option catalogue,
non-battery verticals, section scheduling, multi-round events beyond deterministic
scarcity/season, and calibration finalization. Those follow once the prototype passes
its invariants and the causal fit tables are reviewed.

---

## 11. Prototype demo scenarios

- 4 teams + 2 incumbents:
  - **Ampfield Energy** — Cost Leadership, aligned (OE primary; ERP, MES, process kit,
    quality data, supplier/finance integration; phased/role rollout; change program
    spaced out).
  - **Northstar Cell Works** — Differentiation, aligned (customer/CRM/service,
    innovation lab, servitization, analytics).
  - **Cellmark Power** — Customer & Supplier Intimacy aligned (CRM, EDI, supplier
    exchange, SCM, customer analytics).
  - **Helio Storage** — Cost Leadership **misaligned** (buys innovation lab,
    servitization, customer value platform with no MES/ERP).
- Incumbents Meridian and Atlas hold differentiated starting features and evolve
  slowly.
- Demo prints: baseline and 10-round team table (score, rank, share, revenue, op
  margin, cash), supplier clearing, internal unit adoption/change/health, P&L/BS/CF,
  value ledger, share/sales/score bridges and diagnostics; plus the Firm A/B flex
  cases.

---

## 11a. As-built implementation and verification (2026-12-20)

Files: `backend/prototype/competitive_model/` (`pack.yaml`, `loader.py`, `ledger.py`,
`model.py`, `scoring.py`, `explain.py`, `demo.py`, `tests/test_competitive_model.py`).

Run from the repo root:

```bash
PYTHONPATH=backend/prototype python3 backend/prototype/competitive_model/demo.py
python3 -m pytest backend/prototype/competitive_model/tests -q
```

As-built notes and verification:

- **Tests:** 18 passed — conservation/zero-sum share shift, flex A/B cases (300/400 lost 40;
  300/200 inventory 40, no spillover), saved strategy/objectives command effects, strategy veins,
  objective coherence/dilution/gates,
  unlock refusals, every buy field, all four add-on families, data govern/cleanse/audit,
  existing training, support hire under constrained support, both programs, statement and
  ledger invariants, explanation bridges, change-overload and excess-inventory diagnostics.
- **Demo (10 rounds, 4 teams + 2 incumbents):** all teams start with the same normalized
  baseline index 0.4128 (different incumbent shares: Meridian/Atlas hold ~56% combined at
  baseline). Final scores: Ampfield (Cost Leadership aligned) **0.8159** rank 1; Cellmark
  (Customer & Supplier Intimacy aligned) **0.7980** rank 2; Northstar (Differentiation
  aligned) **0.6776** rank 3; Helio (Cost Leadership, misaligned innovation/customer
  portfolio & low coherence) **0.5451** rank 4. All statement and bridge invariants pass
  for every team-round.
- **As-built formulas that refine the narrative above:**
  - `trust_u = clamp(0.50 + 0.03×change_sprint + trust_extra + 0.06×sponsor_avg/100 +
    0.02×incentive_avg/100 − 0.12×fatigue, 0.10, 0.95)`.
  - `turnover = clamp(0.045 − 0.020×trust_gain − 0.020×avg_unit_fit + 0.008×avg_fatigue −
    0.0015×tech_college_active, 0.02, 0.09)`.
  - `change_health = clamp(1 − 0.5×avg_fatigue, 0, 1)`.
  - Service closure capped at 1 (service attribute max 0.90); `NPS = 12 + 60×service_closure`.
  - `inventory_turns = min(30, sold / average inventory)` (pack scale low 3, high 30).
  - Supplier scarcity events: R4 Corrow ×0.78, R8 Northfield ×0.85; tight supplier adds
    +0.06 price premium.
  - `run_round` runs on a deep copy and commits only on success: refused decisions leave the
    section state unchanged.
- **Prototype simplifications (intentional, before wiring):** cash-basis operating flows
  (no AR/AP/DPO/DSO lines yet; capex payable and inventory are modelled; negative cash is
  funded by 10%/round emergency debt); 4 internal unit groups; incumbents participate in
  customer clearing only, not supplier clearing; one existing-training target (`email`) and
  two programs exposed; value-ledger shadow values cover direct KPI formula contributions,
  while market-share and supply-allocation value are captured in the bridges.

## 11b. Wiring implementation status and audit remediation

The handoff packet `handoffs/competitive-wiring-2026-12-20/` was executed in the initial
builder pass (commit `c47f184`), audited independently, and then remediated for findings
AUD-CW-2026-12-20-001 through -007 in the follow-up builder pass.

- **New pack:** `backend/packs/quellis_transformation_090/` — `quellis_transformation`
  0.9.0 (content digest `ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f`,
  generated file sha256 `eaa262e7f5c3766c5f076c6ca9313fd9046952cad71086ba6fc1b2e33f3cd46f`),
  generated by `scripts/build_competition_pack.py` and the existing build pipeline.
  Rebuilds under different `PYTHONHASHSEED` values are now byte-identical (`cap_entity` and
  capability lists use canonical ordering). 0.7.0 and 0.8.0 packs remain byte-frozen
  (sha256 `b487377d…` and `99e157f8…`); 0.8.0 calibration still passes and 0.8 sections
  are untouched. The 0.9 pack carries all 42 options, 9 production units, 5 add-ons, 4
  strategies/objectives, 4 segments, 3 suppliers, 2 incumbents, 9 programmes (8 authored +
  change sprint) and 4 hire roles.
- **Engine and ledger:** `app/transformation/{ledger,competition,competition_scoring,
  competition_explain,competition_content,competition_runtime,competition_present,
  competition_calibrate}.py`. The pure engine is data-driven from the `competition:` block,
  supports 2–6+ teams, all 42 options/9 units/5 add-ons/9 programmes/4 hires, atomic
  refusal, external-effects hooks, compact JSON state and deterministic replay. Version
  0.9 uses the 9 real production units, not the 4 prototype groups. `new_section` refuses
  duplicate or incumbent-colliding team keys. Programme per-round limits and duplicate
  programme rules are enforced in `_apply_team_decisions` as well as runtime sheet
  validation. The derived DSS/ESS hook now applies 0.8 chapter-2 derived capability levels
  (`dss_decision_support` 0.35, `ess_executive` 0.30) to the engine capability map and
  scores them causally.
- **Opening company portfolios and genuine baseline:** the six Quellis rival companies
  start with segment-level offers (presence, price posture, product exclusivity), distinct
  cost structures and different segment strengths/weaknesses. Profiles attach to the exact
  company display names; Instructor Setup auto-assigns the next unused company name on
  Create team for competitive sections and allows setup-only rename. Generic/calibration
  teams keep a neutral portfolio.
  There is no baseline-only index shift. Opening KPIs are scored by the same scorecard used
  in every round; profiled sections align the opening baseline snapshot with the
  deterministic no-decision opening round, so an empty first close leaves every team's
  opening index unchanged. Teams with identical starting profiles and strategy begin level;
  distinct opening portfolios and strategies can have genuinely different opening indices.
  Strategy affinity is applied exactly once in customer clearing (not folded into segment
  presence). Strategy/objectives and IS capabilities dynamically shift segment presence,
  price, quality/service and cost, moving shares and the index from the opening baseline.
  In profiled sections the incumbent opening utility scale is calibrated so the two
  incumbents hold **40% combined opening share** regardless of how many student teams
  contest the section; generic/calibration sections keep the legacy scale. Opening cost
  multipliers are recalibrated (`Ampfield 0.90`, `Cellmark 1.05`, `Northstar 1.04`,
  `Kestrel 0.91`, `Helio 1.01`, `Brimstone 0.96`; neutral generic `0.98`) so every
  profiled opening is viable while pack plant constants remain `conversion_fixed = 1.4`,
  `unit_run_base = 2.9`.
- **Runtime/API:** transformation round runner selects the competitive engine when content
  contains a `competition:` block (content-based, no casepack identity branch); 0.7/0.8
  path unchanged. Added `model_strategy` sheet command (free through round 2, one paid
  change R3–R5, locked R6). Round records include statements, ledger entries, bridges,
  diagnostics, value ledger, derived caps, decision trace and compatibility aliases for
  shared presenters. The student view adds a `competition` payload: baseline common index
  with per-segment start shares, industry board with differentiated incumbent starts,
  six-group stakeholder strip, statements/history, diagnostics, strategy/objective fit,
  and human-readable option/KPI/unit names. Stakeholder activity now uses the open-round
  budget and actual segment start shares before the first close, and labels closed-round
  cash/budget plus the open-round available budget after closes. Existing 0.8 modules are
  mapped via external effects: governance policy, Inbox responses, ethics/social
  challenges, supply-chain signal sharing, IT Lab active effects (failure recorded in
  `external_effects.lab_error` and notes), and programmes. Unmapped external KPI keys are
  reported in notes instead of silently dropped.
- **Calibration:** `scripts/competition_scripts.py` authors seven 10-round 0.9 rivals
  (`competent_cost_leadership`, `competent_differentiation`, `competent_intimacy`,
  `competent_focus_strategy`, `misaligned_cost_leader`, `median`, `negligent`).
  `scripts/calibrate_transformation_090.py` reports **41 checks passing**:
  - fixed plant sizing for six-team classes (`conversion_fixed` 1.4, `unit_run_base` 2.9)
    keeps competent sheets viable when six firms share one demand pool;
  - 8 rosters, all with distinct keys, including a true 6-team gate (`cost_a`, `cost_b`,
    `diff`, `intimacy`, `median`, `negligent`) and Focus Strategy scenarios;
  - benchmark_4 alignment margin **+0.1719** (intimacy 0.7459, cost 0.7384, diff 0.7247
    vs misaligned 0.5527);
  - weak-rival ordering in every aligned scenario; Focus Strategy scored and reported with
    last-4 operating margin **17.8%** and zero emergency debt, leading the service and
    innovation segments;
  - no strategy dominance: intimacy and cost win scenarios, differentiation leads premium
    and innovation segments, Focus leads service and innovation segments in its mix; no
    weak/negligent script wins any scenario;
  - 20 competent firm-runs across all scenarios (including 4 in the 6-team gate) report
    `emergency_debt_max = 0`, empty survival-round lists and positive last-4 operating
    margins (in the 6-team gate: cost leaders 1.8%, intimacy 11.0%, differentiation
    12.9%);
  - KPI discrimination (minimum 67% interior indices), diagnostics coverage,
    statement/bridge conservation, and no-cosmetic pack coverage.
- **Frontend:** `components/CompetitionCockpit.jsx` + CSS adds the first-login Situation
  Brief, industry board, stakeholder strip, strategy/objective fit editing and strategy
  change via `model_strategy`, explanation drawers for score/KPI/share/P&L/units/suppliers/
  statements, and a competitive Debrief; non-0.9 design screens are unchanged. `npm run
  lint` and `npm run build` pass. The independent re-audit of `e0a191a` executed the
  real-browser Playwright/responsive proof and full PostgreSQL `make check` (**1172 passed**,
  366 warnings, all guards green); the calibration figures above were re-measured on
  `e0a191a` (`scripts/calibrate_transformation_090.py`, 41/41 checks).
- **Audit finding disposition:**
  - **001** (collapsed 6-team / emergency debt): duplicate keys refused; `mixed_6` uses six
    distinct keys; fixed-cost sizing + distinct-key gate; explicit `emergency_debt_max` and
    `survival_rounds` reported for every competent firm.
  - **002** (derived DSS/ESS not in 0.9 score): runtime computes derived caps from the 0.8
    role model and engine applies them to `E`; tests assert DSS 0.35 and ESS 0.30 enter
    capabilities and move forecast/inventory accuracy.
  - **003** (programme limits split): engine validation now refuses >2 programmes per round
    and duplicates; runtime test advances a locked sheet bypassing HTTP and gets the same
    refusal.
  - **004** (round-1 stakeholder zero budget/flat shares): open budget and per-segment
    start shares used before first close; closed-round labels + open-round available budget
    added after close; API test covers both.
  - **005** (non-deterministic pack bytes): canonical cap ordering; rebuild output is
    byte-stable across hash seeds; pack test compares generated text to committed bytes.
  - **006** (focus outside matrix): `competent_focus_strategy` added and scored in
    `focus_vs_cost` / `focus_vs_aligned`, with score, margin, debt and segment edges
    reported.
  - **007** (IT Lab untested/silent failure): sequenced 0.9 runtime test buys a platform,
    configures, tests, deploys on a later round and asserts KPI deltas + $0.07 debit; lab
    exceptions are recorded in `lab_error`/notes.
- **Verification run (remediation pass):** 54 competitive tests passed; 18 prototype tests
  passed; 117 focused 0.7/0.8 transformation regression tests passed; frontend lint and
  production build passed. Full PostgreSQL `make check` and browser re-proof remain for the
  independent auditor on the remediation commit. No production database, pack binding,
  section or deploy was touched.

### Post-remediation follow-ups and re-audit status (2026-12-21/22)

- Independent re-audit of remediation commit `ca61bd4` **passed** (findings
  `AUD-CW-2026-12-20-001..007` closed by execution; 1169-test disposable PostgreSQL gate,
  all guards green). Report:
  `/home/ubuntu/projects/mis-sim-audit-cw-ca61bd4/findings/competitive-wiring-2026-12-21-ca61bd4.md`
  in the auditor worktree. Playwright was not repeated there because the frontend diff from
  `c47f184` was empty.
- Five follow-up commits after that re-audit (`cd13076` company opening profiles,
  `e6172e3`/`e4765c9` caption/lint fixes, `23f97b5` segment portfolio layer with equal
  calibrated baseline index, `994306e` incumbent opening-share rebalance) changed the
  engine/runtime/presenter/scoring/cockpit and were re-audited on 2026-12-22.
- **Re-audit of `ca61bd4`–`994306e` (2026-12-22): Partial.** Findings
  `AUD-CW-2026-12-20-001..007` were re-run and closed again; four new non-blocking findings
  are open (`AUD-CW-2026-12-22-001..004`: opening-profile/team naming, baseline-only
  shift/empty-close jump/double affinity/two-team incumbent scale, duplicate Create team
  race, and stale incumbent segment chips). Disposable PostgreSQL gate: 1170 passed, 358
  warnings, 866.21s, all guards green; browser proof 13 checks passed. Report:
  `/home/ubuntu/projects/mis-sim-audit-cw-994306e/findings/competitive-wiring-2026-12-22-994306e.md`
  in the auditor worktree. No acceptance is claimed here.
- Builder verification on `994306e` (2026-12-22, disposable local data): 55 focused backend
  tests and 18 prototype tests pass; calibration reports 41/41 checks; frontend lint/build
  pass; `frontend/scripts/prove_cockpit_090.py` passes 10 functional + 12 route/viewport
  checks. Registration script `scripts/register_transformation_090.py` and the 0.9.0 switch
  plan are prepared. Evidence: `docs/competitive-causal-model-0.9.0-2026-12-22.md`.

### Remediation for AUD-CW-2026-12-22-001 through -004 (2026-12-22)

- **001 (opening portfolios only on six exact names / no Create-team profile):** competitive
  readiness now publishes the ordered company names; Instructor Setup creates teams as the
  next unused company (`Ampfield Energy` → `Cellmark Power` → … → `Brimstone Cells`, then a
  unique `Team N` fallback) and provides a setup-only team name/company editor using the
  rename route. The industry-board caption is conditional on profiled vs generic teams.
- **002 (baseline-only shift / double affinity / fixed incumbent scale):** baseline score
  is the common scorecard applied to the deterministic opening snapshot; no additive
  baseline-only index shift. Strategy affinity is applied once. Profiled incumbent opening
  scale is calibrated to 40% combined share for any team count, and profile cost
  multipliers/neutral opening cost are recalibrated so empty opening closes keep every
  profile viable and all score deltas are explained through the normal bridges.
- **003 (double-click duplicate Create team):** Create team is guarded by a synchronous
  ref + disabled busy state, waits for the roster reload before setting its notice, and
  the team service trims names and refuses case-insensitive duplicates on create and rename.
- **004 (stale incumbent segment chips):** the presenter builds incumbent segment chips
  from the latest per-segment share history instead of the opening mix, so `Share now` and
  segment chips update together after a close; revenue/operating margin remain null because
  incumbents are non-player leaders.
- **Pack boundary:** `quellis_transformation@0.9.0` bytes/digest remain frozen
  (`ae8ba6c4…`); all remediation changes are engine/API/UI/tests. Pack 0.7.0 and 0.8.0
  remain untouched.

## 12. Parameters/choices left for review after prototype

- Exact KPI floors/targets and perspective weights after calibration.
- Number/grouping of internal units (4 groups in prototype vs 9 in production).
- Whether incumbents enter the supplier pool or stay customer-market only.
- Customer segments' Bass parameters and price-sensitivity β.
- Supplier capacity multipliers and scarcity schedule.
- Whether to add AR/AP/working capital lines (prototype uses cash-basis operations
  with capex payable and inventory; AR/AP/DPO/DSO can be added once the core ties).
- Whether shadow prices remain analytic constants or are recomputed by finite
  differences per round.
