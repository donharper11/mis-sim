# Pack 0.9.0 — competitive causal model wiring, re-audit status and local verification

Date: 2026-12-22 (released 2026-12-25). Scope: builder status and evidence record for the
local 0.9.0 candidate. **Status update:** the docs-only successor `010e957` passed
independent audit (no findings open); the user accepted model semantics, plant constants and
41/41 calibration, and the release was deployed on 2026-12-25 with Section D archived and
fresh Section E active on 0.9.0. See
[the release record](competitive-0.9.0-release-record-2026-12-25.md) and
[launch-readiness status](launch-readiness-2026-12-25.md). QA-05 and the observed human pilot
remain last gates. The rest of this document records the historical 2026-12-22 candidate
status.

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
- Production boundary (read-only auditor observation on 2026-12-22; not acceptance):
  public build `994306e`; `quellis_transformation@0.9.0` registered (`ae8ba6c4f7e0…`);
  **Section D is 0.9.0 active at round 1**; Sections A/B are 0.8.0 active round 1; Section
  C is 0.8.0 archived round 1; Section S is 0.8.0 archived round 6. The auditor did not
  register or bind Section D, and the docs/remediation work did not modify production.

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
- **Re-audit of `ca61bd4`–`994306e` (2026-12-22):** **Partial**. Findings 001–007 were
  re-run and closed again; four new non-blocking findings are open:
  `AUD-CW-2026-12-22-001` (opening profiles only on six exact names / no Create-team
  rename), `002` (baseline-only 44.1% shift, empty-close jump, double affinity, two-team
  incumbent scale), `003` (double-click Create team duplicate), and `004` (stale incumbent
  segment chips after close). Disposable PostgreSQL gate: **1170 passed**, 358 warnings,
  866.21s, all guards green; browser proof **13 checks** passed. Report:
  `/home/ubuntu/projects/mis-sim-audit-cw-994306e/findings/competitive-wiring-2026-12-22-994306e.md`
  in the auditor worktree. **No acceptance is claimed for `994306e`.** Builder remediation
  for 001–004 is consolidated on branch `build/competitive-remediation-20261222`
  (docs branch merged at `5e8da8f`), with full disposable PostgreSQL gate 1172 passed and
  0.8 browser proofs green; see [remediation](competitive-remediation-2026-12-22.md). The
  audit reports remain in their auditor worktrees and were not copied or altered here.
- **Re-audit of `e0a191a` (2026-12-22):** **Partial, documentation-only.** Findings
  `AUD-CW-2026-12-20-001..007` and `AUD-CW-2026-12-22-001..004` were closed by execution;
  full disposable PostgreSQL `make check` passed (**1172 passed**, 366 warnings, 866.79s,
  all guards green) and browser/lint/build checks passed. The sole open item is
  `AUD-CW-2026-12-22-005`: `design/17` quoted pre-change calibration point estimates.
  Those figures (and the matching summary below) are corrected on the docs-only branch
  `build/competitive-docfix-005-20261222`; product code is unchanged from `e0a191a`.
  Report: `/home/ubuntu/projects/mis-sim-audit-cw-e0a191a/findings/competitive-wiring-2026-12-22-e0a191a.md`
  in the auditor worktree. QA-05 and human acceptance remain open.

## Calibration (builder run on `e0a191a`)

`backend/scripts/calibrate_transformation_090.py` reports **41/41 checks passing**
([log](../findings/competitive-docfix-005-20261222/calibration.log)):

- baseline normalized index is identical for identical starting profiles (`0.506` on
  `e0a191a`; the `994306e` 0.441 baseline shift was corrected by finding 002);
- plant constants `conversion_fixed = 1.4` and `unit_run_base = 2.9` are the economic
  retune that keeps six-team competent cost leadership viable; they remain a human
  acceptance decision;
- true six-team roster `mixed_6` uses six distinct keys: competent last-4 operating margins
  are cost leadership **+1.8%** (two firms), differentiation **+12.9%**, intimacy **+11.0%**,
  all with zero emergency debt; median and negligent sheets still borrow;
- four-team alignment margin **+0.1719** (intimacy 0.7459, cost 0.7384, differentiation
  0.7247 vs misaligned 0.5527);
- Focus Strategy is in the matrix (`focus_vs_cost` score 0.7411, last-4 margin **17.8%**,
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

1. **Fresh independent re-audit of the consolidated candidate** (`build/competitive-remediation-20261222`,
   docs branch merged at `5e8da8f`; full disposable PostgreSQL gate 1172 passed, 0.8 proofs
   green) remains open; the 2026-12-22 re-audit of `994306e` was **Partial** with four
   non-blocking findings. No acceptance is self-awarded.
2. **Production observation is not acceptance:** read-only 2026-12-22 evidence shows build
   `994306e`, 0.9.0 registered and **Section D active at round 1**; A/B are 0.8.0 active and
   C/S archived. The auditor did not register/bind Section D; this docs/remediation work
   did not modify production. Accepting the wiring or live section remains the user's
   decision.
3. **Human acceptance** of the 0.9 competitive model, including the retuned plant constants
   (`conversion_fixed = 1.4`, `unit_run_base = 2.9`) and calibration margins.
4. **User authorization** is required before any code deploy, pack registration, section
   binding or migration. Recommended path: deploy code, register 0.9.0, then bind **new**
   sections only; do not rebind live 0.8.0 Sections A/B/C or Section S.
5. QA-05 final acceptance remains external/open; PILOT-03 (human playthrough on the live
   0.8.0 six-team Section C), AI-01–04, the second vertical and the observed human pilot
   remain open.
