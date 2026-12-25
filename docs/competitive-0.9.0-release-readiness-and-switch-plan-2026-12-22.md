# Pack 0.9.0 — release readiness and pack-version switch plan

Date: 2026-12-22 (executed 2026-12-25). Scope: this plan originally prepared the rollout
path for the local candidate at commit `994306e`. **It has since been executed using the
audited successor `010e957`: independent audit PASS, user acceptance, deploy, Section D
archive and fresh Section E creation are recorded in
[the release record](competitive-0.9.0-release-record-2026-12-25.md) and
[launch-readiness status](launch-readiness-2026-12-25.md).** Preconditions below describe
the historical gate.

## Candidate and current state

- Candidate commit: `994306e` on `build/readiness-2026-10-06` (pushed to `origin`,
  verified 2026-12-22).
- New pack: `quellis_transformation@0.9.0`, content digest
  `ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f`,
  generated `transformation.yaml` sha256
  `eaa262e7f5c3766c5f076c6ca9313fd9046952cad71086ba6fc1b2e33f3cd46f`.
- Frozen packs: 0.7.0 file sha256 `b487377d…` / registry digest `76422d01…`; 0.8.0 file
  sha256 `99e157f8…` / registry digest `2949fd8e…`. 0.8.0 calibration and live sections are
  preserved.
- Production observation (read-only auditor check 2026-12-22; not acceptance): public
  build `994306e`; `quellis_transformation@0.9.0` registered; **Section D is 0.9.0 active
  round 1**; Sections A/B are 0.8.0 active round 1; C and S are 0.8.0 archived. The auditor
  did not register or bind Section D, and this work performed no production action.
- Audit status: initial audit at `c47f184` produced findings
  `AUD-CW-2026-12-20-001..007`; remediation `ca61bd4` re-audit passed (1169-test PostgreSQL
  gate, all guards green). The 2026-12-22 re-audit of `ca61bd4`–`994306e` returned
  **Partial**: 001–007 closed, four new non-blocking findings `AUD-CW-2026-12-22-001..004`
  open. Remediation is consolidated on branch `build/competitive-remediation-20261222`
  (docs branch merged at `5e8da8f`; full PostgreSQL gate 1172 passed, 0.8 proofs green);
  fresh re-audit and user acceptance remain open.
- Builder evidence summaries:
  [competitive causal model 0.9.0](competitive-causal-model-0.9.0-2026-12-22.md) and
  [remediation for 001–004](competitive-remediation-2026-12-22.md).

## Preconditions before any production action

All must be true before running `register_transformation_090.py --apply` or
`deploy/deploy.sh` for 0.9.0:

1. The 2026-12-22 re-audit of `994306e` was **Partial** (findings 001–007 closed; new
   findings `AUD-CW-2026-12-22-001..004` open). A fresh independent re-audit of the
   consolidated remediation branch `build/competitive-remediation-20261222` (docs merged at
   `5e8da8f`; full PostgreSQL gate 1172 passed) or its audited successor must be **PASS**
   and its report recorded.
2. The user has explicitly accepted the 0.9 competitive model, including the retuned plant
   constants `conversion_fixed = 1.4` and `unit_run_base = 2.9` and the 41-check calibration
   outcomes.
3. The user has explicitly authorized deployment, registration, and the disposition of the
   live Section D observed on 2026-12-22 (build `994306e`, 0.9.0 active round 1).
4. A pre-release database backup is confirmed, and a disposable PostgreSQL copy has been
   used to rehearse any database step.
5. The release commit is clean, pushed, and matches the audited candidate.

## Registration path (not yet run against production)

The script mirrors `register_transformation_080.py`:

```bash
# Inside the API container, or with DATABASE_URL set:

# 1. Dry run — inspect the on-disk identity/digest and existing row.
python scripts/register_transformation_090.py

# 2. Apply — register the pack, or refresh its digest only while no section is bound.
python scripts/register_transformation_090.py --apply
```

Expected result: a `quellis_transformation@0.9.0` row with digest `ae8ba6c4…` and 10 rounds.
The script refuses to change the digest once any `simulation_instance` row is bound to
`quellis_transformation@0.9.0`. After registration, Instructor Setup lists the pack
in **Registered pack** (the pack selector reads registered rows dynamically; no frontend
hard-coding is needed).

Deployment ordering: the API container and frontend build must carry the 0.9.0 runtime and
`CompetitionCockpit` code before registration. A normal `deploy/deploy.sh` release from the
audited commit backs up PostgreSQL when backend code changed, rebuilds the API image and
publishes the frontend. Verify `/api/health`, `/version.json` matches the release commit,
and live 0.8.0 sections still return `transformation.enabled = true` before registering.

## Recommended switch path — new sections only

1. Instructor → **Instructor setup** → create a new section.
2. Select `quellis_transformation@0.9.0` in **Registered pack** and click **Bind pack**.
3. Create teams/roster (team size minimum applies), choose starting strategies, and click
   **Start simulation**; confirm the dialog says **10 rounds**.
4. Sign in as a student and verify the 0.9 cockpit: Situation Brief, industry board,
   stakeholder strip, strategy/objective fit, pre-close drawers, then close round 1 and
   verify results/drawers/Debrief. On a disposable local stack this path is exercised by
   `frontend/scripts/prove_cockpit_090.py`.
5. Check endpoints: `/api/instances/{id}/transformation` returns
   `transformation.competition.enabled = true` with the 0.9.0 digest.

## Switching existing sections (do not do this without a separate decision)

- **Do not rebind live mid-game or unplayed 0.8.0 Sections A/B/C or Section S.** The 0.9
  competitive model is not a neutral continuation of the 0.8 transformation model: it adds
  closed customer/supplier/internal pools, deterministic policy agents, derived statements
  and a common scorecard baseline. Rebinding would change every team's economics mid-play.
- There is intentionally **no** 0.9 migration script analogous to
  `migrate_sections_to_080.py`. If the user later wants a fresh unplayed section moved to
  0.9.0, treat it as a separate change: verify untouched state, rehearse on a disposable
  PostgreSQL copy, take a backup, and obtain explicit authorization.
- Existing 0.7.0/0.8.0 sections remain resolvable because pack files and registry rows are
  untouched; the runtime picks the competitive engine only when content contains a
  `competition:` block (no casepack identity branch).

## Rollback and recovery

- `deploy/deploy.sh` takes a PostgreSQL dump under `~/backups/mis-sim/` before backend
  rebuilds and keeps the latest 20 dumps.
- Registering an unbound pack is additive: it does not alter 0.7.0/0.8.0 rows or existing
  sections. If a newly created 0.9.0 section encounters a content issue before play, archive
  it rather than editing shared pack files; never mutate a bound pack in place.
- If code rollback is required, redeploy the previous release commit and restore the
  pre-release dump only for data written by the new release; never attempt in-place rollback
  of a section after play has started.
- The 0.9.0 pack directory is regenerated by `scripts/build_competition_pack.py`; keep the
  committed bytes and digest pinned. Any content change requires a new pack version.

## Required production verification after an authorized release

- `deploy/deploy.sh --check` reports local/production/public in sync.
- `/api/health` returns `{"status":"ok"}`; `/version.json` matches the release commit.
- Live 0.8.0 Sections A/B/C and archived Section S still open with 0.8.0 enabled; their
  digests remain `2949fd8e…`.
- Registry contains 0.7.0, 0.8.0 and the new 0.9.0 row with digest `ae8ba6c4…`.
- A newly created 0.9.0 section starts 10 rounds and passes the cockpit smoke checks; record
  public/browser evidence and any open limits.
