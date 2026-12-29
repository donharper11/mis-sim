# MIS Simulation — prioritized work and agent handoff

## Operational data workstream · 2026-12-30

[Design 21 · modular operating company](design/21-operating-company.md) and [offline student lab](docs/company-lab/README.md). [E1 is implemented for v3](docs/company-lab/history.md). [E2 is implemented for v4](docs/workforce-pilot.md). [E3 is implemented for v5](docs/company-lab/inventory.md). [E4 is implemented for v6](docs/company-lab/order-to-cash.md). [E5 is implemented for v7](docs/company-lab/productivity.md). Next is E6 FCLI review and release readiness. No rollout or score weight change.

[Design 20 and phase checklist](design/20-operational-data.md) · [42-offer review and reproducer](docs/invoice-catalogue.md) · [AP prototype](docs/ap-operations.md)

[Invoice pilot](docs/invoice-pilot.md) and [supplier credit and migration](docs/invoice-transfer.md) implemented on the AP branch. New six-system pilots use [v3 hosting and receipt delivery](docs/receipt-delivery.md). Existing sections retain their settings. Course calibration remains open. Keep the pilot out of live classes pending release checks. The deployment history below predates this entry.

Updated 2026-12-28. Current deployed code release: **`7c08ca1`** (Add/upgrade add-ons-only rail/modal refactor). Prior releases: `3062380` (rail toolbar overlap fix), `10753f9` (optional large settings modal), `85e66e9` (card simplification + slider-scaled costs), `2fc9c71` (Add/upgrade console close/reopen), `aa4ca39` (firm building layout & command-center polish), `8c32515` (firm building review fixes), `31c6d9a` (firm building + View estate rack-room + Enterprise Map merge), `49dd167` (distinct procedural 3D platform models), `86798cb` (server/platform workbench correction), `e39c631` (first Phase 3 studio), `2556e9e` (Phase 1 shared 3D world kernel + living-cutaway Enterprise Map), `35dad45` (current-estate map, tracked walk item, interactive systems), `9e40405` (real Three.js 3D Enterprise map and Process Walk), `e8abebb` (spatial facelift for map, Process Walk and existing controls), `e10865a` (Dashboard gauge pointer fix), `9c7cd2e` (sidebar reorder), `5d67f2f` (0.9 AI coach only; Stakeholder interviews removed), `956de03` (AI coach nav stability + persona roster retained for future), `a51b889` (UI headers, Business Units and Ethics layout), `dd4cf9e` (0.9 Inbox cleanup — authored requests hidden, Ethics & challenges), `5c1811f` (Dashboard/Reports refinement, Case briefs and Data quality & governance), `8dc9009` (Rollout step-by-step planning wizard + large IT Lab detail illustration), `35b1561` (Powerhouse "Implement a new program", image persistence and
program images), `2fbdbb4` (visual cleanup: purpose-drawn images, Strategy/Objectives
tabs, Rollout labels, compact Powerhouse/Marketplace cards, IT Lab images), `b3a30f2`
(Applications cleanup/Rollout dual landing), `c568c30` (corrected decision flow),
`674f7ad` (initial launch-readiness), and prior audited `010e957`. The
launch-readiness branch (QA-03/cap/OPS/AI/PACK/visual refinements and cleanup) was
deployed via `deploy/deploy.sh`; the docs/evidence commit for the latest correction is
kept in sync with production and `deploy/deploy.sh --check` reports in sync. AI flags
remain disabled in production and the Northgate pack remains unregistered/unbound.
**Section E (0.9.0 Latest)** is active round 1 of 10 for continued
demo/observation; Sections A/B remain 0.8.0 active round 1; old Section D is archived
(data preserved) and C/S remain archived. The user accepted the 0.9 model semantics, plant
constants (`conversion_fixed = 1.4`, `unit_run_base = 2.9`) and 41/41 calibration on
2026-12-25. The 0.8.0 independent audit at `f042709` passed for new sections with
`AUD-2026-12-19-002` corrected. Run `deploy/deploy.sh --check` for the exact live/build
stamp. User resumed implementation on 2026-10-07; READY-003 instructor start and later
readiness items are recorded below. Preserve pre-existing changes; do not reset the tree.

**Resumed 2026-10-07:** instructor start is closed after independent backend/browser/concurrency acceptance and the 885-test full gate, no skips, all guards green.
[The prior handoff](handoffs/readiness-2026-10-06/NEXT-AGENT.md) preserves the checkpoint basis.

## 2026-12-28 — Add/upgrade add-ons-only rail/modal

- [x] **DEPLOYED (2026-12-28, `7c08ca1`):** rail/modal limited to compact platform header + add-on module cards/sliders/costs; removed chassis tier, rollout & plan fields, dependencies & gates, hosted apps, platform facts, lifecycle; Add/Update/Remove plan actions moved to workbench header; hidden required `model_buy` fields use case-engine defaults (`role`, `phased`, 100%/100%) preserving existing buys; rail has no vertical scroll at 1440×1000. Proof: studio 8/8, cockpit 17 + 34. Evidence: `findings/addons-only-rail-2026-12-28/`, design `design/19` §9.6.

## 2026-12-28 — Add/upgrade rail toolbar overlap fix

- [x] **DEPLOYED (2026-12-28, `3062380`):** rail `× Close` and `Open settings in large panel` moved into one `studio-console__toolbar` row; removed absolute overlapping close; proof asserts expand/close rectangles do not overlap and re-verifies modal width, 2-column grid, live costs, Close/Done and card/save/responsive checks. Evidence: `findings/settings-modal-2026-12-28/`.

## 2026-12-28 — Add/upgrade optional large settings modal

- [x] **DEPLOYED (2026-12-28, `10753f9`):** right rail retained with `Open settings in large panel`; 960px accessible modal reuses the same renderSettings body/state in a two-column module grid, with `× Close`, Done, Escape/backdrop/mode-switch close. Auto-modal on rail click rejected to preserve browsing/comparison. Proof: studio 8/8 (modal width, 2-col grid, live costs, close/Done), cockpit 17 + 34. Evidence: `findings/settings-modal-2026-12-28/`, design `design/19` §9.5 and `design/18` note.

## 2026-12-28 — Platform cards & slider-scaled module costs

- [x] **DEPLOYED (2026-12-28, `85e66e9`):** platform cards show only short display name + status badge (meta/category/risk removed); short labels unified; all 13 names single-line/unclipped; module fixed-cost descriptions removed and replaced with dynamic `Cost at N%` scaled linearly from pack capex/opex (0% → $0; Integration 50% $30k/$3k; Analytics 50% $40k/$4k, 75% $60k/$6k); Integration platform and MDM retained as pack options with prerequisites. Proof: studio 8/8, cockpit 17 functional + 34 responsive. Evidence: `findings/cards-costs-2026-12-28/`, design `design/19` §9.4 and `design/18` note.

## 2026-12-28 — Add/upgrade configuration console close

- [x] **DEPLOYED (2026-12-28, `2fc9c71`):** Add/upgrade right console now has a visible blue `× Close` pill; closing switches `.studio-command` to rail + workbench and widens the canvas while preserving selection/edits/plan tray; `Show configuration` in the workbench header restores it. Responsive closed layout at 1024/760. Proof: studio 8/8 (close visibility + canvas width gain + reopen), cockpit 17 functional + 34 responsive. Evidence: `findings/studio-console-close-2026-12-28/`, design `design/19` §9.3 and `design/18` note.

## 2026-12-28 — Firm building layout & command-center polish

- [x] **DEPLOYED (2026-12-28, `aa4ca39`):** visible blue `× Close` pill; inspector hidden until selection on View estate and Enterprise Map (including Add→View and lens switches); desktop fit with no body scroll (1440×1000, 1440×900, 1366×768, 1280×900); removed standing rack-bay dividers (floor plaques for zones); sparse non-data command-center dressing (abstract 4×2 monitor bank, wall control panel/LEDs, extinguisher, cooling unit, UPS, floor cable vents). Proof: studio 8/8 (incl. close styling and desktop fit), cockpit 17 functional + 34 responsive. Evidence: `findings/firm-building-layout-2026-12-28/`, design `design/19` §9.2 and `design/18` correction note.

## 2026-12-28 — Firm building review fixes

- [x] **DEPLOYED (2026-12-28, `8c32515`):** View estate and Enterprise Map open with no right rail and a full-width server-room cutaway; 3D pointer click zooms/enlarges the component (1.95×), opens a closeable inspector (`×`/Escape restores full width); rail shows live owned integrations only, summarises applications (`live · inherited · on order`) and collapses legacy assets; `Inspect close-up` explicit; back-wall sign and kicker use team/firm name (`map.company`), replacing hardcoded Quellis sign; shell rebuilt with walls, cable trays, ventilation, ceiling soffits/lights and rack bays. Proof: studio 8/8 (includes real canvas click), cockpit 17 functional + 34 responsive. Evidence: `findings/firm-building-fixes-2026-12-28/`, design `design/19` §9.1 and `design/18` correction note.

## 2026-12-28 — Firm building + View estate rack-room + Enterprise Map merge

- [x] **DEPLOYED (2026-12-28, `31c6d9a`):** `/infrastructure` now opens on **View estate** (full-width firm rack-room building, 5 zoning bays, owned/provisioning platforms only, as-built from `owned`, click-to-zoom/enlarge, right state panel, integrations and apps, read-only `Inspect close-up`); `Add or upgrade` keeps the close-up configuration workbench. Enterprise Map merged into one firm building with **Operations** (units, flows, systems/apps, control-room role requirements) and **Infrastructure** lenses; old 3-storey cutaway retired. No backend/schema/rule changes; Applications screen unchanged. Proof: studio 8/8, cockpit 17 functional + 34 responsive. Evidence: `findings/firm-building-2026-12-28/`, design `design/19` §9 and `design/18` convergence note.

## 2026-12-28 — IT Infrastructure distinct 3D platform models

- [x] **DEPLOYED (2026-12-28, `49dd167`):** replaced generic grey/black platform boxes with custom procedural Three.js models/themes for all 13 platforms (distinct cloud rack, on-prem tower, hybrid twin-stack, warehouse rack, data lake basin, NoSQL node arc, abstract Hadoop-style cluster without logo, multiport hub, MDM crystal registry, collaboration station, knowledge library, edge sensor kit, supplier exchange). Refined add-on module hardware (NIC/GPU/PLC/security/wireless), bay sockets, LEDs, outlined edges, gradient backdrop and accent lights. Visual only; proof 8/8 + cockpit regression; production `49dd167`. Evidence: `findings/infrastructure-visuals-2026-12-28/`, blueprint `design/19-it-infrastructure-studio.md` §8.

## 2026-12-28 — IT Infrastructure server & platform workbench (course correction)

- [x] **DEPLOYED (2026-12-28, `86798cb`):** after review that the first studio cutaway drifted from the platform-setup intent, rebuilt IT Infrastructure around a large close-up 3D workbench. Locked taxonomy: 3 base hosting platforms (cloud/onprem/hybrid) get a server chassis with tier-driven hardware and installable add-on modules/NICs (integration, analytics, automation, security, mobile/portal) with 0–100 level sliders and click-to-install; 10 shared platforms get their own component benches; applications (including data mart and ERP) stay a hosted layer unlocked when the hosting platform is online, installing via existing `/applications`. Lifecycle uses existing lead/go-live: Proposed → Draft → Provisioning (ready round N, apps locked) → Online · Ready. Existing `model_buy` save preserved; no backend/API/schema/pack/scoring changes. Proof 8 checks + cockpit regression; production `86798cb`. Evidence: `findings/infrastructure-workbench-2026-12-28/`, blueprint `design/19-it-infrastructure-studio.md`.

## 2026-12-28 — IT Infrastructure Studio (Phase 3)

- [x] **PHASE 3 — DEPLOYED (2026-12-28, `e39c631`):** `/infrastructure` rebuilt as the light-cutaway + command-HUD architecture studio using the live option payload and existing `model_buy` save contract. Live Parts Rail grouped by live needs; Blueprint Bay; current estate with Flow Floor unit highlights and Control Gallery role highlights; existing raw-map dependency conduits/blocked sockets/Strategy gates; Item Console with live facts and existing rollout/cut-over/train/licences/tier/add-on fields; `Now | Plan | At go-live`; plan tray; WebGL fallback workbench. The hardcoded POC catalogue/wizard is retired as the decision basis; no backend/API/schema/pack/scoring changes. Proof 8 checks + cockpit regression 17 functional + 34 responsive/tab checks; production `e39c631`. Evidence: `findings/infrastructure-studio-2026-12-28/`, blueprint `design/19-it-infrastructure-studio.md`.
- [ ] **Remaining follow-up:** Phase 2 Process Walk migration onto the shared kernel + cross-screen focus, if still wanted after studio review.

## 2026-12-28 — Shared 3D world model + living-cutaway Enterprise Map (Phase 1)

- [x] **PHASE 1 — DEPLOYED (2026-12-28, `2556e9e`):** approved blueprint `design/18-3d-world-model.md`; added shared front-end `world/worldModel.js` + `world/worldKernel.js`; rebuilt `/map` as the three-storey living cutaway (Flow Floor / Systems Hall / Control Gallery) with type-specific systems, legacy loops, unit↔system bridges, roles/gates/KPI wall, layer switch and role inspector. Current-estate filtering/diagnostics removal retained; WebGL fallback kept; no backend changes. Proof 17 functional + 34 responsive/tab checks; production `2556e9e`. Evidence: `findings/living-cutaway-map-2026-12-28/`.
- [ ] **Phase 2:** migrate Process Walk onto shared kernel + cross-screen focus.
- [ ] **Phase 3:** IT Infrastructure architecture studio rebuilt on the live option payload (replacing the POC catalogue as decision basis).

