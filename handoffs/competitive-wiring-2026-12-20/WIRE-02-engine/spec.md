# WIRE-02 — Competitive engine and ledger libraries (pure)

**Wave:** 1 · **Depends on:** none to start; final verification against WIRE-01's 0.9 pack
**Baseline:** `e6cb09c`
**Author:** wiring dispatch · **Date:** 2026-12-20

## Read first (in full)

- `design/17-competitive-causal-model-spec.md`
- Entire prototype package `backend/prototype/competitive_model/` — especially `model.py`,
  `ledger.py`, `scoring.py`, `explain.py`, `pack.yaml`, `demo.py`,
  `tests/test_competitive_model.py` (reference behaviour at `e6cb09c`)
- `handoffs/competitive-wiring-2026-12-20/CONTRACTS.md` §2, §3, §4, §6, §7
- `backend/app/transformation/model.py` (read-only: existing Team state/decision naming and
  0.8 conventions to stay compatible with)

## Purpose

Port the prototype's deterministic engine and double-entry ledger into pure production
modules under `backend/app/transformation/` that operate on the 0.9 pack's `competition`
block. No database, API, FastAPI, clock, randomness, or casepack-identity branching.
WIRE-03 will embed these modules in the real runtime and connect existing 0.8 modules via
the external-effects hooks defined below.

## Deliverables

1. **`backend/app/transformation/ledger.py`**
   - Port prototype `Ledger` (accounts, posting validation, balance/trial balance,
     income statement, balance sheet, cash flow).
   - Keep statement shapes from CONTRACTS §2 exactly.
   - Add compact JSON state: `to_state() -> dict` (cumulative balances only) and
     `from_state(state) -> Ledger`; per-round `entries` stay in round records, not in future
     carried state. Posting flow categories: `operating`, `investing`, `financing`, `noncash`.
   - Operating profit excludes one-time `change_expense`; it is reported on
     `operating_profit_after_change`; tax = 20% of positive pre-tax; emergency debt funds
     negative cash at 10%/round (opening-debt interest) and sets survival warning.

2. **`backend/app/transformation/competition.py`** (split into `competition/` package only
   if needed for readable size)
   - Entry points (JSON-serialisable inputs/outputs):
     - `new_competition_section(content, teams, incumbents=None) -> section_state`
     - `run_competition_round(content, section_state, decisions_by_team, external_effects=None) -> (new_section_state, records_by_team)`
     - `DecisionError` (or the existing transformation error class; choose and document).
   - `content` is the 0.9 `competition:` block or the prototype `pack.yaml` (same shape) —
     the engine must be fully data-driven from it.
   - Port all mechanics from prototype `model.py`/`scoring.py`: coherence, data actions,
     option purchases/rollout/training/cutover/redesign/rights/sponsor/power/incentives and
     add-ons, programmes/hires/existing training, data quality, internal unit market
     (change credits/fatigue, support ratio one-round lag, Bass adoption, potential vs
     available, trust, work shares), evidence attributes, commercial agent price policy,
     customer clearing with inertia and exact bridges, supplier closed clearing and terms,
     forecast/plan/supply-limited production, flex band/no spillover, KPI formulas, common
     BSC scoring, ranks/competitive advantage, score/share/demand/P&L bridges, diagnostics,
     value ledger, decision trace.
   - **Real scale:** generic over the content's 9 units, 42 options, 5 add-ons, 4
     strategies, 4 objectives, 4 segments, 3 suppliers, 2 incumbents — no hardcoded
     prototype lists. Prototype tests must be ported to the 9-unit/42-option content (use
     production unit keys in assertions).
   - **Atomic refusals:** invalid, gated, locked, duplicate, or over-budget decisions raise
     with business-readable text and leave input state unchanged (copy-then-commit).
   - **Generic option attributes:** support `family_mix`, `unit_scope`, `change_load`,
     `service_life`, `requires_live`, `max_error`, add-on cap bonuses, and objective
     gates/unlocks exactly as the 0.9 block supplies. Reject unknown option/unit/cap/strategy
     keys at load or run with a clear error.
   - **Generic hires/programmes:** use the authored `hires` and `programs` tables rather than
     hardcoding the prototype's two programmes / one hire kind. Engine applies fields such
     as `support_hours`, `lead_reduction`, `active_rounds`, `change_capacity_bonus`,
     `trust_bonus`, `turnover_bonus`, and generic `effects` supplied in content. If a hire
     kind or programme has no formula effect, the engine/module must raise at load (not
     silently accept a cosmetic item).
   - **External-effects hooks** for WIRE-03 to pass existing-0.8-module outcomes into the
     round without WIRE-02 importing those modules:
     ```python
     external_effects = {
       team_key: {
         "error_deltas": {entity: float},              # before data-quality step
         "kpi_deltas": {kpi_key: float},               # after raw KPI calc, before scoring
         "customer_attr_deltas": {attr: float},        # before customer clearing
         "supplier_evidence_deltas": {attr: float},    # before supplier clearing
         "unit_trust_delta": float,                    # applied to all units (or dict by unit)
         "unit_adoption_delta": float,                 # one-time diffusion shock (clamped)
         "change_capacity_bonus": float,               # additive multiplier for this round
         "lead_slip": {option: int},                   # pushes go-live later
         "budget_debit": float,                        # charged inside transformation envelope
         "cost_events": [{"amount": float, "line": "change_expense"|"operating", "description": str}],
         "notes": [str],                               # appended to decision trace/diagnostics
       }
     }
     ```
     Apply hooks in the order listed; echo them in `decision_trace` and include in the
     relevant bridge residual/explanation where applicable. Missing/empty effects = no-op.
     Every hook must be covered by a test proving it changes state/outcome.

