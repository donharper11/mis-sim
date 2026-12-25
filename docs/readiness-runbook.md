# Readiness, rehearsal and release reproduction runbook

Updated 2026-12-25. This runbook covers the current ten-round Quellis transformation
platform (live pack `quellis_transformation` 0.9.0; 0.8.0 Sections A/B remain active and
0.7.0/0.8.0 are frozen) and the legacy compatibility packs. Use disposable local databases
for all proofs. Production details and the current release boundary are in `../TODO.md`,
`competitive-0.9.0-release-record-2026-12-25.md`, `launch-readiness-2026-12-25.md` and
`deploy/deploy.sh --check`.

## Dependencies and baseline checks

Use the declared Python environment (Python 3.12), Node 22 and PostgreSQL 16 binaries.

```bash
python3.12 -m venv /tmp/mis-sim-readiness-venv
/tmp/mis-sim-readiness-venv/bin/pip install -r backend/requirements-dev.txt
/tmp/mis-sim-readiness-venv/bin/pip check
PATH=/tmp/mis-sim-readiness-venv/bin:$PATH make check
npm --prefix frontend ci
npm --prefix frontend run lint
npm --prefix frontend run build
```

`make check` runs pytest, every `backend/tests/check_*.py` guard and the fixture matrix.
The dedicated PostgreSQL checks require separate disposable databases through:

- `M5_POSTGRES_URL` (`postgresql+asyncpg://...`)
- `HOST_SCOPE_POSTGRES_URL`
- `HOST_LIFECYCLE_POSTGRES_URL`
- `INSTRUCTOR_START_POSTGRES_URL`
- `ARCHIVE_POSTGRES_URL`

Fixtures drop their target schemas; never give them browser, restore, application or
production data. Scope/lifecycle/start fixtures enforce dedicated
`mis_sim_verify_host_scope_`, `mis_sim_verify_host_lifecycle_`,
`mis_sim_verify_instructor_start_` and `mis_sim_verify_archive_` database prefixes.
Use one fresh database per fixture.

## Disposable SQLite stack and seed

The browser proofs expect a local SQLite file under `/tmp/mis_sim_browser_*`.

```bash
rm -f /tmp/mis_sim_browser_070.db
cd backend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_070.db' \
SECRET_KEY='local-070-test' \
python3 scripts/seed_readiness_demo.py \
  --database-url 'sqlite+aiosqlite:////tmp/mis_sim_browser_070.db'
cd ../frontend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_070.db' \
SECRET_KEY='local-070-test' \
python3 scripts/setup_s5_section.py
```

`seed_readiness_demo.py` migrates to head, refuses an existing user population, creates
Sections A and B (legacy 0.3.1 packs), and initializes four teams at round 1. It does not
drop or reset data. `setup_s5_section.py` adds Section C on `quellis_transformation` 0.7.0
with the local `M2-301` student, and refuses an existing Section C. Do not use `--schedule`
as a substitute for the normal setup/start rehearsal.

Start the disposable API and Vite in separate terminals (ports 8212/3004 used by the
current proof scripts):

```bash
cd backend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_070.db' \
SECRET_KEY='local-070-test' PYTHONPATH=. \
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8212
```

```bash
cd frontend
API_TARGET='http://127.0.0.1:8212' npm run dev -- --host 127.0.0.1 --port 3004
```

## Browser proofs

### Full ten-round rehearsal (REHEARSAL-01)

Run against a fresh seeded SQLite database with both sections present. The script creates
its own Section R through Instructor setup:

```bash
cd frontend
DESIGN_BASE='http://127.0.0.1:3004' \
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_070.db' \
REHEARSAL_OUT='/tmp/mis-sim-rehearsal' \
python3 scripts/prove_b6.py
```

It covers setup/bind/roster/strategies/start, pause/resume, reopen after lock-all, ten
rounds for competent/median/negligent teams, normal-navigation Debrief, monitoring,
grading/override/export, clone/reset/archive, four-width overflow checks and diagnostics.
Artifacts include `rehearsal-results.json` and screenshots. Expected persisted firm scores
are **81.7% / 49.6% / 24.8%** with grades **0.8173 / 0.4958 / 0.2483**. This is a seeded
technical rehearsal, not the observed human pilot in `pilot-rehearsal.md`.

