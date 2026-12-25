# MIS Simulation — current battlecard

Updated 2026-12-25. Live at <https://mis-sim.camdani.com> on pack **0.9.0** (audited release
commit `010e957`). Current action queue: [TODO.md](TODO.md); current launch-readiness order
and evidence: [docs/launch-readiness-2026-12-25.md](docs/launch-readiness-2026-12-25.md).
Release record: [docs/competitive-0.9.0-release-record-2026-12-25.md](docs/competitive-0.9.0-release-record-2026-12-25.md).
0.8.0 release evidence remains at [release gates](docs/release-gates-2026-12-16.md),
[ten-round rehearsal](docs/rehearsal-2026-12-16.md),
[responsive/visual comparison](docs/responsive-visual-2026-12-16.md), and
[enterprise map](docs/frontend-enterprise-map.md).

**Launch target and order:** resolve product issues and launch requirements first, run
seeded demo sections with seeded students/teams and calibrated rivals, do the human
walkthrough/fine-tuning, and keep formal human acceptance last (QA-05, observed human
pilot and post-audit sign-off).

## Product and guardrails

Student teams manage Quellis Energy Systems' inherited IT estate across **ten rounds** on
the live `quellis_transformation` **0.9.0** pack. 0.9.0 adds the deterministic competitive
causal model (closed customer/supplier/internal pools, deterministic operating agents,
derived statements, genuine opening baseline, common scorecard, company/incumbent opening
profiles and `CompetitionCockpit`). Production Sections A/B remain active on 0.8.0;
C and Showcase S are archived on 0.8.0; old Section D is archived; **Section E (0.9.0
Latest)** is active round 1 of 10 for continued demo/observation with six opening-company
teams and `M2-301` on Ampfield Energy. The student navigation is Dashboard, Enterprise map,
Research, Strategy, IT infrastructure, Applications, Training, Rollout, Marketplace and
Data hub, with Debrief available after advancement.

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
| Student loop (M3/M4) | Transformation design screens, four strategies, 28 options, shared add-on sliders, existing-system training, asset classes, Marketplace/Data hub actions, Marketplace hiring, ten-round browser rehearsal with competent/median/negligent paths, and the 0.9 competitive cockpit. |
| Enterprise map | Dedicated `/map` graph derived from pack + team state; material MWh flows, legacy manual links, data spine, unlock blockers, analytics decision inputs; flow lenses, pulse animation, collision-placed labels, console drawer, responsive fit. |
| Instructor operations (M5) | Course/section setup, roster CSV import/manual enrollment, pack binding, start-readiness and explicit strategies, pause/resume, lock/reopen/advance, monitoring, grade derivation/override/CSV export, section clone/reset/archive. Student self-service password change is not offered; instructor reset remains the process. |
| AI | Provider fallback/grounding infrastructure and persona backend exist. **AI-01–04 remain launch requirements:** student persona interview UI, chapter-filtered textbook coach, grounded debrief narration, and refreshed AI acceptance. |
| Content (M6) | Quellis Energy Systems is the live case: `quellis_transformation` **0.9.0** (10 rounds, digest `ae8ba6c4…`) on Section E; A/B remain 0.8.0; C/S/D archived; `0.7.0` is the frozen calibration baseline. 0.9.0 supersets the 0.8.0 Laudon layers (Ch 1 objectives, Ch 2 roles/Inbox/personas, Ch 4 challenges, Ch 5 Powerhouse + IT Lab, Ch 6 governance, Ch 9 Bullwhip/CRM) with the competitive causal model. **PACK-01/03/04 (second substantive vertical) remain launch requirements.** Legacy `quellis_energy` and isolation fixture remain for compatibility/tests. |
| Competitive 0.9.0 | Independent audit **PASS on `010e957`** (no findings open); model semantics, plant constants (`conversion_fixed = 1.4`, `unit_run_base = 2.9`) and 41/41 calibration accepted 2026-12-25. Deployed via `deploy/deploy.sh`; Section D archived (data preserved); fresh Section E active 0.9.0 round 1/10; public read-only smoke confirmed 40% combined incumbent opening share and differentiated opening indices. |
| Release and operations | Production API/frontend/database deployed; backups, TLS, deploy verification, restore rehearsal and health checks in place. 2026-12-25: healthcheck now supports alert webhooks/email, auto-restart of unhealthy mis-sim containers, and Docker `restart: unless-stopped`; alert destination/credentials still need configuration before launch. New sections are capped at 10 teams / 60 students (QA-08 profile). |
| QA-03 | Closed 2026-12-25: focused backend/API tests (rollout metadata authored costs, scoped reads, locked writes, cross-instance refusal) and browser proofs (controls save/reload, host platform read-only/cross-instance/locked/720) passed; stale policy label in `controls-proof.mjs` fixed. |
| Seeded 0.9 demo tooling | `backend/scripts/advance_pilot_round.py` now drives both 0.8.0 and 0.9.0 sections with calibrated rival scripts; new `backend/scripts/seed_demo_section_090.py` creates a six-team seeded demo section and plays calibrated rounds. Disposable SQLite and PostgreSQL runs passed round 6 (and full 10-round completion) deterministically. |

