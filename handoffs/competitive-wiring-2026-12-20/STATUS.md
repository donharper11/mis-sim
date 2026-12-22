# Competitive wiring — execution and evidence status

Date: 2026-12-22. Baseline handoff: commit `ee1a642` (WIRE-01..05 packet).
**Status:** packet executed in one combined builder pass (`c47f184`) rather than five separate
`build/WIRE-xx` branches. Per-module `dod.md` files were not created during that pass; this
file records the actual traces instead of backfilling DoD claims after the fact. Nothing here
is production acceptance or an audit report.

## Module-to-evidence map

| Module | Delivered in | Implementation and tests | Audit / follow-up |
|---|---|---|---|
| **WIRE-01-pack** | `c47f184`, remediated `ca61bd4` | `backend/packs/quellis_transformation_090/` (42 options, 9 units, 5 add-ons, 4 strategies/objectives, 4 segments, 3 suppliers, 2 incumbents, 9 programmes, 4 hires, 21 KPIs); `scripts/build_competition_pack.py`, `scripts/build_competition_content.py`; `tests/test_competition_pack.py` (frozen 0.7/0.8 checks, byte determinism, option parity) | Finding 005 (non-deterministic bytes) closed on `ca61bd4`; digest `ae8ba6c4…` |
| **WIRE-02-engine** | `c47f184`, remediated `ca61bd4` | `app/transformation/competition.py` (data-driven engine, 9 production units, closed pools, deterministic policies, external-effect hooks), `competition_scoring.py`, `competition_explain.py`, `ledger.py`; `tests/test_competition_engine.py`, `tests/test_transformation_ledger.py` | Findings 001 (6-team viability), 002 (derived DSS/ESS), 003 (programme limits), 006 (Focus matrix), 007 (IT Lab) closed on `ca61bd4` |
| **WIRE-03-integration** | `c47f184`, remediated `ca61bd4` | `competition_runtime.py`, `competition_present.py`, `competition_content.py`, `app/transformation/runtime.py`, `app/api/runtime_transformation.py`; `model_strategy` sheet command; `tests/test_competition_runtime.py` | Findings 002, 003, 004 (round-1 stakeholder budget/start shares) closed on `ca61bd4`; later commits `cd13076`, `23f97b5`, `994306e` refine industry board, segment portfolio and incumbent share |
| **WIRE-04-calibration** | `c47f184`, remediated `ca61bd4` | `competition_calibrate.py`, `scripts/competition_scripts.py`, `scripts/calibrate_transformation_090.py`; `tests/test_competition_calibration.py`; 41 checks passing | Findings 001 and 006 closed on `ca61bd4`; 0.9 plant constants remain a human acceptance decision |
| **WIRE-05-frontend** | `c47f184`, later UI commits `cd13076`–`994306e` | `frontend/src/components/CompetitionCockpit.jsx` + `.css` wired into `DesignScreen.jsx` and `Debrief.jsx`; builder browser/responsive proof now committed as `frontend/scripts/prove_cockpit_090.py` | Finding 004 closed on `ca61bd4`; new committed proof passes 10 functional + 12 route/viewport checks on disposable SQLite (2026-12-22) |

## Audit trail

- **Initial audit (`c47f184`)**: report
  `/home/ubuntu/projects/mis-sim-audit-cw-20261220/findings/competitive-wiring-2026-12-20.md`
  in the auditor worktree. Verdict Partial; findings `AUD-CW-2026-12-20-001..007`; full
  disposable PostgreSQL `make check` 1164 passed, guards green.
- **Remediation re-audit (`ca61bd4`)**: report
  `/home/ubuntu/projects/mis-sim-audit-cw-ca61bd4/findings/competitive-wiring-2026-12-21-ca61bd4.md`
  in the auditor worktree. Verdict Pass for the remediation; all seven findings closed;
  full disposable PostgreSQL `make check` 1169 passed, guards green. Playwright was not
  repeated on that commit because the frontend diff from `c47f184` was empty.
- **Five follow-up commits after `ca61bd4`** (`cd13076`, `e6172e3`, `e4765c9`, `23f97b5`,
  `994306e`) changed engine/runtime/presenter/scoring/cockpit/spec. Active independent
  re-audit worktree `/home/ubuntu/projects/mis-sim-audit-cw-994306e` is pinned to
  `994306e`; its report was not yet issued on 2026-12-22.
- Audit reports remain in their auditor worktrees; they were not copied or edited here.

## Builder verification (2026-12-22)

See [the 0.9.0 evidence report](../../docs/competitive-causal-model-0.9.0-2026-12-22.md)
and the logs under `findings/competitive-wiring-2026-12-22/`. Summary: 55 focused backend
tests + 18 prototype tests (73 total) + 41 calibration checks + 1 registration-script test +
frontend lint/build + `prove_cockpit_090.py` (10 functional and 12 responsive checks)
passed on disposable local data.

## Remaining before any 0.9.0 release

1. Independent re-audit report for `994306e` must pass.
2. Human acceptance of the 0.9 model and plant constants (`conversion_fixed = 1.4`,
   `unit_run_base = 2.9`).
3. Explicit user authorization for deployment/registration. Rollout steps and boundaries are
   in [`docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md`](../../docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md).
4. Live production remains 0.8.0; Sections A/B/C and S were not touched.
