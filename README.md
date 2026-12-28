# MIS Simulation

A round-based business simulation for an undergraduate **Management Information Systems**
course (Laudon & Laudon; ~8 chapters, emphasis on Ch 1–3, 5, 6, 12).

Student teams inherit Quellis Energy Systems' existing IT estate, choose a competitive
strategy and plan that estate across **ten rounds** — deciding where to invest, what to
train, how to roll out and adopt technology, and how to respond to operational and data
problems. The current live engine is the ten-round transformation pack
**`quellis_transformation` 0.9.0**. Technology creates business value only when people can
use it and management makes coherent decisions:

```
Realised Value  =  Technology Capability  ×  Organisational Readiness  ×  Management Quality
```

**Last reconciled: 2026-12-27.** Start with [BATTLECARD.md](BATTLECARD.md) for current
status and [TODO.md](TODO.md) for the ordered open queue. Historical audit records and
older handoffs remain in the repository as history.

## Current status

- **Live production:** <https://mis-sim.camdani.com>. FastAPI + PostgreSQL API via Docker
  Compose on the build host; React + Vite production build served from the relay. Releases
  use `deploy/deploy.sh` (database backup before backend rebuild) and are verified with
  `deploy/deploy.sh --check`.
- **Live case:** Quellis Energy Systems, `quellis_transformation` **0.9.0**, 10 rounds.
  The launch-readiness branch was deployed on 2026-12-25 at code release **`674f7ad`**
  (replacing audited `010e957`); the post-deploy docs/evidence commit is kept in sync.
  Production Sections A/B remain
  active on 0.8.0 at clean round 1; C and Showcase S remain archived on 0.8.0; old
  **Section D** (0.9.0, unplayed) was archived with its record preserved; **Section E
  (0.9.0 Latest)** is active at round 1 of 10 as the fresh demo/observation section with
  six opening-company teams and `M2-301` on Ampfield Energy. `0.7.0` remains the frozen
  calibration baseline; 0.8.0 remains byte-frozen.
- **Competitive 0.9.0 (released):** `quellis_transformation@0.9.0` (content digest
  `ae8ba6c4f7e0…`, `transformation.yaml` sha256 `eaa262e7…`) implements the deterministic
  competitive causal model: closed customer/supplier/internal pools, deterministic policy
  agents, derived double-entry statements, genuine opening baseline, differentiated
  company/incumbent profiles and the `CompetitionCockpit`. The independent audit of
  `010e957` was **PASS** (finding `AUD-CW-2026-12-22-005` closed; no findings open). The
  user accepted the 0.9 model semantics, plant constants (`conversion_fixed = 1.4`,
  `unit_run_base = 2.9`) and 41/41 calibration outcomes on 2026-12-25 and authorized the
  release and Section D disposition (Option C). See the
  [release record](docs/competitive-0.9.0-release-record-2026-12-25.md) and
  [launch-readiness status](docs/launch-readiness-2026-12-25.md).
