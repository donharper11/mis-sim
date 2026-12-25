# QA-03 closure and launch-readiness evidence — 2026-12-25

Evidence for the QA-03 closure, 0.9 rival/demo tooling, seeded demo runs, large-class cap
and OPS alert/auto-restart checks.

## QA-03 closure

| Check | Command | Result | Log |
|---|---|---|---|
| Focused backend/API tests | `cd backend && SECRET_KEY=... DATABASE_URL=... PYTHONPATH=. python3 -m pytest -q tests/test_rollout_runtime_api.py tests/test_platform_runtime_api.py tests/test_components_runtime_api.py tests/test_review_runtime_api.py tests/test_host_scope_api.py tests/test_simulation_service.py` | 15 passed | `qa03-focused-tests.log` |
| Auth / cross-instance guards | `... pytest -q tests/test_auth_guards.py` | 7 passed | `qa03-auth-guards.log` |
| Controls browser proof (save/reload/revision retention) | `BASE_URL=http://127.0.0.1:3004 MIS_SIM_DISPOSABLE=1 node frontend/tests/controls-proof.mjs` | PASS 5 checks (after fixing stale policy label to “Who can see it”) | `qa03-controls-proof.log` |
| Host platform browser proof (read-only modal, cross-instance 403, locked 409, 720px) | `BASE_URL=http://127.0.0.1:3004 MIS_SIM_DISPOSABLE=1 node frontend/tests/host-platform-proof.mjs` | PASS | `qa03-host-platform-proof.log` |
| Frontend lint + production build | `cd frontend && npx eslint src --max-warnings=0 && npx vite build --logLevel warn` | exit 0 (no output on success) | `qa03-frontend-lint-build.log` |
| Focused launch-readiness suite | `... pytest -q tests/test_pilot_demo_090.py tests/test_instructor_setup_api.py tests/test_auth_guards.py tests/test_rollout_runtime_api.py tests/test_platform_runtime_api.py tests/test_components_runtime_api.py tests/test_review_runtime_api.py tests/test_host_scope_api.py tests/test_platform_hierarchy.py tests/test_lifecycle_api.py` | 40 passed, 1 skipped | `launch-focused-tests.log` |

## 0.9 rival/demo tooling and seeded runs

- New helper tests (`tests/test_pilot_demo_090.py`): **3 passed** — every 0.9 authored
  script decision converts to a valid sheet command, 0.9 profile names and 0.8 legacy
  conversion preserved (`demo090-pytest.log`).
- SQLite seeded demo section F, `--rounds 6`: rounds 1–6 closed, round 7 open, runs=6,
  sheets=42, checkpoints=42, transformation_rows=6 (`demo090-seed-demo.log`).
- SQLite full automated check, `--rounds 10` section G: completed at 10/10, runs=6,
  sheets=60, checkpoints=66, transformation_rows=10 (`demo090-seed-full10.log`).
- Disposable PostgreSQL copy of production (restored dump), seeded section F `--rounds 6`:
  identical deterministic scores to SQLite (`demo090-pg-seed-6rounds.log`).
- Disposable production-copy Section E driven five rounds via
  `advance_pilot_round.py --section E --student M2-301 --apply`: round 1–5 closed, round 6
  open, human sheet untouched (`demo090-pg-advance-E-*.log`).
- Generalised pilot helper checked on a fresh 0.9 section H
  (`demo090-advance-H-dryrun.log`, `demo090-advance-H-apply.log`).

## Large-class cap

- Regression test `test_section_bounds_rejected_before_persistence` includes API 422 and
  service `PlatformConflict` for `max_teams=11`; passed (`launch-cap-test.log`).

## OPS alert and auto-restart drills

- Webhook failure → dedupe → recovery drill using a local receiver:
  `healthcheck-webhook.log`, `alert-webhook-received.jsonl` (2 webhook payloads: fail and
  recovered; second repeated failure suppressed).
- Auto-restart branch drill with an unhealthy disposable container:
  `healthcheck-autorestart.log` (`RESTART mis-sim-health-dummy` followed by recheck).
- Live healthcheck normal run after update: exit 0, status `ok`.
- Running production containers updated to `restart=unless-stopped`
  (`docker update --restart unless-stopped mis-sim-api-1 mis-sim-db-1`), and
  `docker-compose.yml` declares the same for future releases.
