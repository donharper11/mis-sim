# Competitive 0.9.0 — authorized release record (2026-12-25)

Date: 2026-12-25. Status: **executed**. The user accepted the 0.9 competitive model
semantics, plant constants (`conversion_fixed = 1.4`, `unit_run_base = 2.9`) and
41-check calibration outcomes; authorized deployment of the exact audited commit
`010e95788e55e3d3f863edd0f89301daacf141f4`; authorized **Option C** for live Section D
(archive unplayed/unshared D and create a fresh 0.9.0 section); and identified the fresh
section's use as **continued demo/observation**.

This record is documentation/evidence only. It was prepared on the isolated
release-prep branch; production remains stamped at the exact audited code commit
`010e957`.

## 1. Release invariants

- Audited release commit: `010e95788e55e3d3f863edd0f89301daacf141f4`
  (`build/competitive-docfix-005-20261222`), independent audit **PASS** (finding
  `AUD-CW-2026-12-22-005` closed; no findings open).
- `git diff 994306e..010e957 -- backend/packs` is empty; no database migrations or schema
  changes in `994306e..010e957`.
- `quellis_transformation@0.9.0` content digest
  `ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f`;
  `transformation.yaml` sha256
  `eaa262e7f5c3766c5f076c6ca9313fd9046952cad71086ba6fc1b2e33f3cd46f`.