The proof's diagnostic filter excludes only the normal sign-in section-choice
`409 /api/auth/login` response that the login screen deliberately receives before a student
with multiple sections chooses one. All other page, console and HTTP errors are fatal.

### Responsive and visual comparison (UX-02)

Run on the disposable stack with Section C and Section A available:

```bash
cd frontend
DESIGN_BASE='http://127.0.0.1:3004' \
RESPONSIVE_OUT='/tmp/mis-sim-responsive' \
python3 scripts/prove_responsive_visual.py
```

The proof checks 96 route/viewport combinations (design screens, legacy React student
routes and instructor workspaces at 1440/1280/1024/720) for horizontal overflow, offscreen
controls outside intentional table scroll containers, clipped labels, Inter/navy design
system and external font requests. Evidence and screenshots go to `/tmp/mis-sim-responsive`;
summary is in `responsive-visual-2026-12-16.md`.

### Enterprise map and decision screens

```bash
cd frontend
DESIGN_BASE='http://127.0.0.1:3004' python3 scripts/prove_enterprise_map.py
DESIGN_BASE='http://127.0.0.1:3004' python3 scripts/prove_decision_screens.py
DESIGN_BASE='http://127.0.0.1:3004' python3 scripts/prove_wizard_modal.py
DESIGN_BASE='http://127.0.0.1:3004' python3 scripts/prove_slider_ux.py
```

The fresh Section C stack is needed for map/decision proofs. Other component proofs
(`prove_company.py`, `prove_training_targets.py`, `prove_inherited_plans.py`,
`prove_rollout.py`, `prove_design_screens.py`, `prove_b1.py`) use the seeded cohort and
mutate disposable data; reset the database between independent replays.

### Legacy Node proofs

The historical `frontend/tests/readiness-proof.mjs`, `host-platform-proof.mjs`,
`controls-proof.mjs` and `instructor-start-proof.mjs` remain applicable to the legacy React
routes and the fresh lesson seed. They use `MIS_SIM_DISPOSABLE=1` and a loopback
`MIS_SIM_BASE_URL`; follow the comments in each file. The instructor-start proof requires a
fresh database seeded with `python -m app.seed.demo --cohort --users` and no preinitialized
runs.

## Dedicated PostgreSQL targets

Create an isolated local cluster with `initdb`/`pg_ctl` and give each test its own empty
database, then run:

```bash
cd backend
HOST_SCOPE_POSTGRES_URL='postgresql://USER:PASSWORD@127.0.0.1:PORT/mis_sim_verify_host_scope_gate' \
HOST_LIFECYCLE_POSTGRES_URL='postgresql://USER:PASSWORD@127.0.0.1:PORT/mis_sim_verify_host_lifecycle_gate' \
INSTRUCTOR_START_POSTGRES_URL='postgresql://USER:PASSWORD@127.0.0.1:PORT/mis_sim_verify_instructor_start_gate' \
ARCHIVE_POSTGRES_URL='postgresql://USER:PASSWORD@127.0.0.1:PORT/mis_sim_verify_archive_gate' \
M5_POSTGRES_URL='postgresql+asyncpg://USER:PASSWORD@127.0.0.1:PORT/mis_sim_verify_m5_gate' \
SECRET_KEY=mis-sim-test-only-secret PYTHONPATH=. \
python3 -m pytest -q tests/test_host_scope_migration.py tests/test_host_lifecycle.py \
  tests/test_instructor_start.py tests/test_instructor_setup_api.py \
  tests/test_archive_migration.py
```

The same environment variables can be supplied to `make check` so the full gate includes
the PostgreSQL targets instead of skipping them. Stop only the cluster you created using
its exact data directory; never stop a shared service.

## Seeded 0.9 demo sections (disposable databases only)

`backend/scripts/seed_demo_section_090.py` creates a fresh 0.9.0 section (default code `F`)
with six opening-company teams, one seeded demo student per team, round 1 initialized, and
optionally plays calibrated rival scripts for N rounds. Dry-run is the default:

```bash
cd backend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_demo090.db' \
SECRET_KEY='local-demo090-test' PYTHONPATH=. \
  python3 scripts/register_transformation_090.py --apply
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_demo090.db' \
SECRET_KEY='local-demo090-test' PYTHONPATH=. \
  python3 scripts/seed_demo_section_090.py --apply --rounds 6
```