## 2026-12-28 — Current-estate map, tracked walk item, clickable systems

- [x] **REFINEMENT — DEPLOYED (2026-12-28, `35dad45`):** Enterprise Map drops unrelated diagnostics header and defaults to inherited/live/planned estate + units/external + real flows (available/locked options and decision hub hidden; empty lenses omitted; dynamic layout); Process Walk replaces the 7 ambient blue beads with one labelled tracked carrier object and makes the 6 systems clickable in 3D + DOM pills, highlighting used/stored steps and showing existing record/warning details. No backend changes. Proof 17 functional + 34 responsive/tab checks; production `35dad45`. Evidence: `findings/estate-map-tracked-walk-systems-2026-12-28/`.

## 2026-12-28 — Real 3D Enterprise Map and Process Walk

- [x] **REAL 3D — DEPLOYED (2026-12-28, `9e40405`):** replaced 2D map/floor with lazy Three.js scenes; fixed map drawer/canvas height and blank top; Process Walk full-width floor + compact stacked stop details; existing Play/Prev/Next/Speed controls now animate Walk the floor. WebGL fallback + off-screen accessible node list kept; no backend/rule/scoring changes. Proof 17 functional + 34 responsive/tab checks; production `9e40405`. Evidence: `findings/3d-map-walk-2026-12-28/`.

## 2026-12-28 — Spatial facelift (map, Process Walk, existing controls)

- [x] **FACELIFT — DEPLOYED (2026-12-28, `e8abebb`):** frontend-only polish of existing screens: Enterprise map flow traces/halos tied to existing pulse control, canvas depth and tactile nodes; Process Walk framed stage, route flow, active pin glow, handoff pulse and depth cues; shared slider/select/input/button/card hover-focus-active transitions. No new routes, controls, fields, backend or scoring changes. Proof 17 functional + 34 responsive/tab checks; lint/build; production `e8abebb`. Evidence: `findings/facelift-map-walk-controls-2026-12-27/`.

## 2026-12-27 — Dashboard gauge pointer fix

- [x] **GAUGE POINTER FIX — DEPLOYED (2026-12-27, `e10865a`):** Firm index gauge value moved below the SVG so the central pointer hub is not hidden behind the percentage; proof adds hub/value clearance check. Proof 16 functional + 34 responsive/tab checks; lint/build; production `e10865a`. Evidence: `findings/gauge-pointer-2026-12-27/`.

## 2026-12-27 — Sidebar order

- [x] **SIDEBAR ORDER — DEPLOYED (2026-12-27, `9c7cd2e`):** Decisions order Strategy, IT infrastructure, Applications, Data quality & governance, Training, Rollout, IT Powerhouse, IT Lab; Ethics & challenges immediately above Marketplace; Business Units after Marketplace; React and embedded sidebars aligned. Proof 16 functional + 34 responsive/tab checks; lint/build; production `9c7cd2e`. Evidence: `findings/sidebar-order-2026-12-27/`.

## 2026-12-27 — 0.9 AI coach only (Stakeholder interviews removed)

- [x] **0.9 AI COACH ONLY — DEPLOYED (2026-12-27, `5d67f2f`):** hide the Stakeholder interviews
  tab/content and intro mention in 0.9 (`transformation.inbox.requests_hidden`); 0.9 nav
  reads **AI coach** in React and embedded sidebars; 0.8 keeps **AI coach & interviews** and
  its roster. Backend persona roster/endpoint retained for future firm-specific signals.
  Proof 16 functional + 34 responsive/tab checks; lint/build; production `5d67f2f`.
  Evidence: `findings/ai-coach-09-only-2026-12-27/`.

## 2026-12-27 — AI coach nav stability and Stakeholder interviews roster

- [x] **AI COACH / STAKEHOLDER INTERVIEWS — DEPLOYED (2026-12-27, `956de03`):** inject
  **AI coach & interviews** into embedded `.dc.html` sidebars and route `Coach.dc.html` to
  `/coach` so navigation is stable across React and embedded pages; keep the 8 authored
  personas in the 0.9 hidden-requests Inbox payload so Stakeholder interviews shows its
  roster; deterministic persona replies no longer reference hidden Inbox requests.
  Backend targeted 43 passed; proof 16 functional + 34 responsive/tab checks; lint/build;
  production `956de03`. Evidence: `findings/coach-nav-roster-2026-12-27/`.

## 2026-12-27 — UI headers, Business Units, Ethics & challenges layout

- [x] **UI POLISH — DEPLOYED (2026-12-27, `a51b889`):** Ethics & challenges page redesigned
  with a compact page header and 1080 px two-pane cards (Scenario + Facts | Your response +
  choices); standard `.dc.html`-matching topbar for React pages; blue-icon standard page
  headers added to Dashboard, Strategy and Enterprise map, with old `cc-topbar` and
  `Enterprise Nervous System` heading removed; Research moved below Marketplace as
  **Business Units**, page header **Business Unit Profiles**, unit view **Department
  briefs**, Reports dialog/button and Orientation copy updated. Relayed nginx HTML cache
  headers set to `no-store, no-cache, must-revalidate` (hashed assets still immutable).
  Proof: 15 functional + 32 responsive/tab checks at 1440/1280/1024/720, lint/build;
  production `a51b889` live, `/api/health` 200, `/login` 200 with no-store cache header.
  Evidence: `findings/ui-headers-business-units-ethics-2026-12-27/`.

## 2026-12-27 — 0.9 Inbox cleanup: authored requests hidden, Ethics & challenges

- [x] **0.9 INBOX CLEANUP — DEPLOYED (2026-12-27, `dd4cf9e`):** hide all 10 authored Inbox request
  messages from the 0.9.0 student view at the application layer (`include_requests=False` for
  competition packs in `inbox.build_view`), while preserving the 13 ethics/social challenges;
  rename 0.9 navigation/page to **Ethics & challenges**; keep 0.8.0 Inbox requests/label.
  Orientation no longer mentions Stakeholder signals. `quellis_transformation@0.9.0` content
  and digest unchanged. Backend targeted 26 passed; `prove_cockpit_090.py` 14 functional + 30
  responsive/tab checks; lint/build; production `dd4cf9e` deployed with `/api/health` 200 and
  `/login` 200. Evidence: `findings/ethics-challenges-2026-12-27/`.
- [x] **Legacy 0.8 proof refresh — closed as not required:** 0.8.0 is frozen historical content;
  legacy proof-script label drift is test debt only, not launch work.

## 2026-12-27 — Dashboard/Reports, Case briefs, Stakeholder signals and Data quality & governance

- [x] **DASHBOARD/REPORTS REFINEMENT — DEPLOYED (2026-12-27, `5c1811f`):** Dashboard restructured
  into Overview | Industry | Stakeholders | Reports; Balanced Scorecard and Industry Overview
  renames; cleaned firm-only Industry Board; six per-firm stakeholder trends; Reports with unit
  KPIs current vs target, opening-snapshot score/share/profit/statements/adoption/suppliers and
  narration; one-time first-login Orientation; student Debrief nav removed and `/debrief` redirects
  to Reports; Inbox reframed as Stakeholder signals with no nav badge; Research Case briefs replace
  Unit profiles without static KPIs; Data quality & governance moved under Decisions with Data
  quality/Governance tabs and entity dependency hints; Query console, Clean supplier data and legacy
  DataHubPage removed. SQL/transactional lab deferred until real transactional data exists.
  Evidence: full `make check` green (1154 passed, 49 skipped; all guards green),
  `prove_cockpit_090.py` 14 functional + 30 responsive/tab checks, lint/build, production smoke
  `/version.json` = `5c1811f`; files in
  `findings/dashboard-reports-refinement-2026-12-27/`. 0.9.0 pack digest unchanged.

## 2026-12-25 — 0.9.0 release, QA-03 closure and launch-readiness first wave

Corrected launch order agreed with the user: fix/verify product issues and launch feature
scope first → seeded demo runs with seeded students/teams and calibrated rivals → human
walkthrough/fine-tuning → **formal human acceptance gates last** (QA-05, observed human
pilot, post-audit sign-off). See
[docs/launch-readiness-2026-12-25.md](docs/launch-readiness-2026-12-25.md).

- [x] **0.9.0 RELEASE — DEPLOYED (2026-12-25):** exact audited commit `010e957` deployed
  with `deploy/deploy.sh`; backups `mis_sim-20261225-154521-pre-deploy-010e957.dump` and
  `mis_sim-20261225-154538-pre-010e957.dump`; old API image tagged
  `mis-sim-api:pre-010e957`; public `/version.json` = `010e957`, API healthy,
  `deploy --check` in sync. Old unplayed/unshared Section D archived (data preserved);
  fresh Section E created active 0.9.0 round 1/10 with six opening-company teams and
  `M2-301` on Ampfield Energy. Public smoke: competition enabled, 40% combined incumbent
  opening share, differentiated opening indices. See
  [release record](docs/competitive-0.9.0-release-record-2026-12-25.md).
- [x] **QA-03 — CLOSED (2026-12-25):** 15 focused backend/API tests (authored rollout costs,
  scoped reads, locked writes, specific-asset assignment, uninitialized-runtime refusal,
  host/platform/review/component surfaces), 7 auth/cross-instance guards, updated controls
  browser proof (5 checks: save/reload, revision sharing, strategy/ownership preservation,
  Security/People preservation) and host-platform browser proof (creation, member response,
  read-only rollout detail, cross-instance 403, locked 409, 720px) passed. Fixed the stale
  policy label in `frontend/tests/controls-proof.mjs`. Evidence:
  `findings/qa-03-closure-2026-12-25/`.
- [x] **0.9 RIVAL-TEAM ROUND HELPER — DONE (2026-12-25):** generalized
  `backend/scripts/advance_pilot_round.py` and `pilot_common.py` to drive both 0.8.0 and
  0.9.0 sections with calibrated authored scripts; added
  `backend/scripts/seed_demo_section_090.py` (fresh six-team seeded demo section with one
  seeded demo student per team, dry-run default); tests `backend/tests/test_pilot_demo_090.py`
  (3 passed).
- [x] **SEEDED 0.9 DEMO RUNS — PASSED (2026-12-25):** disposable SQLite and PostgreSQL
  copies played seeded Section F through round 6 (round 7 open; 6 runs, 42 sheets, 42
  checkpoints, 6 transformation rows) and a full 10-round completed check (60 sheets, 66
  checkpoints, 10 transformation rows, status completed); deterministic identical scores on
  both engines; disposable production-copy Section E driven through five rounds with
  `advance_pilot_round.py` (round 6 open). Logs: `findings/qa-03-closure-2026-12-25/` and
  `/tmp` working logs copied to `findings/qa-03-closure-2026-12-25/`.
- [x] **LARGE-CLASS CAP — IMPLEMENTED (2026-12-25):** `MAX_TEAMS_PER_SECTION = 10` enforced
  in `SectionService.create` and `SectionIn`; new section creation above 10 teams returns
  422/409; test added. Standard launch cohort is 10 teams / 60 students; QA-08 showed paced
  traffic is fine and a simultaneous round-5 full-read burst p95 7.89s (no crashes). Use
  ≤6 teams / 36 students for simultaneous classroom demos unless full-read optimization is
  done first (see `docs/qa-08-cohort-load-profile-2026-12-19.md`).
- [x] **OPS LAUNCH PLUMBING — IMPLEMENTED (2026-12-25):** `deploy/healthcheck.sh` now
  delivers failure/recovery alerts by webhook and/or SMTP email (de-duplicated with 6h
  re-alert), auto-restarts unhealthy mis-sim containers once, and rechecks; `deploy/send_alert.py`
  and `deploy/alert.env.example` added; `docker-compose.yml` has `restart: unless-stopped`
  for db and api and the running containers were updated with `docker update --restart
  unless-stopped`. Alert destination/credentials remain to be configured in
  `~/.config/mis-sim/alert.env`.
- [ ] **OPS LAUNCH CONFIG — DEFERRED BY USER (2026-12-25):** alert destination/credentials
  configuration was deferred for now; healthcheck webhook/SMTP/restart plumbing remains in
  place and tested. Configure `~/.config/mis-sim/alert.env` and run a delivery drill before
  launch.
- [x] **AI-01–04 — IMPLEMENTED AND BUILDER-VERIFIED (2026-12-25):** local LiteLLM adapter
  and disabled-by-default wiring (`tutor`/`fast`/`embed`); scoped stakeholder interviews in
  the student `/coach` surface and Inbox; chapter-filtered `mis_textbook` textbook coach
  (`POST /api/instances/{id}/coach`) via Qdrant `embed`; grounded debrief narration from the
  immutable latest `TransformationRoundV1` with chapter links
  (`GET /api/instances/{id}/debrief/narration`); policy/grounding/adversarial/read-only
  acceptance refreshed. Evidence: 59 deterministic AI tests passed, 20-response grounding
  audit and 15 adversarial probes pass, live local-LiteLLM/Qdrant probe returned generated
  coach/debrief/persona responses, 7-check browser proof passed, frontend lint/build
  passed, and a live-exposed grounding regex punctuation/suffix bug was fixed with a
  regression test. Details:
  [docs/ai-01-04-launch-acceptance-2026-12-25.md](docs/ai-01-04-launch-acceptance-2026-12-25.md);
  logs/artifacts: `findings/ai-pack-launch-2026-12-25/`. Independent AI acceptance remains
  a final human gate (not self-awarded).
