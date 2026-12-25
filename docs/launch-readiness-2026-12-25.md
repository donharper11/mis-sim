# Launch-readiness status and corrected order (2026-12-25)

Updated 2026-12-25. This is the working launch-readiness checklist after the 0.9.0 release.
It follows the order agreed with the user: **fix/verify product issues and complete launch
feature scope first → run seeded demo sections with seeded students/teams and calibrated
rivals → human walkthrough/fine-tuning → formal human acceptance gates last (QA-05,
observed human pilot and post-audit sign-off).**

## Current production state

- Live release: launch-readiness code release **`674f7ad`** deployed 2026-12-25 via
  `deploy/deploy.sh` (replacing audited `010e957`); the post-deploy docs/evidence commit is
  kept in sync and `deploy/deploy.sh --check` reports in sync. Public `/api/health` ok;
  `/login` 200; live `CompetitionCockpit`, `DecisionVisualStudio` and `three.module` assets
  return 200. Backups: `~/backups/mis-sim/mis_sim-20261225-215341-pre-674f7ad.dump` and
  `/var/www/backups/mis-sim-20261225-215350.tgz`. AI flags remain disabled in production;
  `northgate_appliances` remains unregistered/unbound; OPS alert destination remains
  unconfigured.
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

## Completed in the second launch-readiness wave (2026-12-25)

| Item | Result | Evidence |
|---|---|---|
| AI-01 scoped persona interview UI | **Done.** Student `/coach` → Stakeholder interviews uses the scoped transformation roster; Inbox request conversation retained; deterministic fallback and read-only proof pass. | [AI-01–04 acceptance](ai-01-04-launch-acceptance-2026-12-25.md), `findings/ai-pack-launch-2026-12-25/` |
| AI-02 chapter-filtered textbook coach | **Done.** `POST /api/instances/{id}/coach` filters Qdrant `mis_textbook` to `Course.active_chapters` through local LiteLLM `embed`; advisor prompts refused; sources/grounding digest returned; read-only. | `backend/app/api/runtime_coach.py`, `backend/app/ai/textbook.py`, browser proof |
| AI-03 grounded debrief narration | **Done.** `GET /api/instances/{id}/debrief/narration` reads the latest immutable `TransformationRoundV1` record, grounds facts and causal notes, links chapters, and falls back deterministically; shown on both debrief surfaces. | `backend/app/api/runtime_debrief.py`, `backend/app/ai/debrief_narration.py`, `frontend/src/components/DebriefNarration.jsx` |
| AI-04 refreshed acceptance | **Builder evidence complete.** 59 deterministic AI tests pass (20-response grounding audit, 15 adversarial coach probes, read-only/policy/grounding/disabled-default checks); live local LiteLLM/Qdrant probe returned generated coach, debrief and persona responses; 7-check browser proof passed; grounding regex punctuation/suffix bug fixed with regression test. Independent sign-off remains a final human gate. | `findings/ai-pack-launch-2026-12-25/ai-tests.log`, `live_*_response.json`, `ai-browser/results.json` |
| PACK-01/03/04 light-manufacturing vertical | **Done (builder-verified; not registered/bound in production).** `northgate_appliances@0.9.0` validates 0/0 with digest `8975b604…`; six-round deterministic replay matches audited Quellis calibration; 41/41 calibration; persisted runtime six-round check; digest isolation; registration script dry-run/apply/refresh/bound-refusal; content scan 0 carryover hits. | [Light-manufacturing pack](light-manufacturing-pack-2026-12-25.md), `findings/ai-pack-launch-2026-12-25/` |
| Seeded 0.9 rerun after AI/PACK | **Passed.** Fresh disposable SQLite run replayed Section F through six closed rounds (round 7 open), Section G through full 10-round completion, and Section H through five rounds with `advance_pilot_round.py`; scores matched the prior deterministic runs exactly. | `findings/ai-pack-launch-2026-12-25/rerun-*.log` |
| AI provider decision | **Recorded.** Use the local LiteLLM fleet (`tutor` primary, `fast` fallback, `embed` retrieval); all tiers remain disabled by default and are enabled by host environment settings. | `.env.example`, `docker-compose.yml`, `backend/app/ai/wiring.py` |

## Completed in the third launch-readiness wave — product UX refinements (2026-12-25)