- **Dashboard/Reports and navigation refinement (2026-12-27, deployed `5c1811f`):** **Builder-verified.** Dashboard restructured into **Overview | Industry | Stakeholders | Reports**; **Balanced Scorecard** and **Industry Overview** renames; cleaned firm-only Industry Board; six per-firm stakeholder trends; Reports with unit KPIs current vs target, opening-snapshot score/share/profit/statements/adoption/suppliers and narration; one-time first-login Orientation; student **Debrief** nav removed with `/debrief` redirecting to Reports; Inbox reframed without a nav badge (later replaced by **Ethics & challenges** in `dd4cf9e`); Research Unit profiles replaced by **Case briefs** (renamed **Business Units > Department briefs** in `a51b889`); Data Hub moved under **Decisions** as **Data quality & governance** with Data quality and Governance tabs, entity dependency hints and legacy query/clean console removed. Full backend gate green (1154 passed, 49 skipped; all guards green), `prove_cockpit_090.py` passed 14 functional + 30 responsive/tab checks, lint/build passed; 0.9.0 pack digest unchanged. SQL/transactional data lab deferred until real row-level data exists. See [summary](findings/dashboard-reports-refinement-2026-12-27/SUMMARY.md).
- **0.9 Inbox cleanup — Ethics & challenges (2026-12-27, deployed `dd4cf9e`):** **Builder-verified.** All 10 authored management-level Inbox request messages are hidden from the 0.9.0 student view at the application layer (no pack edit; `quellis_transformation@0.9.0` digest unchanged). The 13 ethics/social challenges remain and the navigation/page is **Ethics & challenges** in 0.9.0; 0.8.0 sections retain the original Inbox requests and label. Orientation no longer mentions Stakeholder signals. Backend targeted tests passed 26, `prove_cockpit_090.py` passed 14 functional + 30 responsive/tab checks, lint/build passed. See [summary](findings/ethics-challenges-2026-12-27/SUMMARY.md).
- **UI headers, Business Units and Ethics layout (2026-12-27, deployed `a51b889`):** **Builder-verified.** Ethics & challenges now uses a compact standard header and a 1080 px two-pane card (Scenario + Facts | Your response + choices); Dashboard, Strategy and Enterprise map share the standard `.dc.html` topbar and blue-icon page header, with the old Competition cockpit and Enterprise Nervous System headers removed; Research moved below Marketplace as **Business Units** with **Business Unit Profiles** and **Department briefs** copy. Proof: 15 functional + 32 responsive/tab checks, lint/build; production `a51b889`, HTML served with no-store/no-cache headers. See [summary](findings/ui-headers-business-units-ethics-2026-12-27/SUMMARY.md).
- **AI coach nav stability + Stakeholder interview roster (2026-12-27, deployed `956de03`):** **Builder-verified.** Embedded design-screen sidebars now carry the same **AI coach & interviews** link as React pages (no more appear/disappear when moving between pages); the 0.9 hidden-requests Inbox payload keeps the 8 authored stakeholder personas for future use; deterministic persona replies no longer mention Inbox requests when hidden. Follow-up `5d67f2f` then removed Stakeholder interviews from the 0.9 student view (0.8 retains it). Backend targeted 43 passed; proof 16 functional + 34 responsive/tab checks; lint/build; production `956de03`. See [summary](findings/coach-nav-roster-2026-12-27/SUMMARY.md).
- **0.9 AI coach only (2026-12-27, deployed `5d67f2f`):** **Builder-verified.** Stakeholder interviews removed from the 0.9 student view per instructor decision; 0.9 shows **AI coach** with **Textbook coach** only. 0.8 sections keep their Inbox-era **AI coach & interviews** experience; backend persona roster/endpoint remains for future firm-specific signals. Proof 16 functional + 34 responsive/tab checks; lint/build; production `5d67f2f`. See [summary](findings/ai-coach-09-only-2026-12-27/SUMMARY.md).
- **Sidebar reorder (2026-12-27, deployed `9c7cd2e`):** **Builder-verified.** Decisions submenu order is now Strategy, IT infrastructure, Applications, Data quality & governance, Training, Rollout, IT Powerhouse, IT Lab; Ethics & challenges sits immediately above Marketplace; embedded and React sidebars match. Proof 16 functional + 34 responsive/tab checks; lint/build; production `9c7cd2e`. See [summary](findings/sidebar-order-2026-12-27/SUMMARY.md).
- **Dashboard gauge pointer fix (2026-12-27, deployed `e10865a`):** **Builder-verified.** Firm index gauge value now sits below the SVG instead of overlaying the needle hub, so the pointer centre is fully visible; proof adds hub/value clearance geometry check. Proof 16 functional + 34 responsive/tab checks; lint/build; production `e10865a`. See [summary](findings/gauge-pointer-2026-12-27/SUMMARY.md).
- **Add/upgrade add-ons-only rail & modal (2026-12-28, deployed `7c08ca1`):** **Builder-verified (frontend-only).** Right rail and large modal now contain only the platform header + add-on module cards/sliders/costs. Removed chassis tier, Add/Update/Remove plan actions (moved to workbench header), rollout/cut-over/train/licences fields, dependencies & gates, hosted apps, platform facts and lifecycle. Hidden required `model_buy` fields use case-engine defaults (`role`, `phased`, 100%/100%) and preserve saved buys; rail has no vertical scroll. Proof 8/8 + cockpit 17/34; production `7c08ca1`. See [summary](findings/addons-only-rail-2026-12-28/SUMMARY.md).
- **Add/upgrade rail toolbar fix (2026-12-28, deployed `3062380`):** **Builder-verified (frontend-only).** Rail `× Close` and `Open settings in large panel` now share one toolbar row instead of the close button floating over the expand button; proof asserts their boxes do not overlap. Modal/rail behaviour unchanged. Proof 8/8 + cockpit 17/34; production `3062380`. See [summary](findings/settings-modal-2026-12-28/SUMMARY.md).
- **Add/upgrade optional large settings modal (2026-12-28, deployed `10753f9`):** **Builder-verified (frontend-only).** Left-rail selection keeps the persistent right rail; a visible **`Open settings in large panel`** button opens a 960px modal with the same settings in a two-column module grid, larger sliders/costs and purchase fields. Rail and modal share one draft state; modal closes via Done, `× Close`, Escape, backdrop or mode switch. Auto-modal on every click was rejected to avoid interrupting comparison of live/locked options. Proof 8/8 + cockpit 17/34; production `10753f9`. See [summary](findings/settings-modal-2026-12-28/SUMMARY.md).
- **Add/upgrade platform cards & slider-scaled module costs (2026-12-28, deployed `85e66e9`):** **Builder-verified (frontend-only).** Removed category/risk meta lines from platform cards and shortened UI labels (On-premises, Cloud warehouse, NoSQL, Big data (Hadoop), Collaboration/Email, Knowledge management, Extranet, Edge server); all 13 labels render one unclipped line. Module descriptions no longer carry fixed costs; each slider shows dynamic `Cost at N%` scaled linearly from pack capex/opex (0% → $0). Integration platform and Master data management kept as real pack options with prerequisites. Proof 8/8 + cockpit 17/34; production `85e66e9`. See [summary](findings/cards-costs-2026-12-28/SUMMARY.md).
- **Add/upgrade configuration console close (2026-12-28, deployed `2fc9c71`):** **Builder-verified (frontend-only).** The Add or upgrade right configuration console now has the same visible blue **`× Close`** pill; closing removes the third grid column and widens the 3D workbench while preserving selection, edits and the plan tray. A `Show configuration` button in the workbench header restores the console. Proof 8/8 + cockpit 17/34; production `2fc9c71`. See [summary](findings/studio-console-close-2026-12-28/SUMMARY.md).
- **Firm building layout & command-center polish (2026-12-28, deployed `aa4ca39`):** **Builder-verified (frontend-only).** Inspector close control is now a visible high-contrast `× Close` pill; right rail stays hidden on View estate and both Enterprise Map lenses until selection (including after Add/upgrade → View estate). Desktop layout fits the window without body scroll (verified 1440×1000, 1440×900, 1366×768, 1280×900). Removed all standing rack-bay dividers; zone labels moved to floor plaques. Added sparse command-center dressing with no fabricated data: abstract 4×2 monitor wall, wall control panel/LEDs, extinguisher, cooling unit, UPS cabinet and floor cable vents. Proof 8/8 + cockpit 17/34; production `aa4ca39`. See [summary](findings/firm-building-layout-2026-12-28/SUMMARY.md).
- **Firm building review fixes (2026-12-28, deployed `8c32515`):** **Builder-verified (frontend-only).** View estate and Enterprise Map now open with **no right rail** and a full-width server-room building; clicking a 3D component zooms, enlarges it 1.95× and opens a closeable inspector (`×`/Escape restores full width). The rail lists only live owned integrations, summarises applications by status (no per-app list) and collapses legacy baseline assets. The building is a solid cutaway server room (walls, cable trays, ventilation, ceiling soffits/lights, rack bays) signed with the team's firm name from `map.company` (e.g. Ampfield Energy) instead of a hardcoded Quellis sign. No backend/rule changes. Proof 8/8 + cockpit 17/34; production `8c32515`. See [summary](findings/firm-building-fixes-2026-12-28/SUMMARY.md).
- **Firm building + IT Infrastructure View estate (2026-12-28, deployed `31c6d9a`):** **Builder-verified (frontend-only).** `/infrastructure` now opens on **View estate**: a full-width rack-room firm building with five zoning bays (Hosting core, Data vault, Integration spine, Collaboration floor, Edge & supplier dock), owned/provisioning platforms only rendered as their custom chassis, click-to-zoom/enlarge, right-hand as-built panel (tier, module levels, integrations, hosted apps) and `Inspect close-up` read-only workbench. `Add or upgrade` keeps the close-up configuration workbench. **Enterprise Map** is merged into the same firm building with **Operations** (units, material flows, systems/apps, control-room roles with requirements) and **Infrastructure** lenses; the tiny 3-storey cutaway is retired. No backend/schema/rule changes; applications screen unchanged. Proof 8/8 + cockpit 17 functional/34 responsive; production `31c6d9a`. See [summary](findings/firm-building-2026-12-28/SUMMARY.md).
- **IT Infrastructure distinct 3D platform models (2026-12-28, deployed `49dd167`):** **Builder-verified (frontend-only).** Replaced generic grey/black boxes with custom procedural Three.js models and themes for all 13 platforms: Public cloud (silver rack + 1U cloud blades + cloud puffs), On-premises tower (graphite tower, drives, CPU/RAM window, PSUs), Hybrid twin-stack (on-prem drives + cloud blades + link bus), Cloud warehouse (pallet rack + structured blocks + dock/canopy), Data lake (teal layered basin + ripples + inflow streams), NoSQL node arc, abstract Hadoop-style compute cluster (own visual, no logo), multiport integration hub, golden MDM registry crystal, collaboration bubbles/envelopes, knowledge bookshelf, rugged edge sensor kit and twin-pylon supplier exchange. Plus refined module hardware, outlined edges, emissive LEDs, gradient backdrop and accent lights. No logo/trademark, data or rule changes. Studio proof 8/8 + cockpit regression passed; production `49dd167`. See [summary](findings/infrastructure-visuals-2026-12-28/SUMMARY.md).
- **IT Infrastructure server & platform workbench — course correction (2026-12-28, deployed `86798cb`):** **Builder-verified (frontend-only).** Replaced the studio's miniature enterprise-map cutaway with a dominant close-up 3D platform workbench and locked the taxonomy: 3 base hosting platforms (Public cloud / On-premises refresh / Hybrid platform) get a detailed server chassis where tier changes hardware and add-ons install as NIC/accelerator/controller/security/wireless modules with 0–100 level sliders and click-to-install; 10 shared platforms get their own component benches; applications stay a hosted layer. Lifecycle uses existing lead/go-live rules: Proposed setup → Draft → Provisioning/installing (ready round N, apps locked) → Online · Ready (apps unlocked; Install opens `/applications`). Existing `model_buy` save contract preserved; no backend/API/schema/pack/scoring changes. Blueprint: `design/19-it-infrastructure-studio.md`. Studio proof 8 checks; cockpit regression 17 functional + 34 responsive/tab checks; production `86798cb`. See [summary](findings/infrastructure-workbench-2026-12-28/SUMMARY.md).
- **IT Infrastructure Studio — Phase 3 (2026-12-28, deployed `e39c631`):** **Builder-verified (frontend-only).** Rebuilt `/infrastructure` as the approved light-cutaway + dark command-HUD architecture workbench: live Parts Rail grouped by live needs, Blueprint Bay, Flow Floor unit/role highlights, existing dependency conduits and Strategy gate sockets, Item Console with live facts plus existing rollout/cut-over/train/licences/tier/add-on fields, `Now | Plan | At go-live`, plan tray and existing save contract. The hardcoded POC catalogue/wizard is retired as the decision basis; no backend/API/schema/pack/scoring changes. Blueprint: `design/19-it-infrastructure-studio.md`. Studio proof 8 checks; cockpit regression 17 functional + 34 responsive/tab checks; production `e39c631`. See [summary](findings/infrastructure-studio-2026-12-28/SUMMARY.md).
- **Shared 3D world model + living-cutaway Enterprise Map — Phase 1 (2026-12-28, deployed `2556e9e`):** **Builder-verified (frontend-only).** Added a shared `frontend/src/world/` adapter and Three.js stage kernel; rebuilt `/map` as the approved three-storey living cutaway: Flow Floor (units, external gates, real MWh/round material channels), Systems Hall (type-specific live/inherited machines, planned wireframe ghosts, conduits, legacy/manual loops, unit↔system bridges) and Control Gallery (TPS/MIS/DSS/ESS/KMS stations from existing roles, locked prerequisite sockets, KPI wall from existing decision-hub/meta data). View-only layer switch (All storeys / Flow floor / Systems hall / Control gallery) and role inspector use existing data only; no diagnostics header, no available/locked options, no backend/scoring changes. Blueprint: `design/18-3d-world-model.md`. Proof 17 functional + 34 responsive/tab checks; production `2556e9e`. See [summary](findings/living-cutaway-map-2026-12-28/SUMMARY.md).
- **Current-estate Enterprise Map + tracked Process Walk item + interactive systems (2026-12-28, deployed `35dad45`):** **Builder-verified (frontend-only).** Enterprise map removes the unrelated Bullwhip/CRM/system-role/IT Lab header and defaults to current estate + committed plan only (inherited/live/planned systems, units, external world, real flows); available/locked future options and the conceptual decision hub are hidden on the map, empty flow lenses are omitted, and layout compacts to fill the board. Process Walk removes the ambient blue route beads in favour of one labelled tracked item (carrier orb + halo + beam + persistent `Tracking N: ...` label); Excel/Outlook/Sage 300/SQL/Fusion/Paper systems are now clickable in 3D and from the stop/IPOS pills, highlighting used/stored steps and showing existing holds/record/warning data in a System details card. No backend/rule/scoring changes. Proof 17 functional + 34 responsive/tab checks; production `35dad45`. See [summary](findings/estate-map-tracked-walk-systems-2026-12-28/SUMMARY.md).
- **Real 3D Enterprise Map and Process Walk (2026-12-28, deployed `9e40405`):** **Builder-verified (frontend-only).** Enterprise map now renders a lazy Three.js scene (3D plinth/card nodes, 3D flow tubes and particles, labels, orbit/zoom, raycast selection) with fixed map/drawer heights so the inspector no longer stretches the canvas. Process Walk now renders a 3D floor (zones, systems, step markers, route tube/beads, truck, lifts, goods, moving token) with full-width floor, compact stacked stop details, and existing Play/Prev/Next/Speed controls working on Walk the floor. WebGL fallback kept; no backend/rule/scoring changes. Proof 17 functional + 34 responsive/tab checks; production `9e40405`. See [summary](findings/3d-map-walk-2026-12-28/SUMMARY.md).
- **Spatial facelift (2026-12-28, deployed `e8abebb`):** **Builder-verified (frontend-only).** Enterprise map gains animated flow traces/halo packets tied to the existing pulse control, canvas depth and tactile node hover/selection; Business Units > Process Walk gains a framed floor stage, route flow, active-pin glow, handoff pulse and depth cues; existing shadow-screen sliders/selects/inputs/buttons/cards get hover/focus/active transitions. No new routes, controls, fields, backend or scoring changes. Proof 17 functional + 34 responsive/tab checks; lint/build; production `e8abebb`. See [summary](findings/facelift-map-walk-controls-2026-12-27/SUMMARY.md).
- **Instructor operations:** course/section setup, roster CSV import and manual enrollment,
  digest-pinned pack binding, explicit strategy start-readiness, round control
  (pause/resume, lock/reopen, advance), monitoring, grade derivation/overrides/CSV export,
  and section clone/reset/archive lifecycle. Student self-service password change is not
  offered; instructors reset a student password to their student ID.
