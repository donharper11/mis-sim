# Wiring contracts — competitive causal model (frozen for dispatch)

These contracts bind all WIRE modules. A module may extend them only additively; changes
to a frozen key require user approval and a note in every affected `dod.md`.
The reference behaviour is the prototype at `e6cb09c` and
`design/17-competitive-causal-model-spec.md`. Where this file and the prototype differ in
scale (units/options), this file wins for wiring.

## 1. New pack: `quellis_transformation@0.9.0`

- **Do not modify** `backend/packs/quellis_transformation/` (0.7.0) or
  `backend/packs/quellis_transformation_080/` (0.8.0) or their digests.
- Author `quellis_transformation@0.9.0` from 0.8.0 content plus one generated top-level
  block `competition:` in its `transformation.yaml` (via the pack build scripts; never hand-
  edit generated pack YAML). If the registry cannot hold the same key at version 0.9.0,
  STOP and report.
- `competition:` block schema = prototype `backend/prototype/competitive_model/pack.yaml`
  structure, with these production adaptations:
  - `options`: an entry for **every one of the 42** `transformation.yaml` option keys.
    Each entry carries both the existing option facts (name, capex, opex, lead, caps,
    objective gates/unlocks, units/serves) and the competition-layer attributes
    (`family_mix`, `unit_scope`, `change_load`, `service_life`, `requires_live`,
    `max_error` where applicable). Option costs/caps must equal the base transformation
    tables (validator asserts equality; the build script should generate both from one
    source so they cannot drift).
  - `unit_groups` and `unit_cap_prefs`: the **9 production unit keys**
    (`inbound_logistics`, `operations`, `outbound_logistics`, `sales_marketing`,
    `service`, `finance`, `human_resources`, `technology`, `procurement`) with the 0.8
    user pools (30/90/22/30/24/35/12/16/14 = 273) and authored change capacity, workaround
    baseline and unit-capability preferences.
  - `segments` (4), `suppliers` (3 + scarcity events), `incumbents` (Meridian Energy
    Group, Atlas Power Cells), `strategies` (same 4 keys as 0.8), `objectives` (same 4),
    `addons` (existing 0.8 add-on keys in `decision_fields.addons` mapped to competition
    cap bonuses), `data` (entities/errors/cap_entity/actions), `constants`, `kpis` and
    `perspectives`.
  - Keep 0.8 `scripts` (competent/median/negligent) for AI rivals/regression unless
    WIRE-04 authors new ones in the same block.
- **Validator rules (WIRE-01):** all competition option keys exist; cap keys exist in
  0.8 capabilities; unit keys exist; objective gates exist; strategy/objective/segment/
  supplier keys resolve; weights per segment/supplier/unit sum to 1 (tolerance 1e-6); KPI
  keys cover all expected record outputs; no unknown constants; all 42 options and 9
  units covered; competition block absent/present must not branch on pack identity.
- `quellis_transformation@0.8.0` digest and tests remain untouched and green.

## 2. Pure libraries (WIRE-02)

New files under `backend/app/transformation/` (production code, no DB/API imports):

- `ledger.py` — double-entry ledger. Required public API (port from prototype, current
  `e6cb09c` version is authoritative):
  - `ACCOUNT_TYPES`, `INCOME_LINES`, `OPERATING_COST_LINES`
  - `Ledger.post(round_no, description, lines, flow, category)`, `.balance(account)`,
    `.income_statement(round_no)`, `.cash_flow_statement(round_no)`, `.balance_sheet()`,
    `.trial_balance_sum()`, `.assets()`, `.liabilities()`, `.equity()`, `.retained_earnings()`
  - JSON state compacting: `to_state()` / `from_state(state)` must carry cumulative
    balances only; per-round entries belong in the round record, not repeated in every
    future state snapshot.
  - Statement keys exactly as prototype: income lines + `operating_profit`,
    `operating_profit_after_change`, `pretax_income`, `net_income`; BS keys `cash`,
    `inventory`, `systems_gross`, `accum_depreciation`, `assets`, `capex_payable`,
    `emergency_debt`, `liabilities`, `contributed_capital`, `retained_earnings`, `equity`,
    `balanced`; CF keys `cfo`, `cfi`, `cff`, `net_change`, `reconciles`.
- `competition.py` (may be split into `competition/` package if needed) — pure deterministic
  engine:
  - Inputs: loaded pack content (`competition` block), prior section/team competition
    state (JSON-serialisable), per-team decision lists (same ops as the sheet), and
    optional effects blocks from existing 0.8 modules (inbox/challenges/governance/
    programs/lab/ch9/ch2 — see §5).
  - Outputs: `(new_section_state, team_records)` where `team_records` follows §4; raises
    `DecisionError`/`SimulationError` with business-readable reason on invalid/over-budget
    decisions and leaves prior state unchanged (operate on copy or validate first).
  - No database, no API, no clock, no randomness, no pack-identity branching.
  - All prototype test invariants from
    `backend/prototype/competitive_model/tests/test_competitive_model.py` must hold for the
    0.9 pack and 9 units (Conservation, statements, zero-sum share shift, flex A/B no
    spillover, strategy veins, objective gates/unlock/over-budget, every decision field,
    addons, data actions, train/hire/programs, explanation bridges, diagnostics, change
    overload, excess inventory).
  - Every accepted decision/field listed in §5 must have a formula effect.

