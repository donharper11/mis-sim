# Launch-readiness status and corrected order (2026-12-25)

Updated 2026-12-25. This is the working launch-readiness checklist after the 0.9.0 release.
It follows the order agreed with the user: **fix/verify product issues and complete launch
feature scope first → run seeded demo sections with seeded students/teams and calibrated
rivals → human walkthrough/fine-tuning → formal human acceptance gates last (QA-05,
observed human pilot and post-audit sign-off).**

## Current production state

- Live release: exact audited commit `010e957`; `deploy/deploy.sh --check` reports
  local/production/HEAD in sync; public `/version.json` = `010e957`; `/api/health` ok.
- Live pack: `quellis_transformation@0.9.0` (digest `ae8ba6c4…`), independent audit PASS.
- Sections: A/B active on 0.8.0 round 1; C and Showcase S archived on 0.8.0; old Section D
  archived (0.9.0 data preserved); **Section E (0.9.0 Latest)** active 0.9.0 round 1 of 10
  for continued demo/observation (six opening-company teams, `M2-301` on Ampfield Energy).
- Acceptance recorded 2026-12-25: 0.9 model semantics, plant constants
  (`conversion_fixed = 1.4`, `unit_run_base = 2.9`) and 41/41 calibration. See
  [release record](competitive-0.9.0-release-record-2026-12-25.md).

## Completed in the first launch-readiness wave (2026-12-25)

| Item | Result | Evidence |
|---|---|---|
| QA-03 contract residues | **Closed.** 15 focused backend/API tests, 7 auth/cross-instance guards, 5-check controls browser proof and host-platform browser proof passed; stale policy label in `frontend/tests/controls-proof.mjs` fixed. | `findings/qa-03-closure-2026-12-25/` |
| 0.9 rival-team round helper | **Done.** `backend/scripts/advance_pilot_round.py` now supports 0.8.0 and 0.9.0 with authored calibrated scripts; `pilot_common.py` converts 0.9 competitive decisions to sheet commands; 3 new tests pass. | `backend/tests/test_pilot_demo_090.py`, logs in `findings/qa-03-closure-2026-12-25/` |
| Seeded 0.9 demo runs | **Passed.** `backend/scripts/seed_demo_section_090.py` created six-team seeded demo section F and played 6 closed rounds (round 7 open) plus a full 10-round completed run on disposable SQLite and on a disposable PostgreSQL copy of production; identical deterministic scores; disposable production-copy Section E also driven five rounds with `advance_pilot_round.py`. | `demo090-*.log` in `findings/qa-03-closure-2026-12-25/` |
| Large-class cap | **Implemented.** `MAX_TEAMS_PER_SECTION = 10` enforced in API and service; >10 teams rejected with 422/409; regression test added. QA-08: paced traffic fine; simultaneous round-5 full-read burst p95 4.79s (6 teams/36 students) / 7.89s (10 teams/60 students), no crashes. | `launch-cap-test.log`, [QA-08 report](qa-08-cohort-load-profile-2026-12-19.md) |
| OPS launch plumbing | **Implemented; destination config open.** Healthcheck delivers failure/recovery alerts via webhook and/or SMTP email with 6h de-dupe, auto-restarts unhealthy mis-sim containers once, and rechecks; `docker-compose.yml` has `restart: unless-stopped` and running api/db containers were updated; local webhook and auto-restart drills passed. | `deploy/healthcheck.sh`, `deploy/send_alert.py`, `deploy/alert.env.example`, `healthcheck-*.log` |
| Docs reconciliation | **Updated.** README, BATTLECARD, TODO, CLAUDE, student guide, pilot rehearsal guide, demo accounts, readiness runbook, QA-08, design/17 and competitive release docs now reflect 0.9.0 live state and the corrected launch order. | repository docs |

## Remaining before “launch/go”

### Launch feature scope (must be resolved first)

1. **AI-01–04 — launch requirements**
   - AI-01: wire scoped persona roster/turns into the student interview UI, verify grounded
     responses, disabled-provider fallback and read-only behavior.
   - AI-02: chapter-filtered textbook coach using the approved `mis_textbook` source; no plan
     recommendations.
   - AI-03: debrief narration from immutable causal evidence with chapter links, safe
     fallback, grounding and advisor-policy checks.
   - AI-04: refresh independent AI acceptance; retain disabled-by-default behavior.
   - Input needed: AI provider configuration/credentials decision for live use (tests use
     deterministic injected providers).

2. **PACK-01/03/04 — launch requirements**
   - PACK-01: select the second substantive industry (community bank, hospital, logistics or
     light manufacturing).
   - PACK-03: author the vertical and run six rounds plus deterministic replay, causal,
     digest and isolation checks with no case-specific engine branches.
   - PACK-04: verify content, explanations and calibration through seeded six-round
     rehearsals and independent content review.

3. **OPS-02 alert destination — launch configuration**
   - Create `~/.config/mis-sim/alert.env` (mode 600) from `deploy/alert.env.example` with
     the chosen webhook URL and/or SMTP host/credentials/recipient; run a delivery drill.
   - Auto-restart and `unless-stopped` policies are already in place and tested.

### Seeded demo runs after the remaining feature work

4. Re-run seeded 0.9 demo sections through rounds 5–6 and a full 10-round automated check
   after AI/PACK changes; resolve any defects before human walkthroughs. Use
   `backend/scripts/seed_demo_section_090.py` on a disposable database, or
   `advance_pilot_round.py` on a disposable copy of Section E.

### Human walkthrough and fine-tuning (after seeded runs are clean)

5. **PILOT-03:** user/assistant decision-by-decision play and usability feedback. Live
   Section E (0.9.0) is ready for this after the seeded rerun; the generalized
   `advance_pilot_round.py --section E --student M2-301 --apply` drives the five calibrated
   AI rivals while leaving the human sheet untouched.

### Final acceptance gates (last)

6. **QA-05 final acceptance** — user/reviewer sign-off; not self-awarded.
7. **Observed human pilot** — real participants/class, competent and negligent paths,
   completed acceptance form, issues fixed/retested, pedagogical acceptance recorded.
8. **Formal sign-off on post-audit production changes** — Section D archive and Section E
   creation were rehearsed and verified by builder evidence; user will address formal
   sign-off last.

## Decisions already recorded

- 0.9 model semantics, plant constants and calibration: **accepted** 2026-12-25.
- Section D disposition: **Option C** executed (archive unplayed/unplayed D, create fresh
  0.9.0 Section E for continued demo/observation).
- Student self-service password change: **not offered**; instructor reset to student ID is
  the process.
- Large-class handling: **cap at 10 teams / 60 students**; use 6-team / 36-student sections
  for simultaneous classroom demos unless full-read optimization is added.
- Human acceptance gates: **last**, after product fixes, launch features and seeded demo
  runs.

## Open inputs needed from the user

1. **PACK-01:** which second industry — community bank, hospital, logistics or light
   manufacturing?
2. **OPS alerts:** webhook URL or SMTP host/credentials/recipient to place in
   `~/.config/mis-sim/alert.env`.
3. **AI provider:** whether live AI calls should stay disabled by default and which provider
   should be configured for release use.
