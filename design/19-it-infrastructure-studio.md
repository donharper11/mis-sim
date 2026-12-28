# 19 — IT Infrastructure Studio: server & platform workbench (Phase 3, revised)

Status: **implemented 2026-12-28** (revised after review that the first command-table
cutaway drifted from the platform-setup intent).
Depends on: [18 — Shared 3D world model](18-3d-world-model.md), existing transformation
payload, existing `model_buy` save contract.

---

## 1. Intent

IT Infrastructure is **setting up the firm's shared platforms** — not a miniature
Enterprise Map. Enterprise Map owns the whole-firm cutaway; IT Infrastructure owns the
platform workbench.

The student:
1. chooses a **base hosting server** or a **shared platform**;
2. configures the chassis and **installs feature modules/NICs with levels** using
   click-to-install and sliders;
3. approves the setup through the existing plan/save contract; it enters
   **Provisioning / installing** and does not run this round;
4. when it returns **Online · Ready** at its existing go-live round, installs
   **applications** on the hosting platform via the existing Applications screen.

No backend, schema, pack, scoring or business-rule changes.

---

## 2. Locked terminology

| Layer | Definition | Live examples | Studio treatment |
|---|---|---|---|
| **Base platform (hosting)** | Shared server/cloud foundation the firm runs on; the live options whose raw map node cluster is `platform` | Public cloud, On-premises refresh, Hybrid platform | Main selectable item; **large 3D server chassis workbench** |
| **Shared platforms** | Enterprise-wide shared infrastructure/platform services, not the base host | Cloud warehouse, Data lake, NoSQL store, Hadoop platform; Integration platform, Master data management; Collaboration & email suite, Knowledge & content management; Edge box & sensor kit, Supplier collaboration exchange | Main selectable items; each gets its own **large 3D component bench** (storage array, hub, appliance, edge box, gateway) |
| **Platform features / add-ons** | Optional capabilities installed onto the selected platform at a chosen level | Integration and master data; Analytics and AI; Workflow automation; Security and monitoring; Mobile and portal access | Modules installed inside the selected workbench (0–100 level and existing bands) |
| **Applications** | Department systems; ERP is the special shared application; a department data mart is an application while a data lake is infrastructure | ERP, MES, SCM, CRM, HR, BI/OLAP, AI apps, Department data mart | Hosted application layer, unlocked when the hosting platform is online; installing opens `/applications` |

`data_mart` is `asset_class: application` in the live pack and does not appear in the
platform rail. `lake`, `warehouse`, `integration`, `mdm`, etc. are
`asset_class: infrastructure` and do appear.

---

## 3. Visual frame

- Standard topbar and `DesignPageHeader` (`IT infrastructure`).
- **Left rail (dark HUD):** platforms grouped as:
  - Base platform (hosting)
  - Shared data platforms
  - Integration & master data
  - Collaboration & knowledge
  - Edge & supplier exchange
- **Centre:** dominant light 3D workbench canvas — **close-up server/platform**, no
  enterprise-map floors, roles or tiny node labels.
  - Canvas at 1440×1000 is ~621×638 px (minimum 560×560 acceptance).
  - Large 3D chassis title label; big DOM overlays for status, lifecycle, installed
    module levels and application layer.
- **Right console (dark HUD):** lifecycle, install modules (toggle + sliders + bands),
  chassis tier, rollout/cut-over/train/licences, dependencies/gates, hosted apps, facts.
- **Bottom plan tray:** current-round plan items with lifecycle state, existing budget
  figures, Save plan / Discard edits and server message/problem.

---

## 4. 3D workbench interaction

### Base hosting server
- Large chassis with tier-driven internals:
  - tier `basic/standard/advanced/premium` changes drive caddies (3/5/7/8), CPU count
    (1/2/2/2), RAM strips (2/4/6/8) and PSUs (1/1/2/2); accent colour follows tier.
- Installable modules are visually distinct and map 1:1 to existing add-on keys:
  - **Integration and master data** → NIC card with ports + two cables to a network
    switch; level bands light ports/segments and cables.
  - **Analytics and AI** → accelerator card with fan + 4 lit segments.
  - **Workflow automation** → controller card with 4 relay indicators.
  - **Security and monitoring** → security module with shield + status bars.
  - **Mobile and portal access** → wireless/portal card with antennas (excluded on base
    platforms when `exclude_needs: [1]` from existing decision fields).
