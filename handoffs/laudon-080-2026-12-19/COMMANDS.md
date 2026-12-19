# Audit commands and disposal procedures

Run all destructive/test work on disposable databases only. Never point test fixtures at
production (`mis-sim-db-1` / `mis-sim.camdani.com`). Production checks below are read-only
except for `curl` health/version.

Paths below use `/home/ubuntu/projects/mis-sim`; substitute your own clean audit worktree.
For a separate checkout (recommended so the builder tree stays untouched):

```bash
git -C /home/ubuntu/projects/mis-sim worktree add --detach /home/ubuntu/projects/mis-sim-audit-080-20261219 HEAD
cd /home/ubuntu/projects/mis-sim-audit-080-20261219
npm --prefix frontend ci   # only if frontend/node_modules is absent in the worktree
```

## 1. Full backend gate with PostgreSQL targets

Start a disposable PostgreSQL 16 container (choose any free loopback port; 55439 matches the
recorded run):

```bash
docker rm -f mis-sim-audit-pg >/dev/null 2>&1 || true
docker run -d --name mis-sim-audit-pg \
  -e POSTGRES_USER=mis_sim -e POSTGRES_PASSWORD=gatepass -e POSTGRES_DB=postgres \
  -p 127.0.0.1:55439:5432 postgres:16
for i in $(seq 1 30); do docker exec mis-sim-audit-pg pg_isready -U mis_sim -d postgres >/dev/null 2>&1 && break; sleep 1; done
for db in \
  mis_sim_verify_host_scope_gate \
  mis_sim_verify_host_lifecycle_gate \
  mis_sim_verify_instructor_start_gate \
  mis_sim_verify_archive_gate \
  mis_sim_verify_m5_gate; do
  docker exec mis-sim-audit-pg psql -U mis_sim -d postgres -c "CREATE DATABASE $db;"
done
```

Run the single gate from the repository root:

```bash
cd /home/ubuntu/projects/mis-sim
HOST_SCOPE_POSTGRES_URL='postgresql://mis_sim:gatepass@127.0.0.1:55439/mis_sim_verify_host_scope_gate' \
HOST_LIFECYCLE_POSTGRES_URL='postgresql://mis_sim:gatepass@127.0.0.1:55439/mis_sim_verify_host_lifecycle_gate' \
INSTRUCTOR_START_POSTGRES_URL='postgresql://mis_sim:gatepass@127.0.0.1:55439/mis_sim_verify_instructor_start_gate' \
ARCHIVE_POSTGRES_URL='postgresql://mis_sim:gatepass@127.0.0.1:55439/mis_sim_verify_archive_gate' \
M5_POSTGRES_URL='postgresql+asyncpg://mis_sim:gatepass@127.0.0.1:55439/mis_sim_verify_m5_gate' \
make check
```

Expected final lines:

```text
1095 passed, ... warnings in ...s
...
make check: all guards green
```

Exit code 0. Warnings vary; skips must be **0**. Fixtures destroy target schemas; never
reuse application/browser databases.

Focused transformation checks (optional but useful):

```bash
cd /home/ubuntu/projects/mis-sim/backend
PYTHONPATH=. python3 -m pytest -q tests/test_transformation_080_calibration.py
PYTHONPATH=. python3 -m pytest -q tests/test_transformation_calibration.py tests/test_transformation_golden.py
```

Expected: 2 passed for `test_transformation_080_calibration.py`.

## 2. Frontend lint/build

```bash
cd /home/ubuntu/projects/mis-sim/frontend
npm run lint
npm run build
```

Both exit 0.

## 3. Local browser stack

Scripts refuse SQLite paths outside `/tmp/mis_sim_browser_*`. Use a fresh file per scenario.

### 3a. Seed a fresh disposable database

```bash
cd /home/ubuntu/projects/mis-sim/backend
rm -f /tmp/mis_sim_browser_audit080.db
PYTHONPATH=. python3 scripts/seed_readiness_demo.py \
  --database-url 'sqlite+aiosqlite:////tmp/mis_sim_browser_audit080.db'
```

### 3b. Add Section O on 0.8.0 (students M2-601/M2-602)

```bash
cd /home/ubuntu/projects/mis-sim/frontend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_audit080.db' \
SECRET_KEY='local-audit-test' PYTHONPATH=../backend \
python3 scripts/setup_objectives_section.py
```

### 3c. Add Section C on 0.7.0 (student M2-301, two teams)

```bash
cd /home/ubuntu/projects/mis-sim/frontend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_audit070.db' \
SECRET_KEY='local-audit-test' PYTHONPATH=../backend \
python3 scripts/setup_s5_section.py
```

### 3d. Register both local packs without adding a section (B4/B6)