- [x] **PACK-01/03/04 — LIGHT MANUFACTURING VERTICAL IMPLEMENTED (2026-12-25):** user chose
  light manufacturing. Authored `northgate_appliances@0.9.0` (Northgate Home Appliances,
  digest `8975b604f2f41549deccc88ea989117b832ff2e91b389f04768b23037e621553`) with
  `backend/scripts/build_light_manufacturing_pack.py`; 0 validator errors/warnings; six-round
  `mixed_6` deterministic replay matches the audited Quellis 0.9 numeric records; 41/41
  calibration; persisted runtime six-round check; digest isolation from Quellis
  0.7/0.8/0.9; no engine changes; 0 forbidden battery/energy carryover terms in student
  content; `backend/scripts/register_northgate.py` dry-run default with bound refusal test.
  Tests: `test_light_manufacturing_pack.py` 7 passed; pack/competitive suites 49 passed.
  Docs: [docs/light-manufacturing-pack-2026-12-25.md](docs/light-manufacturing-pack-2026-12-25.md).
  Not registered or bound in production; independent content/calibration review remains in
  final human gates.
- [x] **SEEDED DEMO RERUN — PASSED (2026-12-25):** fresh disposable SQLite replay after
  AI/PACK changes: Section F 6 teams × 6 closed rounds (round 7 open; identical scores to
  prior run), Section G full 10-round completed, Section H driven 5 rounds with
  `advance_pilot_round.py`. Logs:
  `findings/ai-pack-launch-2026-12-25/rerun-*.log`.
- [x] **VISUAL REFINEMENTS — DASHBOARD, DECISION IMAGES, MAP DRAWER 3D — IMPLEMENTED,
  CORRECTED AND BUILDER-VERIFIED (2026-12-25):** 0.9 `CompetitionCockpit` dashboard has a
  prominent firm-index gauge, all-firm round trend (firm index and market-share modes,
  incumbents included in share view), four perspective meters, eight operating meters, a
  firm bar chart and stat strip; backend exposes read-only
  `score_trend`/`share_trend`/`closed_rounds` with no engine or pack changes. IT
  Infrastructure and Applications landing shows only the two navigational cards (the
  Powerhouse strip now appears only on list views); the legacy Applications Bullwhip/CRM/
  System-roles/Vendor-demos blocks were removed; View Existing cards/modal and the Add
  wizard (options and selected system during setup) show device images and own role chips
  (`TPS`/`MIS`/`DSS`/`ESS`/`KMS`/CRM where pack-provided); gated-systems guidance is inside
  the Add wizard. Rollout uses the same dual landing-card pattern and now opens a
  three-step planning wizard from **+ Plan a new rollout** (Application / IT
  infrastructure radio → dropdown of available or already-planned systems → rollout
  settings → review and **Save rollout plan**); the old guide links to Applications/IT
  infrastructure were removed, and rollout remains tied to systems planned this round.
  Enterprise Map stays a 2D map and its node drawer shows a lazy-loaded inline 3D
  preview with power controls. Evidence: `backend/tests/test_dashboard_trend.py` 3 passed;
  targeted competition/AI/pack tests 62 passed; updated
  `frontend/scripts/prove_visual_refinements.py` passed 5 functional + 36 responsive
  checks; cockpit 10+12, decision-screens, rollout, objectives 9+9, Ch2 9+6, Ch9 13+9,
  Enterprise Map and 96-check responsive visual proofs passed; frontend lint/build passed;
  backend unchanged since full `make check` 1154 passed / 49 skipped / all guards green.
  Logs/screenshots in `findings/visual-refinements-2026-12-25/`. Details:
  [docs/visual-refinements-2026-12-25.md](docs/visual-refinements-2026-12-25.md).
- [x] **VISUAL CLEANUP — IMAGES, STRATEGY TABS, ROLLOUT LABELS, POWERHOUSE AND MARKET
  CARDS — IMPLEMENTED, VERIFIED AND DEPLOYED (2026-12-25/26):** replaced the
  desktop-fallback/long-name SVG renditions with purpose-drawn illustrations across
  Applications, Infrastructure, Training, Rollout, IT Lab, Powerhouse and Marketplace
  (no item names drawn inside images; long names wrap in cards/wizard options); added
  `Strategy | Objectives` tabs on both 0.9 cockpit and 0.8 Strategy screens; renamed
  Rollout cards to **View existing rollout plans** / **+ Plan a new rollout**; renamed
  Powerhouse **Implement a new program** with compact image cards and a 920 px image-carrying
  popup; compacted Marketplace cards to essentials with a 1120 px detail popup; added
  LB-01..LB-04 list/detail art. **Microsoft Excel and Access** stays one digest-bound
  0.9 baseline asset; splitting it is deferred to a future pack-version change. Evidence:
  `prove_visual_refinements.py` 5+36, Powerhouse 11+6, Lab 11+6, objectives 9+9, cockpit
  10+12, Ch2 9+6 and rollout (including a full wizard save) proofs passed; image/card DOM
  sweep and frontend lint/build clean; backend unchanged. Bugfix `35b1561` then fixed
  Rollout guide 404 links, kept program/Lab images through saves, added images to View
  programs and the calendar, and finalised **Implement a new program**. Follow-up
  `8dc9009` then replaced the Rollout guide with the step-by-step wizard and carried a
  large module illustration onto the IT Lab detail screen. Logs/screenshots in
  `findings/visual-cleanup-2026-12-25/`. Details:
  [docs/visual-cleanup-2026-12-25.md](docs/visual-cleanup-2026-12-25.md).
- [x] **PRODUCTION DEPLOYMENT — LAUNCH-READINESS RELEASED THEN CORRECTED FLOW DEPLOYED
  (2026-12-25):** initial launch-readiness release `674f7ad` deployed with `deploy/deploy.sh`
  at `2026-12-25T21:53:35+08:00` (production before release `010e957`); after review the
  corrected decision flow and map drawer preview were released at code commit `c568c30`
  (no backend changes), the Applications cleanup/Rollout dual-landing follow-up at
  `b3a30f2`, the visual cleanup at `2fbdbb4`, the Powerhouse/Rollout bugfix at
  `35b1561`, and the Rollout wizard / Lab detail follow-up at `8dc9009` on 2026-12-26,
  each with its docs/evidence commit in sync. Automatic backups from the initial release:
  DB `~/backups/mis-sim/mis_sim-20261225-215341-pre-674f7ad.dump`; relay
  `/var/www/backups/mis-sim-20261225-215350.tgz`; visual cleanup relay backups
  `/var/www/backups/mis-sim-20261226-143335.tgz`,
  `/var/www/backups/mis-sim-20261226-153105.tgz` and
  `/var/www/backups/mis-sim-20261226-172729.tgz`. Verified `/api/health` = 200, `/login` =
  200, `/version.json` = `8dc9009`, containers healthy, live `DeviceStage3D`/`three.module`
  and cleanup templates served, API `AI_*_ENABLED=false`, and `deploy.sh --check` in sync.
  Evidence: `findings/visual-refinements-2026-12-25/` and
  `findings/visual-cleanup-2026-12-25/` (`deploy-2fbdbb4.log`, `deploy-35b1561.log`,
  `deploy-8dc9009.log`, `smoke-8dc9009.log`, `SUMMARY.md`, proof logs and screenshots).
- [ ] **OPT-IN DECISIONS — USER:** AI host opt-in (`AI_*_ENABLED=true` in host `.env`),
  register/bind `northgate_appliances`, and OPS alert destination remain not enabled in
  production.
- [ ] **PILOT-03 HUMAN WALKTHROUGH — AFTER AI/PACK REVIEW:** user/assistant
  decision-by-decision play and usability feedback; Section E (0.9.0) is available.
- [ ] **FINAL HUMAN ACCEPTANCE GATES — LAST:** QA-05 final acceptance, independent AI/PACK
  review, observed human pilot with real participants, and formal sign-off on post-audit
  production changes.
- [x] **STUDENT PASSWORD CHANGE — DECISION (2026-12-25):** no self-service password change;
  instructor reset to student ID remains the process.


## 2026-12-20/21 — competitive causal model 0.9.0 (re-audit Partial; remediation branch prepared)

User premise: the transformation simulation runs a deterministic competitive causal model
(closed customer/supplier/internal pools; strategy → objectives → capabilities → operations
→ statements → common scorecard; no cosmetic decisions). Spec:
[design/17-competitive-causal-model-spec.md](design/17-competitive-causal-model-spec.md);
wiring packet: [handoffs/competitive-wiring-2026-12-20/](handoffs/competitive-wiring-2026-12-20/);
status and evidence: [docs/competitive-causal-model-0.9.0-2026-12-22.md](docs/competitive-causal-model-0.9.0-2026-12-22.md);
remediation: [docs/competitive-remediation-2026-12-22.md](docs/competitive-remediation-2026-12-22.md)
on branch `build/competitive-remediation-20261222` (consolidated candidate `5e8da8f`).
**Production observation (read-only auditor check, 2026-12-22):** public build `994306e`;
`quellis_transformation@0.9.0` registered (`ae8ba6c4f7e0…`); **Section D is 0.9.0 active
round 1**; Sections A/B are 0.8.0 active round 1; C and S are 0.8.0 archived. The auditor
did not register/bind Section D, and this docs/remediation work did not touch production.
Pack 0.7.0/0.8.0 remain frozen; accepting the wiring or live section remains the user's
decision.

- [x] **PROTOTYPE — DONE (2026-12-20/21):** spec, `backend/prototype/competitive_model/` and
  18 prototype tests (commit `e6cb09c`); WIRE-01..05 handoff packet (`ee1a642`).
- [x] **WIRE-01..05 — BUILT (2026-12-21):** 0.9.0 pack (42 options, 9 units, 5 add-ons, 4
  strategies/objectives, 4 segments, 3 suppliers, 2 incumbents, 9 programmes, 4 hires, 21
  KPIs), pure engine + ledger, runtime/API, calibration scripts and `CompetitionCockpit`
  (`c47f184`). Module trace: [WIRE STATUS](handoffs/competitive-wiring-2026-12-20/STATUS.md).
- [x] **AUDIT FINDINGS + REMEDIATION — CLOSED ON `ca61bd4` (2026-12-21):** initial audit at
  `c47f184` was Partial with `AUD-CW-2026-12-20-001..007`; `ca61bd4` re-audit passed all
  seven by execution with a 1169-test disposable PostgreSQL gate (all guards green).
- [x] **FOLLOW-UPS — DONE (2026-12-21):** industry-board company opening profiles
  (`cd13076`), caption/lint fixes (`e6172e3`, `e4765c9`), segment portfolio layer with equal
  calibrated baseline index (`23f97b5`) and incumbent opening-share rebalance (`994306e`).
- [x] **BUILDER VERIFICATION + ROLLOUT PREP (2026-12-22, docs branch):** 55 focused backend
  tests + 18 prototype tests pass; calibration CLI 41/41; registration script test 1 passed;
  frontend lint/build passed; new `frontend/scripts/prove_cockpit_090.py` passed 10
  functional + 12 cockpit route/viewport checks on disposable SQLite. Added
  `scripts/register_transformation_090.py` (dry-run default; refuses digest change when
  bound) and [0.9.0 release/switch plan](docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md).
  Nothing was applied to production.
- [x] **RE-AUDIT OF `994306e` — PARTIAL (2026-12-22):** report
  `/home/ubuntu/projects/mis-sim-audit-cw-994306e/findings/competitive-wiring-2026-12-22-994306e.md`
  in the auditor worktree. Findings 001–007 were re-run and closed; four new non-blocking
  findings are open: **001** opening profiles only on six exact display names/no Create-team
  rename, **002** baseline-only 44.1% shift/empty-close jump/double affinity/two-team
  incumbent 67%, **003** double-click Create team duplicate, **004** stale incumbent
  segment chips after close. Disposable PostgreSQL gate: 1170 passed, 358 warnings, 866.21s,
  all guards green; browser proof 13 checks passed. QA-05 remains open; no acceptance
  self-awarded.
- [x] **REMEDIATION FOR 001–004 — CONSOLIDATED ON `build/competitive-remediation-20261222`
  (2026-12-22):** original remediation commit `0862c20`; docs branch (`build/competitive-docs-20261222`,
  `a610997`) merged at **`5e8da8f`**. Fixes: team auto-naming/next company + setup rename +
  duplicate name refusal + create-team busy/ref guard; single strategy affinity; genuine
  opening baseline via same scorecard/deterministic opening snapshot; profiled incumbent 40%
  opening scale for any team count; recalibrated profile/neutral opening costs; incumbent
  segment chips use latest per-segment history. Verification on `5e8da8f`: **full disposable
  PostgreSQL `make check` 1172 passed, 366 warnings, 862.40s, 13 guards green, exit 0**;
  `prove_bind_080.py` PASS (Create team still `Team 1` on 0.8); `prove_responsive_080.py`
  PASS 56 route/viewport checks; `prove_cockpit_090.py` PASS 10 functional + 12 responsive
  checks; 41/41 calibration; 18 prototype tests; earlier 140 focused tests + 1 skipped;
  frontend lint/build PASS. Evidence:
  [remediation log summary](docs/competitive-remediation-2026-12-22.md). Not deployed;
  fresh independent re-audit remains open.
