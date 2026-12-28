# Phase 1: shared world kernel + Enterprise Map living cutaway (2026-12-28)

Blueprint approved in `design/18-3d-world-model.md`:
- Three-storey living cutaway (Flow Floor / Systems Hall / Control Gallery)
- IT Infrastructure to be re-based on live option payload in Phase 3
- Build kernel + Enterprise Map cutaway first

## What shipped (frontend only; no backend/API/pack/scoring changes)

### Shared world layer (`frontend/src/world/`)

- `worldModel.js`
  - Single adapter for the map payload; owns current-estate filtering (live/inherited/planned
    only; no available/locked options, no decision hub node), machine-type classification,
    legacy/flow/system layers, system-role extraction and KPI/scorecard summary.
  - `CUTAWAY_LAYERS` shared by screen controls.
- `worldKernel.js`
  - Shared Three.js stage lifecycle: WebGL renderer, orbit/zoom, adaptive FOV, picking and
    hover, camera pose tweening, reduced-motion flag, WebGL-context failure hook, disposal.
  - Shared label sprites and object disposal; ready for Process Walk migration and the
    IT Infrastructure studio.

### Enterprise Map — living cutaway (`EnterpriseMap.jsx`, `EnterpriseMap3D.jsx`, CSS)

- Rebuilt as a stepped three-storey cutaway:
  - **Flow Floor**: unit platforms (real unit colours/names), four external gates, material
    channels with freight tokens and real `MWh / round` labels from existing edges.
  - **Systems Hall**: 15 machine silhouettes keyed to real systems (spreadsheets, mail
    trays, ERP cabinet, database silo, paper, racks, desktops, phones, robots, firewall,
    integration conduits, MDM registry, warehouse/lake reservoir, cloud platform, analytics),
    with live modern vs inherited/legacy styling and planned wireframe ghosts; system
    conduits (color by flow lens) and visible legacy/manual loops with paper/envelope
    tokens; unit↔system bridge lines from existing `option.units`.
  - **Control Gallery**: TPS/MIS/DSS/ESS/KMS stations from existing
    `map.diagnostics.system_types.roles`; active vs locked appearance; locked stations show
    red prerequisite sockets; source feed lines from matching live systems; KPI/scorecard
    board built from the existing decision-hub metrics and meta (KPI measures, entities,
    demand).
- View controls (approved as view-only):
  - Layer switch in existing `em-head`: **All storeys / Flow floor / Systems hall /
    Control gallery**; switches camera focus and filters picking/visibility.
  - Node drawer unchanged (existing actions/costs/feeds/depends/capabilities).
  - Role inspector: clicking a gallery station (or accessible role button) opens a capped
    drawer with existing role description/effect/note/sources and exact requirements
    (`passed`/`actual` from existing roles).
- Existing current-estate filtering, diagnostics removal, inherited-system focus and
  pulse/lens controls retained. Existing 2D SVG map remains as WebGL fallback.
- Off-screen accessible node and role lists provide keyboard/screen-reader equivalents.

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py`: **17 functional + 34 responsive/tab checks passed**:
  - Enterprise map has WebGL cutaway canvas, four layer controls with aria state, five
    control-gallery roles, DSS role drawer with existing requirements (`Data foundation`),
    no diagnostics, no available/locked nodes, inherited systems (Sage 300), fixed/capped
    drawer, pulse/lens controls.
  - Process Walk, Dashboard, Reports, nav, responsive sweep at 1440/1280/1024/720 all pass.
- Manual browser checks on Section F:
  - 34 visible estate nodes, 5 roles, no diagnostics; layers switch and camera responds;
    DSS role panel shows description, effect, note and requirements; Excel node opens the
    existing drawer; layer switch closes selection; 3D raycast picked `Invoice matching`;
    no page errors.
- Production code release **`2556e9e`** deployed; `/version.json` = `2556e9e`,
  `/api/health` 200, `/login` 200.
- `quellis_transformation@0.9.0` unchanged.

## Evidence

- `cockpit-proof.log`, `responsive-results.json`
- `enterprise-map-cutaway-all.png`
- `enterprise-map-flow-floor.png`, `enterprise-map-systems-hall.png`,
  `enterprise-map-control-gallery.png`, `enterprise-map-role-dss.png`
- `deploy-2556e9e.log`, `smoke-2556e9e.log`

## Not in this phase

- Process Walk migration onto the shared kernel and cross-screen focus (Phase 2).
- IT Infrastructure architecture studio re-based on the live option payload (Phase 3;
  approved direction; existing `.dc.html` POC catalogue remains untouched for now).
- Applications/Data/Training/Rollout reuse (Phase 4).
