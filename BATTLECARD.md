# MIS Simulation — current battlecard

Updated 2026-12-27. Live at <https://mis-sim.camdani.com> on pack **0.9.0**, running the
deployed code release **`7c08ca1`** (Add/upgrade add-ons-only rail/modal refactor; prior releases included `3062380`, `10753f9`, `85e66e9`, `2fc9c71`, `aa4ca39`, `8c32515`, `31c6d9a`, `49dd167`, `86798cb`, `e39c631`, `2556e9e`, `35dad45`, `9e40405`, `e8abebb`, `e10865a`, `9c7cd2e`, `5d67f2f`, `956de03`, `a51b889`, `dd4cf9e`, `5c1811f`, `8dc9009`, `674f7ad` and audited `010e957`; the docs/evidence commit is kept in sync). Current action queue: [TODO.md](TODO.md);
current launch-readiness order and evidence:
[docs/launch-readiness-2026-12-25.md](docs/launch-readiness-2026-12-25.md).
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
Business Units, Strategy, IT infrastructure, Applications, Training, Rollout, Marketplace and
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
| Student loop (M3/M4) | Transformation design screens, four strategies, 28 options, shared add-on sliders, existing-system training, asset classes, Marketplace/Data hub actions, Marketplace hiring, ten-round browser rehearsal with competent/median/negligent paths, and the 0.9 competitive cockpit with firm-index gauge, all-firm round trend, meters and bar chart. IT Infrastructure and Applications keep landing to the two navigational cards; View Existing cards/modal and the Add wizard show device images and own role chips (Dell PowerEdge, HP EliteDesk, Sage 300, Excel, TPS/MIS/DSS/ESS, CRM). Rollout uses dual landing cards (View + Plan a new system guide). Legacy Applications Bullwhip/CRM/System-roles/Vendor-demos blocks removed. |
| Enterprise map | Dedicated `/map` graph derived from pack + team state; material MWh flows, legacy manual links, data spine, unlock blockers, analytics decision inputs; flow lenses, pulse animation, collision-placed labels, console drawer, responsive fit; the selected-node drawer includes a lazy-loaded inline 3D preview with power controls and non-WebGL fallback. |
| Instructor operations (M5) | Course/section setup, roster CSV import/manual enrollment, pack binding, start-readiness and explicit strategies, pause/resume, lock/reopen/advance, monitoring, grade derivation/override/CSV export, section clone/reset/archive. Student self-service password change is not offered; instructor reset remains the process. |
| AI | **AI-01–04 implemented and builder-verified (2026-12-25):** local LiteLLM adapter (`tutor`/`fast`/`embed`, all tiers disabled by default), scoped stakeholder interviews in the student `/coach` surface and Inbox, chapter-filtered `mis_textbook` coach (`POST /api/instances/{id}/coach`), grounded immutable-record debrief narration (`GET /api/instances/{id}/debrief/narration` with chapter links), deterministic 59-test AI suite, 20-response grounding audit, 15 adversarial probes, live LiteLLM/Qdrant probe and 7-check browser proof. Independent sign-off remains in the final human gates. |
| Content (M6) | Quellis Energy Systems is the live case: `quellis_transformation` **0.9.0** (10 rounds, digest `ae8ba6c4…`) on Section E; A/B remain 0.8.0; C/S/D archived; `0.7.0` is the frozen calibration baseline. 0.9.0 supersets the 0.8.0 Laudon layers (Ch 1 objectives, Ch 2 roles/Inbox/personas, Ch 4 challenges, Ch 5 Powerhouse + IT Lab, Ch 6 governance, Ch 9 Bullwhip/CRM) with the competitive causal model. **PACK-01/03/04 implemented (2026-12-25):** light-manufacturing second vertical `northgate_appliances@0.9.0` (digest `8975b604…`), 0 validator errors/warnings, six-round deterministic replay matching the audited calibration, 41/41 calibration, persisted runtime six-round check, digest isolation and dry-run registration script (not registered/bound in production). Legacy `quellis_energy` and isolation fixture remain for compatibility/tests. |
| Competitive 0.9.0 | Independent audit **PASS on `010e957`** (no findings open); model semantics, plant constants (`conversion_fixed = 1.4`, `unit_run_base = 2.9`) and 41/41 calibration accepted 2026-12-25. Deployed via `deploy/deploy.sh`; Section D archived (data preserved); fresh Section E active 0.9.0 round 1/10; public read-only smoke confirmed 40% combined incumbent opening share and differentiated opening indices. |
| Release and operations | Production API/frontend/database deployed at audited `010e957`; backups, TLS, deploy verification, restore rehearsal and health checks in place. 2026-12-25: healthcheck now supports alert webhooks/email, auto-restart of unhealthy mis-sim containers, and Docker `restart: unless-stopped`; alert destination/credentials configuration was **deferred by the user** and remains open before launch. New sections are capped at 10 teams / 60 students (QA-08 profile). |
| QA-03 | Closed 2026-12-25: focused backend/API tests (rollout metadata authored costs, scoped reads, locked writes, cross-instance refusal) and browser proofs (controls save/reload, host platform read-only/cross-instance/locked/720) passed; stale policy label in `controls-proof.mjs` fixed. |
| Seeded 0.9 demo tooling | `backend/scripts/advance_pilot_round.py` now drives both 0.8.0 and 0.9.0 sections with calibrated rival scripts; new `backend/scripts/seed_demo_section_090.py` creates a six-team seeded demo section and plays calibrated rounds. Disposable SQLite and PostgreSQL runs passed round 6 (and full 10-round completion) deterministically. |
| Visual refinements (2026-12-25) | **Builder-verified and corrected after review.** 0.9 dashboard gauge/trend/meters/bar chart; read-only backend `score_trend`/`share_trend`; IT Infrastructure/Applications landing only the two navigational cards with the Powerhouse strip moved to list views; Applications cleaned of legacy Bullwhip/CRM/System-roles/Vendor-demos blocks, with device images and own role chips on existing cards, modal and Add-wizard options/setup; Rollout restored to dual landing cards (View + Plan a new system guide); Enterprise Map stays 2D with an inline 3D preview in the node drawer. `prove_visual_refinements.py` passed 5 functional + 36 responsive checks; cockpit 10+12, decision-screen, rollout, objectives 9+9, Ch2 9+6, Ch9 13+9, Enterprise Map and 96-check responsive proofs passed; lint/build passed. | [Refinements](docs/visual-refinements-2026-12-25.md), `findings/visual-refinements-2026-12-25/` |
| Visual cleanup (2026-12-25, deployed 2026-12-26 `2fbdbb4`, bugfix `35b1561`) | **Builder-verified.** Purpose-drawn SVG illustrations replace the desktop fallback and all in-image item names across Applications, Infrastructure, Training, Rollout, IT Lab, Powerhouse and Marketplace; long names wrap safely. **Strategy \| Objectives** tabs added to both the 0.9 cockpit and 0.8 Strategy screen. Rollout labels are **View existing rollout plans** / **+ Plan a new rollout**. IT Powerhouse renamed **Implement a new program** with compact image cards and a larger image-carrying popup; Marketplace cards compacted to essentials with a 1120 px detail popup. IT Lab cards/detail gained module art. Proofs passed: visual refinements 5+36, Powerhouse 11+6, Lab 10+6, objectives 9+9, cockpit 10+12, Ch2 9+6, rollout, plus image/card DOM sweep and lint/build; backend unchanged. Bugfix `35b1561` fixed Rollout guide 404 links, kept images through Powerhouse/Lab saves, added images to View programs and the calendar, and finalised the **Implement a new program** CTA. | [Cleanup](docs/visual-cleanup-2026-12-25.md), `findings/visual-cleanup-2026-12-25/` |
| Rollout wizard + Lab detail (2026-12-26, deployed `8dc9009`) | **Builder-verified.** **+ Plan a new rollout** now opens a three-step wizard directly on Rollout: Application / IT infrastructure radio → dropdown picker of available or already-planned systems → rollout approach, cut-over, licences and complementary rollout assets → review and **Save rollout plan**. Saving adds or updates the round's `model_buy` (preserving tier/add-ons/training when updating a planned system) and the plan appears with its image and editable modal; the guide dialog and Applications / IT infrastructure links were removed. IT Lab module detail now shows a large 190 px illustration carried from the list. Proofs: visual refinements 5+36, Rollout proof including full wizard save and saved-card image/modal, IT Lab 11+6, lint/build; backend unchanged. | [Cleanup](docs/visual-cleanup-2026-12-25.md), `findings/visual-cleanup-2026-12-25/` |