- **Pack 0.8.0** (preserved for Sections A/B and history) adds the Chapter 1 IS Strategic
  Objectives layer, the Chapter 2 TPS/MIS/DSS/ESS/KMS system roles with Power BI/Tableau
  and restored Inbox/personas, the Chapter 4 ethics and social challenges, the Chapter 5
  IT Powerhouse + IT Lab, the Chapter 6 data-governance layer and the Chapter 9
  Bullwhip/CRM layer. The independent audit of 0.8.0 at `f042709` passed for new sections
  with `AUD-2026-12-19-002` corrected; see
  [`docs/audit-response-080-2026-12-19.md`](docs/audit-response-080-2026-12-19.md) and
  [`docs/live-080-migration-and-showcase-2026-12-19.md`](docs/live-080-migration-and-showcase-2026-12-19.md).
  The older `quellis_energy` pack and isolation fixture remain supported for compatibility
  tests and legacy proofs.
- **Student experience (transformation pack):** design-canvas screens mounted in the
  authenticated shell — **Dashboard, Enterprise map, Business Units, Strategy, IT
  infrastructure, Applications, Training, Rollout, Marketplace, Data hub** — plus the
  **Debrief** results page. Decisions use real engine-backed controls:
  - four competitive strategies (Cost Leadership, Differentiation, Focus, Laggard);
  - separate **shared enterprise infrastructure** and **department application** asset
    classes;
  - 28 options including public/on-premises/hybrid platforms, warehouse/lake, Integration,
    MDM, collaboration/email, knowledge/content, ERP/MES/SCM/CRM/HR, BI/OLAP, Department
    data mart and AI use cases;
  - a shared add-on catalogue with 0–100 sliders whose position controls both cost and
    effect (Integration, Analytics, Automation, Security, Mobile portal);
  - Rollout for new systems only; Training for both new and existing systems (including
    inherited Sage 300, Exchange, spreadsheets and SQL Server);
  - explicit cost semantics: capital is paid in equal parts over lead time from the
    commitment round; operating cost is charged per round from go-live;
  - **0.9 dashboard:** a prominent firm-index gauge, all-firm round trend chart with a
    Firm index / Market share switch (incumbents included in share view), perspective and
    operating meters, a firm-index bar chart and stat strip;
  - **IT Infrastructure and Applications** show the original flow: landing shows only the
    two navigational cards; View Existing cards and their detail modal show device images
    (Dell PowerEdge, HP EliteDesk, Sage 300, Excel, etc.); Applications show their own role
    chips (`TPS`, `MIS`, `DSS`, `ESS`, `KMS`, CRM tags) where the pack provides them, with
    no separate Bullwhip/CRM/System-roles/Vendor-demos blocks; the existing Add wizard
    shows images and role chips on options and on the selected system during setup;
  - **Rollout** follows the dual landing-card pattern: **View existing rollout plans** and
    **+ Plan a new rollout**. The second opens a three-step wizard: choose **Application**
    or **IT infrastructure**, pick an available or already-planned system from a dropdown,
    then configure rollout approach, cut-over, licences and complementary rollout assets
    before reviewing and saving. Rollout remains tied to systems planned this round;
    training coverage and program design stay on Training;
  - live **Enterprise map** at `/map` with estate/plan nodes, real volume labels (MWh per
    round, users, six master entities, 23 KPI measures), dependency blockers, flow lenses,
    animated active/planned flows and a console drawer whose selected-node view includes a
    lazy-loaded inline 3D preview with power controls and a non-WebGL fallback.