## 3. Round sequence (WIRE-02/03)

Follow spec §5 exactly, with the production pack data:

1. Board grant ($1.5M/rnd, carry-forward envelope) + apply decisions atomically
   (strategy/objectives first → data → existing training → hires → programs → buys →
   recurring pending capex/support/IT opex/cleansing costs → depreciation).
2. Data quality update (govern/cleanse/audit + existing governance policy hooks).
3. Coherence and capability offers; internal unit market (change load/fatigue, support,
   appeal, Bass adoption, potential vs available, realised work shares, trust).
4. Evidence attributes + provisional KPIs; supplier evidence; provisional material price;
   commercial agent price policy.
5. Customer clearing: segment Bass-shaped potential, ideal-point utility, closed choice
   shares with inertia, exact per-segment own/rival/incumbent/inertia bridges, demand.
6. Forecast/plan; closed supplier capacity clearing (standing, terms, scarcity); operations
   agent; ±flex band; no spillover; sales/lost/inventory/turns.
7. Final KPIs; ledger postings; statements (income/BS/CF); emergency debt if cash < 0.
8. Common-yardstick BSC, ranks/competitive advantage, score/share/demand/P&L bridges,
   diagnostics, value ledger; update prior-market cache and histories.

Support ratio is planned on a one-round lag (previous realised adoption) as prototype.
All bridge checks must be < 1e-6.

## 4. Round record and student-view contract

Each team round record (stored in `TransformationRoundV1.results[team_id]["record"]` and
returned by the pure engine) must contain at least the prototype keys:

- Identity/score: `round`, `firm`, `firm_name`, `strategy`, `objectives`, `kpis`,
  `kpi_indices`, `perspectives`, `firm_score`, `rank`, `competitive_advantage`,
  `kpi_contributions`, `capabilities`, `cap_offer`, `cap_sources`, `strategy_coherence`,
  `option_meta`, `customer_attributes`, `supplier_evidence`, `shares`, `choices`,
  `demand`, `share`, `potential_sales`, `price`, `price_factor`, `cost_advantage`.
- Statements/ledger: `income_statement`, `balance_sheet`, `cash_flow`, `trial_balance_sum`.
- Operations/supply/internal: `ops`, `suppliers`, `units`, `support_ratio`,
  `support_hours`, `support_need`, `coherence`, `program_flags`, `traces`, `live_option_costs`,
  `in_flight`, `budget_left`, `survival_warning`.
- Explanation: `bridges.share` (segments + total with own/rival_teams/incumbents/inertia/
  mix_residual/check), `bridges.demand` (pool_growth/share_effect/check), `bridges.pl`
  (line deltas + operating_profit_delta + check), `bridges.score`
  (perspective_contributions/kpi_contributions/check), `value_ledger`, `decision_trace`.
- **Compatibility aliases:** WIRE-03 must inventory existing consumers
  (`app/transformation/present.py`, `company.py`, `runtime.py`, `why.py`, `api/runtime_*`,
  `Debrief`/Dashboard payloads, existing 0.8 tests) and either provide the legacy record
  aliases they read (e.g. `revenue`, `operating_profit`, `gross_margin`, `demand`, `sold`,
  `K5_share`, `K11_yield`, `K8_on_time`, `K15_ap_match`, `K16_close_days` as applicable) or
  update those consumers in the same module (WIRE-03) with tests. No silent breakage; 0.7/0.8
  code paths must remain unchanged when the `competition` block is absent.
- `GET /api/instances/{id}/transformation` student view must additionally expose a
  `competition` payload (or extend existing keys without breaking 0.8): baseline with
  common index, industry board with differentiated starting shares/postures, stakeholder
  strip (customers, suppliers, employees, internal units, owners/regulators), statement
  summaries, explanation bridge/diagnostics for the latest round, and the existing history.
  Exact shapes are settled in WIRE-03's spec and must be frozen before WIRE-05 starts.

## 5. Commands and 0.8 feature compatibility

New/updated commands in `app/simulation/types.py` + transformation sheet:

- **`model_strategy`** (category `transformation`, op `model_strategy`, required
  `strategy` ∈ 4 strategies) is the persisted strategy decision for 0.9. Legacy
  `declare_strategy` remains for 0.7/0.8; the new Strategy screen saves `model_strategy`.
  Change rules (free through R2, one paid change R3–R5 cost $0.48M + 2-round disruption,
  locked from R6) as prototype.