- Uninstalled modules wait on the front bench; installed modules animate into chassis
  bays. A module can be toggled by clicking its 3D bay/module **or** its DOM Install /
  Remove button. Sliders update LED/segment count from the existing 0–100 scale and band
  descriptions.
- A hosting platform also has an application-rack visual beside the server; its blocks
  brighten only when the platform is online.

### Shared platform benches
- `storage` (warehouse, lake, NoSQL, Hadoop): storage cabinet with drive array.
- `hub` (integration, MDM): network hub chassis with ports.
- `appliance` (collaboration, knowledge): appliance tower.
- `edge` (edge & sensor kit): rugged edge box with antennas.
- `gateway` (supplier exchange): exchange gateway.
- Same module dock, click-to-install and sliders; application hosting remains tied to a
  base hosting platform (shown locked note on shared benches).

---

## 5. Lifecycle and time gap

Derived only from existing payload (`status`, `statusText`, `lead`, `golive_round`):

| State | Trigger | UI |
|---|---|---|
| **Proposed setup** | available, no draft | Blue lifecycle; "ready round {round + lead}" (Public cloud 1 round; On-premises/Hybrid 2 rounds; shared platforms use their existing lead) |
| **Draft configuration** | added to local plan, not saved | Blue; plan tray `Draft`; Save required |
| **Provisioning / installing** | saved `model_buy` (ordered/planned) | Amber scanning ring/pulse; "Scheduled go-live: round N"; apps locked; plan item `Provisioning` |
| **Online · Ready** | live option | Green status light; apps layer unlocked; existing hosted apps listed; `Install application` / `Open Applications` |

- A saved server does **not** run in the same round.
- Provisioning round comes from existing `statusText` ("goes live in round N") when
  ordered, or existing `round + lead` for a draft/available preview.
- No future scores/roles/adoption are simulated. No decommission of the old platform is
  invented; the backend moves `team.platform` at its existing go-live rule.
- Application purchases are not hard-gated by backend rules; the lock is a guided visual
  in the studio. Actual installation uses existing `/applications` and its save contract.

---

## 6. Existing fields and save contract

- Only live infrastructure products (`assetClass === "infrastructure"`) appear in the
  rail. Groups are a presentation mapping of existing fields (`platform` cluster /
  need 7 / existing categories).
- Module levels use `decisionFields.addons` and `decisionFields.addon_scale`
  (`exclude_needs` respected); tier uses `decisionFields.tiers`.
- Rollout, cut-over, trained % and licences % are the existing required live buy fields
  (same as Marketplace); tier and add-ons are the existing optional buy fields.
- Save builds the existing plan from `live.buys/data/hires/training`, edits only
  infrastructure buys and calls existing `onSave`/`saveMarket`. Server response updates
  `props.live` (including raw map when present). Non-infrastructure decisions are
  preserved.
- No local budget totals or financial calculations are displayed beyond existing
  strings; server budget/problem remain authoritative.

---

## 7. Proof acceptance (`prove_infrastructure_studio.py`)

1. Taxonomy: 13 platforms in 5 groups; base hosting set exactly cloud/onprem/hybrid_plat;
   data mart not in infrastructure rail; no POC catalogue strings.
2. Dominant close-up canvas (≥560×560 at 1440×1000); live hosting platform shows
   Online · Ready and unlocks apps (Sage 300 visible).
3. Shared platform (Data lake) shows its component bench, 5 modules, tier and lead time,
   no base-platform app hosting.
4. Base server: clicking a 3D bay/module installs a module; DOM toggles/sliders show
   Integration 50% and Analytics 75% (Advanced band); tier switch; apps stay locked.
5. Required rollout fields validate; add/save persists `model_buy` with cloud, rollout,
   cut-over, train 0.7, licences 0.9, tier advanced, addons {integration: 50,
   analytics: 75}; server enters Provisioning · ready round; other decisions preserved.
6. Reload shows provisioning; remove + save persists removal without dropping other
   decisions.
7. Responsive sweep 1440/1280/1024/720: zero overflow, offscreen or clipped text; canvas
   present.
8. WebGL fallback keeps platform selection, module install and purchase fields usable.

---