- [x] **HUMAN ACCEPTANCE + 0.9.0 RELEASE DECISION — COMPLETED (2026-12-25):** user accepted
  the model semantics, plant constants (`conversion_fixed = 1.4`, `unit_run_base = 2.9`) and
  41/41 calibration, then authorized deployment of exact audited commit `010e957` and Option
  C for Section D. Release executed 2026-12-25; see
  [release record](docs/competitive-0.9.0-release-record-2026-12-25.md). QA-05 final
  acceptance remains the last human gate.

## 2026-12-16 — rival companies, starting estate, visual redesign and pack calibration

User premise: **each student team runs a separate competing battery company**. Build work
recorded this day; deployed to production on 2026-12-16 UTC as `4f9d7e8`, `bd60a80`,
`86f66fd`, `412233a`, `a7f7f39`, then the decision-workspace revision `e5b8809`, scope split `31733f5`, enterprise modals `8fc4151`
rich decision fields `9d198b7`, actionable decision popups `0bc434f`, shared add-on
sliders `b0fe7bd`, slider UX/table layout `fb49fbd`, wizard modal `18172c6`, wizard identity/field ownership `5737e07`, delivery context `efa4735`, pack 0.7.0 asset classes/new options/existing-system training `62e116e`, cost clarity `3713744`, popup cost layout `6707f66`, Enterprise map `b1cd6c4` readiness rehearsal/responsive/release gates `2759177` (audited status/docs commit `503007d`), audit-fix release `1e73147`, and Laudon Ch 1 objectives pack 0.8.0 `5206c3f`.
(production/public/API were at `503007d` for the independent audit; audit-fix release `1e73147` followed; CURRIC-01/02 code release `5206c3f` deployed and registered `quellis_transformation@0.8.0` for new sections; live Sections A/B/C remain on 0.7.0, round 1, results 0; one Section C team sheet has a planned Collaboration purchase and was left intact; public map proof passed after the readiness release; full release gate with PostgreSQL targets 1018 passed/0 skipped; CURRIC-03 Ch 6 governance code release `4713375` deployed and the unbound 0.8.0 registry row refreshed to combined Ch 1 + Ch 6 digest `6a73370a6b89…` (0.7.0 unchanged; Sections A/B/C still 0.7.0, round 1, results 0); CURRIC-04 Ch 9 Bullwhip/CRM code release `8f8e727` deployed and the unbound 0.8.0 registry row refreshed to combined Ch 1 + Ch 6 + Ch 9 digest `85bda8f38686…`; CURRIC-05 Ch 2 system roles/Power BI/Tableau code release `a416b85` deployed and the unbound 0.8.0 registry row refreshed to `b7b78f9db42a…`; CURRIC-06 Ch 2 Inbox/personas code release `e24048d` deployed and the unbound 0.8.0 registry row refreshed to `7fedd074ad49…`; CURRIC-07 Ch 5 IT Powerhouse code release `350e5dc` deployed and the unbound 0.8.0 registry row refreshed to `49cce1f6bc5b…`; CURRIC-08 Ch 5 IT Lab code release `3b17169` deployed and the unbound 0.8.0 registry row refreshed to `81cb89bea9e3…`; CURRIC-09 Ch 4 ethics/social challenges code release `4092bba` deployed and the unbound 0.8.0 registry row refreshed to `2949fd8e36ca…`; production 0.7.0 digest fallback fixed in code release `afba8c4` (Pydantic 2.10-compatible persona serialization; public design canvas and enterprise map proof restored; local gate passed 1044 tests with 49 Postgres-env skips and all guards green); navigation blank-page and Decisions-sidebar fixes deployed in `54e9314`; C16-9 builder calibration/proofs/switch plan complete in code release `f042709` with database backup `mis_sim-20261219-212355-pre-f042709.dump`, full PostgreSQL gate 1095 passed / 0 skipped / 349 warnings / all guards green, public proofs passed, Sections A/B/C unchanged on 0.7.0; pack 0.8.0 independent audit at `f042709` passed for new sections (docs finding `AUD-2026-12-19-002` corrected in `docs/audit-response-080-2026-12-19.md`); after audit close the user authorized making 0.8.0 live in code release `504187e` with backup `mis_sim-20261220-010642-pre-live080.dump`, Sections A/B/C migrated to clean 0.8.0 round 1 and pre-played Showcase section S added at round 6; public live proof 11 checks passed; 2026-12-20 bug sweep/pilot cleanup: 1097 passed/0 skipped all guards green, 17/17 browser proofs, archived Showcase S, rebuilt Section C as six-team pilot with AI rivals, rotated M2-301 password (OPS-05 done), instructor password reset + archived-login filter, QA-08 profile complete; QA-05 acceptance remains open):

- [x] **BUG-SWEEP-2026-12-19 — DONE (2026-12-20):** comprehensive sweep after 0.8.0 went
  live. Full PostgreSQL gate **1097 passed, 0 skipped, 353 warnings, 810.99 s, all guards
  green**; frontend lint/build passed; **17/17 browser proofs passed**; a six-team
  five-round UI click-through on disposable PostgreSQL loaded every screen with zero
  diagnostics. Fixed an archived-section leak in student login contexts and added the
  instructor password-reset endpoint + Instructor Setup button (reset to student ID;
  tests included). Added QA-08 profiler and pilot archive/setup/AI-round scripts; archived
  Showcase S and rebuilt Section C as the six-team pilot; rotated `M2-301` password
  (OPS-05). See [pilot report](docs/pilot-2026-12-19.md) and
  [QA-08 report](docs/qa-08-cohort-load-profile-2026-12-19.md).
- [x] **LIVE-080 — DONE (2026-12-19):** user authorized making 0.8.0 the live experience
  after the audit closed. Added `migrate_sections_to_080.py` (dry-run default; refuses
  played sections; preserves teams/enrollments; clears unsubmitted sheets/round-0
  checkpoints and instance runtime rows; rebinds to 0.8.0; reinitializes 10 rounds) and
  `seed_showcase_080.py` (creates Section S `Showcase 0.8.0 (mid-game)` on 0.8.0; Team 1
  active-feature scenario, Team 2 median baseline; plays 5 deterministic rounds; leaves
  round 6 open; enrolls M2-301 on Team 1). Rehearsed on SQLite and a disposable PostgreSQL
  snapshot copy, then applied in production: **Sections A/B/C are 0.8.0 round 1 active with
  preserved teams/enrollments and clean sheets; Section S is 0.8.0 round 6 active with 5
  closed transformation rounds.** Section C's old planned Collaboration command was cleared
  by the clean reset. Pre-apply backup `mis_sim-20261220-010642-pre-live080.dump`; scripts
  release `504187e`. Added `prove_live_080.py` (11 checks) and updated navigation/map proofs
  for the multi-section chooser; public `prove_live_080.py` 11 checks, navigation 6 checks
  and enterprise map all passed; QA-05 final acceptance remains open. See
  [live 0.8.0 report](docs/live-080-migration-and-showcase-2026-12-19.md).
- [x] **INC-2026-12-19-01 — DONE:** production Sections A/B/C were falling back to the
  legacy React UI because the API container could not resolve `quellis_transformation@0.7.0`.
  Root cause: `PersonaContentV1` optional 0.8.0 fields used `Field(exclude_if=...)`, which
  local Pydantic 2.13.5 honors but the production-pinned Pydantic 2.10.4 ignores; the
  container serialized five `null` persona keys in the 0.7 casepack, computing digest
  `baf114c0…` instead of registered `76422d01…`, so `_runtime_pack` swallowed the
  `RegistryIntegrityError`, `/transformation` returned `enabled:false`, and `Shell.jsx`
  rendered legacy pages. Fix: replaced `exclude_if` with a `@model_serializer(mode="wrap")`
  that removes the optional keys when absent for both Pydantic 2.10 and newer; added
  direct/nested serialization guard tests. Digests unchanged (0.7 `76422d01…`, 0.8
  `2949fd8e…`) and verified in a Pydantic 2.10.4 container. Focused tests 33 passed; full
  gate 1044 passed / 49 skipped / all guards green. Deployed in code release `afba8c4`;
  production `/instances/3/transformation` now returns `enabled:true` and the public
  enterprise map/design-canvas proof passes. See
  [digest fix report](docs/production-0.7-digest-fix-2026-12-19.md).
- [x] **UX-NAV-2026-12-19 — DONE:** design-screen navigation no longer flashes a blank white
  page. Root causes: `DesignScreen` rendered an empty host while sequentially awaiting API
  calls and then the dynamically imported raw screen chunk (no loading chrome), and
  `/map`/`/debrief` fell through `Shell.jsx` to legacy `AppShell`, whose `YOUR DECISIONS`
  sidebar dropped the design-canvas Decisions group. Fix: persistent `DesignShell`/design
  sidebar during load with `Loading <Screen>…` status, screen chunk download started in
  parallel with API calls, idle prefetch of remaining screen chunks, and shared design shell
  wrapping map and debrief when transformation is enabled. New `prove_navigation_loading.py`
  passed 6 checks under simulated latency locally and against public (M2-301), including
  Decisions sidebar staying visible during loading and on map/debrief; 0.8 proofs, 0.7
  company/decision/enterprise-map/96-check responsive proofs and B6 exact calibration passed;
  lint/build passed. Deployed in code release `54e9314`; public navigation and enterprise map
  proofs pass; pack digests/Sections unchanged. See
  [navigation loading/sidebar report](docs/navigation-loading-sidebar-fix-2026-12-19.md).
- [x] **GATE-FIXES — DONE:** the four lifecycle fixture failures from the new
  `transformation_round_v1` table, the `check_auth_invariants` false positive in
  `runtime_learning.py`, and the plain-shell `DATABASE_URL` guard failures are fixed.
- [x] **BASELINE-01 — DONE:** `quellis_transformation` is at **0.7.0** (0.7.0 adds explicit
  asset classes, collaboration/knowledge/data-mart options and existing-system training;
  0.6.0 added level-based add-on sliders; 0.4.0 added the
  Round-0 inherited estate from design/10 §2 and design/09 S37/S38, unit headcounts, 10
  fictional rival company names and two non-player incumbent leaders; 0.4.1 added
  `display.strategy_notes`; 0.4.2 added `display.kpi_units` / `display.unit_codes`; 0.5.0
  added the rich `decision_fields` block; 0.6.0 replaces the binary features/modules lists
  with one shared add-on catalogue of five 0–100 level sliders — Integration and master
  data, Analytics and AI, Workflow automation, Security and monitoring, and Mobile and
  portal access — with max costs, level-band descriptions and capability effects). Both
  `quellis_energy` and the isolation twin stay on 0.3.1. The transformation API returns
  `baseline`, `industry`, `strategies`, `strategy`, `decision_fields` (including add-ons,
  level bands and cost metadata) and a scorecard with the weighted opening index and four
  perspective scores.
- [x] **UX-REV-02 — DONE:** `/` lands on the Dashboard's sparse **Scorecard** tab: one dark
  weighted Performance index with a ring gauge, four equal perspective cards, and four
  equal big-number KPI cards with colour meters. The Dashboard uses standard underline tabs
  (Scorecard / Performance / Industry), the old hero/summary/estate-pulse blocks are gone,
  and the round result/trend appears once rounds close. **Performance** groups every KPI
  under the nine units that own it (equal-height cards). **Industry** keeps the market-share
  donut and board. Cards measured equal within each row (Scorecard 221x216 / 280x148,
  Performance 377x238, Strategy 278x236). Responsive overflow is zero at 1440/1280/1024/720.
- [x] **STRATEGY-01 — DONE:** the Strategy page shows all four pack strategies with focus
  KPIs and saves a declaration change via the existing controls endpoint (pending until the
  round closes; verified that advancing changes the topbar to the new strategy). The four
  scorecard perspectives stay equally weighted in this 10-round build and that is stated on
  the page. The old "Strategy assigned" hero and duplicate scorecard block are removed.
- [x] **DECISIONS-01 — DONE (superseded by UX-REV-03):** IT infrastructure no longer shows
  Units/system users or Data areas; the original prototype sample branches remain in each
  `.dc.html` for reference when no live data is loaded.
- [x] **UX-REV-03 — DONE:** Applications, Training, Rollout and IT infrastructure each open
  on a dual landing card set — **View existing …** and **+ Add a new …**. View Existing is a
  clickable card list (inherited estate, systems planned this round, and previously owned
  buys from the round state); an Add button sits top-right of the View page. Clicking a
  planned item opens a 960px-wide editable modal (rollout, cut-over, training %, licences %)
  that saves to the round's decision sheet; inherited/owned items open a detailed read-only
  modal with **Plan a replacement**. Add actions open a three-step wizard (choose system,
  rollout and people, review and save), and the same model_buy decisions are shared with
  Marketplace across all four screens; removing a plan removes it everywhere. Training adds
  a training program tied to a system plan (training coverage is the model's real train
  share), and the transformation view now exposes `owned` prior-round buys. The original
  vendor-demo and sample-lesson entries remain on the Applications and Training landings.
  Scope split (`31733f5`): Rollout View Existing lists only rollout plans (planned/owned
  systems; inherited Round-0 systems are already live, so Round 1 shows a clean empty state
  with Add). IT infrastructure View Existing lists only the six inherited hardware, network,
  end-user and plant assets, excluding business applications and data stores shown on
  Applications.
