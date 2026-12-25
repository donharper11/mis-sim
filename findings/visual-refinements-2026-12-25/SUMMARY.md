# Visual refinements evidence — 2026-12-25

Builder verification for the dashboard, IT Infrastructure/Applications visual studio and
Enterprise Map 3D refinements. Local disposable stacks only; production remains on
`010e957`.

## Implemented

- **0.9 dashboard (`CompetitionCockpit`)**: firm-index gauge, all-firm round trend with
  Firm index / Market share toggle (incumbents included in share view), perspective
  meters, operating meters, firm bar chart and stat strip. Backend adds read-only
  `score_trend`, `share_trend` and `closed_rounds`.
- **IT Infrastructure / Applications**: navigational landing cards first; compact 64px
  “Strategic objectives unlock specialized systems” notice after them; lazy-loaded
  Three.js interactive studio with SVG cards for inherited and available devices
  (Dell PowerEdge, HP EliteDesk, Sage 300, Excel, etc.), power previews, status lights and
  monitor text, quick add/remove through the saved plan model and Configure options
  returning to the studio.
- **Enterprise Map**: 2D default unchanged; “Explore in 3D” adds a lazy-loaded Three.js
  node/flow view with orbit, zoom, node selection into the existing drawer, lenses and
  pulse.

## Verification results

| Artifact | Result |
|---|---|
| `browser/results.json` (new `frontend/scripts/prove_visual_refinements.py`) | **PASS** — 4 functional checks + 12 responsive checks at 1440/1280/1024/720; zero overflow, zero clipped labels, zero offscreen interactive controls, zero page errors. Covers dashboard gauge/trend/meters/bars, infrastructure landing-first order + HP EliteDesk/Dell PowerEdge cards + power + add/remove + Configure round-trip, Applications landing-first + Sage/Excel cards + power + add/remove, Enterprise Map 48-node 2D default + 3D canvas + node click into drawer + return to 2D. |
| `prove-cockpit-090.log`, `cockpit-responsive-results.json` | **PASS** — 10 functional + 12 responsive checks on disposable SQLite (opening round 1 dashboard, round-2 results, drawers, strategy, debrief, all cockpit routes at 1440/1280/1024/720). |
| `prove-decision-screens.log` | **PASS** — existing 0.7/0.8 decision workspace proof with the visual studio added. |
| `prove-enterprise-map.log` | **PASS** — existing 2D Enterprise Map proof unchanged with the 3D toggle added. |
| `prove-responsive-visual.log`, `full-responsive-results.json` | **PASS** — 96 route/viewport checks at 1440/1280/1024/720; zero overflow/clipping, Inter/navy system, no external fonts. |
| `frontend-lint-build.log` | **PASS** — `npm run lint` clean; `npm run build` succeeded; Three.js is a separate lazy chunk. |
| `full-gate.log` | **PASS** — full backend `make check`: **1154 passed, 49 skipped** (333 warnings, 759.90s), all `check_*.py` guards green and fixture matrix passed. |
| Backend dashboard trend test | `backend/tests/test_dashboard_trend.py` 3 passed (all-team score trend, share trend closes to 1 with incumbents, opening-only round handling); targeted competition/AI/pack suites 62 passed. |
| 3D stage pixel sanity | Stage screenshot diff: power on→off changed 20.8% of stage pixels; drag-rotate changed 7.4%, confirming the WebGL monitor/LED scene renders and responds to controls. |

## Screenshots

- `browser/dashboard.jpg`, `browser/dashboard-charts.jpg`
- `browser/infrastructure-studio.jpg`
- `browser/applications-studio.jpg`
- `browser/enterprise-map-3d.jpg`

## Production deployment — 2026-12-25

- Deployed code release: **`674f7ad`** via `deploy/deploy.sh` (exit 0) on 2026-12-25 at
  `21:53:35+08:00`. Production before release: `010e957`.
- The release includes all five launch-readiness commits ahead of `010e957`: QA-03, seeded
  demo/OPS tooling, AI launch surfaces (all `AI_*_ENABLED=false` on the running API),
  the Northgate pack files (not registered or bound), and the visual refinements.
- Automatic database backup before API rebuild:
  `/home/ubuntu/backups/mis-sim/mis_sim-20261225-215341-pre-674f7ad.dump`.
- Automatic relay backup before frontend publish:
  `/var/www/backups/mis-sim-20261225-215350.tgz`.
- Verification: `/version.json` = `674f7ad`; `/api/health` = 200; `/login` = 200;
  `deploy.sh --check` = in sync; `mis-sim-api-1` and `mis-sim-db-1` healthy; live
  `CompetitionCockpit`, `DecisionVisualStudio`, and `three.module` assets return HTTP 200;
  running API has `AI_PRIMARY_ENABLED=false`, `AI_FALLBACK_ENABLED=false`,
  `AI_LOCAL_ENABLED=false`. Full deploy output: `deploy-674f7ad.log`.
- Production M2-301 password was rotated (OPS-05), so no authenticated production login
  smoke was performed; public/build smoke was used instead.

## Limits

- 0.8.0 `Dashboard.dc.html` stays frozen; the new dashboard charts target the live 0.9
  `CompetitionCockpit`.
- Power toggles are visual previews only and are not persisted to the engine.
- Three.js is loaded only on the decision studio pages and when 3D is opened on the
  Enterprise Map; WebGL failure falls back to the SVG device illustration without
  breaking plan actions.
- Human gates (PILOT-03 walkthrough, QA-05, independent AI/PACK review, observed pilot and
  formal sign-off) remain open and are not self-awarded.
