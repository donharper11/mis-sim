# Dashboard, decision-studio and Enterprise Map refinements (2026-12-25)

Builder implementation, verification and production release record. The launch-readiness
branch was deployed on 2026-12-25 via `deploy/deploy.sh`: code release commit **`674f7ad`**
(replacing production `010e957`), with the post-deploy docs/evidence commit kept in sync
on production. Deploy output and backup details are in
`findings/visual-refinements-2026-12-25/`.

## Requested refinements

1. **Dashboard:** make the firm index a prominent gauge/meter rather than a raw number, add
   a trend line chart showing every firm by round, and add bar charts and metric meters.
2. **IT Infrastructure and Applications:** stop showing the large “Strategic objectives
   unlock specialized systems” card before the navigational landing cards; bring the
   screens to life with interactive 3D visuals (servers, HP desktops, applications),
   click-to-buy/add actions, power toggles, status lights and monitor status.
3. **Enterprise Map:** add a more visual, interactive 3D mode while keeping the existing 2D
   map, flow lenses, drawer and pulse.

## What changed

### 0.9 dashboard

- `backend/app/transformation/competition_present.py` now emits `score_trend` (every
  student firm, opening round 0 through each closed round, with firm score, rank and
  share) and `share_trend` (every student firm plus both incumbents using the same
  base-unit-weighted share definition as the industry board), plus `closed_rounds`.
  These are read-only derivations from stored `TransformationRoundV1` rows; no engine,
  scoring or pack bytes changed.
- `frontend/src/components/CompetitionDashboardCharts.jsx` and its stylesheet add:
  - a semicircular **firm index gauge** with 0–100 scale, needle, opening value, delta
    versus the previous round, rank and standing;
  - an all-firm **trend line chart** across rounds with a **Firm index / Market share**
    toggle (market share includes the two incumbents), per-firm legend highlighting,
    hover/focus readout, opening point, closed-round markers and an “open” round guide;
  - four **perspective metric meters** with round-over-round deltas and a revenue,
    operating profit, market share and rank strip;
  - a **firm index bar chart** for every team, highlighting the student firm;
  - eight **operating meters** showing where key measures sit on their scales.
- `frontend/src/components/CompetitionCockpit.jsx` keeps the existing score summary, KPI
  grid, industry board, stakeholder strip and explanation drawers, and adds the new chart
  block above them. The dashboard topbar now shows the round rather than duplicating the
  raw firm-index number.

### IT Infrastructure and Applications

- `frontend/src/design/livePlanMarkup.js` now places the navigational landing cards first,
  followed by a **compact** single-line gated-systems notice (flex row, ~64px tall) and
  then a visual-studio slot. The notice keeps the phrase “Strategic objectives unlock
  specialized systems” so the existing objectives proof and student guidance remain
  intact.
- `frontend/src/design/planModel.js` adds quick actions for the visual studio —
  `planQuickAdd`, `planQuickRemove`, `planQuickConfigure` — which save through the same
  `saveMarket`/decision model as the Add wizard. Quick add/remove keeps the landing view
  open instead of jumping to the list view.
- `frontend/src/visuals/` adds a lazy-loaded React/Three.js **Decision Visual Studio**:
  - `DecisionVisualStudio.jsx` builds the showcase from live estate data: inherited
    devices (including **Dell PowerEdge servers** and **HP EliteDesk desktop PCs** on IT
    infrastructure; **Sage 300** and **Microsoft Excel and Access** on Applications), live
    and planned systems, and available options;
  - each device card has an SVG rendition with status LEDs/monitor text, a local power
    toggle (lights/screens switch on/off), and an action button (`Add to plan`, `Remove`,
    `View estate` or disabled `Needs objective` with Strategy guidance);
  - `DeviceStage3D.jsx` renders the selected device in an interactive Three.js scene with
    drag-to-rotate, click-to-toggle power, status screen textures, blinking LEDs, glow
    lights, cloud/database/network/AI/desktop/rack/application models, reduced-motion
    handling and a non-WebGL fallback;
  - power is explicitly labelled as a **visual preview only**; it does not change the
    firm score. Adding/removing a system writes the same plan decision as the wizard.
