# MIS Simulation

A round-based business simulation for an undergraduate **Management Information Systems**
course (Laudon & Laudon; ~8 chapters, emphasis on Ch 1–3, 5, 6, 12).

Student teams inherit Quellis Energy Systems' existing IT estate, choose a competitive
strategy and plan that estate across **ten rounds** — deciding where to invest, what to
train, how to roll out and adopt technology, and how to respond to operational and data
problems. The current live engine is the ten-round transformation pack
**`quellis_transformation` 0.8.0**. Technology creates business value only when people can
use it and management makes coherent decisions:

```
Realised Value  =  Technology Capability  ×  Organisational Readiness  ×  Management Quality
```

**Last reconciled: 2026-12-22.** Start with [BATTLECARD.md](BATTLECARD.md) for current
status and [TODO.md](TODO.md) for the ordered open queue. Historical audit records and
older handoffs remain in the repository as history.

## Current status

- **Live production:** <https://mis-sim.camdani.com>. FastAPI + PostgreSQL API via Docker
  Compose on the build host; React + Vite production build served from the relay. Releases
  use `deploy/deploy.sh` (database backup before backend rebuild) and are verified with
  `deploy/deploy.sh --check`.
- **Live case:** Quellis Energy Systems, `quellis_transformation` **0.8.0**, 10 rounds.
  Production Sections A/B/C are on 0.8.0 at clean round 1; **Showcase 0.8.0 (mid-game)** S
  was archived after the demo, and **Section C** is now a six-company pilot with `M2-301` on
  Ampfield Energy and five calibrated AI rivals. `0.7.0` remains the frozen calibration
  baseline. Instructor Setup now has an instructor-controlled password reset to student ID;
  `M2-301`'s production password was rotated (OPS-05 done) and is stored only in the host
  credentials file. **Pack 0.8.0** adds the Chapter 1 IS Strategic Objectives layer, the Chapter 2
  TPS/MIS/DSS/ESS/KMS system roles with Power BI/Tableau and restored Inbox/personas, the
  Chapter 4 ethics and social challenges, the Chapter 5 IT Powerhouse + IT Lab, the
  Chapter 6 data-governance layer and the Chapter 9 Bullwhip/CRM layer. The independent
  audit of 0.8.0 at code `f042709` passed for new sections, with
  `AUD-2026-12-19-002` corrected in
  [`docs/audit-response-080-2026-12-19.md`](docs/audit-response-080-2026-12-19.md); the
  post-audit live migration/showcase is recorded in
  [`docs/live-080-migration-and-showcase-2026-12-19.md`](docs/live-080-migration-and-showcase-2026-12-19.md).
  QA-05 final acceptance remains external/open. See
  [`docs/laudon-ch1-objectives-2026-12-19.md`](docs/laudon-ch1-objectives-2026-12-19.md),
  [`docs/laudon-ch2-system-roles-2026-12-19.md`](docs/laudon-ch2-system-roles-2026-12-19.md),
  [`docs/laudon-ch2-inbox-personas-2026-12-19.md`](docs/laudon-ch2-inbox-personas-2026-12-19.md),
  [`docs/laudon-ch5-it-powerhouse-2026-12-19.md`](docs/laudon-ch5-it-powerhouse-2026-12-19.md),
  [`docs/laudon-ch5-it-lab-2026-12-19.md`](docs/laudon-ch5-it-lab-2026-12-19.md),
  [`docs/laudon-ch4-challenges-2026-12-19.md`](docs/laudon-ch4-challenges-2026-12-19.md),
  [`docs/laudon-ch6-governance-2026-12-19.md`](docs/laudon-ch6-governance-2026-12-19.md) and
  [`docs/laudon-ch9-bullwhip-crm-2026-12-19.md`](docs/laudon-ch9-bullwhip-crm-2026-12-19.md).
  The older `quellis_energy` pack and isolation fixture remain supported for compatibility
  tests and legacy proofs.
