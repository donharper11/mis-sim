# WIRE-04 — Calibration, rival scripts and regression gates

**Wave:** 3 · **Depends on:** WIRE-03 (integrated 0.9 runtime); builds on WIRE-01/02/03
**Baseline:** baseline commit + merged WIRE-01/02/03
**Author:** wiring dispatch · **Date:** 2026-12-20

## Read first (in full)

- `design/17-competitive-causal-model-spec.md` (§7 BSC, §9 tests, §11a as-built, §12 open)
- `handoffs/competitive-wiring-2026-12-20/CONTRACTS.md` (§6, §7)
- WIRE-01/02/03 `dod.md` and the frozen 0.9 pack/engine/runtime entry points
- Prototype demo results and test matrix (`backend/prototype/competitive_model/`)
- Existing calibration harness/tests (`backend/app/transformation/calibrate.py`,
  `backend/tests/test_transformation_080_calibration.py`,
  `backend/tests/test_transformation_calibration.py`,
  `backend/tests/test_transformation_golden.py`) — read-only for 0.8 behaviour

## Purpose

Turn the provisional 0.9 competitive model into a defensible classroom simulation:
tune pack parameters/KPI scales/rival scripts through the build pipeline, verify no
strategy dominates and misaligned portfolios lose, ensure statements are viable, and add
the regression/non-cosmetic/explanation gate that future changes must pass. **Only 0.9 is
tuned. 0.7.0 and 0.8.0 and their calibration results stay byte-for-byte unchanged.**

## In scope

1. **Calibrated 0.9 content (via build pipeline, never hand-edit generated pack)**
   - Tune parameters in the 0.9 `competition` block: plant/materials/fixed costs, price
     decline/pass-through/premiums, segment sizes/growth/weights, incumbent drift,
     supplier capacity/growth/premiums/scarcity events, option costs/fit/change loads,
     KPI floors/targets/weights, support/change constants, coherence/diversion penalties.
   - Preserve all authored causal structures and the no-cosmetic rule: tuning must not
     make any option/field meaningless or create a dominant default.
   - Keep the 0.9 pack build deterministic and the validator green; 0.8 digest untouched.

2. **AI rival scripts for 0.9**
   - Author deterministic 0.9 decision scripts for AI rivals (at minimum `competent`,
     `median`, `negligent`; preferably strategy-aligned variants across the 4 strategies)
     that use only valid sheet decisions (`model_strategy`, objectives, buys, data,
     training, hires, programmes, etc.) within budget and gates.
   - Ensure scripts remain feasible across 10 rounds and do not exploit an over-budget or
     invalid path; include a misaligned/negligent profile that loses.
   - Keep 0.8 scripts unchanged; 0.9 scripts live in the 0.9 pack/build content.

3. **Calibration harness + tests** `backend/tests/test_competition_calibration.py`
   - **Baseline parity:** all teams with identical starting profiles have the same
     normalized baseline index; differentiated incumbent shares are visible but do not
     change team baseline index.
   - **10-round gates** for 3-team and 6-team sections with AI rivals:
     - deterministic replay; all statements tie; shares/supplier/work shares conserve;
       bridges < 1e-6; no NaN; budget never negative.
     - aligned strategy/objective/portfolio teams beat misaligned teams by the documented
       margin; misaligned cost leader is not top; ranks unique.
     - **no strategy dominance:** across the 4 strategies × rival mixes, every strategy
       can win in some configuration or has a distinct segment/edge; no single strategy
       wins all sections; no default no-decision team wins.
     - **viability:** competent/aligned profiles maintain viable operating margins over
       10 rounds (baseline positive; late-round median op margin not chronically negative;
       emergency debt rare/absent unless negligent); statements remain balanced.
     - **KPI discrimination:** normalized KPI indices use the scale (not everything
       clipped at 0/1); leader/contender/follower bands differentiate.
     - **constraints matter:** supplier tightness, change overload, support shortfall,
       stockout/excess inventory, lag and rival-outpace diagnostics fire in at least one
       scripted scenario each; well-paced scripts avoid permanent crisis.
   - **No-cosmetic sweep:** automated paired-run matrix over every decision op, buy field,
     add-on, data action, hire kind, programme, strategy/objectives change, and every
     external-effects hook; any no-op fails. Include all 42 options: each must move at
     least one capability/KPI/cost/adoption/share/statement line.
   - **Explanation reconstruction:** for every stored round record, score/share/demand/
     P&L bridges reconstruct actuals within 1e-6; diagnostics text/numeric payload covers
     each code path; student-view explanation payload contains no engine-only keys.
   - **0.7/0.8 regression:** existing calibration/golden/pack tests unchanged and green;
     full relevant backend gate passes on disposable DBs.
