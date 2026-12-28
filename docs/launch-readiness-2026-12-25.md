# Launch-readiness status and corrected order (2026-12-25)

Updated 2026-12-27. This is the working launch-readiness checklist after the 0.9.0 release.
It follows the order agreed with the user: **fix/verify product issues and complete launch
feature scope first → run seeded demo sections with seeded students/teams and calibrated
rivals → human walkthrough/fine-tuning → formal human acceptance gates last (QA-05,
observed human pilot and post-audit sign-off).**

## Current production state

- Live release: Add/upgrade add-ons-only rail/modal refactor code release **`7c08ca1`** deployed
  2026-12-28 via `deploy/deploy.sh`. Prior releases: rail toolbar overlap fix `3062380`, optional large settings modal `10753f9`, platform cards & slider-scaled module costs `85e66e9`, Add/upgrade console close `2fc9c71`, firm building layout & command-center polish `aa4ca39`, firm building review fixes `8c32515`, firm building + View estate rack-room + Enterprise Map merge `31c6d9a`, distinct procedural 3D platform models `49dd167`, server/platform workbench correction `86798cb`, first Phase 3 IT Infrastructure Studio `e39c631`, Phase 1 shared 3D world kernel + living-cutaway Enterprise Map `2556e9e`, Current-estate map/walk refinements `35dad45`, Real 3D map/walk `9e40405`, Spatial facelift `e8abebb`, Dashboard gauge pointer fix `e10865a` (docs sync `f9fbbfb`), Sidebar reorder `9c7cd2e` (docs sync `8ce1488`), 0.9 AI coach only / Stakeholder interviews removed `5d67f2f` (docs sync `a7d8157`), AI coach nav stability + roster `956de03` (docs sync `49fa004`), UI headers/Business Units/Ethics layout `a51b889` (docs sync `b24b6f9`), 0.9 Inbox cleanup / Ethics & challenges `dd4cf9e` (2026-12-27), Dashboard/Reports refinement `5c1811f` (2026-12-27), Rollout wizard / Lab detail `8dc9009` (2026-12-26),
  visual-cleanup bugfix `35b1561`, visual cleanup `2fbdbb4`, Applications-cleanup/Rollout dual
  landing `b3a30f2`, corrected flow `c568c30`, initial launch-readiness `674f7ad`, and the
  prior audited release `010e957`. The docs/evidence commit for the latest correction is kept
  in sync and `deploy/deploy.sh --check` reports in sync. Public `/api/health` ok;
  `/login` 200 (HTML `Cache-Control: no-store, no-cache, must-revalidate`); `/version.json` = `7c08ca1`; live `CompetitionCockpit` and updated
  Dashboard/Reports, Data quality & governance, Business Units and Ethics & challenges templates served. Release backups:
  `~/backups/mis-sim/mis_sim-20261225-215341-pre-674f7ad.dump`,
  `/var/www/backups/mis-sim-20261225-215350.tgz`, visual-cleanup relay backup
  `/var/www/backups/mis-sim-20261226-143335.tgz`, bugfix relay backup
  `/var/www/backups/mis-sim-20261226-153105.tgz`, and Rollout wizard relay backup
  `/var/www/backups/mis-sim-20261226-172729.tgz`. AI flags remain disabled in production;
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
| Decision landing flow and gated guidance | **Corrected.** IT Infrastructure and Applications landing shows only the two navigational cards; the IT Powerhouse modifiers strip appears only in list/wizard views. The “Strategic objectives unlock specialized systems” guidance is inside the Add wizard. A second cleanup removed the legacy Applications Bullwhip/CRM/System-roles/Vendor-demos blocks; Applications View Existing shows only in-place/in-plan apps, each carrying its own role chips where pack-provided. | `frontend/src/design/livePlanMarkup.js`, `frontend/src/design/screens/Applications.dc.html`, `findings/visual-refinements-2026-12-25/browser/results.json` |
| Decision-screen device images and role tags | **Done and cleaned up.** Existing cards, modals and Add-wizard options/setup show purpose-drawn illustrations and role chips; item names are no longer drawn inside images, and long names wrap safely. Illustrations now cover plants/robot cells, email, spreadsheets, training, lab modules, programs and marketplace products instead of falling back to a desktop. Static SVG renditions include Dell PowerEdge, HP EliteDesk, Sage 300, Excel/Access and available systems; the original wizard/modal save flow is unchanged. | `frontend/src/visuals/deviceGlyphSvg.js`, `frontend/src/design/planModel.js`, `frontend/src/design/livePlanMarkup.js`, `findings/visual-cleanup-2026-12-25/browser/applications-list.jpg` |
| Rollout dual landing cards and planning wizard | **Restored, relabelled, then replaced with a direct wizard.** Rollout landing shows **View existing rollout plans** + **+ Plan a new rollout**. The second card opens a three-step wizard: Application / IT infrastructure radio → dropdown picker of available or already-planned systems → rollout approach, cut-over, licences and complementary rollout assets → review and **Save rollout plan**. The old guide dialog and links to Applications / IT infrastructure were removed. Saving adds/updates the round's `model_buy` decision (preserving tier/add-ons/training when updating a planned system); Rollout remains tied to systems planned this round. | `frontend/src/design/planModel.js`, `frontend/src/design/livePlanMarkup.js`, `findings/visual-cleanup-2026-12-25/browser/rollout-wizard-step1.jpg` |
| Strategy and other cleanup pages | **Done.** Strategy page uses **Strategy \| Objectives** tabs (0.9 cockpit and 0.8 Strategy screen), showing choices one category at a time. IT Powerhouse renamed **Implement a new program**, uses compact image cards and a larger 920 px image-carrying popup; images persist after saves and appear in the existing-programs table and calendar. Marketplace cards show essentials only with details in the 1120 px popup. IT Lab list cards show LB-01..LB-04 illustrations and the module detail shows a large 190 px banner of the selected illustration. | `frontend/src/components/CompetitionCockpit.jsx`, `frontend/src/design/screens/Strategy.dc.html`, `Powerhouse.dc.html`, `Market.dc.html`, `Lab.dc.html`, `findings/visual-cleanup-2026-12-25/browser/` |
| Enterprise Map drawer 3D preview | **Done.** The map remains 2D; clicking a node opens the existing drawer, which includes a lazy-loaded inline Three.js preview (`DeviceStage3D`) with power controls, drag/click interaction and SVG fallback. The full-map 3D toggle was removed. | `frontend/src/pages/EnterpriseMap.jsx`, `frontend/src/pages/EnterpriseMap.css`, `frontend/src/visuals/DeviceStage3D.jsx` |
| Refinement verification | **Builder-verified.** Updated `prove_visual_refinements.py` passed 5 functional + 36 responsive checks (dashboard; landing-only dual cards; image/role list/modal/wizard; Rollout dual cards + planning wizard radios/dropdown/settings/review; Enterprise Map 2D + drawer 3D preview); cockpit 10+12, decision-screens, rollout, objectives 9+9, Ch2 9+6, Ch9 13+9, Enterprise Map and 96-check responsive visual proofs passed; lint/build passed; backend unchanged since full `make check` 1154 passed, 49 skipped, all guards green. | [Refinement record](visual-refinements-2026-12-25.md), `findings/visual-refinements-2026-12-25/` |
| Cleanup verification | **Builder-verified.** Visual cleanup proved on disposable SQLite stacks: visual refinements 5+36 (now covering the Rollout planning wizard flow), Powerhouse 11+6 with new image checks on shop cards, existing table rows, calendar cards and post-save shop cards, IT Lab 11+6 including the module detail illustration, objectives 9+9 (tabs), cockpit 10+12 (tabs), Ch2 9+6 (Marketplace role chips) and rollout proof (including a full wizard save on 0.7) passed; an image/card DOM sweep confirmed all images loaded, no item names inside SVG text and no card/modal overflow; lint/build clean; backend unchanged. | [Cleanup record](visual-cleanup-2026-12-25.md), `findings/visual-cleanup-2026-12-25/` |
| Production deployment | **Deployed and corrected.** Initial launch-readiness release `674f7ad` deployed 2026-12-25 21:53 +08:00 with DB/relay backups; corrected decision flow and Enterprise Map drawer preview released at `c568c30`; Applications cleanup/Rollout dual landing released at `b3a30f2`; visual cleanup released at `2fbdbb4` on 2026-12-26, the Powerhouse/Rollout bugfix released at `35b1561` on 2026-12-26, and the Rollout wizard / Lab detail follow-up released at `8dc9009` on 2026-12-26, each with docs/evidence commit in sync (`deploy.sh --check` in sync). Backend unchanged on corrections; `/api/health` 200, `/login` 200, `/version.json` = `8dc9009`, containers healthy, `DeviceStage3D`/`three.module` and cleanup templates served, AI flags false. Visual cleanup relay backups: `/var/www/backups/mis-sim-20261226-143335.tgz`, `/var/www/backups/mis-sim-20261226-153105.tgz` and `/var/www/backups/mis-sim-20261226-172729.tgz`. | `findings/visual-refinements-2026-12-25/deploy-674f7ad.log`, `findings/visual-cleanup-2026-12-25/deploy-2fbdbb4.log`, `deploy-35b1561.log`, `deploy-8dc9009.log`, `smoke-8dc9009.log`, `SUMMARY.md` |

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
