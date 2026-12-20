# WIRE-03 — Runtime integration, scoring and explanation API

**Wave:** 2 · **Depends on:** WIRE-01 (0.9 pack), WIRE-02 (pure engine + ledger)
**Baseline:** `e6cb09c` + merged WIRE-01 + merged WIRE-02
**Author:** wiring dispatch · **Date:** 2026-12-20

## Read first (in full)

- `design/17-competitive-causal-model-spec.md`
- `handoffs/competitive-wiring-2026-12-20/CONTRACTS.md` (all sections)
- WIRE-01 and WIRE-02 `dod.md` + entry-point signatures
- Current transformation code: `backend/app/transformation/{model,present,company,runtime,score,why,objectives,governance,inbox,challenges,programs,lab,ch2,ch9}.py`
- `backend/app/api/runtime_transformation.py`, `backend/app/simulation/types.py`, runtime/service/model persistence for `TransformationRoundV1` and section state
- `frontend/src/pages/Debrief.jsx`, Dashboard/Design screen payload consumers (read-only contract check)

## Purpose

Make the competitive causal model the real 0.9 transformation runtime: persist its state,
run it atomically in the existing round lifecycle, accept and validate its saved decisions
through the transformation sheet, surface common-yardstick scoring and explanation bridges
through the API/presenter layer, and connect existing 0.8 modules through WIRE-02's
external-effects hooks — without changing 0.7.0/0.8.0 behaviour.

## In scope

1. **New sheet decision: `model_strategy`**
   - Add to `simulation/types.py` command allowlist/validation (category `transformation`)
     and sheet/runtime handling: required `strategy` in the 4 production strategy keys.
   - Persist in the sheet atomically with objectives/buys; change rules per spec (free
     through R2; one paid change R3–R5 $0.48M + disruption; locked from R6).
   - Keep legacy `declare_strategy` unchanged for 0.7/0.8.
   - Add tests for save/patch/round/refusal; invalid strategy refused with business text.

2. **Engine selection by content, not identity**
   - When loaded transformation content contains a `competition` block, the round runner
     uses WIRE-02 engine + ledger; when absent, the existing 0.7/0.8 engine path is
     untouched. No `pack_key == ...`/version identity branching.
   - Support **any team count** (1–6+) and AI rival teams in 0.9 scripts; no hardcoded four
     teams. Incumbents remain fixed market actors.
   - Section initialisation (first advance / ensure) computes baseline KPIs, baseline
     normalized index (identical for identical profiles), start shares/revenue, histories,
     incumbents; persists it so reload/advance is deterministic.

3. **State and round persistence**
   - Store the engine's JSON section/team competition state in the existing section/team
     JSON state carried by `TransformationRoundV1` (add fields to Team/Section state or a
     nested `competition_state`; round-trip through existing `team_to_json`/`team_from_json`
     or equivalent). Use WIRE-02 compact ledger state; do not duplicate cumulative ledger
     entries in every future snapshot.
   - Round records stored per team in `TransformationRoundV1.results` include CONTRACTS §4
     keys (statements, operations, units, suppliers, attributes, bridges, diagnostics,
     value ledger, decision trace, budget, survival warning).
   - Atomicity: invalid sheet decisions refuse before mutation; within an advance, a refused
     round leaves prior state/history unchanged (reuse existing service transaction
     patterns). Replaying the same round from the same state + decisions yields identical
     records (deterministic).
   - Instance scoping: all new persisted rows/queries carry `instance_id`; no cross-instance
     leakage.

4. **Decision & 0.8 feature compatibility (no cosmetic fields)**
   - Map existing sheet commands and all `model_buy`/`model_training`/`model_program`/
     `model_lab`/`model_supply_chain`/`model_request_response`/`model_governance`/
     `model_challenge_response` fields to real engine inputs. Audit every optional field
     declared in `simulation/types.py` / transformation content; write the mapping table in
     `dod.md` (field → formula/hook). Any field/feature not mapped must be explicitly
     disabled in 0.9 (validation rejects/sheet hides) and listed for user approval.
   - Wire existing 0.8 modules into WIRE-02 `external_effects` (or additive engine hooks if
     unavoidable; document):
     - `governance.py`: policy choices, recurring audit cadence, audit findings, file-silo
       diagnostics → error deltas, compliance/trust, costs, notes.
     - `inbox.py`: `model_request_response` outcomes → error/KPI/trust/cost/notes effects;
       update request state deterministically.
     - `challenges.py`: `model_challenge_response` → cost, KPI/trust/turnover/NPS/error
       effects, option lead slips for delays; no double application.
     - `programs.py`: all PB programmes (`model_program`, `target`) → programme effects,
       active/expired/cancel lifecycle; map each programme to non-cosmetic fields.
     - `lab.py`: LB-01–04 configure/test/deploy lifecycle → capability/KPI/cost/adoption/
       supplier effects or disable with approval.
     - `ch9.py`: signal-sharing policy / CRM roles / bullwhip diagnostic → supplier
       visibility/collaboration/stability and capability/evidence effects.
     - `ch2.py`: TPS/MIS/DSS/ESS/KMS roles and derived caps → capability/evidence effects.
     - `objectives.py`: objective gates, unlocks, survival baseline, derived competitive
       advantage, merged with competition strategy coherence.
   - `objective` gates/unlocks enforced by engine content; ensure objective selection
     persistence matches `model_objectives`.

