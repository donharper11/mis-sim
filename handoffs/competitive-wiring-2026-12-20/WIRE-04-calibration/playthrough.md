# WIRE-04 — Playthrough / verification script

Run from repo root on `build/WIRE-04-calibration` after WIRE-03 is merged. Disposable/local
databases only; never write production.

## Part A — builder verification

1. **Pre-flight**
   ```bash
   python3 -m pytest backend/prototype/competitive_model/tests -q
   cd backend
   PYTHONPATH=. python3 -m pytest -q tests/test_transformation_080_calibration.py
   ```
   Expected: `18 passed`; 0.8 calibration `2 passed`.

2. **Baseline 0.9 measurement**
   Run the 0.9 3-team and 6-team scripts (rival competent/median/negligent) for 10 rounds
   via the calibration harness; save summaries:
   - final scores/ranks per team; aligned vs misaligned ordering
   - operating margin path and emergency debt occurrences
   - KPI clipped count per team-round; constraint/diagnostic incidence
   - statement/bridge check maxima
   Record in `dod.md`.

3. **Tune + regenerate (build pipeline)**
   ```bash
   # use the actual 0.9 build command from WIRE-01 dod
   PYTHONPATH=backend python3 backend/scripts/<090-build-command>
   ```
   Expected: deterministic regenerated 0.9 pack; 0.8 digests unchanged.

4. **Calibration suite**
   ```bash
   cd backend
   PYTHONPATH=. python3 -m pytest -q tests/test_competition_calibration.py
   ```
   Expected: all property/band gates pass (baseline parity, 3/6-team ordering, no
   dominance, viability, KPI discrimination, constraint/diagnostic scenarios, no-cosmetic
   matrix, bridge reconstruction).

5. **Planted no-op falsification**
   In a temp copy of the 0.9 pack, blank one option's caps/cost effect or one buy field's
   contribution; run the no-cosmetic sweep; confirm it FAILS. Revert temp copy and record
   output in `dod.md`.

6. **0.9 vs 0.8 isolation**
   ```bash
   git diff e6cb09c -- backend/packs/quellis_transformation backend/packs/quellis_transformation_080
   ```
   Expected: empty. `0.8` calibration/golden tests pass unchanged.

7. **Relevant full gate**
   Run the backend gate on disposable PostgreSQL targets (see prior audit `COMMANDS.md`
   patterns; never reuse app/browser DBs). Record summary (passed/skipped/failures).

## Part B — independent check

Given only the calibration report in `dod.md` and the 0.9 pack, run the 3-team and 6-team
10-round harness independently: confirm scores reproduce, no strategy dominates, statements
tie, and at least one constraint diagnostic fires. Re-run the planted no-op step and
confirm the sweep catches it. Report any band met only by hardcoding or disabling checks.