- **Instructor operations:** course/section setup, roster CSV import and manual enrollment,
  digest-pinned pack binding, explicit strategy start-readiness, round control
  (pause/resume, lock/reopen, advance), monitoring, grade derivation/overrides/CSV export,
  and section clone/reset/archive lifecycle.
- **Verification (builder/local evidence):** see
  [release-gate report](docs/release-gates-2026-12-16.md),
  [ten-round rehearsal](docs/rehearsal-2026-12-16.md),
  [responsive/visual comparison](docs/responsive-visual-2026-12-16.md) and
  [Enterprise map proof](docs/frontend-enterprise-map.md). The full backend gate runs
  pytest, every `check_*.py` guard and the fixture matrix, with dedicated disposable
  PostgreSQL targets when configured. Browser proofs use disposable seeded data and
  record zero unexpected console/network diagnostics.
- **Launch-readiness work (2026-12-25):** QA-03 contract residues are closed with
  focused backend/API/browser checks; the 0.9 rival-team round helper and seeded demo
  runner are implemented and passed rounds 1–6 plus a full 10-round automated check on
  disposable SQLite and PostgreSQL; launch operations now include alert delivery hooks,
  healthcheck auto-restart and `restart: unless-stopped` policies; new sections are capped
  at 10 teams (60 students) based on QA-08. **AI-01–04 are implemented and verified with
  deterministic tests plus a live local-LiteLLM/Qdrant probe and browser proof** (student
  `/coach` textbook coach and stakeholder interviews, grounded debrief narration, disabled
  defaults and injected providers). **PACK-01/03/04 are implemented as the
  `northgate_appliances` light-manufacturing second vertical** (validated pack, six-round
  deterministic replay, 41/41 calibration, runtime/digest/isolation checks, dry-run
  registration script). The seeded 0.9 demo rerun after these changes passed on disposable
  SQLite. **Visual refinements (2026-12-25)** added the 0.9 dashboard gauge/trend/meter/bar
  charts, device images/role chips in the existing IT Infrastructure/Applications list,
  modal and Add-wizard flow (landings remain only the two navigation cards), cleaned the
  legacy Applications blocks and restored Rollout's dual landing cards with the
  Plan-a-new-system guide; an inline 3D preview appears in the Enterprise Map node drawer.
  `prove_visual_refinements.py` passed 5 functional + 36 responsive checks alongside the
  cockpit, decision-screen, rollout, objectives, Ch2, Ch9, Enterprise Map and 96-check
  responsive proofs. The launch-readiness branch was deployed to production; after review
  the corrected flows were released at code commits `c568c30` and `b3a30f2` (replacing
  initial `674f7ad`). **Visual cleanup (2026-12-25, deployed 2026-12-26 at `2fbdbb4`, bugfix `35b1561`)** then
  replaced the long-name/desktop-fallback images with purpose-drawn illustrations for
  plants, email, spreadsheets, training, lab modules, programs and marketplace products;
  added **Strategy | Objectives** tabs; renamed Rollout cards to **View existing rollout
  plans** and **+ Plan a new rollout**; renamed **Implement a new program** and compacted
  Powerhouse and Marketplace cards with larger image-carrying popups; and added IT Lab
  images. Bugfix release `35b1561` fixed the Rollout guide 404 links, kept program and
  Lab images through saves, added program images to View programs and the program
  calendar, and set the Powerhouse CTA to **Implement a new program**. Follow-up
  **`8dc9009`** replaced the Rollout guide with the step-by-step planning wizard and
  carried a large module illustration onto the IT Lab detail screen. Follow-up code release `5c1811f` on 2026-12-27 restructured the competitive Dashboard/Reports, removed the student Debrief nav entry in favour of Reports and cleaned Research Case briefs and Data quality & governance; follow-up `dd4cf9e` then hid the 10 authored 0.9 Inbox requests and renamed the student view to **Ethics & challenges** while retaining the 13 ethics/social challenges; follow-up `a51b889` standardized headers/topbars, reorganized the challenge card, and moved/renamed Research to **Business Units**. The API remains
  healthy, AI flags remain disabled, Northgate remains
  unregistered/unbound and the docs/evidence commit is in sync. OPS alert
  destination configuration is deferred by user decision. QA-05 final
  acceptance, the PILOT-03 human walkthrough and the observed human pilot are deliberately
  last. See [visual refinements](docs/visual-refinements-2026-12-25.md),
  [visual cleanup](docs/visual-cleanup-2026-12-25.md),
  [launch-readiness status](docs/launch-readiness-2026-12-25.md),
  [AI-01–04 acceptance](docs/ai-01-04-launch-acceptance-2026-12-25.md),
  [light-manufacturing pack](docs/light-manufacturing-pack-2026-12-25.md) and
  [0.9.0 release record](docs/competitive-0.9.0-release-record-2026-12-25.md).

