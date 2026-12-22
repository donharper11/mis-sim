# Pack 0.9.0 — competitive causal model wiring, re-audit status and local verification

Date: 2026-12-22. Scope: builder status and evidence record for the local 0.9.0 candidate.
**This document does not self-award independent audit acceptance, does not close QA-05 and
does not authorize production registration, section binding or deployment.** The live
experience remains pack **0.8.0**.

## Candidate and invariants

- Branch `build/readiness-2026-10-06`, candidate **`994306e`** (pushed to `origin` and
  verified on 2026-12-22). Working tree at the candidate is clean.
- New pack directory `backend/packs/quellis_transformation_090/`:
  - identity `quellis_transformation@0.9.0`, 10 rounds;
  - content digest `ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f`;
  - generated `transformation.yaml` sha256
    `eaa262e7f5c3766c5f076c6ca9313fd9046952cad71086ba6fc1b2e33f3cd46f`.
- Frozen packs unchanged: 0.7.0 file sha256 `b487377d…`, registry digest `76422d01…`;
  0.8.0 file sha256 `99e157f8…`, registry digest `2949fd8e…`. 0.8.0 calibration still
  passes and live 0.8.0 sections were not modified.
- Pack contents: 42 options, 9 production units (273 users), 5 add-ons, 4 strategies and
  objectives, 4 customer segments, 3 suppliers, 2 incumbents, 9 programmes (8 authored plus
  change sprint), 4 hire roles and 21 KPIs.
- Production boundary (read-only audit check on 2026-12-21): no 0.9.0 casepack row;
  Sections A/B/C on 0.8.0 round 1 active; Section S on 0.8.0 round 6 archived; public build
  `28c38e9`. No production registration, binding, migration or deploy was performed for
  0.9.0.

## Build history

| Commit | Work |
|---|---|
| `e6cb09c` | Competitive causal model prototype, spec (`design/17-competitive-causal-model-spec.md`) and 18 prototype tests |
| `ee1a642` | WIRE-01..05 builder handoff packet under `handoffs/competitive-wiring-2026-12-20/` |
| `c47f184` | Wired WIRE-01..05: 0.9.0 pack, pure engine + ledger, runtime/API integration, calibration scripts and `CompetitionCockpit` |
| `ca61bd4` | Remediated audit findings `AUD-CW-2026-12-20-001` through `-007` |
| `cd13076` | Differentiated industry board with company opening profiles |
| `e6172e3`, `e4765c9` | Industry board opening-posture caption clarification and lint fix |
| `23f97b5` | Segment portfolio layer with equal calibrated baseline index |
| `994306e` | Rebalanced incumbent opening share so six-team market stays contestable |

Module-to-evidence mapping is in
[`handoffs/competitive-wiring-2026-12-20/STATUS.md`](../handoffs/competitive-wiring-2026-12-20/STATUS.md).

## Independent audit history

- **Initial audit at `c47f184`:** Partial with findings `AUD-CW-2026-12-20-001..007`
  (collapsed 6-team calibration, derived DSS/ESS not scored, programme limits split between
  save and execute, round-1 stakeholder zero budget/flat shares, non-deterministic pack
  bytes, Focus Strategy outside calibration matrix, IT Lab untested/silent failure).
  Disposable PostgreSQL `make check`: **1164 passed**, every guard green. Report:
  `/home/ubuntu/projects/mis-sim-audit-cw-20261220/findings/competitive-wiring-2026-12-20.md`
  in the auditor worktree.
- **Remediation re-audit at `ca61bd4`:** **Overall Pass**, findings 001–007 closed by
  execution, frozen 0.7/0.8 hashes unchanged, calibration 41/41, 54 competitive tests
  passed. Disposable PostgreSQL `make check`: **1169 passed**, 358 warnings, all guards
  green. The auditor did not repeat Playwright on the remediation commit because the
  frontend diff from `c47f184` was empty. Report:
  `/home/ubuntu/projects/mis-sim-audit-cw-ca61bd4/findings/competitive-wiring-2026-12-21-ca61bd4.md`
  in the auditor worktree.
- **Current re-audit:** the five commits after `ca61bd4` (`cd13076` through `994306e`)
  changed the competition engine, runtime, presenters, scoring, cockpit and spec.
  The active auditor worktree `/home/ubuntu/projects/mis-sim-audit-cw-994306e` is pinned to
  `994306e`; its report was not yet issued on 2026-12-22. **No acceptance is claimed for
  `994306e`.** The audit reports remain in their auditor worktrees and were not copied or
  altered here.

## Calibration (builder run on `994306e`)

`backend/scripts/calibrate_transformation_090.py` reports **41/41 checks passing**
([log](../findings/competitive-wiring-2026-12-22/calibration-090.log)):

