# Evidence manifest — pack 0.8.0 audit

All paths are relative to the repository root unless noted. This manifest is a reading
guide, not a substitute for independent reproduction.

## 1. Candidate history

Last independently audited candidate: `70ea3d1` (code `1e73147`; prior report
`/home/ubuntu/projects/mis-sim-audit-20261219/findings/reaudit-2026-12-19/REPORT.md`).
That audit predates the 0.8.0 curriculum expansion and does not cover it.

0.8.0 implementation/release commits after `70ea3d1`:

| Commit | Subject |
|---|---|
| `5206c3f` | Add pack 0.8.0 Chapter 1 IS strategic objectives |
| `90cf7d3` | Add pack 0.8.0 Chapter 6 governance, audit and data foundations |
| `4713375` | Fix async registry row delete in 0.8.0 refresh script |
| `8f8e727` | Add pack 0.8.0 Chapter 9 Bullwhip diagnostic, signal sharing and CRM roles |
| `a416b85` | Add pack 0.8.0 Chapter 2 system roles, derived DSS/ESS and Power BI/Tableau |
| `e24048d` | Add pack 0.8.0 Chapter 2 Inbox, management levels and grounded personas |
| `350e5dc` | Add pack 0.8.0 Chapter 5 IT Powerhouse programs and restored calendar UI |
| `3b17169` | Add pack 0.8.0 Chapter 5 IT Lab modules and restored live lab UI |
| `4092bba` | Add pack 0.8.0 Chapter 4 ethics and social challenges |
| `afba8c4` | Fix 0.7 pack digest drift under production pydantic 2.10 |
| `54e9314` | Show loading shell with sidebar and keep design nav on map and debrief |
| `f042709` | Add C16-9 0.8 calibration review, responsive/bind proofs and switch plan (code release under audit) |
| `77a5326` | Record C16-9 release deploy, backup and public verification (docs/evidence baseline) |

Every slice has intervening docs/evidence commits; inspect `git log --oneline
70ea3d1..77a5326` for the complete sequence. The handoff packet itself is docs-only.

## 2. Packs and generators