## Readiness scope

Readiness means the platform is usable and technically ready to bring in live participants
afterward: verify intended workflows ourselves with seeded demo instructor/student accounts,
real persisted data and complete browser walkthroughs, covering competent and negligent
decision paths, scoring/debrief evidence, authorization/isolation, operational checks and
the planned release gates. Recruiting participants, scheduling an observed teaching pilot
and obtaining human pedagogical acceptance are **post-readiness** activities and are not
claimed here.

## Documentation

| Document | Purpose |
|---|---|
| **`GOVERNANCE.md`** | Principles, completion standard, roles, standing laws |
| **`QUALITY_PROTOCOL.md`** | The six-rung verification ladder and pre-merge/release gate |
| **`SPEC_PROTOCOL.md`** | Authoring specs, evidence tags, definition-of-done |
| **`CONTRACTS.md`** | Cross-cutting field formats |
| **`BATTLECARD.md`** | Current product state, verification boundary and next work |
| **`TODO.md`** | Ordered open queue, evidence and release history |
| [`docs/student-guide.md`](docs/student-guide.md) | Current ten-round student workflow |
| [`docs/pilot-rehearsal.md`](docs/pilot-rehearsal.md) | Instructor rehearsal/acceptance script (technical vs observed pilot) |
| [`docs/readiness-runbook.md`](docs/readiness-runbook.md) | Reproduce local checks, seed, browser proofs and PostgreSQL gates |
| [`docs/release-gates-2026-12-16.md`](docs/release-gates-2026-12-16.md) | Release-gate evidence table and independent-review boundary |
| [`docs/rehearsal-2026-12-16.md`](docs/rehearsal-2026-12-16.md) | Seeded instructor/student ten-round rehearsal (competent/median/negligent) |
| [`docs/responsive-visual-2026-12-16.md`](docs/responsive-visual-2026-12-16.md) | Four-width responsive and visual-system comparison |
| [`docs/frontend-enterprise-map.md`](docs/frontend-enterprise-map.md) | Dedicated live enterprise map page and backend graph |
| [`design/14-p2-transformation-contract.md`](design/14-p2-transformation-contract.md) | Ten-round transformation engine, pack, screens and map contract |
| [`design/16-laudon-alignment-expansion.md`](design/16-laudon-alignment-expansion.md) | Laudon alignment expansion plan (pack 0.8.0; Ch 1, Ch 2 roles/Inbox, Ch 4 challenges, Ch 5 Powerhouse + IT Lab, Ch 6, Ch 9 and C16-9 calibration/proofs/switch plan complete; independent audit passed for new sections) |
| [`docs/laudon-ch1-objectives-2026-12-19.md`](docs/laudon-ch1-objectives-2026-12-19.md) | Pack 0.8.0 Chapter 1 IS objectives: contract, novice UX, gates and evidence |
| [`docs/laudon-ch6-governance-2026-12-19.md`](docs/laudon-ch6-governance-2026-12-19.md) | Pack 0.8.0 Chapter 6 governance, recurring audit, file-silo diagnostics and data options |
| [`docs/laudon-ch9-bullwhip-crm-2026-12-19.md`](docs/laudon-ch9-bullwhip-crm-2026-12-19.md) | Pack 0.8.0 Chapter 9 Bullwhip Index, signal sharing and operational/analytical CRM |
| [`docs/laudon-ch2-system-roles-2026-12-19.md`](docs/laudon-ch2-system-roles-2026-12-19.md) | Pack 0.8.0 Chapter 2 TPS/MIS/DSS/ESS/KMS roles, derived DSS/ESS and Power BI/Tableau |
| [`docs/laudon-ch2-inbox-personas-2026-12-19.md`](docs/laudon-ch2-inbox-personas-2026-12-19.md) | Pack 0.8.0 Chapter 2 restored Inbox, management levels, structured requests and grounded personas |
| [`docs/laudon-ch5-it-powerhouse-2026-12-19.md`](docs/laudon-ch5-it-powerhouse-2026-12-19.md) | Pack 0.8.0 Chapter 5 IT Powerhouse programs, lifecycle, diminishing returns and restored calendar UI |
| [`docs/laudon-ch5-it-lab-2026-12-19.md`](docs/laudon-ch5-it-lab-2026-12-19.md) | Pack 0.8.0 Chapter 5 IT Lab LB-01–LB-04 lifecycle, deterministic replay, effects and restored `/lab` UI |
| [`docs/laudon-ch4-challenges-2026-12-19.md`](docs/laudon-ch4-challenges-2026-12-19.md) | Pack 0.8.0 Chapter 4 ethics/social challenge bank, deterministic tradeoffs, Inbox/Dashboard surfacing and Debrief outcomes |
| [`docs/production-0.7-digest-fix-2026-12-19.md`](docs/production-0.7-digest-fix-2026-12-19.md) | Production fix for the 0.7.0 pack digest drift under Pydantic 2.10 that forced legacy-screen fallback |
| [`docs/navigation-loading-sidebar-fix-2026-12-19.md`](docs/navigation-loading-sidebar-fix-2026-12-19.md) | Persistent design sidebar during screen loading, parallel chunk prefetch, and design shell on enterprise map/debrief |
| [`docs/laudon-080-calibration-review-2026-12-19.md`](docs/laudon-080-calibration-review-2026-12-19.md) | Pack 0.8.0 neutral calibration parity, decision not to re-baseline neutral constants, and active-feature 10-round review scenario |
| [`docs/laudon-080-release-readiness-and-switch-plan-2026-12-19.md`](docs/laudon-080-release-readiness-and-switch-plan-2026-12-19.md) | C16-9 gate/proof summary, independent review boundary and pack-version switch/rollback plan |
| [`handoffs/laudon-080-2026-12-19/README.md`](handoffs/laudon-080-2026-12-19/README.md) | Independent audit handoff packet for pack 0.8.0: candidate, scope, commands, evidence and reviewer output requirements |
| [`docs/audit-response-2026-12-16.md`](docs/audit-response-2026-12-16.md) | Independent audit verdicts, findings and fix/re-test status |
| [`docs/audit-response-080-2026-12-19.md`](docs/audit-response-080-2026-12-19.md) | Independent audit result for pack 0.8.0, AUD-2026-12-19-002 docs correction and remaining QA-05/switch boundary |
| [`docs/live-080-migration-and-showcase-2026-12-19.md`](docs/live-080-migration-and-showcase-2026-12-19.md) | Post-audit production migration of Sections A/B/C to clean 0.8.0, mid-game Showcase section and public verification |
| [`docs/qa-08-cohort-load-profile-2026-12-19.md`](docs/qa-08-cohort-load-profile-2026-12-19.md) | QA-08 ten-team and six-team repair-inclusive read / advance load profile; exact round-5 calibration check |
| [`docs/pilot-2026-12-19.md`](docs/pilot-2026-12-19.md) | Bug sweep result, instructor password reset, archived Showcase cleanup, six-team pilot roster, AI rivals and calibration verification |
| [`docs/competitive-causal-model-0.9.0-2026-12-22.md`](docs/competitive-causal-model-0.9.0-2026-12-22.md) | 0.9.0 competitive candidate: build history, audit/re-audit status, calibration and builder verification |
| [`docs/competitive-remediation-2026-12-22.md`](docs/competitive-remediation-2026-12-22.md) | Remediation for re-audit findings 001–004 on consolidated `build/competitive-remediation-20261222` (docs merged at `5e8da8f`) |
| [`docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md`](docs/competitive-0.9.0-release-readiness-and-switch-plan-2026-12-22.md) | 0.9.0 preconditions, registration path, new-section-only switch path and rollback plan |
| [`docs/competitive-0.9.0-release-record-2026-12-25.md`](docs/competitive-0.9.0-release-record-2026-12-25.md) | Authorized 0.9.0 release, backups, Section D archive and fresh Section E verification |
| [`docs/launch-readiness-2026-12-25.md`](docs/launch-readiness-2026-12-25.md) | Corrected launch-readiness order, QA-03 closure, 0.9 seeded demo runs, OPS and remaining launch scope |
| [`handoffs/competitive-wiring-2026-12-20/STATUS.md`](handoffs/competitive-wiring-2026-12-20/STATUS.md) | WIRE-01..05 module-to-evidence map, audit trail and active re-audit boundary |
| [`design/15-screen-and-launch-sequence.md`](design/15-screen-and-launch-sequence.md) | Screen and launch sequence |
| [`docs/demo-accounts.md`](docs/demo-accounts.md) | Local demo accounts and production credential note |

