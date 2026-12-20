# WIRE-03 — Playthrough / verification script

Run from repo root on `build/WIRE-03-integration` (after WIRE-01/02 merged). Local and
disposable DBs only; never touch production.

## Part A — builder verification

1. **Reference and dependency suites**
   ```bash
   python3 -m pytest backend/prototype/competitive_model/tests -q
   cd backend
   PYTHONPATH=. python3 -m pytest -q tests/test_competition_pack.py \
       tests/test_transformation_ledger.py tests/test_competition_engine.py
   ```
   Expected: 18 passed; all dependency suites green.

2. **0.8 baseline behaviour unchanged**
   ```bash
   cd backend
   PYTHONPATH=. python3 -m pytest -q \
       tests/test_transformation_080_calibration.py \
       tests/test_transformation_calibration.py \
       tests/test_transformation_golden.py
   ```
   Expected: all pass (0.8 calibration `2 passed`); record exact summary in `dod.md`.

3. **New 0.9 runtime integration**
   ```bash
   cd backend
   PYTHONPATH=. python3 -m pytest -q tests/test_competition_runtime.py
   ```
   Expected: 10-round reload/replay test, 3-team and 6-team sections, AI rivals, atomic
   refusal, auth/scope canaries, API payload all pass.

4. **Persistence / replay explicit proof**
   Create a 0.9 section, save rounds 1-5, reload from DB/service, run rounds 6-10; compare
   each round record and final firm score to an uninterrupted run. Record diff result.

5. **API payload sample and vocabulary check**
   Fetch the student transformation view for a local test section and save the JSON shape
   to `dod.md` (keys only). Confirm baseline, industry_board, stakeholder_strip, latest
   statements/bridges/diagnostics, history present; scan strings for engine keys.

6. **Every command/field mapping**
   Run paired-run tests (change one field vs neutral) for every `model_*` command and every
   optional field in 0.8 sheet commands. Record the field → formula/hook mapping table in
   `dod.md`. For any disabled field, attach the list and mark it pending user approval.

7. **No identity branch / no production target**
   ```bash
   git grep -nE "pack_key *==|pack_version *==" backend/app/transformation backend/app/simulation
   git grep -n "mis-sim.camdani.com" backend/tests backend/scripts
   ```
   Expected: no new identity branches; no new production targets in tests/scripts.

## Part B — independent check

Run the 0.9 API walkthrough on a local disposable stack: instructor creates a 0.9 section
with 3 teams, student saves `model_strategy` + objectives + one buy, advances 2 rounds,
reloads, confirms the saved sheet and round history persist and the student view carries
statements/bridges/diagnostics. Confirm 0.8 section still shows 0.8 screens/behaviour with
unchanged records. Report any silent fallback or field with no effect.
