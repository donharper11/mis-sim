# WIRE-02 — Playthrough / verification script

Run from repo root on `build/WIRE-02-engine`. Local/disposable work only; no production.

## Part A — builder verification

1. **Reference prototype**
   ```bash
   python3 -m pytest backend/prototype/competitive_model/tests -q
   PYTHONPATH=backend/prototype python3 backend/prototype/competitive_model/demo.py | tail -8
   ```
   Expected: `18 passed`; 10-round summary + invariants pass.

2. **Ledger verification**
   ```bash
   cd backend
   PYTHONPATH=. python3 -m pytest -q tests/test_transformation_ledger.py
   ```
   Expected: all ledger tests pass, including compact state round-trip and statements.

3. **Engine verification**
   ```bash
   cd backend
   PYTHONPATH=. python3 -m pytest -q tests/test_competition_engine.py
   ```
   Expected: all ported invariants pass on the 0.9 pack (or prototype-pack adapter while
   WIRE-01 is pending; re-run after merging WIRE-01 and record both in `dod.md`).

4. **No DB/API imports in pure modules**
   ```bash
   git grep -nE "import (fastapi|sqlalchemy|asyncpg)|from app\.(api|simulation|models|db)" \
     backend/app/transformation/competition.py backend/app/transformation/ledger.py 2>/dev/null || true
   ```
   Expected: no matches in the pure engine/ledger modules.

5. **No-cosmetic spot checks (from test suite)**
   ```bash
   cd backend
   PYTHONPATH=. python3 -m pytest -q tests/test_competition_engine.py -k "non_cosmetic or hooks or coverage"
   ```
   Expected: all pass; confirm at least one option matrix/no-op test would fail if an option
   row is blanked in a temp pack copy (planted-defect check recorded in `dod.md`).

6. **Atomic refusal check**
   Pick one invalid/gated/over-budget decision test and confirm the captured state is
   unchanged (deep-compare) when the error is raised. Record test name/output.

7. **JSON round-trip**
   Serialise section state + one round's records with `json.dumps`/`json.loads` and run a
   second round from the loaded state; compare to running two rounds directly. Record output.

## Part B — independent check

Using only the two test files and the handoff signature summary in `dod.md`, run the
commands above. Verify that a decision field with no effect is caught (inspect/adjust a temp
copy of the 0.9 pack to make one option a no-op and confirm a matrix test fails). Report
silent passes.