- baseline normalized index is identical for identical starting profiles (`0.441`);
- plant constants `conversion_fixed = 1.4` and `unit_run_base = 2.9` are the economic
  retune that keeps six-team competent cost leadership viable; they remain a human
  acceptance decision;
- true six-team roster `mixed_6` uses six distinct keys: competent last-4 operating margins
  are cost leadership **+1.0%** (two firms), differentiation **+11.3%**, intimacy **+9.5%**,
  all with zero emergency debt; median and negligent sheets still borrow;
- four-team alignment margin **+0.1594** (intimacy 0.7381, cost 0.7332, differentiation
  0.7254 vs misaligned 0.5660);
- Focus Strategy is in the matrix (`focus_vs_cost` score 0.7400, last-4 margin **16.4%**,
  zero emergency debt);
- no strategy dominates: intimacy and cost win scenarios, differentiation and Focus lead
  segments in their mixes, and no weak/negligent script wins a scenario;
- statements, bridges and closed-pool share residuals hold on every scenario; all
  options/units/add-ons/programmes/hires have authored effects.

## Local builder verification (2026-12-22)

These are builder-side checks on disposable data, not a substitute for the independent
re-audit.

| Check | Result | Evidence |
|---|---|---|
| Focused backend tests (`test_competition_pack`, `test_competition_engine`, `test_transformation_ledger`, `test_competition_runtime`, `test_competition_calibration`) | **55 passed** | [focused-tests-090.log](../findings/competitive-wiring-2026-12-22/focused-tests-090.log) |
| Prototype reference suite | **18 passed** | [prototype-tests-090.log](../findings/competitive-wiring-2026-12-22/prototype-tests-090.log) |
| Calibration CLI | **41/41 checks** | [calibration-090.log](../findings/competitive-wiring-2026-12-22/calibration-090.log) |
| 0.9.0 registration script test (dry run, apply, unbound refresh, bound-digest refusal) | **1 passed** | [register-090-test.log](../findings/competitive-wiring-2026-12-22/register-090-test.log) |
| Frontend lint and production build | **PASS** | [frontend-lint-build.log](../findings/competitive-wiring-2026-12-22/frontend-lint-build.log) |
| New browser proof `frontend/scripts/prove_cockpit_090.py` on disposable SQLite | **PASS — 10 functional checks + 12 cockpit route/viewport checks** at 1440/1280/1024/720 | [prove-cockpit-090.log](../findings/competitive-wiring-2026-12-22/prove-cockpit-090.log), [responsive-results.json](../findings/competitive-wiring-2026-12-22/responsive-results.json) |

The browser proof creates Section K through Instructor setup, binds
`quellis_transformation@0.9.0`, starts 10 rounds, and verifies: first-login Situation Brief;
industry board with two differentiated incumbents and baseline copy; six-group stakeholder
strip with open-round budget `$1.50M` and distinct segment start shares; strategy and
objective editing; all six pre-close drawers; round-1 close via Instructor round control;
populated score/share/profit/statements/internal-adoption/supplier drawers; statements
balance and reconcile; competitive Debrief tabs and Decisions sidebar; and a four-width
responsive sweep with zero overflow, clipping, offscreen controls or unexpected browser
diagnostics. It also confirms persisted state: `quellis_transformation@0.9.0`, 10 rounds,
round 2 active and round-1 digest `ae8ba6c4…`.

## New rollout preparation (not executed against production)

- `backend/scripts/register_transformation_090.py` — dry-run by default; registers or
  refreshes an **unbound** 0.9.0 row and refuses to change the digest once any section is
  bound. Tested on disposable SQLite only.
- [0.9.0 release readiness and switch plan](competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md)
  — preconditions, registration steps, new-section-only binding path, backup/rollback and
  evidence requirements.
- `frontend/scripts/prove_cockpit_090.py` — committed local browser/responsive proof for the
  0.9 cockpit; never run against production or a populated shared database.

## Open boundary

1. **Independent re-audit of `994306e` must finish and pass** (worktree
   `mis-sim-audit-cw-994306e`); no acceptance is self-awarded.
2. **Human acceptance** of the 0.9 competitive model, including the retuned plant constants
   (`conversion_fixed = 1.4`, `unit_run_base = 2.9`) and calibration margins.
3. **User authorization** is required before any code deploy, pack registration, section
   binding or migration. Recommended path: deploy code, register 0.9.0, then bind **new**
   sections only; do not rebind live 0.8.0 Sections A/B/C or Section S.
4. QA-05 final acceptance remains external/open; PILOT-03 (human playthrough on the live
   0.8.0 six-team Section C), AI-01–04, the second vertical and the observed human pilot
   remain open.