5. **Scoring, ranks and student view**
   - Use WIRE-02 BSC output only for 0.9: common yardstick, common weights, baseline equal,
     peer ranks and derived competitive advantage; expose absolute KPIs + relative standing.
   - Preserve legacy scoring/records for 0.7/0.8 untouched.
   - Update `present.py` / `company.py` / `runtime.py` / `why.py` / `score.py` /
     `runtime_transformation.py` / any debrief/summary builders to consume 0.9 records:
     either provide compatibility aliases required by existing UI/tests or update the
     consumers in the same branch. Inventory every consumer with `git grep` and report.
   - Extend the student transformation view with a `competition` payload:
     - `baseline` (common index + starting posture)
     - `industry_board` (teams + incumbents, differentiated starting shares/postures)
     - `stakeholder_strip` (customer segments, suppliers, employees, internal units,
       owners/board, regulators/community)
     - `latest` statements (income/BS/CF) + `bridges` + `diagnostics` + `value_ledger`
     - `history` series needed by Dashboard/Debrief.
     Freeze the exact JSON shape in `dod.md` for WIRE-05.
   - Student-facing strings/API labels use business language; no engine keys/raw dict dumps.
   - Preserve auth/scope/instructor endpoints; new data exposed only for the caller's
     instance/section.

6. **Tests**
   - New integration suite (e.g. `backend/tests/test_competition_runtime.py`):
     - create section on 0.9 pack, save sheet (`model_strategy` + objectives + buys etc.),
       advance 10 rounds, reload from persisted state after each round, continue; compare
       to uninterrupted run (byte/float-identical records).
     - multi-team (3 and 6 teams) + AI rivals; instance isolation canary; auth canary.
     - statements/bridges/diagnostics present in API view and round results.
     - 0.7/0.8 existing transformation/API/calibration tests unchanged and green.
     - Each `model_*` command and existing 0.8 feature mapping either has a paired-run test
       showing an outcome change or is listed as disabled with approval evidence.
     - Refused decision leaves sheet/state unchanged.
   - Record test counts/commands in `dod.md`.

## Out of scope

- Frontend screens/components (WIRE-05).
- Final calibration targets and rival scripts (WIRE-04; coordinate on 0.9 scripts but do not
  block integration on tuning).
- Production binding/switch/deploy; modifying 0.7/0.8 packs or existing 0.7/0.8 tests.
- AI narration of scores (any existing AI controls must stay grounded in real records).

## Settled decisions

1. `model_strategy` is the 0.9 strategy command; legacy `declare_strategy` untouched.
2. Content-driven engine selection (`competition` block present); no pack identity branch.
3. 0.9 round records carry both new competition fields and compatibility aliases needed by
   existing presenters; consumers updated in this module where aliases are not desirable.
4. Ledger balances persisted compactly; round entries stored in that round's record.
5. Existing 0.8 feature fields are mapped or explicitly disabled with user approval — never
   accepted cosmetically.
6. 0.9 view payload is additive under a `competition` key; 0.8 payload consumers unchanged.

## Pre-flight verification register

| # | Claim | Check | Expected |
|---|---|---|---|
| 1 | Baseline docs/prototype | `git log -1 --oneline`; `python3 -m pytest backend/prototype/competitive_model/tests -q` | packet baseline + 18 passed |
| 2 | Dependencies merged | WIRE-01/WIRE-02 modules/tests present on branch; their suites pass | present + green |
| 3 | Existing 0.8 focused tests baseline | `cd backend && PYTHONPATH=. python3 -m pytest -q tests/test_transformation_080_calibration.py tests/test_transformation_calibration.py tests/test_transformation_golden.py` | baseline recorded (2 passed + current) |
| 4 | Command inventory | `git grep -n "model_buy\\|model_program\\|model_lab\\|model_supply_chain\\|model_governance\\|model_request_response\\|model_challenge_response\\|model_objectives\\|model_strategy" backend/app` | list recorded for mapping table |

## Build phases and verify

### Phase 1 — Persistence and round runner (0.9 only)
- New sheet command `model_strategy`; content-driven engine selection; section baseline;
  state carry/reload; 10-round integration on 0.9 pack; atomic refusal.
- **Verify:** 10-round reload-equals-uninterrupted test; multi-team/instance isolation test.

### Phase 2 — Scoring, record compatibility, API payload
- Wire BSC/ranks/bridges/diagnostics into records; update presenters/views and API;
  preserve 0.7/0.8 paths.
- **Verify:** API payload tests; existing 0.8 presenter/API tests green; new student view
  contains baseline/industry/stakeholders/statements/bridges/diagnostics.

### Phase 3 — Existing 0.8 modules via hooks
- Map governance/inbox/challenges/programs/lab/ch2/ch9/objectives; complete field mapping
  table; disable unmapped fields only with approval; paired-run tests per command/feature.
- **Verify:** mapping table complete; paired-run tests pass; existing 0.8 suites unchanged.

## Definition of Done (create dod.md)

| Item | Evidence required |
|---|---|
| `model_strategy` saved/validated/atomic + change rules | pytest output + API example |
| 0.9 content-driven engine selection; 0.7/0.8 paths unchanged | code diff + 0.8 tests |
| State persisted/reloaded; 10-round replay identical | test output |
| Works for 3- and 6-team sections + AI rivals; instance scope | test output |
| Records + API `competition` payload complete; shape frozen | payload sample/test |
| All 0.8 feature/command fields mapped or disabled with approval | mapping table in dod.md + paired tests |
| Existing 0.8 focused/full relevant tests green | pytest summaries |
| No cosmetic field/command; no engine identity branch; no production write | grep + tests |
| Known deviations/blockers listed | notes in dod.md |

## Handoff to next modules

WIRE-04 takes the 0.9 pack/engine calibrated values and runtime scripts; WIRE-05 takes the
frozen API `competition` payload shape and copy from `dod.md`.