- `frontend/src/design/DesignScreen.jsx` and `dcRuntime.js` mount the studio through an
  `onVisualSlot` callback and a React portal into the design canvas shadow root, with the
  studio stylesheet carried inside the component so styling works inside shadow DOM. The
  bundle is lazy-loaded only on IT infrastructure and Applications.

### Enterprise Map

- `frontend/src/components/EnterpriseMap3D.jsx` is a lazy-loaded Three.js view built from
  the same map nodes, edges, positions, lenses and selected node state:
  - 3D node cards with status glow, text labels, curved flow lines and travelling pulses;
  - orbit drag, wheel zoom, hover cursor, node click opening the existing drawer;
  - lens and pulse controls apply in 3D, dimming unrelated nodes/flows.
- `frontend/src/pages/EnterpriseMap.jsx` keeps the 2D map as the default and adds an
  **Explore in 3D / 2D map** toolbar toggle. Existing 2D proofs and accessibility remain
  unchanged.

## Verification (builder/local)

All work was verified on disposable local SQLite stacks against seeded 0.9.0 data; no
production state, pack registries or production configuration were changed.

| Check | Result |
|---|---|
| Backend regression | `tests/test_dashboard_trend.py` 3 passed (all-team score trend, incumbent share trend sums to 1 per closed round, opening-only round handling) and targeted competition/calibration/AI/pack suites 62 passed. Full `make check`: **1154 passed, 49 skipped, all guards green** (759.90s). |
| Frontend lint/build | `npm run lint` clean; `npm run build` succeeds; Three.js is emitted as a separate lazy chunk (`three.module-*.js`). |
| New browser proof | `frontend/scripts/prove_visual_refinements.py` passed: dashboard gauge/trend/meters/bars plus market-share incumbents; infrastructure landing-first order, compact 64px gated notice, 3D canvas, HP EliteDesk/Dell PowerEdge cards, power toggle, add/remove and Configure options returning to the studio; Applications landing-first, Sage 300/Excel cards, power toggle and add/remove; Enterprise Map 48-node 2D default, 3D canvas, node click opening the drawer and return to 2D; 12 responsive checks at 1440/1280/1024/720 with zero overflow/offscreen/clipped controls. |
| Existing cockpit proof | `frontend/scripts/prove_cockpit_090.py` passed 10 functional + 12 responsive checks (opening round 1, post-close dashboard, drawers, strategy, debrief, all cockpit routes at 1440/1280/1024/720). |
| Existing decision-screen proof | `frontend/scripts/prove_decision_screens.py` passed on the 0.7/0.8 decision workspace with the visual studio added. |
| Existing Enterprise Map proof | `frontend/scripts/prove_enterprise_map.py` passed with the 2D default unchanged. |
| Existing responsive visual proof | `frontend/scripts/prove_responsive_visual.py` passed 96 route/viewport checks at 1440/1280/1024/720 with zero overflow/clipping, Inter/navy styling and no external fonts. |

Evidence: `findings/visual-refinements-2026-12-25/` (logs, responsive JSON, JPEG
screenshots and `SUMMARY.md`).

## Notes and limits

- 0.8.0 remains frozen and continues to use its original `Dashboard.dc.html`; the new
  dashboard charts target the live 0.9.0 `CompetitionCockpit`.
- Power toggles are local visual previews. The engine does not model device power state,
  so no score or persistence claim is made for them.
- Three.js adds a lazy-loaded ~554 KB minified chunk (137 KB gzip) only on IT
  infrastructure, Applications and the Enterprise Map 3D toggle. WebGL failure falls back
  to the SVG device illustration without breaking the cards or plan actions.
- Human acceptance gates remain last and are not self-awarded: PILOT-03 walkthrough,
  QA-05 final acceptance, independent AI/PACK sign-off, observed human pilot and formal
  sign-off on post-audit production changes.
