# Competitive 0.9.0 — live Section D disposition options

Date: 2026-12-22 (decision and execution recorded 2026-12-25). **Option C authorized and
executed on 2026-12-25:** exact audited commit `010e957` deployed, unplayed/unshared
Section D archived, fresh 0.9.0 Section E created for continued demo/observation.
Independent audit confirmation was **Pass on `010e957`** (finding 005 closed; no findings
open; QA-05 and the observed human pilot remain external/open).

## 1. What is known about live Section D (read-only auditor observation, 2026-12-22)

- Production build is `994306e` — the **pre-remediation** baseline. Its four findings
  (`AUD-CW-2026-12-22-001..004`) are closed in the audited code at `010e957` but not yet
  deployed to production.
- `quellis_transformation@0.9.0` is registered (digest `ae8ba6c4…`).
- **Section D is 0.9.0, active, round 1**; Sections A/B are 0.8.0 active round 1; C and S
  are 0.8.0 archived. The auditor did not register/bind D, and no remediation/release-prep
  work has written production.
- **User confirmation (2026-12-22):** no one has joined, played, or submitted anything in
  Section D, and nothing is being shared with students at this stage. There is therefore no
  student data or in-flight progress to preserve in D.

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
remediation deploy** rather than continuing D. With Section D confirmed unplayed and
unshared, archiving D and creating a fresh section has **no student disruption and no data
loss**, so there is no tradeoff left in favor of continuing the persisted section.

## 3. Options

| Option | What happens | Requirements | Benefits | Costs / risks |
|---|---|---|---|---|
| **A. Leave D as-is (status quo, observation only)** | Keep production at `994306e`; no change to D. | None beyond current read-only handling. | Zero operational risk; preserves current state. | D remains on known pre-remediation behavior (baseline shift, naming/race/chip defects, two-team incumbent scale); not acceptable for graded/real use. |
| **B. Pause D while audit/deploy decision cooks** | Pause D (and do not deploy) so students cannot submit/continue on the pre-remediation build; resume or replace later. | Explicit instructor/user action; confirm pause behavior in Round control; communicate to students. | Stops exposure to known findings without changing code; preserves data for later archive. | Student disruption; must remember to resume/replace; still needs a later decision. Recommended only if students might access D before audit/deploy. |
| **C. After audit PASS + authorization: deploy audited code, archive D, create a fresh 0.9.0 section (recommended clean path)** | Deploy exact audited commit; archive D (keeping its record); create a new section on the already-registered 0.9.0 pack, roster/team setup, start 10 rounds. | Audit PASS; acceptance; explicit deploy + archive/create authorization; backup; Section D has no irreplaceable in-flight data (or is preserved/exported); student communication. | Fresh section gets genuine opening baseline, 40% incumbent calibration for its roster, auto-named teams, race/duplicate fixes, chip updates; clean acceptance evidence; no mid-game rebinding or pack mutation. | Requires setting up/starting a replacement section and moving students; old D remains archived. **Recommended default if D is unplayed or only lightly touched.** |
| **D. After audit PASS + authorization: deploy audited code and continue D** | Deploy exact audited commit; D stays the same bound 0.9.0 section; resume play. | Audit PASS; acceptance; explicit authorization; backup; acknowledgment of persisted-state limitation. | No roster/section migration; keeps current section id/teams. | D keeps old persisted baseline and legacy 0.78 incumbent fallback, so it will not match the remediated model or clean acceptance evidence; mid-section code/state mix can confuse debrief/baseline comparisons. Use only if preserving D’s progress outweighs consistency, and record the limitation. |
| **E. Accept D as-is and leave build unchanged** | No deploy; explicitly accept current limitations for D. | Explicit acceptance of known limitations. | No work. | Not recommended toward production quality; leaves four findings live and 0.9.0 not production-accepted. |

## 4. Recommended decision flow (audit PASS on `010e957`; awaiting user decision)

1. **Now:** leave production and D untouched. Independent audit confirmation is **Pass on
   `010e957`** (finding 005 closed; no findings open). Because nobody has joined or been
   invited to D, there is no student exposure requiring a pause; D can remain an unshared
   observation section at round 1.
2. **Next (user-only):** record acceptance of the model semantics and plant constants, then
   explicitly authorize deployment and the Section D disposition. If authorized, use
   **Option C**: deploy the exact audited commit `010e957`, archive D, and create a fresh
   0.9.0 section. This is the clear default: no student data loss, no student disruption,
   and the fresh section gets the remediated baseline/calibration semantics.
3. **Before any archive/create (only after authorization):** take a fresh backup; record
   D’s current unplayed state (round 1, no results/roster activity); follow
   [deployment/rollback runbook](competitive-0.9.0-remediation-deployment-rollback-2026-12-22.md).
4. **After deploy (Option C):** create a fresh section on registered 0.9.0 (no
   re-registration needed), start 10 rounds, run cockpit smoke checks, and keep archived D
   as an unplayed record. Student communication is only needed later if/when the fresh
   section is shared.

## 5. Remaining decision questions

- Is the fresh replacement section intended for graded student use, a demo/observation, or
  internal verification? (Affects roster/timing, not the archive/recreate choice.)
- Who is the acceptance owner for the audit report and release authorization?
- Does the user authorize deployment of `010e957` + Section D archive/recreate? (Audit
  PASS is already achieved.)

Confirmed answered (2026-12-22): Section D has no joined/played/submitted activity and is
not shared with students.

## 6. Executed disposition (2026-12-25)

The user authorized **Option C** and identified the fresh replacement as continued
demo/observation use.

- **Production code:** exact audited commit `010e957` deployed with `deploy/deploy.sh`;
  public `/version.json` = `010e957`, API healthy, local/production in sync.
- **Old Section D (archived, data preserved):** section id 5, instance 5,
  `Section D (Latest)`, `quellis_transformation@0.9.0`; 6 teams, 1 enrollment, 6 runs/sheets,
  0 transformation rounds/round results. Excluded from student login and instructor setup.
- **Fresh replacement:** section id 6, code **E**, `Section E (0.9.0 Latest)`, instance 6,
  `quellis_transformation@0.9.0` digest
  `ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f`, active round 1 of 10.
  Six opening company teams (`Ampfield Energy` → `Brimstone Cells`), `M2-301` enrolled on
  Ampfield Energy, all teams initialized with `cost_leadership`. Public read-only smoke
  confirmed competition enabled, `incumbent_opening_scale = 0.818319`, combined incumbent
  opening share `0.400000`, and differentiated opening indices.
- **No pack/registry rebinding:** 0.7.0/0.8.0/0.9.0 registry digests unchanged; 0.8.0
  Sections A/B remain active on 0.8.0 and C/S remain archived.
- Execution details and evidence:
  [release record](competitive-0.9.0-release-record-2026-12-25.md) and
  `findings/competitive-0.9.0-release-2026-12-25/`.