- **Competitive 0.9.0 candidate (re-audit Partial; remediation branch prepared):**
  `quellis_transformation@0.9.0` (content digest `ae8ba6c4f7e0…`) adds a deterministic
  competitive causal model: closed customer/supplier/internal pools, strategy → objectives →
  capabilities → operations → statements → common scorecard, differentiated company and
  incumbent opening portfolios, and a competition cockpit. Initial audit at `c47f184`
  produced `AUD-CW-2026-12-20-001..007`; remediation `ca61bd4` passed re-audit with a
  1169-test PostgreSQL gate. The 2026-12-22 re-audit of `ca61bd4`–`994306e` returned
  **Partial**: findings 001–007 closed again, four new non-blocking findings
  `AUD-CW-2026-12-22-001..004` open. **Read-only production observation 2026-12-22:** public
  build `994306e`; 0.9.0 is registered and **Section D is active at round 1**; Sections A/B
  are 0.8.0 active, C/S archived. The auditor did not register or bind Section D, and this
  work did not modify production. Remediation for all four findings is consolidated on
  branch `build/competitive-remediation-20261222` (docs branch merged at `5e8da8f`; full
  PostgreSQL gate 1172 passed, 0.8 browser proofs green) awaiting fresh re-audit and human
  acceptance. Evidence: [0.9.0 status](docs/competitive-causal-model-0.9.0-2026-12-22.md),
  [remediation](docs/competitive-remediation-2026-12-22.md) and
  [release/switch plan](docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md).
- **Student experience (transformation pack):** design-canvas screens mounted in the
  authenticated shell — **Dashboard, Enterprise map, Research, Strategy, IT
  infrastructure, Applications, Training, Rollout, Marketplace, Data hub** — plus the
  **Debrief** results page. Decisions use real engine-backed controls:
  - four competitive strategies (Cost Leadership, Differentiation, Focus, Laggard);
  - separate **shared enterprise infrastructure** and **department application** asset
    classes;
  - 28 options including public/on-premises/hybrid platforms, warehouse/lake, Integration,
    MDM, collaboration/email, knowledge/content, ERP/MES/SCM/CRM/HR, BI/OLAP, Department
    data mart and AI use cases;
  - a shared add-on catalogue with 0–100 sliders whose position controls both cost and
    effect (Integration, Analytics, Automation, Security, Mobile portal);
  - Rollout for new systems only; Training for both new and existing systems (including
    inherited Sage 300, Exchange, spreadsheets and SQL Server);
  - explicit cost semantics: capital is paid in equal parts over lead time from the
    commitment round; operating cost is charged per round from go-live;
  - live **Enterprise map** at `/map` with estate/plan nodes, real volume labels (MWh per
    round, users, six master entities, 23 KPI measures), dependency blockers, flow lenses,
    animated active/planned flows and a console drawer.
- **Instructor operations:** course/section setup, roster CSV import and manual enrollment,
  digest-pinned pack binding, explicit strategy start-readiness, round control
  (pause/resume, lock/reopen, advance), monitoring, grade derivation/overrides/CSV export,
  and section clone/reset/archive lifecycle.
- **Verification (builder/local evidence):** see
  [release-gate report](docs/release-gates-2026-12-16.md),
  [ten-round rehearsal](docs/rehearsal-2026-12-16.md),
  [responsive/visual comparison](docs/responsive-visual-2026-12-16.md) and
  [Enterprise map proof](docs/frontend-enterprise-map.md). The full backend gate runs
  pytest, every `check_*.py` guard and the fixture matrix, with dedicated disposable
  PostgreSQL targets when configured. Browser proofs use disposable seeded data and
  record zero unexpected console/network diagnostics.
- **Open boundaries:** QA-07 (SQLite archive migration) independently passed on
  2026-12-16; the 0.8.0 independent audit at `f042709` passed for new sections on
  2026-12-19 with `AUD-2026-12-19-002` corrected. QA-08 cohort profiling and OPS-05
  (`M2-301` password rotation) are complete (2026-12-20). **QA-05 final acceptance remains
  with the reviewer/user.** The 2026-12-22 re-audit of the 0.9.0 candidate
  (`ca61bd4`–`994306e`) returned **Partial**: 001–007 closed, four non-blocking findings
  `AUD-CW-2026-12-22-001..004` open. Remediation is consolidated on branch
  `build/competitive-remediation-20261222` (docs branch merged at `5e8da8f`; full
  PostgreSQL gate 1172 passed, 0.8 browser proofs green), awaiting fresh re-audit and human
  acceptance; see [0.9.0 status](docs/competitive-causal-model-0.9.0-2026-12-22.md) and
  [remediation](docs/competitive-remediation-2026-12-22.md). Production observation
  2026-12-22: build `994306e`, 0.9.0 registered, Section D active round 1 (read-only; not
  acceptance). AI
  teaching surfaces AI-01–04, a substantive second vertical PACK-01/03/04, the PILOT-03
  human playthrough on live 0.8.0 Section C, and the observed human pilot remain open.