4. **Calibration report** in `dod.md`: parameter/target bands chosen, measured 3-team and
   6-team results, dominance check evidence, known residual weaknesses, and any decision
   requiring user sign-off (e.g. target bands / rival scripts).

## Out of scope

- Production binding, switching, deployment, live section migration.
- Frontend (WIRE-05; coordinate API payload only if a tuning change alters a displayed value).
- Changing 0.7/0.8 packs, scoring or calibration baselines.
- Adding new game mechanics beyond pack parameters/scripts unless a missing link makes a
  decision cosmetic or blocks an invariant (STOP/report first).

## Settled decisions

1. 0.9 only; 0.8 calibration numbers remain frozen.
2. Calibration parameters live in the build source/pack; no hardcoded magic values in
   engine code; no production test hardcodes prototype demo scores.
3. Rival scripts use valid sheet commands under the transformation budget and objective
   gates.
4. Acceptance is property/band-based as above; any proposed hard numeric band is recorded
   in `dod.md` for user sign-off before being treated as final acceptance.

## Pre-flight verification register

| # | Claim | Check | Expected |
|---|---|---|---|
| 1 | WIRE-03 merged and integration green | run WIRE-01/02/03 verify commands | all pass |
| 2 | 0.8 calibration baseline | `cd backend && PYTHONPATH=. python3 -m pytest -q tests/test_transformation_080_calibration.py` | `2 passed` |
| 3 | 0.9 pack/runtime load | small script creates 0.9 section with 3 teams, runs 1 round | valid records/statements |
| 4 | Existing 0.8 scripts/digests | `git diff e6cb09c -- backend/packs/quellis_transformation backend/packs/quellis_transformation_080` | empty |
| 5 | Prototype reference still green | `python3 -m pytest backend/prototype/competitive_model/tests -q` | `18 passed` |

## Build phases and verify

### Phase 1 — Baseline measurement + rival scripts
- Measure current 0.9 3-team/6-team runs with neutral/archetype scripts; record score
  distributions, margins, clipping, constraint hits, dominance.
- Author valid AI rival scripts; verify 10-round completion.
- **Verify:** scripted runs produce deterministic records and statements tie.

### Phase 2 — Parameter tuning
- Adjust build-source parameters/KPI scales/rival scripts; regenerate pack; rerun
  calibration harness until property bands pass; confirm 0.8 untouched.
- **Verify:** calibration tests green; validator green; 0.8 tests unchanged.

### Phase 3 — Full regression gate + report
- Run targeted + relevant full backend gate on disposable DBs; add calibration tests to
  standard test discovery/guard (coordinate with repository gate).
- **Verify:** `PYTHONPATH=backend python3 -m pytest -q tests/test_competition_calibration.py`;
  full gate/make check record; 0.8 calibration/golden green.

## Definition of Done (create dod.md)

| Item | Evidence required |
|---|---|
| 0.9 calibrated content via build pipeline; deterministic + valid | diff/build output, digest |
| AI rival scripts 3+ profiles valid for 10 rounds | script paths + run output |
| Baseline parity + 3/6-team gates + no-dominance + viability + KPI discrimination | test output + summary table |
| Constraint/diagnostic coverage each scenario | test names/output |
| No-cosmetic sweep incl. all 42 options + hooks | matrix test output + planted no-op check |
| Bridge/explanation reconstruction tests | test output |
| 0.7/0.8 packs/calibration unchanged | diff + pytest output |
| Calibration report/target bands/open items in dod.md | written report |
| No production writes/deploy | evidence |

## Handoff

WIRE-05 consumes settled view copy/bands; independent audit follows. Final classroom
acceptance remains a human/user decision.
