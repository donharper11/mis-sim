# Dashboard, decision-flow and Enterprise Map refinements (2026-12-25)

Builder implementation, verification and production release record.

## Requested refinements and correction

1. **Dashboard:** make the firm index a prominent gauge/meter rather than a raw number, add
   a trend line chart showing every firm by round, and add bar charts and metric meters.
2. **IT Infrastructure and Applications:** keep the existing flow. The landing screen shows
   only the two navigational cards; **View Existing** shows the inherited/planned systems
   with device images; **Add a new…** keeps the existing three-step wizard and shows the
   images of the system being bought. The large gated-systems card and the added landing
   studio were removed after review.
3. **Enterprise Map:** keep the 2D interconnected map and its node drawer. The 3D preview
   belongs inside the drawer for the selected node, not as a replacement for the map.

## What changed

### 0.9 dashboard

- `backend/app/transformation/competition_present.py` emits `score_trend` (every student
  firm, opening round 0 through each closed round, with firm score, rank and share) and
  `share_trend` (every student firm plus both incumbents using the same base-unit-weighted
  share definition as the industry board), plus `closed_rounds`. These are read-only
  derivations from stored `TransformationRoundV1` rows; no engine, scoring or pack bytes
  changed.
- `frontend/src/components/CompetitionDashboardCharts.jsx` and its stylesheet add:
  - a semicircular **firm index gauge** with 0–100 scale, needle, opening value, delta
    versus the previous round, rank and standing;
  - an all-firm **trend line chart** across rounds with a **Firm index / Market share**
    toggle (market share includes the two incumbents), per-firm legend highlighting,
    hover readout, opening point, closed-round markers and an “open” round guide;
  - four **perspective metric meters** with round-over-round deltas and a revenue,
    operating profit, market share and rank strip;
  - a **firm index bar chart** for every team, highlighting the student firm;
  - eight **operating meters** showing where key measures sit on their scales.
- `frontend/src/components/CompetitionCockpit.jsx` keeps the existing score summary, KPI
  grid, industry board, stakeholder strip and explanation drawers, adding the chart block
  above them and showing the round in the dashboard topbar.

### IT Infrastructure and Applications — original flow preserved

- `frontend/src/design/livePlanMarkup.js` keeps the landing screen to the header and the
  two cards only: **View existing…** and **+ Add a new…**. The former landing studio slot
  and gated notice were removed. The gated-systems guidance now appears inside the Add
  wizard where “Needs objective” options are selected.
- Device images are rendered as pure SVG data URIs (`frontend/src/visuals/deviceGlyphSvg.js`
  using `deviceModelFor`) and appear where the existing flow already shows systems:
  - **View Existing** cards show a device image above the existing details;
  - the detail modal shows the device image in its header;
  - Add-wizard option cards show an image for each candidate system;
  - the selected-system summary in wizard setup steps shows the image of the system being
    configured (Public cloud, SAP S/4HANA Cloud, inherited systems, etc.).
- `frontend/src/design/planModel.js` enriches existing list items, wizard options, wizard
  selection and modal state with `glyphSrc`. The temporary landing quick-add/remove
  helpers and visual slot plumbing were removed so saves continue to go through the
  original wizard/modal → `saveMarket` path.
- `frontend/src/design/DesignScreen.jsx` and `design/dcRuntime.js` returned to their
  original mounting flow; no landing portal or extra slot remains.

### Enterprise Map — 2D map, drawer 3D preview

- `frontend/src/pages/EnterpriseMap.jsx` keeps the 2D map, flow lenses, pulse, selection
  and drawer as the only map view. The full-map 3D toggle (`EnterpriseMap3D`) was removed.
- Opening a node drawer now shows a lazy-loaded **inline 3D preview** of the selected node
  using the existing `DeviceStage3D` scene (lazy Three.js chunk): power on/off control,
  lights, status texture, drag-to-rotate and click-to-toggle power, with a non-WebGL SVG
  fallback. The preview is labelled “3D preview only” and does not change engine state.
- `frontend/src/pages/EnterpriseMap.css` carries the drawer-stage styles and fallback
  sizing; the obsolete full-map 3D styles were removed.

## Verification (builder/local)

Verified on disposable local SQLite stacks against seeded 0.9.0 / 0.7–0.8 workspaces.

| Check | Result |
|---|---|
| Backend regression | Backend unchanged since full gate: `tests/test_dashboard_trend.py` 3 passed; targeted competition/calibration/AI/pack suites 62 passed; full `make check` **1154 passed, 49 skipped, all guards green**. |
| Frontend lint/build | `npm run lint` clean; `npm run build` succeeds; Three.js is emitted as a separate lazy `DeviceStage3D` chunk. |
| New browser proof | `frontend/scripts/prove_visual_refinements.py` passed: dashboard gauge/trend/meters/bars; infrastructure landing exactly two cards, 12 image list cards, modal image, 8 image wizard options and selected-system image in setup; Applications landing exactly two cards, 9 image list cards, modal image, 21 image wizard options and selected-system image; Enterprise Map 48-node 2D map with drawer inline 3D canvas and power toggle; 30 responsive checks at 1440/1280/1024/720 with zero overflow/offscreen/clipped controls. |
| Existing cockpit proof | `frontend/scripts/prove_cockpit_090.py` passed 10 functional + 12 responsive checks. |
| Existing decision-screen proof | `frontend/scripts/prove_decision_screens.py` passed on the 0.7/0.8 decision workspace with the revised list/wizard images. |
| Existing Enterprise Map proof | `frontend/scripts/prove_enterprise_map.py` passed with the 2D map unchanged. |
| Existing responsive visual proof | `frontend/scripts/prove_responsive_visual.py` passed 96 route/viewport checks at 1440/1280/1024/720 with zero overflow/clipping, Inter/navy styling and no external fonts. |

Evidence: `findings/visual-refinements-2026-12-25/` (logs, responsive JSON, JPEG
screenshots and `SUMMARY.md`).

## Production release

- Initial launch-readiness release `674f7ad` (and docs sync `1991248`) replaced production
  `010e957` on 2026-12-25 with backups:
  `~/backups/mis-sim/mis_sim-20261225-215341-pre-674f7ad.dump` and
  `/var/www/backups/mis-sim-20261225-215350.tgz`.
- After review, the landing flow and Enterprise Map placement were corrected in code
  release **`c568c30`** (no backend changes), and the docs/evidence sync commit was deployed
  through `deploy/deploy.sh`; `deploy/deploy.sh --check` reports in sync. AI flags remain
  disabled, Northgate remains unregistered/unbound, and OPS alert destination remains
  unconfigured.

## Notes and limits

- 0.8.0 remains frozen and continues to use its original `Dashboard.dc.html`; the new
  dashboard charts target the live 0.9.0 `CompetitionCockpit`.
- Device images in list/wizard/modal are static SVG renditions. The interactive Three.js
  preview is in the Enterprise Map node drawer; power toggles are visual previews only and
  are not persisted to the engine.
- Human acceptance gates remain last and are not self-awarded: PILOT-03 walkthrough,
  QA-05 final acceptance, independent AI/PACK sign-off, observed human pilot and formal
  sign-off on post-audit production changes.