- [x] **UX-REV-06 — DONE:** every View Existing decision popup is actionable, not a read-only
  record. Inherited and previously ordered systems open their factual record above an editable
  "Plan a replacement or addition for the next round" form with an available replacement-system
  selector and that page's real fields — tier and add-on sliders (Applications / IT
  infrastructure), training format/provider plus hours/practice/coaching sliders (Training),
  and rollout/cut-over/training/licences plus complementary rollout asset sliders (Rollout).
  "Save plan for this round" writes or updates the round's `model_buy` decision; planned cards
  keep the inline edit modal. Rollout's empty View state keeps its direct Add action. New
  `prove_inherited_plans.py` proves fields, save, reopen and remove for Applications, IT
  infrastructure, Training and the Rollout empty action; all existing browser proofs and B6
  still pass.
- [x] **UX-REV-13 — DONE:** Enterprise map dedicated live canvas at `/map`, linked from the
  AppShell and all design-screen sidebars. Backend `app/transformation/map.py` derives
  nodes/edges from pack content and team state (estate, plan, shared backbone, locked
  blockers, material MWh flows, legacy manual links, unlock dependencies, KPI decision
  hub) with real quantities and no synthetic event counts. React canvas scales to fit,
  highlights selected nodes/neighbours, dims unrelated items, animates active/planned flow
  packets, provides flow lenses and pause/resume, and opens a right console drawer with
  costs, status, blocker, connected flows, feeds/depends, entities and action navigation;
  edge labels are collision-placed so they do not cover nodes. New `prove_enterprise_map.py`
  and backend `test_transformation_enterprise_map.py`; browser proof suite passes.
- [x] **UX-REV-12 — DONE:** cost clarity for capital vs recurring operating cost. Decision
  page headers carry the capital/operating cost policy; picker cards, wizard banners and
  edit modals label "Capital cost (paid over lead time)" and "Operating cost per round
  from go-live" with the actual go-live round; API options expose capex_note/opex_note/
  golive_round and budget exposes operating_note; Marketplace notes include both. New
  `prove_cost_clarity.py` verifies MDM ($250,000 over 2 rounds; $30,000/round from go-live,
  starting round 3). Follow-up layout: wizard/edit dialogs widened to 1220px, cost strips
  split into readable capital/operating lines, summary notes moved into a spaced panel and
  duplicated policy text removed from the bottom strip.
- [x] **MODEL-FIELDS-02 / UX-REV-11 — DONE (pack 0.7.0):** asset class separated from need
  domain. Every option now carries explicit `asset_class` (`infrastructure` = shared
  enterprise platforms/data/collaboration/knowledge; `application` = department operational
  tools, enterprise-scoped ERP, BI/OLAP, data mart and AI use cases). Applications and IT
  infrastructure catalogs filter by asset class; inherited Exchange email and SQL Server are
  infrastructure, Excel/Access and Sage 300 applications. Added `collab` (Collaboration and
  email suite), `knowledge` (Knowledge and content management) and `data_mart` (Department
  data mart, unlocks after warehouse/lake), with real capability effects and additive
  K20 turnover weights; absent new options leave golden/calibration parity and 81.7/49.6/24.8
  unchanged. Added real `model_training` command for training existing inherited/owned
  systems (target + share + program design; cost and K19 coverage in engine). Rollout now
  lists new systems planned this round only, with asset-class filters and no Add action.
  Training picker exposes new planned systems and existing inherited/owned targets; training
  View Existing lists both; saving a new target updates its buy training fields, saving an
  existing target writes `model_training`. New `prove_training_targets.py`; all browser
  proofs, responsive checks and B6 pass; backend tests cover asset classes, new options and
  existing-system training.
- [x] **UX-REV-10 — DONE:** wizard context and field ownership. Wizard steps after system
  selection show a persistent selected-system banner (code tile, name, category, sourcing,
  fit, upfront/per-round cost, lead time). Shared delivery fields are no longer duplicated
  on every screen: Applications and IT infrastructure edit only system, tier and add-ons;
  Rollout owns rollout approach, cut-over, licences and rollout assets (training coverage
  read-only); Training owns people trained and program design (rollout approach, cut-over
  and licences read-only). Inherited replacement forms follow the same split. Backend
  `model_buy` still carries all four delivery inputs because rollout, cut-over, training and
  licences each affect cost and performance scoring. New plans default to Basic training,
  Big bang, 80% trained and 100% licences until changed on their owning screen. Proofs
  updated and all browser proofs, responsive checks and B6 pass.
- [x] **UX-REV-09 — DONE:** the + Add / Create wizard on all four decision screens is now a
  focused modal dialog over the underlying landing/list: fixed overlay, 1040px dialog card,
  header title/step line and close control, scrollable body with step indicator, content and
  add-on/rollout tables, and sticky footer Close / Previous / Next / Save actions. The page
  behind stays in place and closing returns to it. Add-on sliders inside the wizard use the
  stable DOM-morph drag path. New `prove_wizard_modal.py` verifies the dialog role and fixed
  overlay, background page, real slider drag stability, Close behaviour, and 1024/720 fit;
  `prove_decision_screens.py` now drives every wizard through its dialog. All browser proofs,
  responsive checks and B6 pass.
- [x] **UX-REV-08 — DONE:** slider interaction and layout cleanup. Add-on controls are now a
  four-column table grid (Add-on / Level / What this level offers / Cost), with the same
  table for rollout assets and a three-column Setting / Level / Offer table for training;
  the cost summary is a compact strip. Range sliders use a larger thumb and fixed margins.
  The design-canvas runtime now morphs DOM nodes in place while a range is active/dragged,
  preserving the same input node, focus, modal position and scroll position instead of
  rebuilding the tree under the pointer. New `prove_slider_ux.py` performs a real mouse drag
  and track click and asserts node/focus continuity, no modal movement, unchanged scroll and
  live cost updates; all browser proofs, responsive checks and B6 still pass.
- [x] **UX-REV-07 — DONE (pack 0.6.0):** shared add-on review and slider UX. Applications and
  infrastructure now use the same four core add-ons (Integration and master data, Analytics
  and AI, Workflow automation, Security and monitoring) at 0–100 level sliders; Mobile and
  portal access is the single documented exception, hidden on platform/hardware options
  (need 1: servers, firewalls, cloud/on-premises/hybrid platforms) by the pack's
  `exclude_needs` and enforced in runtime validation and engine scoring. Every slider shows
  its current level band and what that level offers; cost and capability bonus scale linearly
  with level. The modal/wizard shows live add-on cost, component cost and whole-round plan
  estimate as sliders move; training hours/practice/coaching and all six rollout assets are
  sliders too. `prove_decision_screens.py` proves wizard/modal cost changes, persistence and
  the platform exclusion; `prove_inherited_plans.py` proves the same inside inherited popups;
  a read-only public probe verified sliders and costs on `https://mis-sim.camdani.com`.
- [x] **UX-REV-05 — DONE:** each decision page has a distinct 1040px enterprise modal using only
  real pack/database fields: Applications shows business fit (units, capability bars, catalog
  fit), commercials/timing and a delivery plan; IT infrastructure shows the current platform,
  infrastructure profile, commercials/capacity and deployment plan; Rollout shows rollout and
  cut-over with the pack's training/capital context, system context and a decision record;
  Training shows program scope, training plan (rollout + coverage only, with system cut-over
  and licences read-only) and workforce context. Modals have a header tile/eyebrow/status,
  metric strip, two-column body with decision-record sidebar, and footer actions. Add-wizard
  step labels and step 2 fields are page-specific. `prove_decision_screens.py` now asserts the
  distinct sections and that Training does not expose cut-over/licences editors.
- [x] **MODEL-FIELDS-01 — DONE (packs 0.5.0–0.6.0):** promoted the design/09
  S35/S36/S39/S40/S44 fields onto optional `model_buy` inputs, documented in design/14:
  `tier` + `addons` map (shared 0–100 add-on levels), training format/provider/hours/
  practice/coaching, and six rollout assets. 0.6.0 removed the old binary `features`/
  `modules` fields entirely: `CommandV1` accepts `addons` as up to 10 add-on keys with
  integer levels 0–100 and rejects retired fields; `simulation_sheet_v1` persists the map;
  payload allowlists and the transformation view (including `owned`) carry `addons`; the
  view exposes labels, costs, level bands and `exclude_needs` but never capability weights
  or effect multipliers. `model.py` charges `addon capex/opex × level/100` and adds
  `capability bonus × level/100` for applicable add-ons, plus tiers, training and rollout
  assets; `_known` refuses unknown add-ons and add-ons excluded for the option's need.
  Absent/zero add-ons reproduce the calibrated design/10 model exactly, so golden parity and
  the 10-round rehearsal scores are unchanged; chosen levels move cost and results.
  `calibrate.py` checks neutral parity, rich uplift and bounded extremes;
  `test_transformation_fields.py` (11 tests) covers command/pack validation, applicability,
  linear level effects, parity, training/rollout effects and the student view. The old
  6-round tables remain untouched.
- [x] **RIVAL-NAMES — DONE:** cohort seed, Section C setup scripts and the ten-round switch
  script assign the pack's fictional rival names; live Sections A/B/C now show Ampfield
  Energy and Cellmark Power, round 1 of 10, with `started_at` set.
- [x] **CALIB-01 — DONE:** pack-level calibration only (no UI controls):
  `app/transformation/calibrate.py` + `scripts/calibrate_transformation.py` report the
  authored settings and check design/10 targets on the real engine. All checks pass; the
  opening order uses the pack's K11 base instead of an engine literal.
- [x] **SWEEP-01 — DONE (disposable stack + production proof):** `make check` **959 passed,
  49 PostgreSQL tests skipped only because URLs absent**, all 13 guards green; those 49 pass
  on a disposable PostgreSQL container (**959 + 49 = 1008** with the full environment).
  Frontend lint/build pass. Browser proofs passed: `prove_company.py` (dual landing cards,
  View Existing lists, wide modals, sparse Scorecard, unit-grouped Performance, Industry,
  four-strategy Strategy), `prove_decision_screens.py` (add wizard and edit modal including
  add-on table layout, slider level bands, live add-on/component cost changes, platform
  add-on exclusion, persistence across reload, shared Marketplace sync, remove from plan),
  `prove_slider_ux.py` (real mouse drag and track click with stable node, focus, modal
  position, scroll and live cost), `prove_wizard_modal.py` (create wizard as a fixed
  overlay dialog with background page, wizard slider drag and close behaviour),
  `prove_dashboard.py`, `prove_strategy.py`, `prove_applications.py`, `prove_training.py`,
  `prove_rollout.py`, `prove_design_screens.py`, `prove_b1.py` (closed-round result, trend
  and industry results), `prove_inherited_plans.py` (actionable inherited/owned popups with
  add-on and training sliders, platform exclusion, save/reopen/remove) and the full ten-round
  `prove_b6.py` (81.7% / 49.6% / 24.8%; grades 0.8173 / 0.4958 / 0.2483). Responsive checks
  show zero horizontal overflow and modals fit 1440/1280/1024/720. `prove_company.py` and
  read-only rich-field, actionable-popup, add-on-slider, real-drag, wizard-modal and
  wizard-identity/field-ownership probes passed against `https://mis-sim.camdani.com`.
- [x] **OPS-04 — DEPLOYED (updated 2026-12-16):** branch pushed (`2759177`; status/docs
  commit `503007d` at audit), `deploy/deploy.sh` backed up the database and rebuilt
  API/frontend; `switch_section_to_ten_round_case.py --apply` registered pack 0.7.0 and moved
  Sections A/B/C from 0.6.0 while untouched. At the independent audit, `deploy.sh --check`
  reported local = production = public = `503007d` (code `2759177`); live Sections A/B/C on
  0.7.0, round 1, results 0 (one Section C planned Collaboration sheet preserved). Audit
  follow-up fixes are recorded in `docs/audit-response-2026-12-16.md`; code release
  `1e73147` deployed with local = production = public and API 200 in sync (final docs/status
  commit follows; run `deploy.sh --check` for current HEAD).
- [x] **OPS-05 — DONE (2026-12-20):** `M2-301`'s production password was rotated and
  stored only in the host credentials file (`~/.config/mis-sim/demo-passwords.tsv`, mode
  600); it no longer uses the development password. Instructor Setup now includes a
  password-reset action that sets any student's password to their student ID; a self-service
  student password change remains an optional follow-up. README/BATTLECARD and
  current guides were reconciled (DOC-02, 2026-12-16). QA-07 independently passed on
  2026-12-16; the 2026-12-16 QA-05 findings were re-tested and closed on `70ea3d1`. The
  0.8.0 independent audit at code `f042709` passed for new sections; its minor
  documentation finding `AUD-2026-12-19-002` is corrected in
  `docs/audit-response-080-2026-12-19.md`. QA-05 final acceptance remains open/human;
  cohort profiling (QA-08), AI and second-vertical work remain as below.

## Laudon curriculum alignment expansion — pack 0.8.0 implemented and live (A/B/C migrated post-audit; Showcase S added)