## Readiness scope

Readiness means the platform is usable and technically ready to bring in live participants
afterward: verify intended workflows ourselves with seeded demo instructor/student accounts,
real persisted data and complete browser walkthroughs, covering competent and negligent
decision paths, scoring/debrief evidence, authorization/isolation, operational checks and
the planned release gates. Recruiting participants, scheduling an observed teaching pilot
and obtaining human pedagogical acceptance are **post-readiness** activities and are not
claimed here.

## Documentation

| Document | Purpose |
|---|---|
| **`GOVERNANCE.md`** | Principles, completion standard, roles, standing laws |
| **`QUALITY_PROTOCOL.md`** | The six-rung verification ladder and pre-merge/release gate |
| **`SPEC_PROTOCOL.md`** | Authoring specs, evidence tags, definition-of-done |
| **`CONTRACTS.md`** | Cross-cutting field formats |
| **`BATTLECARD.md`** | Current product state, verification boundary and next work |
| **`TODO.md`** | Ordered open queue, evidence and release history |
| [`docs/student-guide.md`](docs/student-guide.md) | Current ten-round student workflow |
| [`docs/pilot-rehearsal.md`](docs/pilot-rehearsal.md) | Instructor rehearsal/acceptance script (technical vs observed pilot) |
| [`docs/readiness-runbook.md`](docs/readiness-runbook.md) | Reproduce local checks, seed, browser proofs and PostgreSQL gates |
| [`docs/release-gates-2026-12-16.md`](docs/release-gates-2026-12-16.md) | Release-gate evidence table and independent-review boundary |
| [`docs/rehearsal-2026-12-16.md`](docs/rehearsal-2026-12-16.md) | Seeded instructor/student ten-round rehearsal (competent/median/negligent) |
| [`docs/responsive-visual-2026-12-16.md`](docs/responsive-visual-2026-12-16.md) | Four-width responsive and visual-system comparison |
| [`docs/frontend-enterprise-map.md`](docs/frontend-enterprise-map.md) | Dedicated live enterprise map page and backend graph |
| [`design/14-p2-transformation-contract.md`](design/14-p2-transformation-contract.md) | Ten-round transformation engine, pack, screens and map contract |
| [`design/16-laudon-alignment-expansion.md`](design/16-laudon-alignment-expansion.md) | Laudon alignment expansion plan (pack 0.8.0; Ch 1, Ch 2 roles/Inbox, Ch 4 challenges, Ch 5 Powerhouse + IT Lab, Ch 6, Ch 9 and C16-9 calibration/proofs/switch plan complete; independent audit passed for new sections) |
| [`docs/laudon-ch1-objectives-2026-12-19.md`](docs/laudon-ch1-objectives-2026-12-19.md) | Pack 0.8.0 Chapter 1 IS objectives: contract, novice UX, gates and evidence |
| [`docs/laudon-ch6-governance-2026-12-19.md`](docs/laudon-ch6-governance-2026-12-19.md) | Pack 0.8.0 Chapter 6 governance, recurring audit, file-silo diagnostics and data options |
| [`docs/laudon-ch9-bullwhip-crm-2026-12-19.md`](docs/laudon-ch9-bullwhip-crm-2026-12-19.md) | Pack 0.8.0 Chapter 9 Bullwhip Index, signal sharing and operational/analytical CRM |
| [`docs/laudon-ch2-system-roles-2026-12-19.md`](docs/laudon-ch2-system-roles-2026-12-19.md) | Pack 0.8.0 Chapter 2 TPS/MIS/DSS/ESS/KMS roles, derived DSS/ESS and Power BI/Tableau |
| [`docs/laudon-ch2-inbox-personas-2026-12-19.md`](docs/laudon-ch2-inbox-personas-2026-12-19.md) | Pack 0.8.0 Chapter 2 restored Inbox, management levels, structured requests and grounded personas |
| [`docs/laudon-ch5-it-powerhouse-2026-12-19.md`](docs/laudon-ch5-it-powerhouse-2026-12-19.md) | Pack 0.8.0 Chapter 5 IT Powerhouse programs, lifecycle, diminishing returns and restored calendar UI |
| [`docs/laudon-ch5-it-lab-2026-12-19.md`](docs/laudon-ch5-it-lab-2026-12-19.md) | Pack 0.8.0 Chapter 5 IT Lab LB-01–LB-04 lifecycle, deterministic replay, effects and restored `/lab` UI |
| [`docs/laudon-ch4-challenges-2026-12-19.md`](docs/laudon-ch4-challenges-2026-12-19.md) | Pack 0.8.0 Chapter 4 ethics/social challenge bank, deterministic tradeoffs, Inbox/Dashboard surfacing and Debrief outcomes |
| [`docs/production-0.7-digest-fix-2026-12-19.md`](docs/production-0.7-digest-fix-2026-12-19.md) | Production fix for the 0.7.0 pack digest drift under Pydantic 2.10 that forced legacy-screen fallback |
| [`docs/navigation-loading-sidebar-fix-2026-12-19.md`](docs/navigation-loading-sidebar-fix-2026-12-19.md) | Persistent design sidebar during screen loading, parallel chunk prefetch, and design shell on enterprise map/debrief |
| [`docs/laudon-080-calibration-review-2026-12-19.md`](docs/laudon-080-calibration-review-2026-12-19.md) | Pack 0.8.0 neutral calibration parity, decision not to re-baseline neutral constants, and active-feature 10-round review scenario |
| [`docs/laudon-080-release-readiness-and-switch-plan-2026-12-19.md`](docs/laudon-080-release-readiness-and-switch-plan-2026-12-19.md) | C16-9 gate/proof summary, independent review boundary and pack-version switch/rollback plan |
| [`handoffs/laudon-080-2026-12-19/README.md`](handoffs/laudon-080-2026-12-19/README.md) | Independent audit handoff packet for pack 0.8.0: candidate, scope, commands, evidence and reviewer output requirements |
| [`docs/audit-response-2026-12-16.md`](docs/audit-response-2026-12-16.md) | Independent audit verdicts, findings and fix/re-test status |
| [`docs/audit-response-080-2026-12-19.md`](docs/audit-response-080-2026-12-19.md) | Independent audit result for pack 0.8.0, AUD-2026-12-19-002 docs correction and remaining QA-05/switch boundary |
| [`docs/live-080-migration-and-showcase-2026-12-19.md`](docs/live-080-migration-and-showcase-2026-12-19.md) | Post-audit production migration of Sections A/B/C to clean 0.8.0, mid-game Showcase section and public verification |
| [`docs/qa-08-cohort-load-profile-2026-12-19.md`](docs/qa-08-cohort-load-profile-2026-12-19.md) | QA-08 ten-team and six-team repair-inclusive read / advance load profile; exact round-5 calibration check |
| [`docs/pilot-2026-12-19.md`](docs/pilot-2026-12-19.md) | Bug sweep result, instructor password reset, archived Showcase cleanup, six-team pilot roster, AI rivals and calibration verification |
| [`docs/competitive-causal-model-0.9.0-2026-12-22.md`](docs/competitive-causal-model-0.9.0-2026-12-22.md) | 0.9.0 competitive candidate: build history, audit/re-audit status, calibration and builder verification |
| [`docs/competitive-remediation-2026-12-22.md`](docs/competitive-remediation-2026-12-22.md) | Remediation for re-audit findings 001–004 on consolidated `build/competitive-remediation-20261222` (docs merged at `5e8da8f`) |
| [`docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md`](docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md) | 0.9.0 preconditions, registration path, new-section-only switch path and rollback plan |
| [`docs/competitive-0.9.0-human-acceptance-brief-2026-12-22.md`](docs/competitive-0.9.0-human-acceptance-brief-2026-12-22.md) | Human acceptance brief: plain-language findings 001–004, decision items, limits and sign-off record |
| [`docs/competitive-0.9.0-remediation-deployment-rollback-2026-12-22.md`](docs/competitive-0.9.0-remediation-deployment-rollback-2026-12-22.md) | Deployment and rollback runbook for the audited remediation code (draft; requires audit PASS and authorization) |
| [`docs/competitive-0.9.0-audit-evidence-map-2026-12-22.md`](docs/competitive-0.9.0-audit-evidence-map-2026-12-22.md) | Finding-to-code/test/proof evidence map for the frozen `e0a191a` re-audit candidate |
| [`docs/competitive-0.9.0-section-d-disposition-2026-12-22.md`](docs/competitive-0.9.0-section-d-disposition-2026-12-22.md) | Live Section D options and persisted-state limitation; decision support only |
| [`handoffs/competitive-wiring-2026-12-20/STATUS.md`](handoffs/competitive-wiring-2026-12-20/STATUS.md) | WIRE-01..05 module-to-evidence map, audit trail and active re-audit boundary |
| [`design/15-screen-and-launch-sequence.md`](design/15-screen-and-launch-sequence.md) | Screen and launch sequence |
| [`docs/demo-accounts.md`](docs/demo-accounts.md) | Local demo accounts and production credential note |

