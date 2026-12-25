# Competitive 0.9.0 remediation — deployment and rollback runbook

Date: 2026-12-22 (executed 2026-12-25). **Status: this runbook was executed for the exact
audited commit `010e95788e55e3d3f863edd0f89301daacf141f4` after independent audit PASS and
explicit user authorization. See
[the release record](competitive-0.9.0-release-record-2026-12-25.md) for backups, image IDs,
Section D archive, fresh Section E and post-deploy verification. The text below remains the
historical runbook and rollback reference.**

## 1. Preconditions (all required)

1. **Audit PASS** on the exact commit to deploy: **`010e95788e55e3d3f863edd0f89301daacf141f4`**
   on `build/competitive-docfix-005-20261222`. The independent confirmation note
   `mis-sim-audit-cw-e0a191a/findings/competitive-wiring-2026-12-22-010e957.md` reports
   **Pass**: `AUD-CW-2026-12-22-005` is closed; findings `AUD-CW-2026-12-20-001..007` and
   `AUD-CW-2026-12-22-001..004` stay closed; no findings remain open. The product tree is
   identical to `e0a191a`; the `e0a191a` gate/browser evidence (1172 passed, 366 warnings,
   866.79s, guards green; browser proof clean) carries forward. If any docs/evidence commit
   is added after audit, either deploy the exact audited commit or obtain explicit auditor
   confirmation that the delta is docs-only.
2. **User acceptance** of the 0.9 model semantics and plant constants
   (`conversion_fixed = 1.4`, `unit_run_base = 2.9`), recorded via the
   [human acceptance brief](competitive-0.9.0-human-acceptance-brief-2026-12-22.md).
3. **Explicit user authorization** for the code deploy and for the Section D disposition
   (see [Section D options](competitive-0.9.0-section-d-disposition-2026-12-22.md)).
4. **Clean release checkout:** the deployment checkout's `HEAD` is exactly the audited
   commit, `git status --porcelain -- frontend backend` is empty, and
   `frontend/node_modules` is present. `deploy/deploy.sh` builds from committed `HEAD` and
   stamps `frontend/dist/version.json` with that short commit.
5. **Pre-deploy backup confirmed** (deploy script also takes one automatically when backend
   code changed). Keep the pre-release database dump and relay archive until acceptance.
6. **No rebinding** of live 0.8.0 Sections A/B/C/S. No pack file mutation. No pack
   re-registration on current production (0.9.0 is already registered at digest
   `ae8ba6c4…`); a fresh environment would register 0.9.0 after code deploy per the
   [release/switch plan](competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md).

## 2. What actually changes in production

| Item | Change in `994306e..e0a191a` |
|---|---|
| Backend database schema / migrations | **None** (`git diff 994306e..e0a191a -- backend/migrations backend/app/models backend/app/database.py` is empty) |
| Pack 0.9.0 bytes / digest | **None** (digest `ae8ba6c4…`; `transformation.yaml` sha256 `eaa262e7…`) |
| Pack 0.7.0 / 0.8.0 | **None** (frozen; registry digests `76422d01…` / `2949fd8e…`) |
| Backend code | Competition engine, presenter, instructor readiness/team naming; 0.8 path untouched |
| Frontend code | Instructor Setup team naming/rename/guards, CompetitionCockpit opening-baseline copy |
| Live 0.8.0 Sections A/B/C/S | Continue on 0.8.0; no competition engine selection (content-based `competition:` block only) |
| Live 0.9.0 Section D | If left in place, its **persisted pre-remediation state persists**; code deploy alone does not give it the new genuine baseline or calibrated incumbent scale. Prefer archive-and-recreate as a fresh section after deploy. |

`deploy/deploy.sh` behavior relevant to this release:

- Builds frontend from committed `HEAD` and runs ESLint + Vite build as a release gate.
- If backend changed since the live commit: takes a `pg_dump -Fc` under
  `~/backups/mis-sim/mis_sim-<timestamp>-pre-<HEAD>.dump` (keeps latest 20), builds the
  `mis-sim-api` image, runs `docker compose up -d --no-build api`, and waits for the
  `mis-sim-api-1` health check. It aborts **before** publishing frontend if the API is not
  healthy.
- Backs up `/var/www/mis-sim` on the relay to `/var/www/backups/mis-sim-<stamp>.tgz`
  (keeps latest 10), rsyncs the frontend, and verifies local/production/public
  `version.json` plus public `/api/health` returns 200.

## 3. Pre-deploy snapshot and backup verification (read-only except optional explicit dump)

Run only after authorization:

```bash
# In the deployment checkout at the exact audited commit:
git rev-parse HEAD
git status --porcelain -- frontend backend        # expect empty
deploy/deploy.sh --check                          # expect drift before deploy
```