| Dashboard/Reports, Case briefs, Signals, Data quality & governance (2026-12-27, deployed `5c1811f`) | **Builder-verified.** Dashboard tabs **Overview | Industry | Stakeholders | Reports**; Firm index, Trend, Balanced Scorecard, Industry Overview; cleaned firm-only Industry Board; six stakeholder trends; unit KPIs current vs target with case briefs; baseline reports before close and closed-round reports after; one-time Orientation; Debrief nav removed and `/debrief` redirects to Reports; Inbox reframed without a badge (later replaced by **Ethics & challenges** in `dd4cf9e`); Research Case briefs without static KPIs; Data quality & governance under Decisions with Data quality and Governance tabs, entity dependency hints and no Query/Clean console. Full backend `make check` green (1154 passed, 49 skipped; all guards green); `prove_cockpit_090.py` 14 functional + 30 responsive/tab checks; lint/build passed. | [Summary](findings/dashboard-reports-refinement-2026-12-27/SUMMARY.md), `findings/dashboard-reports-refinement-2026-12-27/` |
| 0.9 Inbox cleanup — Ethics & challenges (2026-12-27, deployed `dd4cf9e`) | **Builder-verified.** All 10 authored Inbox request messages hidden for 0.9.0 student view at the application layer; `quellis_transformation@0.9.0` digest unchanged. Navigation/page **Ethics & challenges** in 0.9.0 retains the 13 ethics/social challenges; 0.8.0 keeps original Inbox requests/label. Orientation Stakeholder signals mention removed. Backend targeted 26 passed; `prove_cockpit_090.py` 14 functional + 30 responsive/tab checks; lint/build passed; production `/version.json` = `dd4cf9e`. | [Summary](findings/ethics-challenges-2026-12-27/SUMMARY.md), `findings/ethics-challenges-2026-12-27/` |
| UI headers, Business Units, Ethics layout (2026-12-27, deployed `a51b889`) | **Builder-verified.** Ethics & challenges two-pane Scenario/Facts | Your response layout in a 1080 px column with compact standard header; standard topbar + blue-icon page header on Dashboard, Strategy and Enterprise map (old Competition cockpit and Enterprise Nervous System headers removed); Research moved below Marketplace as **Business Units**, headers **Business Unit Profiles**/**Department briefs**, Reports brief renamed Department brief. Proof 15 functional + 32 responsive/tab checks, lint/build; production `/version.json` = `a51b889`, HTML no-store/no-cache. | [Summary](findings/ui-headers-business-units-ethics-2026-12-27/SUMMARY.md), `findings/ui-headers-business-units-ethics-2026-12-27/` |
| AI coach nav + Stakeholder roster (2026-12-27, deployed `956de03`) | **Builder-verified.** AI coach & interviews injected into embedded `.dc.html` sidebars so navigation is stable on every page; 0.9 hidden-requests Inbox keeps 8 authored personas for Stakeholder interviews; persona replies grounded, non-scoring, and no longer reference Inbox requests when hidden. Backend targeted 43 passed; proof 16 functional + 34 responsive/tab checks; lint/build; production `/version.json` = `956de03`. | [Summary](findings/coach-nav-roster-2026-12-27/SUMMARY.md), `findings/coach-nav-roster-2026-12-27/` |
| 0.9 AI coach only (2026-12-27, deployed `5d67f2f`) | **Builder-verified.** Stakeholder interviews removed from 0.9 student view; 0.9 nav says **AI coach** and page shows Textbook coach only. 0.8 keeps Inbox-era AI coach & interviews; backend persona roster retained for future signals. Proof 16 functional + 34 responsive/tab checks; lint/build; production `/version.json` = `5d67f2f`. | [Summary](findings/ai-coach-09-only-2026-12-27/SUMMARY.md), `findings/ai-coach-09-only-2026-12-27/` |
| Sidebar reorder (2026-12-27, deployed `9c7cd2e`) | **Builder-verified.** Decisions order Strategy, IT infrastructure, Applications, Data quality & governance, Training, Rollout, IT Powerhouse, IT Lab; Ethics & challenges immediately above Marketplace; Marketplace then Business Units; embedded and React sidebars aligned. Proof 16 functional + 34 responsive/tab checks; lint/build; production `/version.json` = `9c7cd2e`. | [Summary](findings/sidebar-order-2026-12-27/SUMMARY.md), `findings/sidebar-order-2026-12-27/` |
| Dashboard gauge pointer fix (2026-12-27, deployed `e10865a`) | **Builder-verified.** Firm index gauge value moves below the SVG so the needle hub/pointer centre is no longer hidden behind the percentage; proof verifies hub clears value text. Proof 16 functional + 34 responsive/tab checks; lint/build; production `/version.json` = `e10865a`. | [Summary](findings/gauge-pointer-2026-12-27/SUMMARY.md), `findings/gauge-pointer-2026-12-27/` |
| Add/upgrade add-ons-only rail & modal (2026-12-28, deployed `7c08ca1`) | **Builder-verified (frontend-only).** Rail/modal only platform header + add-on cards/sliders/costs; removed tier, rollout/cut-over/train/licences, dependencies, facts, apps, lifecycle; plan actions moved to workbench header; hidden case-engine buy defaults; no rail vertical scroll (≤2px). Proof 8/8 + cockpit 17/34; production `/version.json` = `7c08ca1`. | [Summary](findings/addons-only-rail-2026-12-28/SUMMARY.md), `findings/addons-only-rail-2026-12-28/` |
| Add/upgrade rail toolbar fix (2026-12-28, deployed `3062380`) | **Builder-verified (frontend-only).** Rail `× Close` and `Open settings in large panel` share one toolbar row (no floating overlap); proof checks non-overlapping boxes; modal behaviour unchanged. Proof 8/8 + cockpit 17/34; production `/version.json` = `3062380`. | [Summary](findings/settings-modal-2026-12-28/SUMMARY.md), `findings/settings-modal-2026-12-28/` |
| Add/upgrade optional large settings modal (2026-12-28, deployed `10753f9`) | **Builder-verified (frontend-only).** `Open settings in large panel` button opens a 960px modal (2-column modules, shared live draft state, visible `× Close`, Done/Escape/backdrop close); right rail retained; auto-modal rejected. Proof 8/8 + cockpit 17/34; production `/version.json` = `10753f9`. | [Summary](findings/settings-modal-2026-12-28/SUMMARY.md), `findings/settings-modal-2026-12-28/` |
| Add/upgrade platform cards & slider-scaled module costs (2026-12-28, deployed `85e66e9`) | **Builder-verified (frontend-only).** Meta lines removed, short single-line labels unclipped at 1440/1366/1280/1024/720; dynamic `Cost at N%` on modules from pack capex/opex (0% → $0, 50/75% verified), no fixed cost in descriptions; saved addon levels unchanged. Proof 8/8 + cockpit 17/34; production `/version.json` = `85e66e9`. | [Summary](findings/cards-costs-2026-12-28/SUMMARY.md), `findings/cards-costs-2026-12-28/` |
| Add/upgrade configuration console close (2026-12-28, deployed `2fc9c71`) | **Builder-verified (frontend-only).** Visible blue `× Close` on the Add/upgrade console; closing frees the third grid column and widens the workbench without losing selection/edits/plan tray; `Show configuration` restores it. Responsive overrides at 1024/760. Proof 8/8 + cockpit 17/34; production `/version.json` = `2fc9c71`. | [Summary](findings/studio-console-close-2026-12-28/SUMMARY.md), `findings/studio-console-close-2026-12-28/` |
| Firm building layout & command-center polish (2026-12-28, deployed `aa4ca39`) | **Builder-verified (frontend-only).** Visible blue `× Close` pill; rail hidden until selection everywhere (incl. Add→View and lens switches); desktop body fits at 1440×1000, 1440×900, 1366×768, 1280×900; standing bay dividers removed; sparse non-data set dressing (abstract 4×2 monitor bank, control panel, extinguisher, cooling unit, UPS, floor vents). Proof 8/8 + cockpit 17/34; production `/version.json` = `aa4ca39`. | [Summary](findings/firm-building-layout-2026-12-28/SUMMARY.md), `findings/firm-building-layout-2026-12-28/` |
| Firm building review fixes (2026-12-28, deployed `8c32515`) | **Builder-verified (frontend-only).** No default right rail; full-width server-room cutaway (solid walls, cable trays, lights, rack bays) with firm-name sign from `map.company`. 3D click zooms/enlarges 1.95× and opens closeable inspector; rail lists live owned integrations only, summarises applications and collapses legacy assets; `Inspect close-up` explicit. Proof 8/8 + cockpit 17/34; production `/version.json` = `8c32515`. | [Summary](findings/firm-building-fixes-2026-12-28/SUMMARY.md), `findings/firm-building-fixes-2026-12-28/` |
| Firm building + IT Infrastructure View estate (2026-12-28, deployed `31c6d9a`) | **Builder-verified (frontend-only).** `/infrastructure` defaults to **View estate**: rack-room firm building (5 zoning bays), owned/provisioning platforms as-built from `owned`, click-to-zoom/enlarge, right state panel, read-only close-up workbench; `Add or upgrade` retains the 13-platform configuration workbench. Enterprise Map merged into one firm building with Operations and Infrastructure lenses; old 3-storey cutaway retired; no backend/rule changes. Proof 8/8 + cockpit 17/34; production `/version.json` = `31c6d9a`. | [Summary](findings/firm-building-2026-12-28/SUMMARY.md), `findings/firm-building-2026-12-28/` |
| IT Infrastructure distinct 3D platform models (2026-12-28, deployed `49dd167`) | **Builder-verified (frontend-only).** Custom procedural Three.js models/themes for all 13 platforms: 3 hosting servers visibly differ (cloud rack/blades/puffs, on-prem tower/drives/CPU/RAM, hybrid twin-stack/link bus); shared platforms are distinct (warehouse rack, data-lake basin, NoSQL node arc, abstract Hadoop-style cluster without logo, multiport hub, golden MDM crystal, collaboration station, bookshelf, rugged edge kit, supplier twin pylons). Refined module hardware, outlined edges, LEDs, gradient backdrop and accent lights; no logos/trademarks, data or rule changes. Proof 8/8 + cockpit regression; production `/version.json` = `49dd167`. | [Summary](findings/infrastructure-visuals-2026-12-28/SUMMARY.md), `findings/infrastructure-visuals-2026-12-28/` |
| IT Infrastructure server & platform workbench — course correction (2026-12-28, deployed `86798cb`) | **Builder-verified (frontend-only).** Replaced the studio's miniature cutaway with a large close-up 3D server/platform workbench; taxonomy locked to Base hosting platforms (server chassis + tier drives/CPU/RAM and installable NIC/accelerator/controller/security/wireless modules with levels) vs Shared platforms (own component benches) vs Applications (hosted layer via existing `/applications`). Click-to-install + sliders + animation; lifecycle Proposed → Draft → Provisioning (round N, apps locked) → Online · Ready (apps unlocked) using existing lead/go-live rules; existing `model_buy` save preserved. No backend/rule/scoring changes. Blueprint `design/19-it-infrastructure-studio.md`; studio proof 8 checks + cockpit regression passed; production `/version.json` = `86798cb`. | [Summary](findings/infrastructure-workbench-2026-12-28/SUMMARY.md), `findings/infrastructure-workbench-2026-12-28/` |
| IT Infrastructure Studio — Phase 3 (2026-12-28, deployed `e39c631`) | **Builder-verified (frontend-only).** `/infrastructure` rebuilt as the light-cutaway + command-HUD architecture studio on live infrastructure options: Parts Rail by live needs, Blueprint Bay, Flow Floor units + Control Gallery role highlights, existing dependency conduits/blocked sockets/Strategy gates, Item Console with existing facts and rollout/cut-over/train/licences/tier/add-ons, Now/Plan/At go-live, plan tray and existing `model_buy` save contract; POC catalogue/wizard retired as decision basis. No backend/rule/scoring changes. Blueprint `design/19-it-infrastructure-studio.md`; studio proof 8 checks + cockpit regression passed; production `/version.json` = `e39c631`. | [Summary](findings/infrastructure-studio-2026-12-28/SUMMARY.md), `findings/infrastructure-studio-2026-12-28/` |
| Living-cutaway Enterprise Map + shared world kernel — Phase 1 (2026-12-28, deployed `2556e9e`) | **Builder-verified (frontend-only).** Shared `worldModel` + `worldKernel`; `/map` rebuilt as Flow Floor / Systems Hall / Control Gallery with machine silhouettes, legacy/manual loops, real MWh channels, roles stations + locked sockets, KPI wall; layer switch and role inspector; current-estate filter and diagnostics removal retained; WebGL fallback kept. No backend/rule/scoring changes. Blueprint `design/18-3d-world-model.md`; proof 17 functional + 34 responsive/tab checks; production `/version.json` = `2556e9e`. | [Summary](findings/living-cutaway-map-2026-12-28/SUMMARY.md), `findings/living-cutaway-map-2026-12-28/` |
| Current-estate map + tracked walk item + interactive systems (2026-12-28, deployed `35dad45`) | **Builder-verified (frontend-only).** Map diagnostics header removed; map defaults to inherited/live/planned systems + units + external world + real flows, hiding available/locked options and decision hub; dynamic layout fills board; empty lenses omitted. Process Walk has one labelled tracked carrier item (no ambient blue beads) and clickable Excel/Outlook/Sage/SQL/Fusion/Paper systems highlighting used/stored steps with existing record/warning data in a System details card. No backend/rule/scoring changes. Proof 17 functional + 34 responsive/tab checks; production `/version.json` = `35dad45`. | [Summary](findings/estate-map-tracked-walk-systems-2026-12-28/SUMMARY.md), `findings/estate-map-tracked-walk-systems-2026-12-28/` |
| Real 3D Enterprise Map + Process Walk (2026-12-28, deployed `9e40405`) | **Builder-verified (frontend-only).** Lazy Three.js scenes replace the 2D map/floor: 3D nodes/flow particles/orbit/raycast map; 3D zones/steps/route/truck/lifts/goods/token floor; fixed map/drawer heights; full-width floor with compact stacked stop details; existing Play/Speed controls and process motion now work on Walk the floor. WebGL fallback kept. Proof 17 functional + 34 responsive/tab checks; production `/version.json` = `9e40405`. | [Summary](findings/3d-map-walk-2026-12-28/SUMMARY.md), `findings/3d-map-walk-2026-12-28/` |
| Spatial facelift (2026-12-28, deployed `e8abebb`) | **Builder-verified (frontend-only).** Enterprise map animated flow traces/pulse, canvas depth and tactile nodes; Process Walk framed floor/route flow/active pins/depth cues; existing shadow-screen sliders, selects, inputs, buttons and cards polished. No new routes, controls, fields, backend or scoring changes. Proof 17 functional + 34 responsive/tab checks; lint/build; production `/version.json` = `e8abebb`. | [Summary](findings/facelift-map-walk-controls-2026-12-27/SUMMARY.md), `findings/facelift-map-walk-controls-2026-12-27/` |
## Current verification boundary

- Full backend gate (`make check`) is green for the audited 010e957 tree; final release-gate
  counts and PostgreSQL target results are in
  [release-gates-2026-12-16.md](docs/release-gates-2026-12-16.md).
- Competitive 0.9.0 gate on the audited tree: 1172-test disposable PostgreSQL gate,
  13 guards green, 0.8 bind/responsive proofs, `prove_cockpit_090.py` 10 functional + 12
  responsive checks, 41/41 calibration, 18 prototype tests. Independent audit confirmation:
  `mis-sim-audit-cw-e0a191a/findings/competitive-wiring-2026-12-22-010e957.md` — **PASS**.
- Live production release: launch-readiness was first deployed at `674f7ad` (docs sync
  `1991248`) on 2026-12-25, then after review the corrected decision flow and Enterprise
  Map drawer preview were released at code commit **`c568c30`** (no backend changes), and
  the Applications cleanup/Rollout dual-landing follow-up at **`b3a30f2`**, and the visual
  cleanup at **`2fbdbb4`**, bugfix **`35b1561`**, and Rollout wizard / Lab detail follow-up
  **`8dc9009`** on 2026-12-26, each with its docs/evidence sync commit deployed;
  `deploy/deploy.sh --check` reports in sync. Public `/api/health` ok, `/login` 200, live
  `CompetitionCockpit` and `DeviceStage3D`/`three.module` assets served; `mis-sim-api-1`
  and `mis-sim-db-1` healthy. Release backups:
  `~/backups/mis-sim/mis_sim-20261225-215341-pre-674f7ad.dump`; relay
  `/var/www/backups/mis-sim-20261225-215350.tgz`, visual cleanup relay backup
  `/var/www/backups/mis-sim-20261226-143335.tgz`, and bugfix relay backup
  `/var/www/backups/mis-sim-20261226-153105.tgz`, and Rollout wizard relay backup
  `/var/www/backups/mis-sim-20261226-172729.tgz`. Production API keeps
  `AI_PRIMARY_ENABLED=false`, `AI_FALLBACK_ENABLED=false`, `AI_LOCAL_ENABLED=false`;
  Northgate remains unregistered/unbound and OPS alert destination remains unconfigured.
- 2026-12-25 launch-readiness checks: QA-03 focused tests 15 passed; auth/cross-instance
  guards 7 passed; controls browser proof 5 checks passed; host-platform browser proof
  passed; new pilot-demo helper tests 3 passed; seeded 0.9 demo passed 6 closed rounds and a
  full 10-round completed run on disposable SQLite and PostgreSQL. AI-01–04: 59 deterministic
  tests passed, live local-LiteLLM/Qdrant coach/debrief/persona responses generated, and a
  7-check browser proof passed. PACK-01/03/04: 49 pack/competitive tests passed, Northgate
  pack validates clean, six-round deterministic replay matches the audited calibration,
  41/41 calibration and runtime/digest/isolation checks pass. Seeded 0.9 Section F/G/H rerun
  after AI/PACK changes matched prior deterministic scores. 2026-12-25 visual refinements:
  new dashboard trend test 3 passed, targeted competition/AI/pack suites 62 passed,
  `prove_visual_refinements.py` 5 functional + 36 responsive checks passed,
  `prove_cockpit_090.py` 10+12 passed, `prove_decision_screens.py`,
  `prove_rollout.py`, `prove_objectives.py` (9+9), `prove_ch2.py` (9+6),
  `prove_ch9.py` (13+9), and `prove_enterprise_map.py` passed, responsive visual proof
  96/96 passed, frontend lint/build passed, and backend unchanged since full `make check`
  passed 1154 tests (49 skipped) with all guards green. 2026-12-25/26 visual cleanup:
  purpose-drawn images and no in-image item names, Strategy/Objectives tabs, renamed
  Rollout labels, Implement-a-new-program, compact Powerhouse/Marketplace cards, and IT Lab
  images; follow-up `8dc9009` added the Rollout planning wizard (radio → dropdown →
  rollout settings → save) and the large IT Lab detail illustration;
  `prove_visual_refinements.py` 5+36, Powerhouse 11+6, Lab 11+6, objectives 9+9,
  cockpit 10+12, Ch2 9+6 and rollout (including wizard save) proofs passed; lint/build
  clean; logs are in
  `findings/visual-refinements-2026-12-25/`, `findings/visual-cleanup-2026-12-25/`,
  `findings/ai-pack-launch-2026-12-25/`, `findings/qa-03-closure-2026-12-25/` and
  `findings/competitive-0.9.0-release-2026-12-25/`.
- 2026-12-27 release `5c1811f`: full backend gate green (1154 passed, 49 skipped; all guards green); `prove_cockpit_090.py` passed 14 functional + 30 responsive/tab checks at 1440/1280/1024/720; frontend lint/build passed; production `/version.json` = `5c1811f`, `/api/health` 200, `/login` 200; evidence in `findings/dashboard-reports-refinement-2026-12-27/`. 0.9.0 pack digest unchanged. Older 0.8.0 proof scripts that still assert the removed Debrief nav item, `Data hub` label or Query/Clean supplier tabs were not rewritten in this change.
- **Human gates remain deliberately last:** QA-05 final acceptance, independent AI/PACK
  sign-off, the PILOT-03 human walkthrough, the observed human pilot and formal sign-off on
  post-audit production changes are not claimed by builder evidence.

## Next work, in order

1. **OPS launch configuration (deferred by user):** configure the alert webhook or SMTP
   recipient/credentials in `~/.config/mis-sim/alert.env` (see `deploy/alert.env.example`)
   before launch; verify alert delivery and auto-restart with a drill.
2. **Optional production opt-ins (user):** the launch-readiness branch is deployed at code
   release `b3a30f2`; decide whether/when to opt in to the local LiteLLM fleet via host
   `.env` (`AI_*_ENABLED=true`) and whether/when to register and bind the
   light-manufacturing vertical. Both remain disabled/unbound in production.
3. **Human walkthrough/fine-tuning (PILOT-03):** user/assistant decision-by-decision play
   and usability feedback.
4. **Final acceptance gates (last):** QA-05 final acceptance, independent AI/PACK content
   and calibration review, observed human pilot, formal sign-off on post-audit production
   changes.

Use [TODO.md](TODO.md) for exact evidence, decisions and release history. Distinguish
implemented, locally verified, independently reviewed and production accepted. Historical
audit records under `findings/`, `handoffs/` and `design/` remain history.
