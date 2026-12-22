# MIS Simulation — current battlecard

Updated 2026-12-22. Live at <https://mis-sim.camdani.com> on pack **0.8.0**. Current action
queue: [TODO.md](TODO.md). Current competitive-candidate evidence:
[0.9.0 status and verification](docs/competitive-causal-model-0.9.0-2026-12-22.md) and
[0.9.0 release/switch plan](docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md);
0.8.0 release evidence: [release gates](docs/release-gates-2026-12-16.md),
[ten-round rehearsal](docs/rehearsal-2026-12-16.md),
[responsive/visual comparison](docs/responsive-visual-2026-12-16.md), and
[enterprise map](docs/frontend-enterprise-map.md).

**Readiness target:** a usable platform verified through our own complete seeded
instructor/student rehearsals before inviting live participants. Recruitment, an observed
human teaching pilot and human pedagogical acceptance follow readiness; they are not
claimed as done.

## Product and guardrails

Student teams manage Quellis Energy Systems' inherited IT estate across **ten rounds** on
the live `quellis_transformation` **0.8.0** pack. A local **0.9.0** candidate adds the
competitive causal model (closed customer/supplier/internal pools, deterministic operating
agents, derived statements, common scorecard) but is not registered or deployed. The student
navigation is Dashboard, Enterprise map, Research, Strategy, IT infrastructure,
Applications, Training, Rollout, Marketplace and Data hub, with Debrief available after
advancement.

- Four authored competitive strategies.
- Shared enterprise infrastructure (platforms, warehouse/lake, Integration, MDM,
  collaboration/email, knowledge/content) is separated from department applications
  (ERP, MES, SCM, CRM, HR, BI/OLAP, Department data mart, AI use cases).
- A shared add-on catalogue uses 0–100 sliders; slider position drives both cost and
  server-side effect.
- Rollout applies to new systems only; Training can target new and existing systems.
- Capital cost is paid in equal parts over lead time from the commitment round; operating
  cost is recurring per round from go-live.
- The Enterprise map at `/map` shows the actual estate and plan, real flow quantities,
  blockers, dependencies and a console drawer.
- AI may explain, role-play and teach; it must not recommend a plan or produce scored
  values. All numeric persona claims must come from scoped engine facts.

## What is available

| Area | Evidence and limit |
|---|---|
| Simulation (M0–M2) | Typed decision sheets, state evolution, accounting, atomic progression, scoped persistence, auth, casepack registry and scheduling. Scope/lifecycle/instructor-start gates independently accepted; legacy packs retained. |
| Student loop (M3/M4) | Transformation design screens, four strategies, 28 options, shared add-on sliders, existing-system training, asset classes, Marketplace/Data hub actions, Marketplace hiring, ten-round browser rehearsal with competent/median/negligent paths. |
| Enterprise map | Dedicated `/map` graph derived from pack + team state; material MWh flows, legacy manual links, data spine, unlock blockers, analytics decision inputs; flow lenses, pulse animation, collision-placed labels, console drawer, responsive fit. |
| Instructor operations (M5) | Course/section setup, roster CSV import/manual enrollment, pack binding, start-readiness and explicit strategies, pause/resume, lock/reopen/advance, monitoring, grade derivation/override/CSV export, section clone/reset/archive. |
| AI | Provider fallback/grounding infrastructure and persona backend exist; student interview UI, chapter-filtered textbook coach and narrated debrief remain open (AI-01–04). |
| Content (M6) | Quellis Energy Systems is the live case: `quellis_transformation` **0.8.0** (10 rounds) on production Sections A/B/C; Showcase S was archived after the demo and **Section C is a six-company pilot** (`M2-301` on Ampfield Energy plus five calibrated AI rivals); `0.7.0` remains the frozen calibration baseline. **0.8.0** adds Chapter 1 IS Strategic Objectives (four objectives, max three; derived Competitive Advantage; survival baseline; hard-gated specialized catalogue), Chapter 6 data governance (compact policy, recurring deterministic audit, file-silo diagnostics, NoSQL/Hadoop/data-mining options), Chapter 9 Bullwhip Index/CRM roles/signal sharing, Chapter 2 TPS/MIS/DSS/ESS/KMS roles, restored Inbox, management-level requests and grounded personas, Chapter 5 IT Powerhouse programs plus IT Lab modules (LB-01–LB-04 lifecycle, deterministic replay and effects; `/lab` live UI), and a Chapter 4 ethics/social challenge bank (13 challenges across rounds 1–10 covering all seven moral dimensions with real cost/delay/trust/adoption/data-risk/KPI tradeoffs; Dashboard card, Inbox cards and Debrief outcomes). C16-9 builder calibration (neutral B6 exact; active 10-round review scenario), full PostgreSQL gate, 0.8 responsive/bind proofs and the pack-version switch plan are complete. The independent audit of 0.8.0 at code `f042709` passed for new sections on 2026-12-19 with `AUD-2026-12-19-002` corrected; after audit close the user authorized the live migration and showcase (code `504187e`). QA-05 final acceptance remains open. Legacy `quellis_energy` 0.3.1 and isolation fixture support compatibility tests. A substantive second vertical remains open (PACK-01/03/04). |
| Competitive 0.9.0 (re-audit Partial; remediation candidate ready) | `quellis_transformation@0.9.0` (content digest `ae8ba6c4…`, 10 rounds) adds the competitive causal model: closed customer/supplier/internal pools, deterministic operating agents, derived double-entry statements, genuine opening scorecard, differentiated company/incumbent opening profiles, 41-check calibration and the `CompetitionCockpit`. Initial audit `c47f184` produced `AUD-CW-2026-12-20-001..007`; remediation `ca61bd4` re-audit passed (1169-test PostgreSQL gate). The 2026-12-22 re-audit of `ca61bd4`–`994306e` returned **Partial**: 001–007 closed again, four new non-blocking findings `AUD-CW-2026-12-22-001..004` open (disposable PostgreSQL gate 1170 passed, guards green; browser proof 13 checks). Read-only production observation: build `994306e`, 0.9.0 registered, Section D active round 1; A/B 0.8.0 active, C/S archived. Remediation for all four is consolidated on branch `build/competitive-remediation-20261222` (docs merged at `5e8da8f`); builder evidence on `5e8da8f`: **full PostgreSQL gate 1172 passed, guards green**, 0.8 bind/responsive proofs green, `prove_cockpit_090.py` (10 functional + 12 responsive checks), 41/41 calibration, 18 prototype tests. Fresh independent re-audit and human acceptance remain open. |
| Release and operations | Production API/frontend/database deployed; backups before backend releases; TLS, health checks, deploy verification and restore rehearsal in place. Bug sweep 2026-12-20: full PostgreSQL gate 1097 passed / 0 skipped, all guards green; 17/17 browser proofs; instructor password reset and archived-login filter; QA-08 profile completed; OPS-05 M2-301 password rotated; QA-05 final acceptance remains external/open. |