Use this on a fresh seeded database before `prove_b4.py` / `prove_b6.py`:

```bash
cd /home/ubuntu/projects/mis-sim/backend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_auditrehearsal.db' \
SECRET_KEY='local-audit-test' PYTHONPATH=. python3 - <<'PY'
import asyncio
from pathlib import Path
from app.casepack.registry import register_casepack
from app.database import async_session, engine
async def main():
    async with async_session() as session:
        for name in ("quellis_transformation", "quellis_transformation_080"):
            row = await session.run_sync(lambda sync, name=name: register_casepack(sync, Path("packs") / name))
            print("registered", row.pack_key, row.pack_version, row.pack_digest[:12])
        await session.commit()
    await engine.dispose()
asyncio.run(main())
PY
```

Expected digests prefixes `76422d01b54d` and `2949fd8e36ca`.

### 3e. Start API + Vite

```bash
cd /home/ubuntu/projects/mis-sim/backend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_audit080.db' \
SECRET_KEY='local-audit-test' PYTHONPATH=. \
nohup python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8216 \
  > /tmp/mis_sim_audit_api.log 2>&1 &

cd /home/ubuntu/projects/mis-sim/frontend
API_TARGET='http://127.0.0.1:8216' \
nohup npm run dev -- --host 127.0.0.1 --port 3009 \
  > /tmp/mis_sim_audit_vite.log 2>&1 &
sleep 3
```

Kill/restart between scenarios:

```bash
(command -v fuser >/dev/null && fuser -k 8216/tcp 3009/tcp 2>/dev/null) || true
```

## 4. 0.8.0 browser proofs (fresh Section O per proof)

Each of these needs a fresh seed + Section O + API/Vite (the proof closes rounds and
changes state). Expected counts are for the first line of the script output.

| Proof script | Expected |
|---|---|
| `frontend/scripts/prove_objectives.py` | 9 checks, 9 responsive measurements, clean diagnostics |
| `frontend/scripts/prove_governance.py` | 10 checks, 6 responsive measurements, clean diagnostics |
| `frontend/scripts/prove_ch9.py` | 13 checks, 9 responsive measurements, clean diagnostics |
| `frontend/scripts/prove_ch2.py` | 9 checks, 6 responsive measurements, clean diagnostics |
| `frontend/scripts/prove_inbox.py` | 10 checks, 9 responsive measurements, clean diagnostics |
| `frontend/scripts/prove_powerhouse.py` | 11 checks, 6 responsive measurements, clean diagnostics |
| `frontend/scripts/prove_lab.py` | 10 checks, 6 responsive measurements, clean diagnostics |
| `frontend/scripts/prove_challenges.py` | 10 checks, 6 responsive measurements, clean diagnostics |
| `frontend/scripts/prove_navigation_loading.py` | 6 checks, clean diagnostics |

Example loop (bash; each call resets the DB/stacks):

```bash
cd /home/ubuntu/projects/mis-sim
run08() {
  proof="$1"; db="mis_sim_browser_audit_${proof%.py}.db"
  url="sqlite+aiosqlite:////tmp/$db"
  (command -v fuser >/dev/null && fuser -k 8216/tcp 3009/tcp 2>/dev/null) || true
  sleep 1; rm -f "/tmp/$db"
  (cd backend && PYTHONPATH=. python3 scripts/seed_readiness_demo.py --database-url "$url")
  (cd frontend && DATABASE_URL="$url" SECRET_KEY='local-audit-test' PYTHONPATH=../backend \
     python3 scripts/setup_objectives_section.py)
  (cd backend && DATABASE_URL="$url" SECRET_KEY='local-audit-test' PYTHONPATH=. \
     nohup python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8216 >/tmp/mis_sim_audit_api.log 2>&1 &)
  (cd frontend && API_TARGET='http://127.0.0.1:8216' \
     nohup npm run dev -- --host 127.0.0.1 --port 3009 >/tmp/mis_sim_audit_vite.log 2>&1 &)
  sleep 3
  (cd frontend && DESIGN_BASE='http://127.0.0.1:3009' python3 "scripts/$proof")
}
for proof in prove_objectives.py prove_governance.py prove_ch9.py prove_ch2.py prove_inbox.py prove_powerhouse.py prove_lab.py prove_challenges.py prove_navigation_loading.py; do run08 "$proof"; done
```

### 0.8.0 responsive sweep (fresh Section O)

```bash
cd /home/ubuntu/projects/mis-sim/frontend
DESIGN_BASE='http://127.0.0.1:3009' python3 scripts/prove_responsive_080.py
```

Expected: `responsive 0.8 proof passed: 56 route/viewport checks, zero overflow/clipping,
design sidebar present`. Screenshots/results default under `/tmp/mis-sim-responsive-080/`.

