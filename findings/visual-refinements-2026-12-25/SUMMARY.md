# Visual refinements evidence — 2026-12-25

Builder verification for the dashboard refinements, the corrected decision-screen flow
(IT Infrastructure and Applications) and the Enterprise Map drawer 3D preview.

## Implemented

- **0.9 dashboard (`CompetitionCockpit`)**: firm-index gauge, all-firm round trend with
  Firm index / Market share toggle (incumbents included in share view), perspective
  meters, operating meters, firm bar chart and stat strip. Backend adds read-only
  `score_trend`, `share_trend` and `closed_rounds`.
- **IT Infrastructure / Applications — original flow preserved**:
  - landing shows only the two navigational cards;
  - View Existing lists every inherited/planned system with its device image;
  - the detail modal shows the device image;
  - the existing Add wizard shows an image on every option and on the selected-system
    summary during setup;
  - the gated-systems guidance lives in the Add wizard, not on the landing page.
- **Enterprise Map**: 2D map remains the only map view; clicking a node opens the existing
  drawer, which now contains a lazy-loaded inline 3D preview with power controls and a
  non-WebGL fallback.

## Verification results

| Artifact | Result |
|---|---|
| `browser/results.json` (updated `frontend/scripts/prove_visual_refinements.py`) | **PASS** — 4 functional checks + 30 responsive checks at 1440/1280/1024/720; zero overflow, zero clipped labels, zero offscreen interactive controls, zero page errors. Covers dashboard; infrastructure landing exactly 2 cards, 12 image list cards, modal image, 8 image wizard options and setup selection image; Applications landing exactly 2 cards, 9 image list cards, modal image, 21 image wizard options and setup selection image; Enterprise Map 48-node 2D map with drawer inline 3D canvas and power toggle. |
| `prove-cockpit-090.log`, `cockpit-responsive-results.json` | **PASS** — 10 functional + 12 responsive checks on disposable SQLite (dashboard unchanged). |
| `prove-decision-screens.log` | **PASS** — existing 0.7/0.8 decision workspace proof with the revised list and wizard images. |
| `prove-enterprise-map.log` | **PASS** — existing 2D Enterprise Map proof with the drawer 3D preview. |
| `prove-responsive-visual.log`, `full-responsive-results.json` | **PASS** — 96 route/viewport checks at 1440/1280/1024/720; zero overflow/clipping, Inter/navy system, no external fonts. |
| `frontend-lint-build.log` | **PASS** — `npm run lint` clean; `npm run build` succeeded; Three.js is a separate lazy `DeviceStage3D` chunk. |
| `full-gate.log` | **PASS** — backend unchanged since full `make check`: **1154 passed, 49 skipped**, all `check_*.py` guards green. |
| Backend dashboard trend test | `backend/tests/test_dashboard_trend.py` 3 passed; targeted competition/AI/pack suites 62 passed. |

## Screenshots

- `browser/dashboard.jpg`, `browser/dashboard-charts.jpg`
- `browser/infrastructure-landing.jpg`, `browser/infrastructure-list.jpg`,
  `browser/infrastructure-modal.jpg`, `browser/infrastructure-wizard-options.jpg`,
  `browser/infrastructure-wizard-step1.jpg`
- `browser/applications-landing.jpg`, `browser/applications-list.jpg`,
  `browser/applications-modal.jpg`, `browser/applications-wizard-options.jpg`,
  `browser/applications-wizard-step1.jpg`
- `browser/enterprise-map-drawer.jpg`

## Production deployment — 2026-12-25

- Initial launch-readiness release: code release **`674f7ad`** via `deploy/deploy.sh`
  (exit 0), followed by docs sync `1991248`; production before release was `010e957`.
  Backups: `/home/ubuntu/backups/mis-sim/mis_sim-20261225-215341-pre-674f7ad.dump`,
  `/var/www/backups/mis-sim-20261225-215350.tgz`; full output `deploy-674f7ad.log`.
- Post-review correction: code release **`c568c30`** restored the original decision
  landing flow, moved images into existing list/modal/wizard surfaces, removed the
  full-map 3D mode, and added the 3D preview to the Enterprise Map drawer. The
  docs/evidence commit was deployed with `deploy/deploy.sh`; backend was unchanged and
  not rebuilt. `deploy/deploy.sh --check` reports in sync.
- Running API keeps `AI_PRIMARY_ENABLED=false`, `AI_FALLBACK_ENABLED=false`,
  `AI_LOCAL_ENABLED=false`; Northgate remains unregistered/unbound and OPS alert
  destination remains unconfigured.
- Production M2-301 password was rotated (OPS-05), so no authenticated production login
  smoke was performed; public/build smoke and disposable-stack proofs were used.

## Limits

- 0.8.0 `Dashboard.dc.html` stays frozen; the new dashboard charts target the live 0.9
  `CompetitionCockpit`.
- Device images in list/wizard/modal are static SVG renditions. The interactive Three.js
  scene appears in the Enterprise Map drawer; its power toggle is a visual preview only
  and is not persisted to the engine.
- Human gates (PILOT-03 walkthrough, QA-05, independent AI/PACK review, observed pilot and
  formal sign-off) remain open and are not self-awarded.
