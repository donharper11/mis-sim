# Firm building fixes — 2026-12-28

Correction after first firm-building review (Ampfield Energy case).

**Production:** code release `8c32515`; `/version.json` = `8c32515`, health/login 200, `deploy/deploy.sh --check` in sync. Deploy/smoke logs: `deploy-8c32515.log`, `smoke-8c32515.log`.

## Fixes

### (a) Click a 3D component → clearly enlarge and zoom
- The building now opens with **no selection and overview camera** (previously the hosting platform was auto-selected and zoomed, masking the interaction).
- Clicking any component (larger raycast hit areas on the model bay) opens the right inspector, zooms the camera to it, dims the rest of the room to 10% and scales the selected model **1.95×** with a lift and amber selection ring.
- Clicking no longer toggles into read-only close-up directly; `Inspect close-up` is an explicit button. This removes the confusing click-again behaviour.

### (b) Right rail hidden until a component is clicked, and closeable
- Default View estate and both Enterprise Map lenses have **no right rail**; the canvas fills the page width (1153×718 at 1440 viewport in the seeded demo).
- Selecting a component opens the right rail and shrinks the canvas to 817×718 (a visible give-way to the inspector).
- `× Close details` button (and `Escape`) closes the rail, resets selection/zoom and restores the full-width building canvas.
- Closing from a close-up also returns to the full-width overview.

### (c) Right rail only shows what the firm actually has
- **Applications**: no longer enumerates every inherited/live/on-order app. Shows a compact summary — `N live · N inherited · N on order` — plus `Open Applications`. (Per-app detail stays in Applications, as built.)
- **Live integrations**: only lists other platforms that are actually **online** (live) and owned; on-order/provisioning or unowned catalogue platforms are excluded.
- **Legacy server room**: shows the three key inherited assets, with the remainder hidden behind a collapsed `View N more inherited assets` disclosure instead of a long list.
- Bays/zones continue to include only owned/provisioning platforms.

### (d) Firm name replaces hardcoded Quellis sign
- The back-wall sign and overlay kicker now use the team/firm name from the transformation payload (`map.company`), e.g. **AMPFIELD ENERGY** for the current Ampfield Energy team.
- Removed the hardcoded `QUELLIS ENERGY SYSTEMS · FIRM BUILDING` text.

### (e) Server room instead of an open frame
- Replaced the skeletal roof-frame shell with a cutaway **server room**:
  - solid back wall with baseboard, panel seams, wall-mounted cable trays, coloured cable runs, ventilation units and the firm sign;
  - solid left/right walls with a door (left) and glazed panel (right), lower wall cladding and top trim;
  - floor grid, ceiling soffits, recessed light strips and a clear cutaway front opening;
  - open rack bays (uprights, perforated back panel, top rail, accent strip) behind each zone's platform models;
  - larger platform models inside bays (0.38 scale) and larger hit areas.
- Operations lens reuses the same server-room/facility shell; no "Quellis" brand remains.

## Proof
- `scripts/prove_infrastructure_studio.py`: 8/8 pass — includes a real pointer click on the 3D canvas that opens the inspector (Cloud warehouse), verifies panel/canvas give-way, close restores 1153×718, firm name `Ampfield Energy`, no Quellis text, no individual app list, live-only integrations, close-up, Add/upgrade save/remove, responsive and fallback.
- `scripts/prove_cockpit_090.py`: 17 functional + 34 responsive checks pass — Enterprise Map starts with no inspector, firm-name kicker, Operations DSS/Sage details, closeable panel, Infrastructure legacy estate and 5 zones.
- `npm run lint`, `npm run build` pass.

## Screenshots
- `fix-view-estate.png` — default View estate, no right rail, full-width server-room building
- `fix-view-selected.png` — component selected: enlarged/zoomed, right rail open, live-only integrations and app summary
- `fix-view-closeup.png` — read-only close-up
- `fix-view-closed-again.png` — panel closed, canvas restored
- `fix-ops-overview.png` — Enterprise Map Operations lens, no default panel
- `fix-ops-role.png` — DSS role selected with requirements
- `fix-map-infra.png` — Enterprise Map Infrastructure lens, no default panel