Captured 2026-12-16 from the user's curriculum review. Full specification:
[design/16-laudon-alignment-expansion.md](design/16-laudon-alignment-expansion.md).
**CURRIC-01 through CURRIC-09 are implemented on pack 0.8.0 (production registration digest
`2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`; code release
`f042709`); 0.7.0 remains the frozen calibration baseline.** C16-9 builder calibration,
proofs and switch plan are complete below; the independent audit of 0.8.0 passed for new
sections at `f042709` with `AUD-2026-12-19-002` corrected. After audit close the user
explicitly authorized making 0.8.0 live: Sections A/B/C were migrated to clean 0.8.0
round 1 and Showcase section S was added at round 6 on 2026-12-19 (see
[live report](docs/live-080-migration-and-showcase-2026-12-19.md)). QA-05 final acceptance
remains open.

- [x] **CURRIC-01 — DONE (2026-12-19):** 0.8.0 schema/neutrality gate and pack versioning.
  `quellis_transformation` 0.8.0 lives in `backend/packs/quellis_transformation_080`; 0.7.0
  stays byte-identical and registered sections resolve by `(pack_key, pack_version)`. No
  objectives reproduces 0.7.0 outputs exactly; registration CLI adds 0.8.0 without rebinding
  live sections.
- [x] **CURRIC-02 — DONE (2026-12-19):** Ch 1 IS Strategic Objectives — 4 selectable
  objectives (max 3), Survival baseline, derived Competitive Advantage, hard-gated
  specialized catalogue, bounded alignment, change window/cost/disruption/lock, Strategy
  selector, gate guidance in Applications/Infrastructure/Marketplace/Map, Dashboard/Debrief
  display. Evidence:
  [Laudon Ch 1 report](docs/laudon-ch1-objectives-2026-12-19.md);
  `test_transformation_objectives.py` (11 passed), `prove_objectives.py` (9 checks, clean
  diagnostics), existing 0.7.0 proofs passed. **Next queued slice:** CURRIC-03 (Ch 6).
- [x] **CURRIC-03 — DONE (2026-12-19):** Ch 6 compact governance policy, recurring
  deterministic data-quality audit, file-silo diagnostics, and NoSQL/Hadoop/data-mining
  options. `model_governance` (ownership, access, quality gate, retention, audit cadence),
  cost/effect/prerequisite tests, audit report persisted in team state and round records,
  Data hub governance/audit/file-silo UI, Marketplace/Infrastructure options and
  Dashboard/Debrief audit summaries. Evidence:
  [Laudon Ch 6 report](docs/laudon-ch6-governance-2026-12-19.md);
  `test_transformation_governance.py` (9 passed), `prove_governance.py` (10 checks, clean
  diagnostics), objectives and 0.7.0 proofs passed. Deployed in code release `4713375`;
  0.8.0 registry refreshed while unbound. **Next queued slice:** CURRIC-04 (Ch 9).
- [x] **CURRIC-04 — DONE (2026-12-19):** Ch 9 supporting Bullwhip Index and supply-chain
  signal-sharing decision (`model_supply_chain`), deterministic lagged forecast/supplier/
  safety-stock effects, SCM visibility dampening, operational vs analytical CRM derivation
  with data prerequisites and `customer_analytics`, no duplicate counting, Application card/
  chart, Dashboard/Enterprise-map/Debrief diagnostics and Marketplace role tags. Neutral
  0.8.0 parity and B6 calibration remain exact; effects activate only from explicit
  signal-sharing decisions. Evidence:
  [Laudon Ch 9 report](docs/laudon-ch9-bullwhip-crm-2026-12-19.md);
  `test_transformation_ch9.py` (11 passed), `prove_ch9.py` (13 checks, clean diagnostics),
  objectives and governance proofs plus 0.7.0 regressions passed. Deployed in code release
  `8f8e727`; 0.8.0 registry refreshed while unbound. **Next queued slice:** CURRIC-05
  (Ch 2 system roles + Power BI/Tableau).
- [x] **CURRIC-05 — DONE (2026-12-19):** Ch 2 TPS/MIS/DSS/ESS/KMS system roles authored on
  every option, deterministic DSS/ESS derivation from data + integration + analytics + AI
  decision feature / executive presentation + portal + security + support, bounded derived
  capabilities wired into KPI rules, Microsoft Power BI and Tableau options with
  `visual_analytics` effects, System-roles card, role chips/tooltips, Enterprise-map
  data→BI flows/diagnostics and Debrief. Neutral parity and B6 calibration remain exact.
  Evidence: [Laudon Ch 2 report](docs/laudon-ch2-system-roles-2026-12-19.md);
  `test_transformation_ch2.py` (8 passed), `prove_ch2.py` (9 checks, clean diagnostics),
  Ch 9/objectives/governance and 0.7.0 regressions passed. Deployed in code release
  `a416b85`; 0.8.0 registry refreshed while unbound. **Next queued slice:** CURRIC-06
  (Ch 2 personas/Inbox).
- [x] **CURRIC-06 — DONE (2026-12-19):** Ch 2 management levels, restored `/inbox` and
  grounded personas. Pack 0.8.0 persona roster carries `management_level`, unit/function,
  communication style and authored ground facts (0.7.0 digest preserved via conditional
  serialization); ten authored round requests cover operational/TPS, tactical/MIS-DSS and
  strategic/ESS; structured `model_request_response` commands drive one-time cost, bounded
  data-error correction and bounded KPI effects with non-scoring notes; grounded persona
  turn endpoint returns authored deterministic fallback when AI is off and optional
  non-scoring narration when enabled; Debrief shows responses by level. Evidence:
  [Laudon Ch 2 Inbox report](docs/laudon-ch2-inbox-personas-2026-12-19.md);
  `test_transformation_inbox.py` (8 passed), `test_transformation_inbox_api.py` (2 passed),
  `prove_inbox.py` (10 checks / 9 responsive, clean diagnostics), transformation suite
  100 passed; Ch 2, Ch 9, objectives, governance and 0.7.0 regressions passed. Deployed in
  code release `e24048d`; 0.8.0 registry refreshed while unbound to `7fedd074ad49…`.
  **Next queued slice:** CURRIC-07 (Ch 5 IT Powerhouse).
- [x] **CURRIC-07 — DONE (2026-12-19):** Ch 5 IT Powerhouse revival. Pack 0.8.0 program
  catalogue with eight authored PB-01..PB-08 programs; `model_program` sheet command with
  optional target (unit/go-live), max 2 per round, one per program per round, atomic
  validation/budget and one-off operating cost; Planned → Active → Expired lifecycle;
  cancelling planned programs before close; repeat diminishing effect 0.6^prior (floor
  0.25); bounded deterministic capture/adoption/innovation-alignment/lead/slip/turnover/
  visibility/governance-drift modifiers integrated into real engine channels; restored
  `/powerhouse` landing, filters, program modal, plan table/cancel and derived non-scoring
  calendar; Rollout modifier line and Debrief section. Evidence:
  [Laudon Ch 5 report](docs/laudon-ch5-it-powerhouse-2026-12-19.md);
  `test_transformation_programs.py` (11 passed), transformation suite 111 passed,
  `prove_powerhouse.py` (11 checks / 6 responsive, clean diagnostics), Ch 2/Inbox/Ch 9/
  objectives/governance and 0.7.0 regressions passed. Deployed in code release `350e5dc`;
  0.8.0 registry refreshed while unbound to `49cce1f6bc5b…`. **Next queued slice:**
  CURRIC-08 (Ch 5 IT Lab).
- [x] **CURRIC-08 — DONE (2026-12-19):** Ch 5 IT Lab revival. Pack 0.8.0 `edge_kit`
  hardware option and `lab` catalogue for LB-01 virtualization, LB-02 Edge box,
  LB-03 edge defect detection and LB-04 Quantum pilot; structured `model_lab` sheet command
  (`buy`/`configure`/`test`/`deploy` with typed `lab_config`), costed add-ons and per-job
  cloud charge; Pending → In lab → Tested → Deployed lifecycle where config changes clear
  Tested/Deployed and effects start the round after deploy; prerequisites wired to live
  platform/edge hardware, LB-02 deployed and the hard Innovation objective + cloud-job gate;
  deterministic last-quarter replay models (virtualization HA/sizing, Line 2 incident
  patterns, 10,000-cell vision confusion/speed model, Grover state-vector search with a
  seeded two-round 12% breakthrough pilot); bounded KPI effects with `lab_delta`
  attribution and late K3 cost-per-kWh saving; restored `/lab` live UI with module cards,
  prerequisites, typed config form, clear disabled reasons, replay results and no sample
  data; Enterprise map IT Lab diagnostics strip and Debrief section; `0.7.0` hidden and
  byte-identical. Evidence:
  [Laudon Ch 5 IT Lab report](docs/laudon-ch5-it-lab-2026-12-19.md);
  `test_transformation_lab.py` (8 passed), transformation suite 119 passed,
  `prove_lab.py` (10 checks / 6 responsive, clean diagnostics), 0.8 Ch2/Inbox/Ch9/
  objectives/governance/powerhouse and 0.7 company/decision-screen/map/96-check
  responsive/B6 rehearsal regressions passed; local gate 1037 passed / 49 skipped / all
  guards green. Deployed in code release `3b17169`; unbound 0.8.0 registry refreshed to
  `81cb89bea9e3…`; Sections A/B/C remain 0.7.0 round 1 results 0. **Next queued slice:**
  CURRIC-09 (Ch 4 ethics/social challenges).
- [~] **C16-9 — BUILDER COMPLETE; INDEPENDENT AUDIT PASSED FOR NEW SECTIONS (docs finding corrected); QA-05 AND SECTION SWITCH OPEN:** builder
  calibration/proof/release-readiness work completed. 0.7.0 and 0.8.0 neutral calibration
  harness both pass 21/21 and produce identical results; B6 remains exact 81.7% / 49.6% /
  24.8% (grades 0.8173 / 0.4958 / 0.2483), so no neutral constants were re-baselined.
  Added `test_transformation_080_calibration.py` (2 tests) with a deterministic active
  0.8.0 10-round scenario exercising objectives, governance/audits, supply-chain
  collaboration, Inbox, all 13 challenges, two Powerhouse programs and all four IT Lab
  modules (final score 0.3955799301; revenue $134.2388M; operating profit $1.4974M; spend
  $4.1098M; budgets non-negative). Added `prove_responsive_080.py` (56 route/viewport
  checks at 1440/1280/1024/720, zero overflow/clipping, design sidebar present) and
  `prove_bind_080.py` (instructor creates/binds 0.8.0/start 10 rounds; student sees
  Inbox/challenges, IT Lab, IT Powerhouse, map, Debrief and Decisions sidebar). Full gate
  with dedicated disposable PostgreSQL targets: **1095 passed, 0 skipped, 349 warnings,
  793.58s; all guards green**. 0.8 proofs, 0.7 B4/B6/company/decision/enterprise-map/96-check
  responsive proofs, lint/build and public production proofs passed. Pack-version switch
  plan and rollback are documented; **post-audit user authorization** then moved A/B/C to
  clean 0.8.0 round 1 and created Showcase S (see LIVE-080 above). **Independent audit
  (2026-12-19):** `findings/audit-080-2026-12-19/REPORT.md` in the audit worktree
  `/home/ubuntu/projects/mis-sim-audit-080-20261219` reports **Pass for pack 0.8.0 at code
  `f042709` for new sections** (full PostgreSQL gate 1095 passed / 0 skipped / 349 warnings,
  neutral parity/B6 exact, active scenario accepted as provisional opt-in, all screen/
  responsive/bind/B4/navigation proofs and production read-only checks passed); only
  documentation accuracy was Partial for `AUD-2026-12-19-002`, corrected in
  [audit response](docs/audit-response-080-2026-12-19.md). **Open external items:** QA-05
  final acceptance (the user authorized and completed the section migration/showcase
  post-audit); see
  [calibration review](docs/laudon-080-calibration-review-2026-12-19.md),
  [release readiness/switch plan](docs/laudon-080-release-readiness-and-switch-plan-2026-12-19.md)
  and the [independent audit handoff packet](handoffs/laudon-080-2026-12-19/README.md).
  Deployed in code release `f042709` with pre-deploy backup
  `mis_sim-20261219-212355-pre-f042709.dump`; public health/version/navigation/map proofs
  passed; post-audit user-authorized migration then moved A/B/C to 0.8.0 round 1 and added
  Showcase S (LIVE-080 above).
- [x] **CURRIC-09 — DONE (2026-12-19; deployment recorded below):** Ch 4 ethics and social
  challenge bank + deterministic engine. Pack 0.8.0 `challenges` block with 13 authored
  challenges across rounds 1–10 (one or two per round), all seven moral dimensions
  (information rights/privacy, property rights, system quality, quality of life,
  accountability/control, AI bias/surveillance, sustainability/e-waste), facts, Laudon
  source chunks, linked chapter tags and 2–4 response options per challenge; every response
  has authored tradeoff/effect text and only bounded real effects (one-off budget cost,
  planned-release delay, NPS/trust, adoption delta, data-error adjustments and bounded KPI
  deltas); validation requires both paid/delayed and cost-free alternatives per challenge;
  structured `model_challenge_response` sheet command with one-time answer, arrival,
  duplicate/choice/note validation and atomic refusal; notes are non-scoring narration;
  effects derived from recorded responses avoid double application; neutral scripts add no
  challenge rows/effects and reproduce 0.7.0 exact scores, while 0.7.0 rejects the new
  command and view; Dashboard **Open challenges** linked card, Inbox **Ethics & social
  challenges** cards with response tradeoffs/optional note/save/reload/answered state, and
  Debrief chapter/dimension-tagged outcomes. Evidence:
  [Laudon Ch 4 report](docs/laudon-ch4-challenges-2026-12-19.md);
  `test_transformation_challenges.py` (7 passed), transformation suite 126 passed,
  `prove_challenges.py` (10 checks / 6 responsive, clean diagnostics), all 0.8 and 0.7
  regressions and B6 rehearsal exact calibration unchanged; local gate 1044 passed / 49
  skipped / all guards green. Deployed in code release `4092bba`; unbound 0.8.0 registry
  refreshed to `2949fd8e36ca…`; Sections A/B/C remain 0.7.0 round 1 results 0. **Next:**
  C16-9 completed above (builder calibration/proofs/switch plan; independent audit passed
  for new sections with docs finding corrected).

