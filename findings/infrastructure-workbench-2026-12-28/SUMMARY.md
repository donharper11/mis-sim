# IT Infrastructure Studio — server/platform workbench course correction (2026-12-28)

Review finding: the first Phase 3 studio reused the Enterprise Map cutaway as a small
central canvas and buried the platform-setup intent. This release replaces that central
experience with the **server & platform workbench** and locks the taxonomy:

- **Base platform (hosting):** Public cloud, On-premises refresh, Hybrid platform
  (`platform` cluster in the existing map payload) — large 3D server setup.
- **Shared platforms (10):** data platforms, integration & master data,
  collaboration & knowledge, edge & supplier exchange — each gets its own large
  single-component bench.
- **Platform features / add-ons (5):** installed as visual modules/NICs inside the
  selected platform with existing 0–100 levels and bands; not separate platform items.
- **Applications:** department systems (ERP as shared application; data mart is an
  application while data lake is infrastructure) — hosted application layer; installing
  opens the existing Applications screen (no new rules).

No backend, API, schema, pack, scoring or business-rule changes.

## What changed

### 3D server / platform workbench (`frontend/src/studio/PlatformWorkbench3D.jsx`)

- Removed the miniature enterprise-map cutaway from the studio (old `InfrastructureStudio3D.jsx`
  retired).
- Dominant light close-up canvas: **621×638 px at 1440×1000** (min 560×560 in proof).
- Base hosting server chassis:
  - Tier changes visible hardware: drive caddies (3/5/7/8), CPUs (1/2/2/2), RAM strips
    (2/4/6/8), PSUs (1/1/2/2), accent colour.
  - Five installable module designs keyed to existing add-on keys:
    - Integration and master data → NIC card + ports + two cables to a network switch.
    - Analytics and AI → accelerator card with fan and segment bars.
    - Workflow automation → controller card with relay indicators.
    - Security and monitoring → security module with shield and bars.
    - Mobile and portal access → wireless/portal card with antennas.
  - Uninstalled modules sit on the front bench; installed modules animate into chassis
    bays. Clicking a 3D bay/module toggles installation (proof verified a canvas click
    installed a module); DOM Install/Remove buttons and 0–100 sliders are equivalent.
  - Level bands drive lit segments/ports and integration cables.
- Shared platform benches: storage cabinet (data), hub (integration/MDM), appliance
  (collaboration/knowledge), edge box (edge kit), gateway (supplier exchange) — same
  modules, tier and click-to-install.
- Hosting platform shows an application-rack visual that brightens only when online.

### Lifecycle (existing lead/go-live rules, no same-round go-live)

- **Proposed setup** → available; shows ready round = round + existing lead.
- **Draft configuration** → added to local plan; Save required.
- **Provisioning / installing** → saved `model_buy`/ordered; amber scan ring; shows
  "Scheduled go-live: round N"; plan tray state `Provisioning`; applications locked.
- **Online · Ready** → live option; green status light; apps unlocked; existing hosted
  apps shown; `Install application` / `Open Applications` route to `/applications`.
- Public cloud lead 1 (next round); On-premises refresh and Hybrid platform lead 2
  (two rounds) — taken from existing payload, not forced to one round.
- No future scores/roles/adoption simulated; no decommissioning invented.

### Taxonomy and rail

- `studioModel.js` groups the 13 live infrastructure options:
  1. Base platform (hosting) — cloud, onprem, hybrid_plat.
  2. Shared data platforms — warehouse, lake, nosql_store, hadoop_platform.
  3. Integration & master data — integration, mdm.
  4. Collaboration & knowledge — collab, knowledge.
  5. Edge & supplier exchange — edge_kit, supplier_exchange.
- Department data mart (`asset_class: application`) does not appear in the platform rail.
- Retired POC catalogue strings are absent.

### UI / accessibility

- Dark command HUD rails around light workbench; large DOM overlay status/lifecycle,
  module legend and application layer; right console with modules, tier, rollout fields,
  dependencies/gates, apps and facts; plan tray with lifecycle state, existing budget and
  save/discard.
- WebGL fallback gives platform list + module install controls and keeps purchase fields.
- Responsive layout at 1440/1280/1024/720 has zero overflow, offscreen controls or
  clipped text.

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_infrastructure_studio.py` passed **8/8**:
  1. 13 platforms in 5 locked groups; base hosting exactly cloud/onprem/hybrid_plat;
     data mart stays application; no POC strings.
  2. Live hosting platform Hybrid platform shows Online · Ready, apps unlocked with
     existing apps (Sage 300 visible); canvas 621×638.
  3. Shared Data lake bench with 5 modules, tier, lead; no hosting app layer.
  4. 3D canvas click installed a module; DOM toggles installed Integration 50% and
     Analytics 75% (Advanced band); tier Advanced; apps stayed locked.
  5. Validation + save persisted `model_buy` (cloud, rollout, cut-over, train 0.7,
     licences 0.9, tier advanced, addons integration 50 / analytics 75); server entered
     Provisioning · ready round; other decisions preserved.
  6. Reload kept provisioning; remove + save persisted removal without dropping others.
  7. Responsive sweep passed at 1440/1280/1024/720.
  8. WebGL fallback kept platform selection, module install and purchase fields usable.
- `prove_cockpit_090.py` regression passed 17 functional + 34 responsive/tab checks.

## Evidence

- `studio-proof.log`, `studio-responsive.json`, `cockpit-regression-proof.log`
- `server-online-ready-apps.png`
- `server-configure-modules.png`
- `server-provisioning.png`
- `shared-data-platform-bench.png`
- `webgl-fallback.png`
- `workbench-720.png`
- Blueprint: `design/19-it-infrastructure-studio.md` (revised).