## 8. Visual grammar upgrade (2026-12-28)

All platform visuals are custom procedural Three.js geometry and materials — no third-party
logos or trademarks — chosen so each platform reads as its own kind of equipment:

| Platform | Visual treatment |
|---|---|
| Public cloud | Open silver rack with stacked 1U cloud blades, blue LED strips, handles, stylised cloud puffs above; tier adds lit blades. |
| On-premises refresh | Classic graphite floor tower with steel bezel, drive caddies, cutaway CPU/RAM window, PSUs, vent grille and status LEDs; tier adds drives/CPU/RAM/PSU. |
| Hybrid platform | Twin-stack rack: on-prem drives left, cloud blades right, glowing link bus between halves, dual status LEDs. |
| Cloud warehouse | Cobalt pallet-rack warehouse with layered shelves, neat structured blue data blocks, loading dock and pitched canopy. |
| Data lake | Teal stone basin with three translucent water layers, concentric ripples, floating data droplets/buoys and three inflow channels from sensor towers. |
| NoSQL store | Scale-out arc of document/sensor nodes joined by an orange ring and node-link cables. |
| Big-data Hadoop platform | Distributed compute cluster of rack nodes linked by mesh paths with a cloud of golden/green data blocks (own abstract cluster, no logo). |
| Integration platform | Wide multi-port hub with a multicoloured port matrix, data ring and arcing cross-connection cables. |
| Master data management | Dark registry pedestal with a floating golden master-record crystal, orbiting record rings and satellite record cubes. |
| Collaboration & email | Blue appliance with message screen, floating chat bubbles, envelopes and comms mast. |
| Knowledge & content | Violet library rack with rows of multicoloured book spines, index crystal and search lens. |
| Edge box & sensor kit | Rugged orange-bumpered edge unit on a pedestal with heat fins, dual antennas and cabled sensor pucks. |
| Supplier collaboration exchange | Twin amber/teal gateway pylons, exchange arch, conveyor rollers and parcels crossing the bridge. |

Supporting visual language: metallic/roughness materials, outlined edges, LED/emissive
accents, a soft gradient studio backdrop, coloured rim/accent lights, floor plinth and
lifecycle scan ring. Add-on modules were also refined into distinct hardware (NIC with
ports, GPU with fan/blades, PLC relay controller, shield security module, dual-antenna
wireless module) with metal brackets, recessed bay sockets and bay indicator LEDs.

## 9. View estate rack-room + merged firm building (2026-12-28)

The instruction page now has two explicit modes inside `/infrastructure`:

- **View estate (default)** — read-only rack-room building. No left catalogue rail: the canvas is the firm building cutaway with five large zoning bays (Hosting core, Data vault, Integration spine, Collaboration floor, Edge & supplier dock). Only owned/provisioning platforms appear; as-built tier and add-on levels come from the existing transformation `owned` list. Clicking a component zooms the camera, enlarges/lifts the model, dims the rest and opens the right state panel (lifecycle, as-built configuration, integrations, hosted apps, facts). Clicking again or `Inspect close-up` reuses the read-only `PlatformWorkbench3D` close-up. No host platform shows the legacy server room with inherited baseline infrastructure.
- **Add or upgrade** — the existing close-up configuration workbench (platform catalogue, modules/levels, tier, purchase fields, plan tray, save).

Enterprise Map is merged into the same firm building world with two lenses:

- **Operations lens** — units + external gates + material flow lanes in front, live/inherited/planned systems in rear rows, and a raised control room with TPS/MIS/DSS/ESS/KMS role stations. Clicking enlarges/focuses; the right panel keeps role requirements, system facts/links and unit flows.
- **Infrastructure lens** — the same rack-room estate, with `Open IT Infrastructure`.

The old 3-storey Enterprise Map cutaway (`EnterpriseMap3D.jsx`) is retired. Conventions: large DOM/3D zone labels only, no per-node tiny labels; overview camera auto-fits canvas aspect; no backend/schema/rule changes; routes and navigation unchanged.

### §9.1 Review correction (2026-12-28)

