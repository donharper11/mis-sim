# WIRE-01 — Competitive pack content and validation

**Wave:** 1 · **Depends on:** none · **Baseline:** `e6cb09c`
**Author:** wiring dispatch · **Date:** 2026-12-20

## Read first (in full)

- `design/17-competitive-causal-model-spec.md`
- `backend/prototype/competitive_model/pack.yaml`
- `backend/packs/quellis_transformation_080/transformation.yaml` (read-only source of truth for 42 options, 9 units, 5 add-ons, 4 objectives, strategy keys, inbox/challenges/programs/lab/governance data)
- `backend/scripts/build_transformation_content.py`, `backend/scripts/build_quellis_pack.py`, `backend/scripts/register_transformation_080.py`
- `handoffs/competitive-wiring-2026-12-20/CONTRACTS.md` §1 and §5

## Purpose

Author the new pack version `quellis_transformation@0.9.0`: a superset of 0.8.0 content
with one generated `competition:` block carrying the authored tables for the competitive
causal model. The model engine is not built here — this module delivers content, loader
and validation that the engine and runtime agents consume.

## In scope

1. **New pack version 0.9.0**
   - Generate from the same build scripts used for 0.8.0 (do not hand-edit generated YAML).
   - Keep all 0.8.0 content blocks intact (options, unlocks, data, hiring, governance,
     inbox, challenges, programs, lab, scripts, etc.) so 0.9.0 is a superset.
   - Do **not** modify `backend/packs/quellis_transformation/` (0.7.0) or
     `backend/packs/quellis_transformation_080/` (0.8.0), their digests, or their tests.
   - Add a registration/refresh script for 0.9.0 only if needed; it must refuse digest
     changes once bound and must never run against production in this module.
2. **`competition:` block** (top-level key in 0.9.0 `transformation.yaml`) with the
   prototype `pack.yaml` schema, adapted to production facts:
   - `meta` (rounds 10, currency, volume unit).
   - `constants`: market, plant, finance, support, training, rollout assets, data,
     programs (technical college, change sprint), change, strategy/objective coherence.
   - `strategies`: same 4 keys as 0.8 `display.strategy_notes`
     (`cost_leadership`, `differentiation`, `customer_supplier_intimacy`, `focus_strategy`)
     with `family_weights`, `objective_fit`, `segment_affinity`, `price_policy`.
   - `objectives`: same 4 keys as 0.8 selectable objectives
     (`operational_excellence`, `innovation`, `customer_supplier_intimacy`,
     `improved_decision_making`) with competition family weights and descriptive fit.
   - `addons`: map all **5** production add-ons (`integration`, `analytics`, `automation`,
     `security`, `mobile_portal`) to capability bonuses, capex/opex and levels; align with
     0.8 `decision_fields.addons` so costs/bonuses do not drift. Competition cap bonuses
     may be derived from the add-on's existing `caps` table.
   - `options`: an entry for **all 42** `transformation.yaml` option keys. Each entry
     includes existing option facts (capex, opex, lead, caps, gates/unlocks) plus
     competition attributes: `family_mix` (sums to 1), `unit_scope` (maps to the 9 units,
     sums to 1 or a valid subset), `change_load`, `service_life`, `requires_live`,
     `max_error` where applicable. Existing costs/caps/objective gates/unlock rules must
     match the base tables exactly (validator asserts equality; derive both from one
     source).
   - `unit_groups`: all 9 production units with pools 30/90/22/30/24/35/12/16/14 (total
     273), authored change capacity, workaround baseline, support requirement behaviour.
   - `unit_cap_prefs`: fit of each of the 9 units for the capability keys used by the
     model; workaround baseline / legacy appeal per unit.
   - `segments`: 4 segments (Volume OEM, Premium ESS, Service & Industrial, Innovation & EV)
     with the prototype values (Bass p/q, market growth max, affinity, β, inertia, ideals,
     weights).
   - `suppliers`: 3 suppliers (Northfield, Baylin, Corrow) with capacity shares, growth,
     allocation power, scarcity events, list shares, weights, price/preferences.
   - `incumbents`: Meridian Energy Group and Atlas Power Cells with evidence attributes and
     drift (display names must match 0.8 `display.incumbents`).
   - `data`: entities/errors/cap_entity/actions aligned with production 0.8 data entities
     (all 6 entities; map entity keys to production names).
   - `kpis` and `perspectives`: all prototype KPI keys with perspective, weight, low/high,
     relative flag, step and shadow value; 4 perspectives at 0.25 each. Every display KPI
     used by 0.9 views must resolve to a KPI entry.
