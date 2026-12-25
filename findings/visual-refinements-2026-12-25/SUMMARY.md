# Visual refinements evidence — 2026-12-25

Builder verification for the dashboard refinements, the corrected decision-screen flow
(IT Infrastructure and Applications), the restored Rollout dual landing pattern and the
Enterprise Map drawer 3D preview.

## Implemented

- **0.9 dashboard (`CompetitionCockpit`)**: firm-index gauge, all-firm round trend with
  Firm index / Market share toggle (incumbents included in share view), perspective
  meters, operating meters, firm bar chart and stat strip. Backend adds read-only
  `score_trend`, `share_trend` and `closed_rounds`.
- **IT Infrastructure / Applications — original flow preserved and Applications cleaned**:
  - landing shows only the two navigational cards (the IT Powerhouse modifiers strip now
    appears only in list/wizard views, never on landing);
  - the legacy 0.8 Applications blocks (Bullwhip Index, CRM capabilities, System roles,
    Vendor demos) were removed from the Applications workspace; Ch9/Ch2 diagnostics remain
    on Dashboard, Enterprise Map and Debrief;
  - View Existing lists only the firm's inherited/in-plan applications with images; no
    available-options catalogue or separate roles card is shown below. Applications carry
    their own role chips (`TPS`, `MIS`, `DSS`, `ESS`, `KMS`, CRM tags) where the pack
    provides them;
  - the detail modal shows the device image and role chips where applicable;
  - the existing Add wizard shows an image and role chips on every option and on the
    selected-system summary during setup;
  - the gated-systems guidance lives in the Add wizard, not on the landing page.
- **Rollout**: restored the dual landing-card pattern: **View new-system rollout plans** and
  **+ Plan a new system**. The second card opens a guide dialog explaining that new systems
  are planned on Applications or IT infrastructure (with links to both), keeping rollout
  limited to new systems. Rollout list/empty state also offers the guide; the inaccurate
  capital/operating cost note was replaced with rollout-specific copy.
- **Enterprise Map**: 2D map remains the only map view; clicking a node opens the existing
  drawer, which now contains a lazy-loaded inline 3D preview with power controls and a
  non-WebGL fallback.

## Verification results

| Artifact | Result |
|---|---|
| `browser/results.json` (updated `frontend/scripts/prove_visual_refinements.py`) | **PASS** — 5 functional checks + 36 responsive checks at 1440/1280/1024/720; zero overflow, zero clipped labels, zero offscreen interactive controls, zero page errors. Covers dashboard; infrastructure landing exactly 2 cards with no modifier strip, 12 image list cards, modal image, wizard options and setup selection image; Applications landing exactly 2 cards with no legacy blocks, 9 image list cards with own role chips, modal image, 21 image wizard options and setup selection with role chips; Rollout landing dual cards (View + Plan a new system), guide dialog links, list empty CTA and rollout-specific copy; Enterprise Map 48-node 2D map with drawer inline 3D canvas and power toggle. |
| `prove-cockpit-090.log`, `cockpit-responsive-results.json` | **PASS** — 10 functional + 12 responsive checks on disposable SQLite (dashboard unchanged). |
| `prove-decision-screens.log` | **PASS** — existing 0.7/0.8 decision workspace proof with the revised list and wizard images. |
| `prove-rollout.log` | **PASS** — Rollout proof with new-systems-only scope and dual landing cards. |
| `prove-objectives.log` | **PASS** — 9 checks + 9 responsive measurements; Applications wizard gated notice and three gated options, unlock/save, Marketplace, map, instructor close, Strategy/Dashboard/Debrief. |
| `prove-ch2.log` | **PASS** — 9 checks + 6 responsive measurements; clean Applications landing, TPS/MIS/DSS/ESS/KMS chips on wizard options, derived DSS/ESS on Power BI card + Marketplace, Enterprise Map and Debrief diagnostics. |
| `prove-ch9.log` | **PASS** — 13 checks + 9 responsive measurements; clean Applications workspace, API signal-sharing refusal/persistence, Salesforce CRM role chip, Dashboard/Enterprise Map/Debrief Bullwhip and CRM diagnostics. |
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
- `browser/rollout-landing.jpg`, `browser/rollout-guide.jpg`, `browser/rollout-list.jpg`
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
- Applications/Rollout cleanup: code release **`b3a30f2`** removed the legacy Applications
  Bullwhip/CRM/System-roles/Vendor-demos blocks, moved the Powerhouse strip off landing,
  added own-chip role tags on application cards/wizard, and restored the Rollout
  dual-card landing with the Plan-a-new-system guide. Its docs/evidence sync commit was
  published with `deploy/deploy.sh` (backend unchanged, not rebuilt); `deploy.sh --check`
  reports in sync.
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