Historical design and audit records remain in `design/`, `handoffs/`, `findings/` and
`docs/`. Headlines in the original implementation north star and packet registry describe
the earlier build; use this README, BATTLECARD and TODO for current status.

## Repository layout

```
backend/      FastAPI app, transformation engine/pack builder, migrations, tests, guards
frontend/     React + Vite app, design-canvas screens and runtime, browser proof scripts
design/       design decisions and contracts (including 10-round transformation + mockups)
docs/         current guides, runbooks and evidence reports
handoffs/     historical contracts and dispatch notes; original audits preserved
findings/     dated audit output and regressions
screenshots/  dated browser evidence
deploy/       release, backup and health-check scripts/configuration
mockups/      historical static reference HTML
```

## Product guardrail

Before any element ships — a screen, a decision, a metric, a label:

> **What does it cost? Who does it affect? What happens if it fails?**

If a student needs to know how the technology works to answer, it is an IT-course element
and it comes out. The engine may be technical; the interface speaks business. Decision
fields are real persisted backend fields that drive company cost, performance and the
balanced scorecard. No invented telemetry or cosmetic fields.

## Local verification quickstart

```bash
# Backend gate (pytest + every guard + fixture matrix)
make check

# Optional dedicated disposable PostgreSQL targets (separate databases; fixtures drop schemas)
cd backend && SECRET_KEY=mis-sim-test-only-secret PYTHONPATH=. python3 -m pytest -q \
  tests/test_host_scope_migration.py tests/test_host_lifecycle.py \
  tests/test_instructor_start.py tests/test_instructor_setup_api.py \
  tests/test_archive_migration.py

# Frontend
cd frontend && npm run lint && npm run build
```