For an existing active section (0.8.0 or 0.9.0) with one human student, drive one round:

```bash
cd backend
DATABASE_URL='postgresql+asyncpg://.../disposable' SECRET_KEY='local' PYTHONPATH=. \
  python3 scripts/advance_pilot_round.py --section E --student M2-301 --apply
```

It locks the human sheet as-is, fills rival teams from calibrated scripts, closes the
shared market round and advances. On a disposable copy of the production dump, point the
`casepack.path` rows at the host pack directories first so the host Python process can
resolve the registered pack files.

## Production deployment and operations

Production is live at <https://mis-sim.camdani.com>: API via Docker Compose on the build
host (port 8211 behind the relay), PostgreSQL published on loopback only, frontend built
with Vite and copied to the relay (see `../CLAUDE.md` "Deployment"). Release commands:

```bash
cd ~/projects/mis-sim
deploy/deploy.sh          # backs up DB, rebuilds/restarts API, publishes frontend
deploy/deploy.sh --check  # verifies local/production/public revision sync
```

Operational controls in place: pre-release database backups, TLS renewal on the relay,
`deploy/healthcheck.sh` every five minutes (public `/api/health`, local API and container
health, log `~/logs/mis-sim-health.log`, syslog tag `mis-sim-health`, failure/recovery
alerts by webhook/SMTP, auto-restart of unhealthy mis-sim containers, and
`restart: unless-stopped` on the API/DB containers), and a restore rehearsal into a
disposable PostgreSQL database (`OPS-02`). Restore verification records row counts and
revision rather than trusting a dump exit code. To configure alert delivery, copy
`deploy/alert.env.example` to `~/.config/mis-sim/alert.env` (mode 600) with the webhook URL
and/or SMTP credentials/recipient and run a delivery drill. **2026-12-25:** the alert
destination is deliberately deferred by the user; the healthcheck alert/restart plumbing
is in place and tested, but delivery configuration remains a launch prerequisite.

**AI teaching support (2026-12-25):** the local LiteLLM fleet is wired through
`AI_PRIMARY_*` / `AI_FALLBACK_*` / `AI_LOCAL_*` and `AI_EMBEDDING_*` settings (see
`.env.example` and `docker-compose.yml`). All tiers are disabled by default; to opt in,
set `AI_PRIMARY_ENABLED=true` (and the fallback if desired) plus the gateway key in the
host `.env`, then run the coach/debrief/persona smoke and the AI tests. Do not commit
credentials. Textbook retrieval requires only the `mis_textbook` Qdrant collection at
`TEXTBOOK_QDRANT_URL`; the approved local fleet serves the `embed` alias.

**Second vertical (2026-12-25):** `northgate_appliances@0.9.0` (light manufacturing) is
built and validated in `backend/packs/northgate_appliances`; `scripts/register_northgate.py`
is dry-run by default and refuses digest changes while bound. Do not register/bind it in
production until the rollout decision and independent content review are recorded.

OPS-05 (`M2-301` password rotation) is complete (2026-12-20); keep the host credential file
listed in `demo-accounts.md` current. Student self-service password change is not offered;
Instructor Setup resets a student's password to their student ID. Never seed production
accounts with `python -m app.seed.demo --users`; the Compose `db` host counts as local.

## Independent review evidence (historical)

The October 6 independent reviews live under `../findings/readiness-2026-10-06/` (backend
and frontend reports), with contract dispatch review under
`../handoffs/readiness-2026-10-06/`. The frontend reviewer authored separate browser probes
in the `frontend-review/` evidence subdirectory. They use an isolated reviewer API/Vite and
disposable cohort; read the report for ports, fixture state and expected deliberate 409
diagnostics before replaying. Original failures are retained in `*-before.json`; the
closure checker must fail with `--before` and pass with corrected results. These bounded
acceptance probes do not replace the current independent candidate sign-off (QA-05) or the
observed competent/negligent teaching pilot.

The SQLite seed transaction regression is retained as
`backend/tests/test_readiness_seed.py`. The SQLite archive CHECK migration gap
(READY-AUD-BE-002) is repaired by migration `20261210_0015` and covered by
`backend/tests/test_archive_migration.py` on SQLite and disposable PostgreSQL; independent
review of that specific migration (QA-07) remains external.