| Item | Result | Evidence |
|---|---|---|
| 0.9 Dashboard as a real dashboard | **Done.** Added a firm-index semicircular gauge (opening, delta vs previous round, rank/standing), all-firm round trend chart with Firm index / Market share switch (incumbents included in share view), four perspective meters, eight operating meters, firm-index bar chart and stat strip. Backend adds read-only `score_trend`/`share_trend`/`closed_rounds`; no engine or pack changes. | `backend/app/transformation/competition_present.py`, `frontend/src/components/CompetitionDashboardCharts.jsx`, `backend/tests/test_dashboard_trend.py` |
| Decisions landing order and gated notice | **Done.** Navigator landing cards are first on IT Infrastructure and Applications; the “Strategic objectives unlock specialized systems” guidance is now a compact ~64px one-line notice after them. | `frontend/src/design/livePlanMarkup.js`, `findings/visual-refinements-2026-12-25/browser/results.json` |
| Interactive 3D decision studio | **Done.** Lazy-loaded Three.js studio on IT Infrastructure and Applications: SVG device cards (Dell PowerEdge, HP EliteDesk, Sage 300, Excel, available options/incumbents), power preview toggles, status lights/monitor screens, interactive rotate/click 3D stage and quick add/remove through the saved plan model. Power is labelled preview-only. | `frontend/src/visuals/`, `frontend/src/design/planModel.js`, `frontend/src/design/DesignScreen.jsx`, `frontend/src/design/dcRuntime.js` |
| Enterprise Map 3D mode | **Done.** 2D map remains default; “Explore in 3D” adds an orbitable/zoomable Three.js node-and-flow view using the same nodes, lenses, pulse and drawer. | `frontend/src/components/EnterpriseMap3D.jsx`, `frontend/src/pages/EnterpriseMap.jsx` |
| Refinement verification | **Builder-verified.** New `prove_visual_refinements.py` passed (dashboard gauge/trend/meters/bars, infrastructure/applications landing order + 3D studio + power + add/remove + Configure round-trip, Enterprise Map 3D node selection + return to 2D, 12 responsive checks); existing cockpit proof 10+12 passed; decision-screens proof passed; Enterprise Map proof passed; responsive visual proof 96/96 passed; frontend lint/build passed; full `make check` 1154 passed, 49 skipped, all guards green. | [Refinement record](visual-refinements-2026-12-25.md), `findings/visual-refinements-2026-12-25/` |
| Production deployment | **Deployed.** `deploy/deploy.sh` released `674f7ad` on 2026-12-25 21:53 +08:00 (exit 0); DB and relay backups created; `/version.json` verified, `/api/health` 200, `/login` 200, containers healthy, new lazy assets 200, AI flags false; docs/evidence sync commit deployed and `deploy.sh --check` in sync. | `findings/visual-refinements-2026-12-25/deploy-674f7ad.log`, `SUMMARY.md` |

## Remaining before “launch/go”

### Launch configuration

1. **OPS-02 alert destination — deferred by user on 2026-12-25**
   - Create `~/.config/mis-sim/alert.env` (mode 600) from `deploy/alert.env.example` with
     a webhook URL and/or SMTP host/credentials/recipient; run a delivery drill.
   - Auto-restart and `unless-stopped` policies are already in place and tested.

2. **Optional production opt-ins (user)**
   - The launch-readiness branch (QA-03/cap/OPS/AI/PACK/visual refinements) is deployed at
     code release `674f7ad`. `northgate_appliances` has not been registered or bound in
     production, and live AI remains disabled.
   - Before live AI use, set the `AI_*_ENABLED`/key values in the host `.env`; keep the
     defaults disabled in source control. Registering/binding Northgate and configuring
     OPS alerts remain separate decisions.

### Human walkthrough and fine-tuning

3. **PILOT-03:** user/assistant decision-by-decision play and usability feedback. Live
   Section E (0.9.0) is available; the generalized
   `advance_pilot_round.py --section E --student M2-301 --apply` drives the five calibrated
   AI rivals while leaving the human sheet untouched.

### Final acceptance gates (last)

4. **QA-05 final acceptance** — user/reviewer sign-off; not self-awarded.
5. **Independent AI/PACK review** — independent acceptance of AI-01–04 and independent
   content/calibration review of the light-manufacturing vertical; builder evidence is
   recorded above and does not substitute for this gate.
6. **Observed human pilot** — real participants/class, competent and negligent paths,
   completed acceptance form, issues fixed/retested, pedagogical acceptance recorded.
7. **Formal sign-off on post-audit production changes** — Section D archive, Section E
   creation, and any later launch-readiness deployment/AI opt-in/second-vertical binding.

## Decisions already recorded

- 0.9 model semantics, plant constants and calibration: **accepted** 2026-12-25.
- Section D disposition: **Option C** executed (archive unplayed/unshared D, create fresh
  0.9.0 Section E for continued demo/observation).
- Student self-service password change: **not offered**; instructor reset to student ID is
  the process.
- Large-class handling: **cap at 10 teams / 60 students**; use 6-team / 36-student sections
  for simultaneous classroom demos unless full-read optimization is added.
- Human acceptance gates: **last**, after product fixes, launch features and seeded demo
  runs.
- PACK-01 second industry: **light manufacturing** (Northgate Home Appliances,
  `northgate_appliances@0.9.0`).
- AI provider: **local LiteLLM fleet** (`tutor`/`fast`/`embed`); disabled-by-default
  behavior retained; host environment opts in.
- OPS alert destination: **deferred for now**; plumbing remains in place.

## Open inputs needed from the user

1. **OPS alerts (deferred):** webhook URL or SMTP host/credentials/recipient for
   `~/.config/mis-sim/alert.env` when ready.
2. **Rollout timing:** whether/when to deploy the launch-readiness branch, opt in to the
   local LiteLLM fleet in production, and register/bind the light-manufacturing vertical.
