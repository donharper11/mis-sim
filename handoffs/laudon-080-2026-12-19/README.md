# Independent audit handoff — pack 0.8.0 (Laudon curriculum expansion)

Date: 2026-12-19. This packet prepares an **independent** review of the 0.8.0 candidate.
It is a builder handoff, not an audit report and not a self-award of QA-05. The reviewer
must work from a clean checkout of the candidate and must not rely on this packet's claims
without reproducing them.

## Candidate and boundaries

- Repository: `/home/ubuntu/projects/mis-sim`
- Branch: `build/readiness-2026-10-06`
- Runtime code release: **`f042709`** (`Add C16-9 0.8 calibration review, responsive/bind proofs and switch plan`)
- Verified docs/evidence baseline: **`77a5326`** (`Record C16-9 release deploy, backup and public verification`)
- Handoff packet: the docs-only commit immediately after `77a5326` (this directory).
  Use `deploy/deploy.sh --check` and `/version.json` for the current published docs stamp;
  `f042709` is the code release under audit.
- Changes since the last audited candidate (`70ea3d1`, code `1e73147`) are the 0.8.0
  curriculum expansion, the 0.7.0 production digest fix and the navigation/sidebar fix.
  The prior re-audit does **not** cover 0.8.0. Exact range: `70ea3d1..f042709` (plus
  docs-only commits through `77a5326` and this packet).
- Pack identities:
  - `quellis_transformation@0.7.0` — `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`
  - `quellis_transformation@0.8.0` — `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`
- Production state at handoff: Sections A/B/C remain `quellis_transformation 0.7.0`,
  round 1, active, 0 transformation results; 0.8.0 is registered but **no section is bound
  to it**. Section C Ampfield Energy has one saved, unsubmitted planned Collaboration
  purchase (revision 1); it is known prior testing state, not a C16-9 change.
- Do not modify the candidate tree during the audit (write only your report under your own
  audit worktree). Do not write to production data, switch sections, create production
  users, or point any test fixture at production.

## What to audit

1. **Gate freshness and reproducibility**
   - Reproduce `make check` with five dedicated disposable PostgreSQL targets and all
     backend guards (expected **1095 passed, 0 skipped, 349 warnings, ~13 min; all guards
     green**). See `COMMANDS.md`.
   - Reproduce frontend `npm run lint` and `npm run build`.
2. **0.7.0 isolation and 0.8.0 neutrality/calibration**
   - Confirm 0.7.0 pack and digest are unchanged from the last audited candidate, and that
     0.7.0 sections/commands reject 0.8-only commands.
   - Confirm 0.8.0 neutral scripts reproduce 0.7.0 exactly across the calibration harness
     and 3-team rehearsal: **81.7% / 49.6% / 24.8%**, grades **0.8173 / 0.4958 / 0.2483**.
   - Review the **calibration decision**: neutral constants were not re-baselined; new
     coefficients are provisional and opt-in. Review the deterministic active 0.8.0
     10-round scenario (score `0.3955799301`, revenue `$134.2388M`, operating profit
     `$1.4974M`, spend `$4.1098M`) and state whether those provisional effects are
     acceptable for classroom use.
3. **Curriculum behavior against `design/16-laudon-alignment-expansion.md`**
   - Ch 1: ≤3 of 4 objectives, derived Competitive Advantage, Survival baseline, hard
     gates, specialized assets; no retroactive gating of existing 0.7.0 options.
   - Ch 2: TPS/MIS/DSS/ESS/KMS roles and derived DSS/ESS prerequisites, Power BI/Tableau,
     restored Inbox with level-aware requests and grounded personas/fallback.
   - Ch 4: 13 authored challenges across rounds 1–10, all seven moral dimensions,
     paid/delayed and cost-free alternatives, deterministic bounded effects, non-scoring
     note, no double application.
   - Ch 5: IT Powerhouse programs (PB-01–PB-08, targets, active/expired/repeat/cancel)
     and IT Lab (LB-01–LB-04 lifecycle, prerequisites, replay, effects).
   - Ch 6: governance policy validation, recurring audit, file-environment diagnostics,
     deterministic outcome.
   - Ch 9: Bullwhip Index as supporting diagnostic (not in firm-score weights), supply-chain
     signal-sharing effects, operational vs analytical CRM derivation.
   - Student screens: no raw engine keys, novice-readable explanations, Debrief/Enterprise
     map/Inbox/Lab/Powerhouse consistency.