- Prototype commands `model_objectives`, `model_buy`, `model_data`, `model_training`,
  `model_hire`, `model_program`, `model_supply_chain`, `model_request_response`,
  `model_governance`, `model_lab`, `model_challenge_response` keep their existing sheet
  shape. New pack decisions must be validated and refused atomically (state unchanged).
- **Existing 0.8 `model_buy` optional fields** that the prototype did not use — `tier`,
  `licences`, `training_format`, `training_provider`, `training_hours`, `training_practice`,
  `training_coach`, `rollout_project_team`, plus existing `model_training` optional fields,
  `model_program.target`, `model_lab.config` — must be kept only if each has a real
  formula effect in 0.9. Otherwise the 0.9 UI/config must disable/hide that field and it must
  be listed in `dod.md` for user approval. No cosmetic field may survive.
- Existing 0.8 feature modules must be wired to real inputs/effects in 0.9 (or explicitly
  disabled with approval, listed in `dod.md`):
  - `governance.py` (policy fields ownership/access/quality_gate/retention/audit_cadence +
    recurring audit + file-silo diagnostics): map policy to data-quality drift/cleanse/
    compliance/trust/audit-report inputs; every option must affect formulas or be disabled.
  - `inbox.py` requests (`model_request_response`): apply error/KPI/adoption/trust effects
    to the new state and include in explanation records.
  - `challenges.py` (`model_challenge_response`): apply costs/delays/KPI/turnover/NPS/
    error/adoption effects in the new state; delay affects in-flight go-live.
  - `programs.py` (PB-01..PB-08, `model_program`): map programmes to change credits,
    adoption/diffusion, trust, lead-time/slip, alignment or KPI effects; keep `target`.
  - `lab.py` (LB-01..LB-04, `model_lab`): map lifecycle and deployed effects to
    capabilities/KPIs/costs or disable with approval.
  - `ch9.py` (bullwhip/signal sharing, CRM): map supply-chain policy to supplier
    visibility/collaboration/stability and supply clearing; keep bullwhip diagnostic.
  - `ch2.py` (TPS/MIS/DSS/ESS/KMS roles, derived caps): map derived DSS/ESS levels into
    capabilities or disable with approval.
  - `objectives.py` gates/unlocks/competitive advantage: keep 4 objectives, gates,
    survival baseline and derived leader/contender/follower, merged with competition
    coherence.
- `present.py`/runtime/persona/inbox/challenge views must remain grounded in real engine
  facts; no AI narration may produce scores.

## 6. Scoring, explanation and calibration

- Common BSC yardstick for all firms (same perspectives/weights/scales/normalization);
  baseline normalized firm index identical for identical starting profiles. Strategy acts
  causally (fit/coherence/agents), not via different score weights.
- KPI floors/targets/weights are pack data, not hardcoded; WIRE-04 may tune them in the
  build script within the calibration protocol. No production test may hardcode final
  prototype scores (0.8159 etc.) as calibration truth; tests assert invariants/ordering and
  the documented calibration bands.
- Every record's `bridges.score`, `bridges.share.total`, `bridges.demand`,
  `bridges.pl` checks must be < 1e-6. Diagnostics must fire for: in-flight lag, low
  coherence/strategy fit, change overload, support shortfall, stalled/unused adoption,
  stockout, excess inventory, supplier tightness/constraint, rival outpace, floor/ceiling.
- Explanation payload returned by API must let a student answer "why did/didn't my
  decision move this KPI/score?" with numeric bridges (own vs rivals vs incumbents vs
  inertia vs pool/mix; P&L lines; score KPI contributions; unit/supplier constraints).

## 7. Scope and safety invariants (tested)

| Invariant | Falsification check |
|---|---|
| 0.7/0.8 packs/digests unchanged | `git diff <baseline> -- backend/packs/quellis_transformation backend/packs/quellis_transformation_080` empty; existing digest tests pass |
| No engine branch on casepack identity | `git grep -nE 'pack_key *==|pack_version *==' backend/app/transformation backend/app/simulation` no new identity branches |
| No production writes in builds | test/script URLs only disposable/localhost; `git grep -n 'mis-sim.camdani.com' backend/tests backend/scripts` no new production targets |
| Every accepted decision/field non-cosmetic | paired-run effect matrix tests (WIRE-02/WIRE-03/WIRE-04) fail on a planted no-op field |
| Closed pools | shares sum to 1 per segment; supplier alloc sums to min(capacity, want); internal work share sums to 1 |
| Statements tie | BS balanced, CF reconciles, trial balance 0, inventory/RE roll-forward |
| Atomic refusals | over-budget/invalid/locked decisions leave state unchanged |
| 0.8 behaviour preserved | existing 0.7/0.8 test suites unchanged and green |
| No student engine vocabulary | screens/API copy checks (WIRE-05 + existing govern checks) |
| Responsive/no errors | WIRE-05 Playwright proof zero console errors at 1440/1280/1024/720 |
