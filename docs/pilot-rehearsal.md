# Instructor pilot rehearsal and acceptance

Updated 2026-12-25 for the ten-round transformation case (`quellis_transformation` 0.9.0;
0.8.0 Sections A/B remain active and frozen). This is an acceptance script, not a record of
observed human acceptance. Use a disposable cohort for technical rehearsals; use a
separately prepared class for an observed pilot. Keep seeded technical results distinct
from actual human observations.

**Order reminder (agreed 2026-12-25):** finish product fixes and launch requirements and
run seeded demo sections with seeded students/teams and calibrated rivals first. AI-01–04
and PACK-01/03/04 are implemented and builder-verified; the seeded 0.9 rerun passed on
disposable SQLite. OPS alert destination configuration was deferred by the user. Only then
do the PILOT-03 walkthrough and this acceptance script. Independent AI/PACK review, QA-05,
the observed human pilot and formal post-audit sign-off are the last gates. See
[launch-readiness status](launch-readiness-2026-12-25.md).

**Technical rehearsal already recorded:** see
[`rehearsal-2026-12-16.md`](rehearsal-2026-12-16.md) for the seeded ten-round
instructor/student run (competent/median/negligent paths, pause/resume, reopen, debrief,
monitoring, grading override/export, clone/reset/archive, four-width checks and zero
unexpected diagnostics). That is builder/local evidence, not human acceptance. For the
0.9.0 pack, `backend/scripts/seed_demo_section_090.py` creates a six-team seeded demo
section and plays calibrated rounds; `backend/scripts/advance_pilot_round.py` drives the
calibrated rival teams one round at a time on both 0.8.0 and 0.9.0 sections.

## Before inviting students

- Confirm the exact revision and working-tree state under review. Run the checks in
  `readiness-runbook.md`, including the release-gate evidence. Reconcile any failed or
  skipped check.
- Confirm the host, account provisioning method, roster/team membership, casepack
  version/digest (`quellis_transformation` 0.9.0, digest
  `ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f`), timezone, round
  deadlines, scheduler worker and instructor access.
- Production `M2-301` password rotation (OPS-05) is complete (2026-12-20); keep the host
  credential file current. Student self-service password change is not offered — use
  Instructor Setup **Reset password** (sets the student password to their student ID).
- Demonstrate restoration from a backup on a separate database. Record restored row counts
  and immutable report identity; a successful dump alone is not proof of recovery.
- In Instructor Setup, bind the case, create teams and assign active students (or import a
  roster CSV). Resolve all start-readiness reasons, explicitly choose each team's agreed
  initial strategy, and confirm Start simulation. Verify round 1 and student access through
  the normal UI. Existing course/team records alone do not mean a playable game has started.
  The deployment caps new sections at 10 teams / 60 students (QA-08).
- Provide `student-guide.md`, credentials and a route for reporting problems.

## Observed competent path

Ask a student team to sign in without developer intervention. Have them read the company
situation on Dashboard and Research, use the Enterprise map to inspect estate and blockers,
choose a strategy, inspect costs and lead times, plan shared enterprise infrastructure and
department applications with add-on sliders, plan training for new and existing systems,
set rollout for new systems, use Marketplace/Data hub where appropriate, and explain how
the plan fits the budget.

EXPECT: choices persist on reload; saves do not erase unrelated choices; capital and
operating cost evidence reconcile; the Enterprise map reflects the saved plan; no
unexpected console/network errors, clipped controls or unexplained technical messages. Ask
students to describe what each control will do before the round advances.

Have the instructor lock and advance the round; ask students to locate **Debrief** from the
navigation and explain the firm score, four perspectives and causal evidence. Repeat
through **ten rounds** with coherent decisions. Record why any result differs from
expectations; do not silently alter scoring constants to force a preferred outcome.

## Observed negligent path

Use a separate team. Let it prioritize purchases while leaving training, rollout, data
quality or signal responses unsupported. Do not rescue the team through hidden database
edits.

EXPECT: low realised value is explained by the actual missing support and causal evidence
in Debrief/market results. Check whether students can identify the consequence and
describe a defensible response. A do-nothing automated smoke run does not replace this
observed purchasing/negligence path.

## Instructor operations

Exercise setup, roster assignment or CSV import, ownership/authorization refusal,
pause/resume, lock/reopen, advance, monitoring, grade derivation, a documented override,
CSV export and section clone/reset/archive lifecycle. Use disposable copies for reset/archive
actions. Check every resulting state rather than only the success message. Use another
instructor/section to verify isolation. Verify the student login section chooser and
read-only/archived behaviour.

## Acceptance record

The rows below are for an actual human pilot. Do not fill them from seeded technical
rehearsals.

| Field | Record during observation |
|---|---|
| Date, host, revision, casepack version/digest | Pending |
| Instructor observer (outside implementation loop) | Pending |
| Student participants and device/viewports | Pending |
| Competent path, rounds and report references | Pending |
| Negligent path and causal explanation | Pending |
| Setup → export workflow | Pending |
| Recovery rehearsal evidence | Pending |
| Issues: reproduction, impact, owner, retest evidence | Pending |
| Teaching usability and balance judgment | Pending |
| Accepted / accepted with bounded limits / returned | Pending |

Implementation agents may prepare and reproduce technical evidence. They must not fill
these rows as observed human acceptance without the actual participants and decision.