4. **Navigation and UX fixes**
   - Research/Applications show the persistent design sidebar and loading state without a
     blank page; Enterprise map and Debrief use the design shell and keep the Decisions
     group visible; no legacy `YOUR DECISIONS` sidebar appears in design mode.
   - Reproduce 0.8 responsive sweep (56 route/viewport checks) and 0.7 responsive proof
     (96 checks) at 1440/1280/1024/720.
5. **Security, scope and production state**
   - Reproduce auth/isolation/scope behavior in the full gate; spot-check that a student
     cannot access another section/instance or instructor routes.
   - Read-only check of production: `/api/health` 200; `deploy/deploy.sh --check` in sync;
     public 0.7 design-canvas, Enterprise map and navigation proofs; registry digests;
     Sections A/B/C on 0.7.0 round 1 active results 0; no 0.8.0-bound instance.
6. **Switch/release plan**
   - Verify the new-section path (`prove_bind_080.py`: instructor binds 0.8.0 and starts
     10 rounds; student sees the new screens) and review the backup/rollback and
     existing-section switch restrictions in
     `docs/laudon-080-release-readiness-and-switch-plan-2026-12-19.md`.
7. **Documentation accuracy**
   - Check reported counts, commit/digest references, test/check claims, and the explicit
     open boundaries (independent review, QA-08, OPS-05, AI, second vertical, human pilot).

## Falsification probes the reviewer should try

- Run pack hashing with the production-pinned **Pydantic 2.10.4** image/container as well as
  the local environment; confirm both digests and `/transformation` `enabled: true`.
- Inspect/execute negative cases: fourth objective, hard objective gate, locked-platform
  prerequisite, duplicate challenge response, invalid lab state transition, governance
  master-data prerequisite, 0.7.0 rejection of 0.8 commands, cross-section access.
- Inspect whether Bullwhip is absent from scoring weights and whether challenge notes or
  AI fallback can affect scores.
- Compare production DB rows read-only with the claimed state; confirm Section C's saved
  purchase has not been submitted/locked.
- Attempt to identify any product behavior changed after `f042709` (should be none; later
  commits are docs/evidence/packet only).

## Required reviewer output

Create an independent report (suggested path in your audit worktree:
`findings/audit-080-2026-12-19/REPORT.md`) and include:

- Candidate commit/digest checked; checkout cleanliness; environment/versions.
- A verdict table for each audit area above (Pass / Partial / Fail, with evidence).
- Findings with stable IDs (continue `AUD-2026-12-19-###`), severity, reproduction steps,
  observed vs expected, and whether each blocks 0.8.0 use for new sections.
- Exact commands run and raw log paths; note anything not verified.
- Explicit statement that independent acceptance/QA-05 remains a human/user decision and
  that QA-08, OPS-05, AI-01–04, PACK-01/03/04 and PILOT-03 are outside this audit unless
  separately commissioned.

## Packet contents

- [`COMMANDS.md`](COMMANDS.md) — disposable environment, full gate, proof and read-only
  production commands.
- [`EVIDENCE.md`](EVIDENCE.md) — commits, tests, proofs, reports, findings directories and
  expected results.
- [`REPORT-TEMPLATE.md`](REPORT-TEMPLATE.md) — suggested structure for the independent
  report and findings.
- Source spec: `design/16-laudon-alignment-expansion.md`.
- Prior audit context (not 0.8.0): `docs/audit-response-2026-12-16.md`.
