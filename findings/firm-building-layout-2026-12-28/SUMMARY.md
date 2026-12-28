# Firm building layout & command-center room — 2026-12-28

Follow-up fixes after review of the closeable-inspector build.

**Production:** code release `aa4ca39`; `/version.json` = `aa4ca39`, health/login 200, `deploy/deploy.sh --check` in sync. Deploy/smoke logs: `deploy-aa4ca39.log`, `smoke-aa4ca39.log`.

## Fixes

### (a) Close button now clearly visible
- The `.firm-panel__close` rule had not been applied in the previous deploy, leaving a raw browser-default button.
- It is now a high-contrast blue pill on the dark inspector: **`× Close`**, white text, white 2px border, 30px height, shadow, hover/focus states. Verified in proof: visible, text “Close”, height ≥24px, non-transparent blue background (`rgb(12, 102, 228)`).

### (b) Right rail hidden until a platform is selected (everywhere)
- View estate, Enterprise Map Operations lens and Enterprise Map Infrastructure lens all open with **no right rail** and the full-width building canvas.
- Verified in proof:
  - `/infrastructure` default: no panel;
  - selecting a platform opens it; closing removes it;
  - switching **Add or upgrade → View estate** remounts View estate with no panel;
  - switching Enterprise Map Operations ↔ Infrastructure resets selection and hides the panel.

### (c) Everything fits within the desktop window
- `.firm-explorer__main` height is now `clamp(380px, calc(100vh - 310px), 740px)`; page gaps/padding reduced.
- Add/upgrade command height is `clamp(420px, calc(100vh - 390px), 720px)` so the workbench + plan tray fit too.
- On desktop (`min-width: 1025px`), the design shell is locked to `height: 100vh` for studio/firm pages with the workspace as the only scroll fallback; this removes the phantom 1–2px body scrollbar.
- Measured in Chromium:
  - 1440×1000 → `scrollHeight = 1000` (canvas 1153×688)
  - 1440×900 → `scrollHeight = 900` (canvas 1153×588)
  - 1366×768 → `scrollHeight = 768` (canvas 1079×456)
  - 1280×900 → `scrollHeight = 900` (canvas 994×588)
- Proof checks desktop fit at 1440×1000, 1366×768 and 1280×900 for View estate: no page scroll and no workspace scroll.

### (d) Removed standing dividers / bay frames
- Deleted the rack-bay uprights, top rails and tall rear panels behind each zone. Components now sit on open floor pads; the room can fill without dividers hiding models or blocking the centre.
- Zone labels moved to low floor plaques at the front edge of each bay.

### (e) Sparse command-center server room dressing
- Added non-data, ambient set dressing only (no invented numbers/metrics):
  - **Command-centre monitor bank** on the back wall: 4×2 abstract dashboards (panels, bars, sparklines) rendered to canvas textures; no labels or fabricated values.
  - Wall control panel with three status LEDs by the left-wall door, plus a fire extinguisher.
  - Sparse floor-standing **cooling unit** (right front corner) and **UPS cabinet** (left front corner), both clear of component bays.
  - Flush floor cable vents in the centre aisle.
- Existing solid walls, baseboard, cable trays, coloured cables, ventilation units, ceiling soffits and recessed light strips remain; sign uses the team's firm name.

## Proof
- `scripts/prove_infrastructure_studio.py`: 8/8 pass — visible close button styling, real 3D click selection, close/restore full width, no default panel after Add→View, 5-zone room, desktop fit at 1440×1000 / 1366×768 / 1280×900, responsive 1024/720, fallback.
- `scripts/prove_cockpit_090.py`: 17 functional + 34 responsive checks pass.
- `npm run lint`, `npm run build` pass.

## Screenshots
- `room-cmd-view.png` — View estate default: full-width command-center server room, no right rail (1440×1000)
- `room-cmd-selected.png` — selected Cloud warehouse with visible `× Close` button
- `room-cmd-add.png` — Add/upgrade workbench fitting the desktop viewport
- `room-cmd-map-ops.png` — Enterprise Map Operations lens, no default panel
- `room-cmd-map-infra.png` — Enterprise Map Infrastructure lens, no default panel