## Current verification boundary

- Full backend gate (`make check`) is green; final release-gate counts and any PostgreSQL
  target results are in [release-gates-2026-12-16.md](docs/release-gates-2026-12-16.md).
- Full browser rehearsal (`prove_b6.py`) creates a section through instructor setup, starts
  it, pauses/resumes, reopens a locked team, plays all ten rounds as competent/median/
  negligent teams, reads debriefs, checks monitoring, derives grades, saves/exports/clears
  an override, exports CSV, clones/resets a setup copy, archives the completed instance, and
  checks four widths plus diagnostics. Persisted firm scores: **81.7% / 49.6% / 24.8%**;
  grades **0.8173 / 0.4958 / 0.2483**.
- Responsive visual proof (`prove_responsive_visual.py`) checks 96 route/viewport
  combinations across design screens, legacy React student routes and instructor workspaces
  at 1440/1280/1024/720: zero overflow, zero offscreen controls outside table scroll wraps,
  zero clipped labels, Inter/navy system and no external font requests.
- Enterprise map proof passed locally and against public production; ten-round rehearsal
  and auth/isolation canaries passed on a disposable seeded database.
- **Independent audit boundary (2026-12-16):** fresh auditor report on candidate `503007d`
  reproduced the full gate (1018 passed, 0 skipped, 13 guards green); **QA-07 passed**;
  **REHEARSAL-01 passed**; `AUD-001..005` were fixed and the **2026-12-19 re-audit closed
  all five** on candidate `70ea3d1` (code `1e73147`); proofs/lint/build passed. The sole
  report-only stamp note (`AUD-2026-12-19-001`) is corrected in the release-gate note.
  QA-05 final acceptance remains with the reviewer/user; production acceptance is not
  self-awarded. See [audit response](docs/audit-response-2026-12-16.md).
- **Competitive 0.9.0 audit boundary (2026-12-22):** initial audit at `c47f184` was Partial
  with `AUD-CW-2026-12-20-001..007` (1164-test gate); remediation re-audit at `ca61bd4`
  passed with all findings closed (1169-test disposable PostgreSQL gate, guards green). The
  re-audit of `ca61bd4`–`994306e` returned **Partial**: 001–007 closed again, four new
  non-blocking findings `AUD-CW-2026-12-22-001..004` open; 1170-test PostgreSQL gate green,
  browser proof 13 checks. Report:
  `/home/ubuntu/projects/mis-sim-audit-cw-994306e/findings/competitive-wiring-2026-12-22-994306e.md`.
  Builder remediation is consolidated on `build/competitive-remediation-20261222` (docs
  merged at `5e8da8f`); full disposable PostgreSQL gate on `5e8da8f` passed 1172 tests with
  13 guards green, and 0.8 bind/responsive proofs are green; fresh independent re-audit is
  pending. Read-only production observation: build `994306e`, 0.9.0 registered, Section D
  active round 1; not accepted by this work.
  See [0.9.0 status](docs/competitive-causal-model-0.9.0-2026-12-22.md) and
  [remediation](docs/competitive-remediation-2026-12-22.md).

## Next work, in order

1. **Fresh independent re-audit of consolidated remediation branch**
   `build/competitive-remediation-20261222` (docs merged at `5e8da8f`, where the full
   disposable PostgreSQL gate passed 1172 tests and 0.8 proofs are green); do not claim
   acceptance before its report passes.
2. **User acceptance and 0.9.0 release decision** — review the four findings and the
   remediation branch, accept the competitive model and plant constants
   (`conversion_fixed = 1.4`, `unit_run_base = 2.9`), then decide the live Section D and any
   deploy/registration/binding. See
   [release/switch plan](docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md).
   **QA-05 final acceptance** remains with the user/reviewer.
3. **PILOT-03** — human decision-by-decision playthrough around round 5 and usability
   feedback on the live 0.8.0 six-team pilot Section C.
4. **AI-01–04** — student persona interviews, chapter-filtered textbook coach, grounded
   debrief narration and refreshed acceptance.
5. **PACK-01/03/04** — choose and author a substantive second vertical with independent
   content review.
6. **Observed human pilot** — recruit participants and complete the human acceptance record
   after platform readiness; do not substitute seeded technical evidence.

Use [TODO.md](TODO.md) for exact evidence, decisions and release history. Distinguish
implemented, locally verified, independently reviewed and production accepted. Historical
audit records under `findings/`, `handoffs/` and `design/` remain history.