Historical design and audit records remain in `design/`, `handoffs/`, `findings/` and
`docs/`. Headlines in the original implementation north star and packet registry describe
the earlier build; use this README, BATTLECARD and TODO for current status.

## Repository layout

```
backend/      FastAPI app, transformation engine/pack builder, migrations, tests, guards
frontend/     React + Vite app, design-canvas screens and runtime, browser proof scripts
design/       design decisions and contracts (including 10-round transformation + mockups)
docs/         current guides, runbooks and evidence reports
handoffs/     historical contracts and dispatch notes; original audits preserved
findings/     dated audit output and regressions
screenshots/  dated browser evidence
deploy/       release, backup and health-check scripts/configuration
mockups/      historical static reference HTML
```

## Product guardrail

Before any element ships — a screen, a decision, a metric, a label:

> **What does it cost? Who does it affect? What happens if it fails?**

If a student needs to know how the technology works to answer, it is an IT-course element
and it comes out. The engine may be technical; the interface speaks business. Decision
fields are real persisted backend fields that drive company cost, performance and the
balanced scorecard. No invented telemetry or cosmetic fields.

## Local verification quickstart

```bash
# Backend gate (pytest + every guard + fixture matrix)
make check

# Optional dedicated disposable PostgreSQL targets (separate databases; fixtures drop schemas)
cd backend && SECRET_KEY=mis-sim-test-only-secret PYTHONPATH=. python3 -m pytest -q \
  tests/test_host_scope_migration.py tests/test_host_lifecycle.py \
  tests/test_instructor_start.py tests/test_instructor_setup_api.py \
  tests/test_archive_migration.py

# Frontend
cd frontend && npm run lint && npm run build
```