## 2026-12-08 — platform review, fixes, redeploy and restyle

User resumed after a two-month gap. Findings: the live API container was built
2026-10-05 (migration 0011) while the frontend was the 2026-10-07 build; the live
database carried rehearsal residue and pack-digest mismatches (instance runs bound
to an older digest), which made Review/Dashboard fail and the UI crash to blank.

- [x] **OPS-03 — DONE:** live DB backed up (`~/backups/mis-sim/mis_sim-pre-rebuild-20261208.dump`),
  API rebuilt from this branch (migrations 0012–0013), fresh database seeded with
  `--cohort --users`, both sections started through the instructor UI
  (Team 1 Cost Leadership, Team 2 Differentiation). Old frontend kept at
  `/var/www/mis-sim.bak-20261208` on the relay.
- [x] **BUG — DONE:** blank pages. API error details (objects/arrays) were rendered as
  React children; now `src/api/errors.js` maps every failure to plain English, pages
  show a retryable in-shell message, and an ErrorBoundary prevents blank screens.
- [x] **PERF (READY-004 / PERF-01) — DONE:** `RuntimePackV1` deep-copied the pack on every
  attribute access (≈95% of read time). A per-operation/per-request shared detached
  view (`pack_view_scope`, `PackViewScopeMiddleware`) keeps the immutability contract;
  `/review` 4.8 s → 0.11 s, `/platform` 0.32 s → 0.014 s. Frontend caches shared
  context across pages and fetches in parallel; instructor/dev pages lazy-loaded
  (main bundle 1.1 MB → 0.62 MB).
- [x] **UX — DONE:** Atlassian restyle ported from aide-platform (Inter, navy/blue tokens),
  duplicate "Review & Budget" nav entry removed, missing table headers fixed, raw
  keys humanised, internal milestone labels removed, dev pages hidden in production.
- [ ] **UX-03 — OPEN (user step d):** overall flow and navigation review. Noted so far:
  duplicate "New Host Platform" buttons; dashboard "Implemented" lines list raw
  per-deployment numbers; review shows baseline wages/maintenance as this round's
  run-rate effect, so "was $0" in round 1 (consistent with the pack contract, but
  confusing); instructors see student navigation with no simulation behind it.

- [x] **SWAP-01 — DONE (2026-12-10):** Quellis replaces Riverside as the live case
  (user D1). Plan: `design/13-quellis-swap-plan.md`, phases Q0–Q6. Q0 (PACK-02 code
  generalisation) DONE 2026-12-09; Q1–Q2 (pack `quellis_energy` generated by
  `backend/scripts/build_quellis_pack.py`, 0 errors / 0 warnings, 12 port tests) DONE 2026-12-09.
  Q3 (messages fit senders, 3 events from the order-to-cash walk, scripted plans respond) DONE
  2026-12-09. Q4 DONE 2026-12-09: the live demo runs Quellis (both sections; switch script,
  release 1131f98; design/13 §3d). Q5 DONE 2026-12-09: pack 0.1.1 (nine units from design/10
  and the walks), competent/median/negligent rehearsal, debrief explanations readable
  (design/13 §3e). Calibration DONE 2026-12-09: pack 0.2.0 (money x6, $15M a round, business
  margin as the financial perspective, graded firm score; design/13 §3f). Q6 DONE 2026-12-10: the two process walks live in the pack under learning/ and the Research page reads them from the API (design/13 §3g). The pack digest is unchanged.
  HR DONE 2026-12-10: pack 0.3.0 adds the 12-person HR unit and Workday HCM (SW-132) /
  SAP SuccessFactors (SW-133) for firm infrastructure, which now also needs employee records
  (release b4f60f5, live instances switched; design/13 §3h).
  Individual hands-on work is not scored for now (user D2).
- [ ] **PORT-01 — IN PROGRESS (2026-12-10):** move the prototype pages into the live app per
  `design/12-prototype-port-plan.md`. D1 and D2 are decided (see SWAP-01): Quellis is the live
  case, and individual hands-on work is not scored. Wave 1 so far: process walks are done
  (Q6); vendor demos D1–D3 play on Applications from the pack (`learning/vendor-demos.json`,
  2026-12-10); the TR-01 sample lesson plays at /lesson from `learning/lesson.json`
  (2026-12-10). The data-hub explanations play at /data from `learning/data-hub.json`
  (2026-12-10). They do not score. Plan-to-produce and issue-to-resolve play on Research
  with the two walks already there (2026-12-10). The problems a student spots stay on that
  student. The training calendar, the query console, and the supplier clean-up are not ported.
  Unit briefs (all nine units, first section of Research) DONE 2026-12-10.
  Marketplace, wizard, and scored fit-gap stay kind B until the engine phases.

- [ ] **P2-ENGINE — IN PROGRESS (2026-12-11):** port the design/10 transformation model into the
  engine, 10 rounds (user decisions 2026-12-10). Contract and slices:
  `design/14-p2-transformation-contract.md`. S1 model core DONE 2026-12-10. S2 decisions and
  state LOCAL PASS 2026-12-11: sheet commands `model_buy`, `model_data`, and `model_hire`;
  state in `transformation_round_v1` (alembic `20261210_0016`); content inside the digest of
  the opt-in pack `quellis_transformation` (10 rounds). Live `quellis_energy` and
  `quellis_isolation_fixture` no longer carry `transformation.yaml`, so their digest is
  unchanged. S3 section market step LOCAL PASS 2026-12-11: one shared round after every team
  is locked; a 3-team game equals `run_scripts`; a 10-team round equals `run_round` and the
  ten advances finish within 30s. S4 why and firm score LOCAL PASS 2026-12-11. The four perspectives count one quarter each. On the six-team mix the mean firm scores are competent 0.626, median 0.400, negligent 0.287. K4 is reported and left out of the index because it has no scale. Revenue, margin and cost are capped at their opening level. S5 decision screens LOCAL PASS 2026-12-11. The model pack uses one marketplace for option choice, rollout, data audit, cleansing, governance, and hiring, and a model debrief. Names and figures come from the pack and the same rules as the round. A disposable browser proof kept the live pack on its old pages, saved a plan, refused an over-budget plan without storing it, and showed the debrief after advance with no raw keys. The order from here is design/15-screen-and-launch-sequence.md. Next step there is A1 Research. Not deployed. Not the live case.

## Readiness target — clarified by the user, 2026-10-07

Launch/production-ready means the platform is usable and technically ready to bring in live
participants afterward. Verify the intended workflows ourselves using seeded demo instructor
and student accounts, real persisted data, and complete browser walkthroughs. Include both
competent and negligent decision paths, scoring/debrief evidence, authorization/isolation,
operational checks and representative simulated cohort load. Demo accounts must exercise the
normal application flows; a seed script must not hide a missing instructor start/onboarding flow.
Recruiting participants, scheduling an observed teaching pilot and obtaining live human
pedagogical acceptance are POST-READINESS activities, not blockers for this target. Keep those
activities visible separately without claiming they have been performed. This clarification
changes acceptance timing, not the remaining product feature scope. Implementation resumed at the user’s request.

Status vocabulary: OPEN, IN PROGRESS, LOCAL PASS, ACCEPTED, EXTERNAL DEPENDENCY.
A local pass is not independent audit or production acceptance.

## P0 — restore a verified working baseline

- [x] **DOC-01:** Reconcile README and battlecard, create this queue with current evidence.
- [x] **QA-01 — LOCAL PASS:** Seven frontend lint errors fixed; lint/build pass.
- [x] **QA-02 — LOCAL PASS:** final instructor-start `make check`: 885 passed, no skips, all guards green,
  including all four dedicated PostgreSQL targets. Previous host-lifecycle gate:834 passed. Frontend lint/build
  and independent browser closing checks pass; see the dated report.
- [x] **QA-03 — CLOSED (2026-12-25):** 15 focused backend/API tests (authored rollout
  metadata costs/specific asset assignment, scoped reads, uninitialized/locked refusals,
  platform/component/review surfaces, host-scope CRUD), 7 auth/cross-instance guards, the
  updated controls browser proof (5 checks: revision sharing, strategy/ownership retention,
  People/Security retention, save/reload) and the host-platform browser proof (creation,
  member response, read-only rollout detail, cross-instance 403, locked 409, 720px) all
  passed. Fixed the stale policy label in `frontend/tests/controls-proof.mjs`. Evidence:
  `findings/qa-03-closure-2026-12-25/`.
- [x] **QA-04 — LOCAL PASS (technical smoke; full competent/negligent seeded rehearsal still open):** Fresh seeded student/instructor browser rehearsal at 1440, 1280,
  1024 and 720 widths; login, all current routes, decisions, review/lock, six advances and
  persisted debrief; zero browser errors; screenshots and exact commands recorded.
- [ ] **QA-05 — FINAL ACCEPTANCE OPEN (HUMAN/USER); 2026-12-16 FINDINGS AND 0.8.0 AUDIT PASSED FOR NEW SECTIONS:**
  Independent auditor report:
  `192.168.50.220:/home/ubuntu/projects/mis-sim-audit-20261216/findings/audit-2026-12-16/REPORT.md`
  (audited candidate `503007d`, code `2759177`). Auditor reproduced the full gate:
  **1018 passed, 0 skipped, 344 warnings, 13 guards green**, frontend lint/build green;
  QA-07 passed; REHEARSAL-01 passed. Re-audit report:
  `192.168.50.220:/home/ubuntu/projects/mis-sim-audit-20261219/findings/reaudit-2026-12-19/REPORT.md`
  on candidate `70ea3d1` (code `1e73147`): **AUD-2026-12-16-001..005 all closed**;
  proofs/lint/build exited 0; rehearsal unchanged. The sole new report note
  (`AUD-2026-12-19-001`, a stale version stamp in the release-gate doc) is fixed in the
  follow-up; see [audit response](docs/audit-response-2026-12-16.md). The 0.8.0 independent
  audit at code `f042709` passed for new sections; `AUD-2026-12-19-001` was closed and
  `AUD-2026-12-19-002` was closed on `dff1862` (re-check appended to
  `192.168.50.220:/home/ubuntu/projects/mis-sim-audit-080-20261219/findings/audit-080-2026-12-19/REPORT.md`;
  see [0.8.0 audit response](docs/audit-response-080-2026-12-19.md)). **QA-05 final
  acceptance remains with the independent reviewer/user and is not self-awarded.**
  **2026-12-25 update:** the 0.9.0 independent audit at `010e957` is **PASS** (no findings
  open), QA-03 is closed and the 0.9 rival/seeded demo tooling is verified; QA-05 is
  deliberately the final human gate after AI/PACK launch requirements, the seeded rerun and
  the PILOT-03 walkthrough are complete. See [launch-readiness status](docs/launch-readiness-2026-12-25.md).

- [x] **QA-06 — SCOPE/LIFECYCLE/START ACCEPTED:** Host scope, activation/reset and instructor start
  are closed (READY-001–003). Next repair the SQLite archive gap (QA-07), then profile slow
  repair-inclusive requests (QA-08 / READY-004). These precede P2 feature work. Proposed contract:
  [host scope contract](handoffs/readiness-2026-10-06/host-scope-contract.md), independently
  [accepted for dispatch](handoffs/readiness-2026-10-06/contract-independent-review.md).
  Scope migration 0012 and scoped APIs pass both independent audits and the 816-test full gate.
  [Scope evidence](docs/host-scope-2026-10-06.md). Lifecycle/start remain separate contracts;
  [lifecycle contract](handoffs/readiness-2026-10-06/host-lifecycle-contract.md) passed independent
  dispatch review. Activation/reset passed both independent audits and the final 834-test
  gate with no skips and all guards green; [lifecycle evidence](docs/host-lifecycle-2026-10-06.md).
  The [instructor-start contract](handoffs/readiness-2026-10-06/instructor-start-contract.md)
  passed independent dispatch review; implementation and independent backend/browser/concurrency audits now pass. The final full gate passed 885 tests with no skips and all guards green; see [start evidence](docs/instructor-start-2026-10-07.md). It protects
  in-flight writes across restart. New requests from stale tabs still need separately owned
  client generation tokens (READY-START-CLIENT).

- [x] **QA-07 — INDEPENDENT PASS (2026-12-16):** Independent audit report
  (`192.168.50.220:/home/ubuntu/projects/mis-sim-audit-20261216/findings/audit-2026-12-16/REPORT.md`)
  confirms: pre-repair SQLite rejects archived; populated upgrade, the real archive route,
  and downgrade keep the row archived; PostgreSQL already has the five-value check at 0014;
  archive tests **7 passed**. Implementation: revision `20261210_0015` widens only
  `ck_simulation_instance_status`; downgrade is a no-op.