- **No default inspector:** View estate and both Enterprise Map lenses open with no right rail; the building canvas takes the full page width. Selecting a component (3D click or accessible button) opens the right inspector, zooms and scales the component (1.95×) and dims the rest. `× Close details` (or Escape) closes it and restores the overview/full width. `Inspect close-up` is an explicit button, not click-again.
- **Truthful right rail:** only online/owned integrations are listed; hosted applications are summarised by status (`live · inherited · on order`) with `Open Applications` rather than listing every app; legacy baseline shows 3 key assets plus a collapsed disclosure for the rest.
- **Firm name sign:** the back-wall sign and overlay kicker use `map.company` (the team's firm name, e.g. Ampfield Energy) instead of a hardcoded Quellis sign.
- **Server-room shell:** solid back/side walls, baseboard, panel seams, cable trays, coloured cables, ventilation units, door/glazed panel, ceiling soffits and recessed light strips replace the open frame; each zone has an open rack bay with uprights/back panel/top rail, and models sit in the bays at larger scale.

### §9.2 Layout & command-center correction (2026-12-28)

- Inspector close control is a visible high-contrast blue `× Close` pill on the dark rail; the rail stays hidden on View estate and Enterprise Map until a component is selected, including after Add/upgrade → View estate and lens switches.
- Desktop fit: View estate height is `clamp(380px, calc(100vh - 310px), 740px)` and Add/upgrade command height `clamp(420px, calc(100vh - 390px), 720px)`; studio/firm pages lock the desktop shell to `100vh` so the body has no phantom scroll (verified at 1440×1000, 1440×900, 1366×768, 1280×900).
- Removed all standing rack-bay dividers/uprights; zone labels are low floor plaques, so components can fill any pad without occlusion.
- Added sparse command-center dressing with no fabricated data: abstract 4×2 wall monitor bank (canvas UI panels), wall control panel/LEDs, extinguisher, cooling unit, UPS cabinet and floor cable vents.

### §9.3 Add/upgrade console close control (2026-12-28)

- The Add or upgrade configuration console (`.studio-console`) now has the same visible blue `× Close` pill as the inspector.
- Closing it removes the third grid column so the 3D workbench expands into the freed width; selection, edits and the plan tray are preserved. A `Show configuration` button in the workbench header restores the console.
- Responsive layouts keep rail + workbench at 1024px and stack at 760px; no backend, save or lifecycle changes.

### §9.4 Platform cards & slider-scaled module costs (2026-12-28)

- Platform cards show only the display name and status badge; category/risk meta lines are removed. UI-only short labels: On-premises, Cloud warehouse, Data lake, NoSQL, Big data (Hadoop), Integration platform, Master data management, Collaboration/Email, Knowledge management, Extranet, Edge server. Names are one line, unclipped; rail widened to 244px on desktop/1024.
- Integration platform (middleware connecting data/ERP systems) and Master data management (governed shared records) remain pack options because prerequisites/roles reference them; removal requires a pack/governance decision.
- Module cards show no fixed cost in the description. A dynamic line shows `Cost at N%: $X capital · $Y per round`, scaled linearly from the pack addon capex/opex by level/100 (0% → $0), matching the server calculation; saved addons levels remain unchanged.

### §9.5 Optional large settings modal (2026-12-28)

- Left-rail selection still opens the persistent right rail; an `Open settings in large panel` button opens a 960px (max) modal showing the same settings in a roomier two-column module grid; rail and modal share one draft state.
- Modal has header platform name + visible blue `× Close`, Done button, Escape/backdrop close, and closes on mode switches. Auto-modal on every rail click was rejected to avoid interrupting browsing/comparison of live/locked platforms.
- Rail Close and `Open settings in large panel` share one toolbar row (no absolute floating close overlapping the expand button).

### §9.6 Add-ons-only rail/modal (2026-12-28)

- The right rail and large modal now contain only the compact platform header (name/status) and add-on module cards (install toggle, level slider, band, dynamic cost).
- Removed from rail/modal: chassis tier, Add/Update/Remove plan actions, rollout/cut-over/train/licences fields, dependencies & gates, hosted applications, platform facts and lifecycle section.
- Add/Update/Remove plan actions moved to the workbench header; tier uses saved value or `standard`; hidden required `model_buy` rollout fields default to the case engine values (`role`, `phased`, `1.0`, `1.0`) and preserve saved values on existing buys. No backend/schema/rule changes.
- Rail module cards are compacted (module descriptions shown in the modal only) so the rail has no vertical scroll at desktop size.