## Current verification boundary

- Full backend gate (`make check`) is green for the audited 010e957 tree; final release-gate
  counts and PostgreSQL target results are in
  [release-gates-2026-12-16.md](docs/release-gates-2026-12-16.md).
- Competitive 0.9.0 gate on the audited tree: 1172-test disposable PostgreSQL gate,
  13 guards green, 0.8 bind/responsive proofs, `prove_cockpit_090.py` 10 functional + 12
  responsive checks, 41/41 calibration, 18 prototype tests. Independent audit confirmation:
  `mis-sim-audit-cw-e0a191a/findings/competitive-wiring-2026-12-22-010e957.md` — **PASS**.
- Live production release: `deploy/deploy.sh --check` reports local/production/HEAD in sync
  at `010e957`; public `/api/health` ok; `/version.json` = `010e957`.
- 2026-12-25 launch-readiness checks: QA-03 focused tests 15 passed; auth/cross-instance
  guards 7 passed; controls browser proof 5 checks passed; host-platform browser proof
  passed; new pilot-demo helper tests 3 passed; seeded 0.9 demo passed 6 closed rounds and a
  full 10-round completed run on disposable SQLite and PostgreSQL. Logs are in
  `findings/qa-03-closure-2026-12-25/` and `findings/competitive-0.9.0-release-2026-12-25/`.
- **Human gates remain deliberately last:** QA-05 final acceptance, the PILOT-03 human
  walkthrough, the observed human pilot and formal sign-off on post-audit production
  changes are not claimed by builder evidence.

## Next work, in order

1. **Launch feature scope:** implement AI-01–04 (persona interviews, chapter-filtered
   textbook coach, grounded debrief narration and acceptance) and PACK-01/03/04 (choose and
   author the second vertical). PACK-01 needs the industry choice; AI needs the provider
   decision.
2. **OPS launch configuration:** configure the alert webhook or SMTP recipient/credentials
   in `~/.config/mis-sim/alert.env` (see `deploy/alert.env.example`); verify alert delivery
   and auto-restart with a drill.
3. **Re-run seeded demo validation** through rounds 5–6 (and full 10-round automated)
   after AI/PACK work, using `seed_demo_section_090.py` and `advance_pilot_round.py`.
4. **Human walkthrough/fine-tuning (PILOT-03):** user/assistant decision-by-decision play
   and usability feedback after the seeded runs are clean.
5. **Final acceptance gates (last):** QA-05 final acceptance, observed human pilot, formal
   sign-off on post-audit production changes.

Use [TODO.md](TODO.md) for exact evidence, decisions and release history. Distinguish
implemented, locally verified, independently reviewed and production accepted. Historical
audit records under `findings/`, `handoffs/` and `design/` remain history.
