# Real 3D Enterprise Map and Process Walk (2026-12-28)

## Why this pass

The prior CSS facelift stayed 2D and left structural issues the user hit directly:

- Enterprise Map: opening a node stretched `.em-body` and the canvas from 560 px to 711 px,
  re-centering the board and leaving a large blank top band; the drawer was too tall and
  could grow to its full content height.
- Process Walk: the floor was 652 px wide while the inner floor was 900 px, so it cropped and
  horizontally scrolled; stop details were an 861 px tall side column; and the existing
  playback controls were only rendered in "2 · The process", so "3 · Walk the floor" had no
  process motion.

The user chose **real 3D on both screens**.

## Changes

### Enterprise Map — Three.js scene (`EnterpriseMap3D.jsx`)

- Replaced the main 2D SVG board with a lazy-loaded Three.js scene while keeping the same
  page, lenses, legend, pulse control, node inspector drawer and `DeviceStage3D` device
  preview.
- Nodes are 3D plinths/cards at cluster-dependent elevations; flows are 3D tubes with moving
  pulse particles; labels are rendered as crisp 3D sprites; categories/status/lenses dim
  nodes and edges exactly as before.
- Interactions: drag to orbit, wheel to zoom, click a node (raycast) to open the existing
  drawer, hover raises a node, selected nodes glow. The existing **Pause/Resume pulse**
  control stops/starts the flow particles.
- Fixed layout: `.em-body` has a fixed/clamped height; the drawer is aligned to the map and
  capped at 100% with internal scrolling, so it no longer stretches the map or creates a
  blank top band. Camera FOV widens when the drawer narrows the canvas so edge nodes remain
  in view.
- WebGL fallback: if Three.js/WebGL is unavailable, the previous 2D SVG map renders; an
  off-screen accessible node list preserves keyboard/screen-reader selection.

### Business Units > Process Walk — Three.js floor (`ProcessWalk3D.js`)

- Replaced the 2D floor rendering with a lazy-loaded Three.js floor: 3D zone slabs and
  borders, 3D systems row, numbered step markers, curved route tube with moving flow beads,
  delivery truck, lifts/trolleys with carried drums, dock goods/drums, and the moving order
  token with selected-step label.
- Interactions: drag to orbit, wheel to zoom, hover/click numbered stop markers (raycast) to
  select the stop; the existing step chips, stop checklist, artefact lines and "Check this
  stop" flow are unchanged. WebGL failure falls back to the existing SVG floor.
- Fixed layout: floor card now gets full content width (`walk-layout` stacks vertically);
  the stop/artefact panel sits below the floor with a capped height and internal scroll,
  replacing the 861 px side column.
- Process motion now works on **Walk the floor**: the existing Play/Pause, previous/next and
  Speed controls are shown there too and drive the existing animation state. Stop selection
  stays synchronized between map and walk modes; truck/lifts/goods/token/badge move while
  playing. No new backend or data fields were added.
- DCLogic repaint bridge lives in `dcRuntime.js`: the Three.js canvas is persistent across
  shadow-DOM repaints, updates with each animation frame, and is disposed on unmount.

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py`: **17 functional + 34 responsive/tab checks passed** at
  1440/1280/1024/720, including:
  - Enterprise Map has a WebGL 3D canvas, selecting a node opens the drawer, drawer/canvas
    heights stay fixed and capped, pulse and lens controls still work.
  - Process Walk uses the 3D WebGL floor, layout is stacked with compact stop card and
    full-width stage, existing Play/Speed controls work on Walk the floor, and the 3D canvas
    survives playback repaint.
- Manual browser verification: 3D map raycast selected a node ("Bank"), orbit drag worked;
  3D Process Walk raycast selected "Quality check"; Fast playback advanced the stop heading
  from step 1 to "Purchase order placed" with no page errors; both P2P and O2C processes and
  Map/Walk tabs rendered 3D scenes.
- Production code release **`9e40405`** deployed; `/version.json` = `9e40405`,
  `/api/health` 200, `/login` 200. Production serves the 3D lazy chunks
  `EnterpriseMap3D-*.js`, `ProcessWalk3D-*.js`, `Research.dc-*.js` and `DesignScreen-*.js`.
- `quellis_transformation@0.9.0` unchanged; no backend/API/schema/rule/scoring changes.

## Evidence

- `cockpit-proof.log`, `responsive-results.json`
- `enterprise-map-3d.png`, `enterprise-map-3d-drawer.png`
- `process-walk-3d-floor.png`, `process-walk-3d-playing-a.png`, `process-walk-3d-playing-b.png`
- `deploy-9e40405.log`, `smoke-9e40405.log`