3. **Tests**
   - `backend/tests/test_transformation_ledger.py`: balanced entries, trial balance,
     statement tie-out, cash reconciliation, inventory/retained-earnings roll-forward,
     emergency debt, compact `to_state`/`from_state` round-trip, NaN guard.
   - `backend/tests/test_competition_engine.py`: port every prototype test invariant plus:
     - all 42 options purchasable on a legal script and each moves at least one capability,
       KPI, cost, adoption, share or statement line (no-op option fails);
     - all 5 add-on families and all buy fields move outcomes;
     - all 9 units non-cosmetic (each unit has authored preferences and can adopt/stall);
     - generic hires/programmes: every authored hire kind and programme either moves an
       outcome or is rejected at load;
     - external-effects hooks each demonstrably change results;
     - atomic refusals for every invalid/gated/over-budget/locked case;
     - conservation, zero-sum, flex A/B, statement/bridge checks < 1e-6, diagnostics.
   - Reference suite stays green: `python3 -m pytest backend/prototype/competitive_model/tests -q`.

## Out of scope

- Persisting state in DB/round JSON, atomic service round wrapper, API endpoints, presenter
  views, `model_strategy` command registration (WIRE-03).
- Authoring pack tables (WIRE-01).
- Calibration bands / final tuning (WIRE-04).
- Frontend.

## Settled decisions

1. The engine consumes the 0.9 `competition` block as its complete content; it does not
   import `app.transformation.governance/inbox/challenges/lab` etc. WIRE-03 translates those
   into `external_effects` or owns any additive bridge.
2. Real units = the 9 production unit keys; real options = 42; add-ons = 5.
3. Ledger state is compact balances; entries live per round record.
4. Engine returns pure JSON-serialisable state and records; no classes exposed across the
   boundary that cannot round-trip through JSON.
5. `DecisionError`/exception text uses business language (e.g. "over transformation budget
   by $0.05M"), never Python tracebacks or engine keys alone.

## Pre-flight verification register

| # | Claim | Check | Expected |
|---|---|---|---|
| 1 | Prototype reference passes | `python3 -m pytest backend/prototype/competitive_model/tests -q` | 18 passed |
| 2 | Prototype demo runs clean | `PYTHONPATH=backend/prototype python3 backend/prototype/competitive_model/demo.py | tail -8` | scores and invariants pass |
| 3 | WIRE-01 pack present if merged | check `backend/packs/quellis_transformation_090/transformation.yaml` (or path from WIRE-01 dod) | competition block with 42 options/9 units; otherwise note dependency and use prototype pack during development |
| 4 | Existing modules import boundaries | `git grep -n "from app.api\\|import fastapi\\|import sqlalchemy" backend/app/transformation` | no new DB/API imports in these pure modules |

## Build phases and verify

### Phase 1 — Ledger module + tests
- Port/ledger with compact state and statement helpers.
- **Verify:** `PYTHONPATH=backend python3 -m pytest -q tests/test_transformation_ledger.py`.

### Phase 2 — Pure engine core
- Port model/scoring/explain mechanics generically over content.
- **Verify:** ported engine tests on prototype pack (adapter fixture) and, once WIRE-01 is
  merged, on 0.9 pack; all invariants < tolerance.

### Phase 3 — Generic coverage + hooks + no-cosmetic matrix
- Add 42-option/9-unit/5-addon coverage tests, hire/programme coverage, external-effects
  hook tests, refusal atomicity.
- **Verify:** `PYTHONPATH=backend python3 -m pytest -q tests/test_competition_engine.py`.

## Definition of Done (create dod.md)

| Item | Evidence required |
|---|---|
| Ledger module + compact state + statement tests | pytest output |
| Engine pure (no DB/API imports), JSON round-trip | import grep + test output |
| All prototype invariants ported and green on 0.9 pack | test names/output |
| 42 options / 9 units / 5 addons / hire kinds / programmes non-cosmetic | matrix test output |
| External-effects hooks all tested | test names/output |
| Atomic refusals verified | test output |
| Prototype reference suite + demo still pass | command output |
| WIRE-01 integration (or documented blocker) | merge/rebase note + test output |

## Handoff to next module

Document in `dod.md`: module import paths, exact entry-point signatures, `external_effects`
keys implemented, any content fields added beyond prototype, and the command that runs the
ported suite. WIRE-03 builds its runtime bridge against this contract only.
