# WIRE-01 — Playthrough / verification script

Run from repo root (`/home/ubuntu/projects/mis-sim`) on branch `build/WIRE-01-pack`.
Use only local files and disposable test databases; never touch production.

## Part A — builder verification

1. **Reference prototype still green**
   ```bash
   python3 -m pytest backend/prototype/competitive_model/tests -q
   ```
   Expected: `18 passed`.

2. **Baseline pack digests recorded before changes**
   ```bash
   sha256sum backend/packs/quellis_transformation/transformation.yaml \
             backend/packs/quellis_transformation_080/transformation.yaml
   ```
   Record values in `dod.md`.

3. **Generate new pack**
   ```bash
   # substitute the actual build command documented by the script
   PYTHONPATH=backend python3 backend/scripts/<new-090-build-command>
   ```
   Expected: deterministic new pack directory/file at `backend/packs/quellis_transformation_090/`
   (or exact path chosen in spec/dod), with 0.8.0 files unchanged.

4. **Counts and coverage**
   ```bash
   python3 - <<'PY'
   import yaml
   p = yaml.safe_load(open('backend/packs/quellis_transformation_090/transformation.yaml'))
   c = p['competition']
   print('options', len(p['options']), len(c['options']))
   print('units', list(c['unit_groups']))
   print('addons', list(c['addons']))
   print('strategies', list(c['strategies']))
   print('objectives', list(c['objectives']))
   print('segments', [s['key'] for s in c['segments']])
   print('suppliers', [s['key'] for s in c['suppliers']])
   print('incumbents', [i['key'] for i in c['incumbents']])
   print('kpis', len(c['kpis']))
   PY
   ```
   Expected: options 42/42; 9 production unit keys; 5 add-ons; 4 strategies; 4 objectives;
   4 segments; 3 suppliers; 2 incumbents; prototype KPI coverage present.

5. **Validator tests + existing pack tests**
   ```bash
   cd backend
   PYTHONPATH=. python3 -m pytest -q tests/test_competition_pack.py
   PYTHONPATH=. python3 -m pytest -q tests/test_pack*.py tests/test_transformation_080_calibration.py
   ```
   Expected: all pass; 0.8 calibration `2 passed`.

6. **0.8 unchanged**
   ```bash
   sha256sum backend/packs/quellis_transformation/transformation.yaml \
             backend/packs/quellis_transformation_080/transformation.yaml
   git diff e6cb09c -- backend/packs/quellis_transformation backend/packs/quellis_transformation_080
   ```
   Expected: identical digests; empty diff.

7. **Planted-defect falsification check**
   Temporarily corrupt a temp copy (not the tracked pack) by removing one option key and by
   breaking a weight sum; run validator; confirm both fail with readable errors. Revert
   temp file. Record command output in `dod.md`.

## Part B — independent check (another agent, spec not read)

Given only the new pack path, run the printed count/coverage command and the validator
test file. Confirm all 42 options/9 units are present and that a deliberately malformed
`competition` block is rejected. Report any silent pass.