- 0.7.0: `backend/packs/quellis_transformation/` — digest
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`
- 0.8.0: `backend/packs/quellis_transformation_080/` — digest
  `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`
- Authoring/generators: `backend/scripts/build_transformation_content.py`,
  `backend/scripts/build_quellis_pack.py`
- Registration CLI: `backend/scripts/register_transformation_080.py` (registers/refreshes
  only while 0.8.0 is unbound; refuses digest changes once bound). No production section is
  bound at handoff.

## 3. Feature implementation map

Backend:
- `backend/app/transformation/model.py` — core 10-round engine, round/decision dispatch,
  neutral defaults, shared state, round records.
- `backend/app/transformation/objectives.py` — Ch 1 objective catalog/selection, derived
  Competitive Advantage, survival baseline and gates.
- `backend/app/transformation/ch2.py` — system-role taxonomy (TPS/MIS/DSS/ESS/KMS),
  derived DSS/ESS prerequisites and system-role metadata.
- `backend/app/transformation/ch9.py` — Bullwhip Index, supply-chain signal-sharing policy
  and effects, operational/analytical CRM derivation.
- `backend/app/transformation/governance.py` — Ch 6 policy validation, recurring audit,
  file-environment diagnostics and KPI/data effects.
- `backend/app/transformation/inbox.py` — Inbox requests/levels, grounded persona answers,
  fallback and response recording.
- `backend/app/transformation/programs.py` — IT Powerhouse programme catalogue, targets,
  active/expired/repeat/cancel lifecycle and effects.
- `backend/app/transformation/lab.py` — IT Lab LB-01–LB-04 prerequisites, configure/test/
  deploy lifecycle, replay and effects.
- `backend/app/transformation/challenges.py` — Ch 4 challenge bank, validation, response,
  deterministic effects, coverage and rows.
- `backend/app/transformation/map.py`, `present.py`, `runtime.py`, `score.py`, `why.py`,
  `company.py`, `calibrate.py` — map integration, views/history, commands, scoring/why,
  calibration harness.
- `backend/app/api/runtime_transformation.py`, `backend/app/simulation/types.py` — API
  views/commands and command allowlists.

Frontend:
- `frontend/src/design/DesignScreen.jsx`, `frontend/src/components/DesignShell.jsx`,
  `frontend/src/components/DesignShell.css`, `frontend/src/design/dcRuntime.js`,
  `frontend/src/pages/Shell.jsx` — design canvas loading shell, shared navigation and
  map/debrief shell.
- Screens: `Strategy.dc.html`, `Applications.dc.html`, `Dashboard.dc.html`,
  `Data.dc.html`, `Inbox.dc.html`, `Lab.dc.html`, `Powerhouse.dc.html`, `Market.dc.html`,
  `Research.dc.html`, `Training.dc.html`, `Rollout.dc.html`, `Platform.dc.html`.
- React pages: `frontend/src/pages/EnterpriseMap.jsx` / `.css`, `Debrief.jsx`.

## 4. Automated tests

New/extended backend tests (all run inside `make check`):
- `backend/tests/test_transformation_080_calibration.py` — 0.7/0.8 exact neutral parity
  and deterministic active 0.8.0 10-round scenario.
- `backend/tests/test_transformation_objectives.py`
- `backend/tests/test_transformation_governance.py`
- `backend/tests/test_transformation_ch9.py`
- `backend/tests/test_transformation_ch2.py`
- `backend/tests/test_transformation_inbox.py`, `test_transformation_inbox_api.py`
- `backend/tests/test_transformation_programs.py`
- `backend/tests/test_transformation_lab.py`
- `backend/tests/test_transformation_challenges.py`
- Existing guards/regressions relevant: `test_transformation_calibration.py`,
  `test_transformation_golden.py`, `test_transformation_company.py`,
  `test_transformation_fields.py`, `test_transformation_screens.py`,
  `test_transformation_play.py`, `test_transformation_weighted.py`-style score/why tests,
  plus auth/scope/isolation suites and all `check_*.py` guards in `make check`.

Frontend/browser proofs:
- `frontend/scripts/prove_objectives.py`
- `frontend/scripts/prove_governance.py`
- `frontend/scripts/prove_ch9.py`
- `frontend/scripts/prove_ch2.py`
- `frontend/scripts/prove_inbox.py`
- `frontend/scripts/prove_powerhouse.py`
- `frontend/scripts/prove_lab.py`
- `frontend/scripts/prove_challenges.py`
- `frontend/scripts/prove_navigation_loading.py`
- `frontend/scripts/prove_responsive_080.py`
- `frontend/scripts/prove_bind_080.py`
- Regressions: `prove_company.py`, `prove_decision_screens.py`,
  `prove_enterprise_map.py`, `prove_responsive_visual.py`, `prove_b4.py`, `prove_b6.py`.

## 5. Recorded builder evidence (reproduce independently)

Recorded full gate (disposable PostgreSQL 16; 5 target DBs):

- `findings/laudon-080-release-2026-12-19/make-check-with-postgres.log` —
  **1095 passed, 0 skipped, 349 warnings, 793.58s; all guards green**, exit 0.

Recorded proofs and expected results (`findings/laudon-080-release-2026-12-19/`):

| Log | Expected |
|---|---|
| `regression-080-prove_objectives.log` | 9 checks, 9 responsive, clean diagnostics |
| `regression-080-prove_governance.log` | 10 checks, 6 responsive, clean diagnostics |
| `regression-080-prove_ch9.log` | 13 checks, 9 responsive, clean diagnostics |
| `regression-080-prove_ch2.log` | 9 checks, 6 responsive, clean diagnostics |
| `regression-080-prove_inbox.log` | 10 checks, 9 responsive, clean diagnostics |
| `regression-080-prove_powerhouse.log` | 11 checks, 6 responsive, clean diagnostics |
| `regression-080-prove_lab.log` | 10 checks, 6 responsive, clean diagnostics |
| `regression-080-prove_challenges.log` | 10 checks, 6 responsive, clean diagnostics |
| `navigation-loading-proof-local.log` | 6 checks, clean diagnostics |
| `responsive-080-proof.log` + `responsive-080-results.json` | 56 route/viewport checks, zero overflow/clipping, design sidebar present |
| `bind-080-proof.log` | instructor binds 0.8.0, starts 10 rounds; student sees all new screens; Section H bound active |
| `rehearsal-b6-exact.log` | 81.7% / 49.6% / 24.8%; grades 0.8173 / 0.4958 / 0.2483 |
| `rehearsal-b4-instructor.log` | Section D 0.7.0 starts round 1 of 10, advances to 2 |
| `regression-070-prove_responsive_visual.log` | 96 route/viewport checks, zero overflow/clipping, Inter/navy, no external fonts |
| `backend-080-calibration-tests.log` | 2 passed (`test_transformation_080_calibration.py`) |
| `calibration-harness-070-080.log` | 21/21 both packs; identical neutral results |
| `production-verify.log`, `deploy.log` | release `f042709`, backup, public proofs, production state |
| `frontend-lint.log`, `frontend-build.log` | lint/build pass |

Earlier slice evidence remains under:
`findings/laudon-ch1-2026-12-19/`, `findings/laudon-ch2-2026-12-19/`,
`findings/laudon-ch2-inbox-2026-12-19/`, `findings/laudon-ch4-challenges-2026-12-19/`,
`findings/laudon-ch5-powerhouse-2026-12-19/`, `findings/laudon-ch5-lab-2026-12-19/`,
`findings/laudon-ch6-2026-12-19/`, `findings/laudon-ch9-2026-12-19/`,
`findings/navigation-loading-sidebar-fix-2026-12-19/`,
`findings/production-0.7-digest-fix-2026-12-19/`.

## 6. Reports and design references

- Spec: `design/16-laudon-alignment-expansion.md` (C16-0..C16-9 acceptance gates).
- Calibration review: `docs/laudon-080-calibration-review-2026-12-19.md`.
- Release readiness, proofs and switch plan:
  `docs/laudon-080-release-readiness-and-switch-plan-2026-12-19.md`.
- Slice reports:
  - `docs/laudon-ch1-objectives-2026-12-19.md`
  - `docs/laudon-ch2-system-roles-2026-12-19.md`
  - `docs/laudon-ch2-inbox-personas-2026-12-19.md`
  - `docs/laudon-ch4-challenges-2026-12-19.md`
  - `docs/laudon-ch5-it-powerhouse-2026-12-19.md`
  - `docs/laudon-ch5-it-lab-2026-12-19.md`
  - `docs/laudon-ch6-governance-2026-12-19.md`
  - `docs/laudon-ch9-bullwhip-crm-2026-12-19.md`
- Fixes:
  - `docs/production-0.7-digest-fix-2026-12-19.md`
  - `docs/navigation-loading-sidebar-fix-2026-12-19.md`
- Prior audit context (not 0.8.0): `docs/audit-response-2026-12-16.md`,
  `docs/release-gates-2026-12-16.md`.
- Orientation: `README.md`, `BATTLECARD.md`, `TODO.md`, `CLAUDE.md`.

## 7. Production state recorded at handoff

- Live code release `f042709`, docs/evidence `77a5326`, in sync at handoff record time
  (`deploy/deploy.sh --check`; use current `HEAD` / `/version.json` for latest docs stamp).
- Public health `{"status":"ok"}`; public navigation proof (M2-301) 6 checks and public
  enterprise map proof passed after the release.
- Registry: exactly 0.7.0 `76422d01…` and 0.8.0 `2949fd8e…`.
- Sections A/B/C all `quellis_transformation 0.7.0`, 10 rounds, round 1, active;
  `transformation_round_v1` count 0. C has one saved unsubmitted Collaboration plan on
  Ampfield Energy (revision 1); all other team sheets revision 0.
- Backup from the C16-9 deploy:
  `~/backups/mis-sim/mis_sim-20261219-212355-pre-f042709.dump`.

## 8. Out of scope / still open

- QA-05 final user/reviewer acceptance (this review informs it; do not assume closure).
- QA-08 cohort load profiling.
- OPS-05 production `M2-301` password rotation (parked by user).
- AI-01–AI-04 optional grounded AI features; live provider availability separate.
- PACK-01/03/04 second industry vertical.
- PILOT-03 observed human teaching pilot.
- Any switch of existing Sections A/B/C to 0.8.0 (explicit user authorization required;
  new-section path is the recommended classroom route and is covered by
  `prove_bind_080.py`).