3. **Validation**
   - Extend/add a validator (e.g. `backend/app/transformation/competition_content.py` or the
     existing content validator, agent to inspect) with the rules in CONTRACTS §1.
   - Invalid competition block must fail load with actionable business-readable errors.
   - `check_content` must remain valid for 0.7/0.8 packs that have no `competition` block.
4. **Tests** `backend/tests/test_competition_pack.py`
   - 0.7 and 0.8 pack digests identical to baseline; existing pack tests unchanged.
   - 0.9 pack loads/validates; digest is deterministic across repeated builds.
   - All 42 options, 9 units, 5 add-ons, 4 strategies, 4 objectives covered.
   - Every competition option's cost/caps/gates match base option tables.
   - Validator rejects planted defects (missing option, bad unit key, weights not summing,
     cap key absent, negative constant, extra unknown key in strict sections).
   - No engine code branches on case identity.

## Out of scope

- Engine formulas/round progression (WIRE-02/03).
- Runtime persistence, API, scoring, explanation payload (WIRE-03).
- Calibration tuning beyond porting prototype values (WIRE-04).
- Registering/binding 0.9.0 into production or touching Sections A/B/C.

## Settled decisions

1. Same pack key, version `0.9.0`; no mutation of 0.8.0. If the registry/loader cannot
   represent a same-key new version, STOP and report rather than forking the key.
2. 9 real production units, not 4 prototype groups; 5 add-ons; 42 options.
3. `competition:` is a top-level block in generated `transformation.yaml` (single digest
   surface); not a separate file.
4. Strategy and objective keys use the production keys verbatim.

## Pre-flight verification register

| # | Claim | Check | Expected |
|---|---|---|---|
| 1 | Baseline tests pass | `python3 -m pytest backend/prototype/competitive_model/tests -q` | 18 passed |
| 2 | 0.8 pack digest baseline | `sha256sum backend/packs/quellis_transformation_080/transformation.yaml` (and existing digest test) | recorded; unchanged at end |
| 3 | Build scripts generate 0.8 pack | inspect `build_transformation_content.py` / `build_quellis_pack.py`; run generator in dry/temp output | deterministic output matches current 0.8 pack or documented build command |
| 4 | Option/unit/objective/addon counts | `python3 -c "import yaml; p=yaml.safe_load(open('backend/packs/quellis_transformation_080/transformation.yaml')); print(len(p['options']), list(p['units']), len(p['decision_fields']['addons']), list(p['display']['strategy_notes']))"` | 42, 9 units, 5 add-ons, 4 strategies |

## Build phases and verify steps

### Phase 1 — Generator + block authoring
- Extend build pipeline to emit `competition:` into a new 0.9.0 pack without altering 0.8 output.
- Author all tables (option mapping from 0.8 facts + competition attributes; 9 unit groups;
  5 add-ons; segments/suppliers/incumbents/KPIs/constants).
- **Verify:** build twice to temp; digests equal; 0.8 artifacts byte-identical.

### Phase 2 — Loader/validator
- Implement validation + error surface; allow 0.7/0.8 packs with no competition block unchanged.
- **Verify:** unit tests for every validator rule; planted defects fail with readable errors.

### Phase 3 — Pack tests and DoD
- Add `backend/tests/test_competition_pack.py`; run relevant existing pack/registry tests.
- **Verify:** `PYTHONPATH=backend python3 -m pytest -q tests/test_competition_pack.py` green; existing 0.8 pack tests green; no production writes.

## Definition of Done (create dod.md with this table)

| Item | Evidence required |
|---|---|
| 0.9.0 generated by build scripts; 0.8.0/0.7.0 unchanged | commit diff + digest commands |
| `competition:` block complete (42 options/9 units/5 add-ons/4 strategies/4 objectives/4 segments/3 suppliers/2 incumbents/KPIs) | counts command output |
| Option costs/caps/gates equality checks pass | test names/output |
| Validator rejects planted defects | test names/output |
| 0.7/0.8 existing pack/validator tests pass | pytest summary |
| No cross-contamination: no engine identity branch, no production write | grep evidence, script review |
| Open deviations/blockers listed | notes in dod.md |

## Handoff to next module

WIRE-02 consumes the 0.9.0 `competition:` block. WIRE-03 consumes the loader/validator.
Report the exact pack path, block top-level keys and any schema deviations in `dod.md`.