- [x] **QA-08 — DONE (2026-12-20):** `backend/scripts/profile_cohort_load.py` profiled
  repair-inclusive reads, lightweight budget reads and all-team round transitions on
  disposable PostgreSQL copies for six-team/36-student and ten-team/60-student sections
  over five rounds. Six-team round transitions 1.30–3.45 s; ten-team 2.14–5.68 s; budget
  reads sub-second. 60 simultaneous full reads after five rounds have multi-second tail
  latency (p95 7.89 s at ten teams; 4.79 s at six teams) because full reads are CPU-heavy
  in one Python process; round-1 p95 is 1.2–1.5 s. Persisted round-5 results matched the
  pure engine exactly in both runs. See
  [QA-08 report](docs/qa-08-cohort-load-profile-2026-12-19.md). No functional/calibration
  blocker for the small-class pilot; large-class concurrency optimization remains optional.

Current evidence: [instructor start](docs/instructor-start-2026-10-07.md) and
[prior readiness work](docs/readiness-2026-10-06.md).

Initial October 6 evidence (superseded by that report): `npm run build` passes (1,096.16 kB JS / 336.94 kB gzip);
`npm run lint` reports seven errors (unused imports/helpers, unescaped quotes, missing
prop validation). Initial full gate subsequently passed 790 tests, one skipped; explicit PostgreSQL
concurrency passed separately. Full corrected gate passed 795 tests with no skips and all guards green. Seventeen browser checks
passed with six persisted rounds and zero diagnostics. Host and five controls browser checks
also passed, including restored People/Security tabs and draft preservation across saves.

## P1 — seeded rehearsal and operational readiness

- [x] **PILOT-01 — PREPARED:** [Student guide](docs/student-guide.md) matched to current navigation. Use seeded accounts for the readiness walkthrough; live acceptance is post-readiness.
- [x] **PILOT-02 — PREPARED:** [Instructor rehearsal and acceptance form](docs/pilot-rehearsal.md);
  include competent and negligent paths and clear expected causal evidence.
- [x] **OPS-01 — LOCAL PASS:** [Reproduction runbook](docs/readiness-runbook.md), guarded round-one seed, real migration and restore proof;
  verify against a disposable database and capture the actual migration inventory.
- [~] **OPS-02 — LAUNCH PLUMBING IN PLACE; ALERT DESTINATION CONFIG OPEN (updated 2026-12-25):**
  Production runs at https://mis-sim.camdani.com (API via docker compose on the build host,
  frontend on the relay; CLAUDE.md "Deployment"). In place: domain, TLS (Let's Encrypt on the
  relay, renewal dry run passed 2026-12-10), deployed-version verification
  (`deploy/deploy.sh --check`), DB backup before every backend release, restore rehearsal
  (`mis_sim-20261210-105846-pre-b334ad7.dump` restored to disposable PostgreSQL; revision
  20261210_0015), Alibaba budget alert (user), demo passwords rotated (docs/demo-accounts.md),
  and `deploy/healthcheck.sh` every 5 minutes (public `/api/health`, local API on 8211,
  `mis-sim-api-1` and `mis-sim-db-1` health; log `~/logs/mis-sim-health.log`, syslog tag
  `mis-sim-health`). **2026-12-25 additions:** healthcheck now delivers failure/recovery
  alerts via webhook and/or SMTP email (`deploy/send_alert.py`, `deploy/alert.env.example`)
  with 6h failure re-alert de-duplication; it auto-restarts unhealthy mis-sim containers
  once and rechecks; `docker-compose.yml` declares `restart: unless-stopped` and the running
  api/db containers were updated with `docker update --restart unless-stopped`. Verified:
  webhook failure/dedupe/recovery and auto-restart branches tested locally. **Still required
  before launch:** configure the actual alert destination/credentials in
  `~/.config/mis-sim/alert.env` and run a delivery drill.
- [x] **REHEARSAL-01 — LOCAL PASS (2026-12-16):** Complete seeded ten-round
  instructor/student rehearsal on a disposable SQLite database through normal UI flows:
  Section R created/bound/enrolled/started, pause/resume, lock/reopen, all 10 rounds for
  competent/median/negligent teams, normal-navigation Debrief, monitoring, grading/
  override/export, clone/reset/archive. Persisted firm scores **81.7% / 49.6% / 24.8%**,
  grades **0.8173 / 0.4958 / 0.2483**; 10 lifecycle/operations checks, 14 responsive
  measurements (all zero overflow), 0 unexpected page/console/HTTP diagnostics; Section R
  archived with 10 transformation round rows, clone S reset to 0 rounds; Sections A/B/C
  untouched by the rehearsal. Evidence:
  [rehearsal report](docs/rehearsal-2026-12-16.md),
  [results JSON](screenshots/rehearsal-2026-12-16/rehearsal-results.json) and screenshots.
  This is seeded technical evidence, not the observed human pilot. **Independent audit
  (2026-12-16): Pass** — Section R archived at round 10 with 0.8173/0.4958/0.2483,
  Section S setup round 0, override NULL; the rehearsal's only HTTP 409s were
  `POST /api/auth/login`. The audit's `AUD-2026-12-16-005` script diagnostic-filter note
  was fixed in the follow-up (`prove_b6.py` now reconciles expected login 409 counts).
  **Re-audit (2026-12-19): passed** — expected login 409s 3, console 409s 3, unmatched 0,
  all other diagnostics empty; proofs/lint/build green.

## P2 — complete M5 teaching and onboarding

- [x] **AI-01 — IMPLEMENTED AND BUILDER-VERIFIED (2026-12-25):** scoped persona roster and
  grounded turns are wired into the student `/coach` interviews surface and Inbox; authored
  disabled-provider fallback and read-only proofs pass. See the 2026-12-25 section above and
  `docs/ai-01-04-launch-acceptance-2026-12-25.md`.
- [x] **AI-02 — IMPLEMENTED AND BUILDER-VERIFIED (2026-12-25):** chapter-filtered
  `mis_textbook` textbook coach (`POST /api/instances/{id}/coach`) uses Qdrant + LiteLLM
  `embed` filtered by `Course.active_chapters`; advisor prompts refused; no plan
  recommendations; read-only.
- [x] **AI-03 — IMPLEMENTED AND BUILDER-VERIFIED (2026-12-25):** grounded debrief narration
  (`GET /api/instances/{id}/debrief/narration`) from the latest immutable
  `TransformationRoundV1` with causal evidence, chapter links, safe fallback and
  grounding/policy checks.
- [x] **AI-04 — BUILDER ACCEPTANCE REFRESHED (2026-12-25):** 59 deterministic AI tests,
  20-response grounding audit, 15 adversarial probes, live local LiteLLM/Qdrant probe and
  7-check browser proof pass; disabled-by-default retained. Independent acceptance remains a
  final human gate (not self-awarded).
- [x] **ROSTER-01 — DONE (2026-12-10, 0c99c45):** Roster CSV import on Instructor setup
  (`student_id,name,email[,team]`): preview with row-level errors saves nothing; apply re-checks
  and creates accounts, named teams, enrollments and team moves in one transaction through the
  setup services; section owner or admin, setup only; re-applying is a no-op. Initial passwords
  are returned once as a CSV download and stored hashed. Tests `test_roster_import.py`; browser
  `frontend/tests/roster-import-proof.mjs` (8 checks). **Decision 2026-12-25:** no student
  self-service password change; instructor password reset to student ID remains the process.

## P3 — M6 content portability

- [x] **PACK-01 — DECIDED (2026-12-25):** user selected **light manufacturing**; authored as
  Northgate Home Appliances (`northgate_appliances@0.9.0`, digest `8975b604…`). See
  `docs/light-manufacturing-pack-2026-12-25.md`.
- [x] **PACK-02 — DONE (2026-12-09):** Done as SWAP-01 Q0 (code generalisation); Quellis runs
  on it (design/13 §3a).
- [x] **PACK-03 — IMPLEMENTED AND BUILDER-VERIFIED (2026-12-25):** authored the light-
  manufacturing vertical and ran six rounds with deterministic replay, causal/bridge,
  calibration (41/41), persisted runtime, digest and isolation checks; no case-specific
  engine branches. `backend/scripts/register_northgate.py` is dry-run default; not
  registered/bound in production.
- [x] **PACK-04 — BUILDER CONTENT/CALIBRATION REVIEW (2026-12-25):** 0 forbidden carryover
  terms in student-facing content, causal diagnostics exercised, calibration matches the
  audited numeric baseline; independent content review remains a final human gate (not
  self-awarded). Retain the authored estimate/calibration inventory; live participant
  pedagogical validation follows readiness.

## P4 — presentation and performance

- [x] **UX-01 — DONE (2026-12-10, f92e4ef):** Firm score and operating margin by round,
  scorecard sparklines, adoption by unit, from each round's recorded result (dashboard API
  `history`). No market-share metrics.
- [x] **UX-02 — INDEPENDENT RE-TEST PASS (2026-12-19):**
  Independent re-audit closed `AUD-2026-12-16-001` (4 material labels, 0 node intersections
  at 1440/1024/720) and `AUD-2026-12-16-002` (0 header/cell overlaps, Edit visible).
  The 96-check responsive proof recorded zero overflow, clipping, map/header/cell overlaps;
  fixes were strict collision placement and sticky-left Team carrying Edit. Earlier local pass: remaining responsive/visual comparison against
  the supplied reference screenshots and the Atlassian-style Inter/navy system completed.
  `prove_responsive_visual.py` passed **96** route/viewport checks across transformation
  design screens, legacy React student routes and instructor workspaces at
  1440/1280/1024/720: zero horizontal overflow, zero offscreen controls outside intentional
  scrollable table wraps, zero clipped labels, Inter/navy body styling, zero external font
  requests and zero page errors. Fixed map 720px overflow, compact map labels/statuses,
  edge-label collisions, grading Edit action accessibility and added Debrief to design
  navigation. The later audit follow-up replaced the sticky-right Action with a sticky-left
  Team + Edit column and made map label placement strict. Evidence:
  [responsive/visual report](docs/responsive-visual-2026-12-16.md),
  [results JSON](screenshots/responsive-2026-12-16/responsive-results.json) and selected
  screenshots.
- [x] **PERF-01 — DONE (2026-12-10, 19e88e2):** Student pages load on demand, vendor chunk,
  Ant Design only with Rollout. First visit 261 -> 165 KB compressed (measured on production);
  six-round readiness proof passed on the production build with zero errors.
- [x] **DOC-02 — COMPLETE (2026-12-19):**
  Re-audit closed `AUD-2026-12-16-003` (96 checks in all three docs) and
  `AUD-2026-12-16-004` (audited `503007d`/code `2759177` distinguished from audit-fix code
  `1e73147`). The final report-only note `AUD-2026-12-19-001` (release-gate doc said
  published `version.json` was still `1e73147`) is corrected to reference
  `deploy/deploy.sh --check` / `/version.json` for the current status stamp; no product or
  spec behavior changed. See [audit response](docs/audit-response-2026-12-16.md). Earlier reconciliation:
  `README.md`, `BATTLECARD.md`, `docs/student-guide.md`, `docs/pilot-rehearsal.md`,
  `docs/readiness-runbook.md`, `docs/demo-accounts.md`, all `docs/frontend-*.md` current-
  state notes plus new `docs/frontend-enterprise-map.md`, `docs/mockup-review.md` historical
  banner, `design/08-implementation-north-star.md` and `design/06-plan-index.md` current
  status pointers, and `CLAUDE.md` current build-state block. Historical audits/handoffs
  preserved as history; see [doc reconciliation](docs/doc-reconciliation-2026-12-16.md).

## Human walkthrough and final acceptance gates — deliberately last

Do not start these until the launch requirements above are resolved and the seeded 0.9 demo
runs are clean. Formal human acceptance is the final gate, not an early filter.

- [ ] **SEEDED 0.9 DEMO RERUN — AFTER AI/PACK:** replay seeded demo sections through rounds
  5–6 and a full 10-round automated check after the remaining launch features land. The
  2026-12-25 runs passed on disposable SQLite/PostgreSQL and are recorded in the top section
  and `findings/qa-03-closure-2026-12-25/`.
- [~] **PILOT-03 — HUMAN WALKTHROUGH (AFTER SEEDED RUNS):** user + assistant
  decision-by-decision play and usability feedback. Production **Section E (0.9.0 Latest)**
  is active round 1 of 10 for this; the generalized
  `backend/scripts/advance_pilot_round.py --section E --student M2-301 --apply` drives the
  five calibrated AI rivals while leaving the human sheet untouched (verified through five
  rounds on a disposable copy of Section E on 2026-12-25). The older Section C 0.8.0 pilot
  remains archived.
- [ ] **QA-05 FINAL ACCEPTANCE — LAST HUMAN GATE (OPEN):** user/reviewer final acceptance of
  the platform; not self-awarded. Model/constants/calibration acceptance on 2026-12-25 is
  separate.
- [ ] **OBSERVED HUMAN PILOT — LAST (OPEN):** recruit real participants/class, run the
  competent/negligent path, complete the acceptance form, fix/retest issues and record
  pedagogical acceptance.
- [ ] **FORMAL SIGN-OFF ON POST-AUDIT PRODUCTION CHANGES — PARKED:** user will address after
  all other launch items are resolved.

## Evidence and continuation rules

Use `BATTLECARD.md` for a quick orientation. Consult current source and later audit entries
before interpreting old open findings. `README.md`'s former 11/47 count is obsolete.

For each task record changed paths, exact verification commands/results, remaining limits
and the next action here or in a linked readiness report. Never overwrite original audit
history or represent a backend endpoint as a completed browser workflow.