Disposable browser rehearsal recipe (SQLite, fresh seed and Section C, API on 8212, Vite
on 3004) is in [`docs/readiness-runbook.md`](docs/readiness-runbook.md). Browser proof
scripts live in `frontend/scripts/`; they use seeded demo data and must not run against
production or a populated shared database.

## External systems (historical reference)

Never guess at external systems — they are inspectable; full table in
`GOVERNANCE.md §4.1`: `mis_lite`, BECSR/globalstrat, aide-platform, aib-study, worklab,
nexus, mis-tutor. These are historical design inputs; the current live product is
self-contained in this repository plus its deployment configuration.

## Delivery milestones (historical north-star framing; current status above)

| Milestone | Current disposition |
|---|---|
| M0 — trustworthy baseline | Recorded complete; rerun in current gate |
| M1 — decision-driven simulation | Recorded complete; legacy pack contracts retained |
| M2 — platform/auth/scheduling/scope | Accepted; scope/lifecycle/start migrations verified |
| M3 — playable browser loop | Complete for legacy and transformation packs; browser proofs pass |
| M4 — student coverage and balance | Recorded complete; transformation calibration preserved |
| M5 — instructor operations and teaching support | Setup/start/lifecycle/grading/roster verified; AI surfaces remain open |
| M6 — second vertical and observed pilot | Open; second vertical and human pilot follow platform readiness |