Disposable browser rehearsal recipe (SQLite, fresh seed and Section C, API on 8212, Vite
on 3004) is in [`docs/readiness-runbook.md`](docs/readiness-runbook.md). Browser proof
scripts live in `frontend/scripts/`; they use seeded demo data and must not run against
production or a populated shared database.

## External systems (historical reference)

Never guess at external systems — they are inspectable; full table in
`GOVERNANCE.md §4.1`: `mis_lite`, BECSR/globalstrat, aide-platform, aib-study, worklab,
nexus, mis-tutor. These are historical design inputs; the current live product is
self-contained in this repository plus its deployment configuration.

## Delivery milestones (historical north-star framing; current status above)

| Milestone | Current disposition |
|---|---|
| M0 — trustworthy baseline | Recorded complete; rerun in current gate |
| M1 — decision-driven simulation | Recorded complete; legacy pack contracts retained |
| M2 — platform/auth/scheduling/scope | Accepted; scope/lifecycle/start migrations verified |
| M3 — playable browser loop | Complete for legacy and transformation packs; browser proofs pass |
| M4 — student coverage and balance | Recorded complete; transformation calibration preserved |
| M5 — instructor operations and teaching support | Setup/start/lifecycle/grading/roster verified; AI-01–04 implemented and builder-verified 2026-12-25 (independent sign-off remains a final gate) |
| M6 — second vertical and observed pilot | Light-manufacturing second vertical `northgate_appliances@0.9.0` implemented and builder-verified 2026-12-25 (not registered/bound in production; independent review remains a final gate); observed human pilot follows launch readiness |