Record read-only production state before deploy:

- `curl -fsS https://mis-sim.camdani.com/api/health` -> `{"status":"ok"}`
- `curl -fsS https://mis-sim.camdani.com/version.json` -> current commit `994306e`
- Registry/section read-only check through the authorized instructor UI/API or protected
  read-only DB query:
  - registry rows 0.7.0 (`76422d01…`), 0.8.0 (`2949fd8e…`), 0.9.0 (`ae8ba6c4…`);
  - sections A/B 0.8.0 active round 1; C/S 0.8.0 archived; **D 0.9.0 active round 1**
    (or paused/archived if the authorized disposition changes it first).
- Confirm no 0.9.0 results/round closures exist on D if the plan is archive/recreate; if
  student decisions exist, export/preserve before changing anything.
- Optional explicit pre-deploy backup (in addition to the deploy script's automatic dump):
  capture the same `pg_dump -Fc` command and verify with `pg_restore --list` that the dump
  is readable and non-empty. Note the dump filename and byte size.
- Optional rollback insurance: record the current API image ID
  (`docker inspect -f '{{.Image}}' mis-sim-api-1`) and tag it locally before the deploy
  (for example `docker tag <image-id> mis-sim-api:pre-<short-sha>`); never remove the
  previous image until post-deploy verification passes.

## 4. Deploy

```bash
# From a clean checkout whose HEAD is the exact audited commit and has node_modules:
deploy/deploy.sh
```

The script performs its backup, API rebuild/health wait, relay backup, frontend publish and
stamp verification. If it exits non-zero or reports API unhealthy, **do not publish or
retry blindly**; inspect `docker logs --tail 30 mis-sim-api-1` and follow rollback below.

## 5. Post-deploy verification

| Check | Expected |
|---|---|
| `deploy/deploy.sh --check` | `HEADS=... production=... local=...` matches and reports **in sync** |
| `/version.json` | commit = audited short SHA; `built_at` fresh |
| `/api/health` | HTTP 200, `{"status":"ok"}` both public and local |
| `docker inspect -f '{{.State.Health.Status}}' mis-sim-api-1` | `healthy` |
| Registry invariants | 0.7.0/0.8.0/0.9.0 rows unchanged; 0.9.0 digest still `ae8ba6c4…` |
| 0.8.0 Sections A/B | still open/active on 0.8.0; transformation enabled; no competition block; roster/results intact |
| 0.8.0 archived C/S | remain archived; no rebind |
| Section D disposition | matches the authorized choice (fresh section created, or documented decision to leave/pause/continue) |
| Fresh 0.9.0 section smoke (if created) | binds registered 0.9.0, starts 10 rounds; instructor Create team auto-names companies; student Situation Brief shows opening baseline; board shows company profiles + ~40% incumbent opening share; setup rename works; pre-close drawers open; do **not** advance live D just for smoke—use a disposable rehearsal section |
| Incident scan | no 5xx / 409 login anomalies; public static assets load |

Record the deploy timestamp, new commit, backup paths, image ID, smoke results and any
known limits in a release note and in `docs/` after the authorized change.

## 6. Rollback

Rollback is code-only first; database schema is unchanged.

1. **When to roll back:** API fails to become healthy or returns 5xx; `/version.json` or
   `--check` mismatch; 0.8.0 Sections A/B misbehave; cockpit/transformation requests fail;
   or the acceptance owner requests rollback.
2. **Code rollback:** in the deployment checkout, return `HEAD` to the previous audited
   release commit (`994306e` — or the preserved pre-deploy image/tag), then run
   `deploy/deploy.sh` from that clean checkout. This rebuilds the API from the prior commit
   and republishes the previous frontend; the deploy script takes another pre-rollback DB
   backup. Verify `/version.json`, `/api/health`, `--check`, and 0.8.0 sections again.
   If using the preserved image + relay archive instead, stop API, run the prior image with
   the same env/compose, restore only the frontend archive, and re-verify; record which
   path was used.
3. **Database restore:** only if the new release corrupted data and the data written since
   the pre-deploy dump can be discarded. Restoring the dump loses all writes after it
   (decisions, submissions); never restore the DB for a code regression alone. Keep the
   pre-deploy dump until acceptance closes.
4. **Do not** attempt in-place schema/pack rollback of a section after play starts; archive
   the affected section and preserve its data. Never edit frozen pack files.

## 7. Roll-forward / cleanup after success

- Keep pre-deploy dump, relay archive and prior image through the acceptance window.
- If Section D was archived/recreated, record the old section id/status and new section
  id/roster/start state, and communicate the change to students.
- Retire temporary backups only after acceptance; never delete the pre-release backup
  before the next successful release or acceptance sign-off.
