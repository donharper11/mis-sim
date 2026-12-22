# Competitive 0.9.0 — live Section D disposition options

Date: 2026-12-22. **Decision support only; no production action has been taken.** This
document assumes the independent re-audit of `e0a191a` is still underway and that the user
will decide only after the report and explicit authorization.

## 1. What is known about live Section D (read-only auditor observation, 2026-12-22)

- Production build is `994306e` — the **pre-remediation** baseline with the four open
  findings (`AUD-CW-2026-12-22-001..004`).
- `quellis_transformation@0.9.0` is registered (digest `ae8ba6c4…`).
- **Section D is 0.9.0, active, round 1**; Sections A/B are 0.8.0 active round 1; C and S
  are 0.8.0 archived. The auditor did not register/bind D, and no remediation/release-prep
  work has written production.

## 2. Critical persisted-state limitation for an existing 0.9 section

The remediation changes opening baseline scoring and incumbent opening calibration for
**new sections**. A 0.9 section created under `994306e` persists old state:

- `section_from_state` (`backend/app/transformation/competition.py`) restores
  `incumbent_opening_scale` only if present in persisted state; pre-remediation Section D
  state does not contain that key and the loader falls back to legacy
  `INCUMBENT_OPENING_SCALE = 0.78` when any team has an opening profile, rather than the
  newly calibrated 40% target for the section’s roster.
- `baseline_kpis` / `baseline_score` remain the persisted pre-remediation baseline snapshot
  for each firm (old baseline-only shift), not the new deterministic no-decision opening
  snapshot.
- Therefore, **deploying the remediation code does not retroactively make Section D into a
  clean remediated section.** Some UI/team fixes (auto-naming only affects new teams,
  duplicate refusal, incumbent chips after close) would appear, but the genuine opening
  baseline and dynamic 40% incumbent calibration would not.

This is the main reason to recommend a **fresh 0.9.0 section after an authorized
remediation deploy** rather than continuing D, unless preserving D’s current state is more
important than consistent remediation semantics.

## 3. Options

| Option | What happens | Requirements | Benefits | Costs / risks |
|---|---|---|---|---|
| **A. Leave D as-is (status quo, observation only)** | Keep production at `994306e`; no change to D. | None beyond current read-only handling. | Zero operational risk; preserves current state. | D remains on known pre-remediation behavior (baseline shift, naming/race/chip defects, two-team incumbent scale); not acceptable for graded/real use. |
| **B. Pause D while audit/deploy decision cooks** | Pause D (and do not deploy) so students cannot submit/continue on the pre-remediation build; resume or replace later. | Explicit instructor/user action; confirm pause behavior in Round control; communicate to students. | Stops exposure to known findings without changing code; preserves data for later archive. | Student disruption; must remember to resume/replace; still needs a later decision. Recommended only if students might access D before audit/deploy. |
| **C. After audit PASS + authorization: deploy audited code, archive D, create a fresh 0.9.0 section (recommended clean path)** | Deploy exact audited commit; archive D (keeping its record); create a new section on the already-registered 0.9.0 pack, roster/team setup, start 10 rounds. | Audit PASS; acceptance; explicit deploy + archive/create authorization; backup; Section D has no irreplaceable in-flight data (or is preserved/exported); student communication. | Fresh section gets genuine opening baseline, 40% incumbent calibration for its roster, auto-named teams, race/duplicate fixes, chip updates; clean acceptance evidence; no mid-game rebinding or pack mutation. | Requires setting up/starting a replacement section and moving students; old D remains archived. **Recommended default if D is unplayed or only lightly touched.** |
| **D. After audit PASS + authorization: deploy audited code and continue D** | Deploy exact audited commit; D stays the same bound 0.9.0 section; resume play. | Audit PASS; acceptance; explicit authorization; backup; acknowledgment of persisted-state limitation. | No roster/section migration; keeps current section id/teams. | D keeps old persisted baseline and legacy 0.78 incumbent fallback, so it will not match the remediated model or clean acceptance evidence; mid-section code/state mix can confuse debrief/baseline comparisons. Use only if preserving D’s progress outweighs consistency, and record the limitation. |
| **E. Accept D as-is and leave build unchanged** | No deploy; explicitly accept current limitations for D. | Explicit acceptance of known limitations. | No work. | Not recommended toward production quality; leaves four findings live and 0.9.0 not production-accepted. |

## 4. Recommended decision flow

1. **Now (audit underway):** keep production and D untouched by builder/release-prep work.
   If students may access D before audit PASS, ask the user to authorize **Option B**
   (pause D) to avoid exposure to pre-remediation behavior.
2. **When audit report arrives:**
   - If **PASS**, record acceptance and decide between **C (recommended clean path)** and
     **D/B** based on whether D has meaningful student progress.
   - If **Partial/FAIL**, do not deploy; keep D paused/observation-only and remediate.
3. **Before any archive/create:** take a fresh backup; record D’s current state (round,
   results, decisions, roster); confirm no student data would be lost; follow
   [deployment/rollback runbook](competitive-0.9.0-remediation-deployment-rollback-2026-12-22.md).
4. **After deploy (Option C):** create fresh section on registered 0.9.0 (no
   re-registration needed), start 10 rounds, run the cockpit smoke checks, communicate the
   replacement to students, and keep the archived D public record intact.

## 5. Questions for the user before choosing

- Has any student logged into Section D, joined a team, or submitted decisions? Are there
  any closed rounds/results to preserve?
- Is D intended for graded student use, a demo/observation, or only internal verification?
- If D is active with students: pause now (authorization) or accept exposure until audit?
- If deploy passes: prefer a fresh replacement section (C) or continuing D with documented
  persisted-state divergence (D)?
- Who is the acceptance owner and what is the communication channel for students?