### Bind/start 0.8.0 section switch path (fresh seed, no Section O)

1. Fresh seed + register both packs (3a + 3d; do **not** add Section O).
2. Start API + Vite on port 8216/3009.
3. Run:

```bash
cd /home/ubuntu/projects/mis-sim/frontend
DESIGN_BASE='http://127.0.0.1:3009' \
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_auditrehearsal.db' \
python3 scripts/prove_bind_080.py
```

Expected: `bind 0.8 proof passed`; Section H stored as
`quellis_transformation 0.8.0`, 10 rounds, active, 1 team; student sees Inbox/challenges,
IT Lab, IT Powerhouse, map, Debrief and Decisions sidebar. The multi-section login 409
chooser is expected and reconciled by the proof.

## 5. 0.7.0 regressions and rehearsal

- **Company / decision screens / enterprise map / 96-check responsive:** fresh seed +
  `setup_s5_section.py` (Section C, M2-301), start API/Vite, then:

```bash
cd /home/ubuntu/projects/mis-sim/frontend
DESIGN_BASE='http://127.0.0.1:3009' python3 scripts/prove_company.py
DESIGN_BASE='http://127.0.0.1:3009' python3 scripts/prove_decision_screens.py
DESIGN_BASE='http://127.0.0.1:3009' python3 scripts/prove_enterprise_map.py
DESIGN_BASE='http://127.0.0.1:3009' python3 scripts/prove_responsive_visual.py
```

Expected: all pass; responsive visual = **96 route/viewport checks**, zero overflow,
clipping, Inter/navy, no external fonts.

- **B4 instructor setup / advance (0.7.0):** fresh seed + register packs (3d, no Section C),
  start API/Vite:

```bash
cd /home/ubuntu/projects/mis-sim/frontend
DESIGN_BASE='http://127.0.0.1:3009' \
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_auditrehearsal.db' \
python3 scripts/prove_b4.py
```

Expected: `b4 proof passed`; Section D 0.7.0 starts at round 1 of 10 and advances to 2.

- **B6 ten-round rehearsal (0.7.0):** use its **own** fresh seed + register packs (3d, no
  Section C; do not reuse B4's database), start API/Vite:

```bash
cd /home/ubuntu/projects/mis-sim/frontend
DESIGN_BASE='http://127.0.0.1:3009' \
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_auditrehearsal.db' \
REHEARSAL_OUT=/tmp/mis-sim-rehearsal-audit \
python3 scripts/prove_b6.py
```

Expected: `b6 rehearsal proof passed`; **81.7% / 49.6% / 24.8%**, grades
**0.8173 / 0.4958 / 0.2483**; results JSON written to the REHEARSAL_OUT directory.

## 6. Read-only production checks

```bash
cd /home/ubuntu/projects/mis-sim
deploy/deploy.sh --check
curl -sS --max-time 20 https://mis-sim.camdani.com/api/health
curl -sS --max-time 20 https://mis-sim.camdani.com/version.json

docker exec mis-sim-db-1 psql -U mis_sim -d mis_sim -P pager=off \
  -c "SELECT pack_version, pack_digest FROM casepack WHERE pack_key='quellis_transformation' AND pack_version IN ('0.7.0','0.8.0') ORDER BY pack_version;" \
  -c "SELECT s.section_code, i.pack_key, i.pack_version, i.total_rounds, i.current_round, i.status FROM section s JOIN simulation_instance i ON i.section_id=s.id ORDER BY s.section_code;" \
  -c "SELECT count(*) AS transformation_results FROM transformation_round_v1;" \
  -c "SELECT s.section_code, sh.team_id, sh.round, sh.revision, sh.locked_revision, json_array_length(sh.commands::json) AS commands FROM section s JOIN simulation_instance i ON i.section_id=s.id JOIN simulation_sheet_v1 sh ON sh.instance_id=i.instance_id ORDER BY s.section_code, sh.team_id;"
```

Public browser proofs (read-only; no mutations):

```bash
cd /home/ubuntu/projects/mis-sim/frontend
DESIGN_BASE='https://mis-sim.camdani.com' STUDENT_ID='M2-301' \
  python3 scripts/prove_navigation_loading.py
DESIGN_BASE='https://mis-sim.camdani.com' \
  python3 scripts/prove_enterprise_map.py
```

## 7. Cleanup

```bash
(command -v fuser >/dev/null && fuser -k 8216/tcp 3009/tcp 2>/dev/null) || true
docker rm -f mis-sim-audit-pg >/dev/null 2>&1 || true
rm -f /tmp/mis_sim_browser_audit*.db
```

Do not leave audit containers, servers, or files in `/home/ubuntu/projects/mis-sim`.