- Frozen registry rows unchanged: 0.7.0
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`; 0.8.0
  `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`.
- Builder checkout `build/readiness-2026-10-06` was fast-forwarded from `994306e` to
  `010e957` before release; `git status --porcelain -- frontend backend` was empty and
  `frontend/node_modules` was present.
- No section was rebound, no pack bytes were changed, and no 0.8.0 section was modified.

## 2. Pre-deploy snapshot and backups

Pre-deploy production (read-only):

- public `/version.json`: `994306e`, built `2026-12-21T04:33:48+08:00`; `/api/health` ok.
- registry: 0.7.0, 0.8.0 and 0.9.0 rows at the digests above.
- sections: A/B active on 0.8.0 round 1; C archived; S archived round 6; **D active on
  0.9.0 round 1** with 6 teams, 1 enrollment, 0 transformation rounds, 0 round results.

Backups and rollback insurance:

- Explicit pre-deploy dump: `~/backups/mis-sim/mis_sim-20261225-154521-pre-deploy-010e957.dump`
  (1,145,651 bytes; `pg_restore --list` verified, 282 TOC entries).
- Automatic deploy-script dump before API rebuild:
  `~/backups/mis-sim/mis_sim-20261225-154538-pre-010e957.dump` (1,145,651 bytes).
- Previous API image preserved as `mis-sim-api:pre-010e957`
  (`sha256:0d85476be217f6fc41720b65530b87c29b884964584d95a21356f31ca25c1bec`).
- New API image: `sha256:424b05de7999f10fb17073faaaa78644cc890992cccb5fa515cfdb368343951c`.

## 3. Deployment

- Command: `deploy/deploy.sh` from the clean `010e957` checkout.
- Started `2026-12-25T15:45:32+08:00`; the script detected the backend change since
  `994306e`, took the automatic dump, rebuilt `mis-sim-api`, waited for health, backed up
  the relay, published the frontend and verified stamps.
- Release result:
  `live: local=010e957 production=010e957 public=010e957 api=200` (exit 0).
- Post-deploy `deploy/deploy.sh --check`: `HEAD=010e957 local=010e957 production=010e957`
  — **in sync**.
- Public `/api/health`: `{"status":"ok"}`; public `/version.json`:
  `{"commit":"010e957","built_at":"2026-12-25T15:45:38+08:00"}`.
- API container health after deploy: `healthy`.

## 4. Section D disposition — Option C executed

A disposable PostgreSQL 16 instance (restored from the explicit pre-deploy dump) was
used first to rehearse the archive and fresh-section steps; the container was removed
after rehearsal. Live steps then followed the same path.

### Archived Section D (record preserved)

- Section id 5, code `D`, `Section D (Latest)`; instance 5;
  `quellis_transformation@0.9.0` digest `ae8ba6c4…`; status **archived**, round 1 of 10.
- Data preserved: 6 teams, 1 enrollment (`M2-301`), 6 simulation runs, 6 sheets,
  6 round-0 checkpoints; 0 transformation rounds and 0 round results.
- Archived D is excluded from student login and instructor setup; an explicit student
  login for section 5 returned HTTP 403 `Section selection is not available`.

### Fresh 0.9.0 section (continued demo/observation)

- Section id 6, code `E`, `Section E (0.9.0 Latest)`; instance 6;
  `quellis_transformation@0.9.0` digest
  `ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f`;
  **active, round 1 of 10** (0 transformation rounds / 0 round results; 6 runs, 6 sheets,
  6 round-0 checkpoints).
- Six opening-company teams in order: `Ampfield Energy` (id 19), `Cellmark Power` (20),
  `Northstar Cell Works` (21), `Kestrel Batteries` (22), `Helio Storage` (23),
  `Brimstone Cells` (24).
- `M2-301` (user 20) enrolled on `Ampfield Energy` (enrollment 20); all six teams
  initialized with `cost_leadership`.
- No re-registration or rebinding was performed; the existing registered 0.9.0 row was
  used.

## 5. Post-deploy verification

| Check | Result |
|---|---|
| `deploy/deploy.sh --check` | **in sync** at `010e957` (local, production, HEAD) |
| Public `/api/health` / `/version.json` | ok / `010e957`, fresh `built_at` |
| API container health | `healthy` |
| Registry rows 0.7.0 / 0.8.0 / 0.9.0 | unchanged; 0.9.0 digest `ae8ba6c4…` |
| Sections A/B runtime | active on 0.8.0 round 1; transformation API `enabled: true`, no competition block |
| Sections C/S | remain archived on 0.8.0, not rebound |
| Instructor setup list | shows A, B and E only; C/S/D excluded |
| Section D | archived; data preserved; explicit login 403 |
| Student `M2-301` login | resolves directly to fresh Section E (section 6, instance 6) |
| Section E transformation smoke | `enabled: true`, `competition.enabled: true`, round 1/10 |
| Section E opening calibration | `incumbent_opening_scale = 0.8183189`; combined incumbent opening share `0.400000`; six profiled teams with distinct opening indices `0.4103 / 0.4327 / 0.4386 / 0.4000 / 0.4358 / 0.4041` |
| Incumbent opening shares | Meridian Energy Group `0.231019`; Atlas Power Cells `0.168981` (sum `0.40`) |

Read-only public verification performed as an authenticated instructor and as `M2-301`;
no live section was advanced or closed during smoke checks.

## 6. Evidence

Logs are in `findings/competitive-0.9.0-release-2026-12-25/`:

- `pre-state.txt` — read-only public/DB state before release.
- `deploy.log` — `deploy/deploy.sh` output.
- `live-archive-dryrun.log`, `live-archive-apply.log` — Section D archive.
- `rehearsal-archive-*.log`, `rehearsal-create-*.log`, `rehearsal-baseline-check.log` —
  disposable PostgreSQL rehearsal.
- `live-create-dryrun.log`, `live-create-apply.log` — fresh Section E creation.
- `live-verify.log` — read-only public API verification.
- `live-post-state.txt` — post-deploy deployment, registry, and section/instance state.

## 7. Open limits / remaining items

- **QA-05 final acceptance** and the observed human pilot remain external/user and were
  not self-awarded.
- The fresh Section E is a **demo/observation** section with one human team (`M2-301` on
  Ampfield Energy) and five non-student rival teams; it is not a graded class roster.
- Existing 0.8.0 sections A/B/C/S remain untouched; no mid-game rebinding is attempted.
- AI teaching surfaces AI-01–04, a substantive second vertical PACK-01/03/04 and the
  PILOT-03 human playthrough remain open from the prior readiness queue.
- Rollback remains available via `mis-sim-api:pre-010e957` and the two pre-deploy dumps;
  keep both backups until acceptance closes.
