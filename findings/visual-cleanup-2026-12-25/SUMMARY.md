# Visual cleanup — 2026-12-25 — evidence summary

Cleanup of image choices/overflow, Strategy organisation, Rollout naming, IT Powerhouse
and Marketplace cards. No backend changes; no page structure changes except Strategy
tabs (`Strategy | Objectives`).

## Proof results

| Artifact | Result |
|---|---|
| `prove-visual-refinements.log`, `browser/results.json` | **PASS** — 5 functional + 36 responsive checks at 1440/1280/1024/720; zero overflow/clipping; Applications/Infrastructure image lists/modals/wizards, Rollout landing dual cards plus the new wizard (Application / IT infrastructure radios, dropdown picker, rollout settings, review; no Applications / IT infrastructure guide links), Enterprise Map 2D + 3D preview. |
| `prove-powerhouse.log` | **PASS** (bugfix rerun) — 11 checks, 6 responsive measurements; **Implement a new program** labels, compact image cards, 920 px details dialog, targets, 2-per-round limit, cancel/active/expired, repeat 0.60×, calendar, Debrief; assertions added that all shop cards, existing-table rows, calendar cards and post-save shop cards have loaded images. |
| `prove-lab.log` | **PASS** (final rerun) — 11 checks, 6 responsive measurements; every opened Lab module detail shows a loaded large illustration; LB-01..LB-04 list/detail images persist through saves, lifecycle, prerequisites, replays and Debrief. |
| `prove-objectives.log` | **PASS** — 9 checks, 9 responsive measurements; Strategy | Objectives tabs on the 0.8 Strategy screen, max-3 selection, save/reload, gates, derived advantage. |
| `prove-cockpit-090.log`, `cockpit-responsive-results.json` | **PASS** — 10 functional + 12 responsive checks; 0.9 Strategy | Objectives tabs, objective save, strategy change, round close, drawers and Debrief. |
| `prove-ch2.log` | **PASS** — 9 checks, 6 responsive measurements; compact Marketplace cards keep role chips (Power BI `MIS`, derived `DSS-enabled`/`ESS-enabled`), applications wizard/cards and Debrief. |
| `prove-rollout.log` | **PASS** — View existing rollout plans, list modal, and a full new Rollout wizard save on the 0.7 stack (radio → dropdown → rollout settings → review → saved card with loaded image and editable modal). |
| `browser-image-checks.log`, `browser/powerhouse-*.png`, `browser/rollout-wizard-step1.jpg`, `rollout-wizard-step2.jpg`, `rollout-wizard-step3.jpg`, `rollout-list-after-save.png` | **PASS** — all images loaded across Applications, Infrastructure, Training, Lab, Powerhouse and Marketplace; no item name rendered inside SVG text; bugfix browser sweep confirmed 9/9 shop images, 3/3 existing-row images, 1/1 calendar image, no `buy` text on Powerhouse; Rollout wizard screenshots show the radio/dropdown, settings and review steps with the selected-system image. |
| `frontend-lint-build.log` | **PASS** — `npm run lint` clean, `npm run build` succeeded. |
| Backend | Unchanged; prior full gate (1154 passed, 49 skipped, all guards green) remains applicable. |
| Production deployment | **Deployed** at `2fbdbb4`, bugfix **`35b1561`**, and follow-up **`8dc9009`** on 2026-12-26; frontend-only, relay backups `/var/www/backups/mis-sim-20261226-143335.tgz`, `/var/www/backups/mis-sim-20261226-153105.tgz` and `/var/www/backups/mis-sim-20261226-172729.tgz`; smoke checks 200 and `deploy.sh --check` in sync after docs sync. |

## Screenshots and artifacts

- `browser/applications-landing.jpg`, `applications-list.jpg`, `applications-modal.jpg`,
  `applications-wizard-options.jpg`, `applications-wizard-step1.jpg`,
  `applications-excel-modal.png`, `applications-wizard.png`
- `browser/infrastructure-list.jpg`, `infrastructure-modal.jpg`,
  `infrastructure-wizard-options.jpg`, `infrastructure-wizard-step1.jpg`,
  `infrastructure-plant-modal.png`, `infrastructure-wizard.png`
- `browser/training-list.png`, `browser/rollout-landing.jpg`, `rollout-list.jpg`
- `browser/rollout-wizard-step1.jpg`, `browser/rollout-wizard-step2.jpg`,
  `browser/rollout-wizard-step3.jpg`, `browser/rollout-list-after-save.png`
- `browser/lab-list.png`, `browser/lab-detail.png` (updated with the large detail illustration)
- `browser/powerhouse-landing.png`, `powerhouse-shop.png`, `powerhouse-modal.png`
- `browser/market-list.png`, `browser/market-modal.png`
- `browser/strategy-tab-strategy.png`, `strategy-tab-objectives.png`, plus
  `strategy-720/1024/1280/1440.png`
- `browser/dashboard.jpg`, `dashboard-charts.jpg`, `enterprise-map-drawer.jpg`,
  `browser/results.json`

## Notes

- **Microsoft Excel and Access** remains one baseline application in the 0.9.0 pack.
  Splitting it into two baseline assets would change the digest-bound pack identity and
  the baseline map/edges; it is left as a future pack-version change. Its image and card
  wrapping are fixed.
- No item names are drawn inside SVG pictures. Short fixed art labels remain (for example
  `SHEETS`, `SRV`, `AI`, `EDGE`); cards and buttons still expose the full accessible name.
- Rollout stays tied to systems planned this round and no longer links out to Applications
  or IT Infrastructure: **+ Plan a new rollout** opens a three-step wizard (Application /
  IT infrastructure radio, dropdown of available or already-planned systems, rollout
  settings, review, **Save rollout plan**). Saving adds/updates the round's `model_buy`
  decision (preserving tier, add-ons and training when updating a planned system);
  inherited and already-live systems remain ineligible. Training stays on Training.
- Production release **`2fbdbb4`** deployed 2026-12-26 14:33:29 +08:00 via
  `deploy/deploy.sh` (production before: `5a90501`; backend unchanged, frontend only).
  Relay backup: `/var/www/backups/mis-sim-20261226-143335.tgz`. Public smoke:
  `/api/health` 200, `/login` 200, `/version.json` = `2fbdbb4`, and deployed lazy assets
  served the new Rollout/Powerhouse/Market templates.
- **Bugfix release `35b1561`** deployed 2026-12-26 15:30:58 +08:00 via `deploy/deploy.sh`
  (production before: `6698909`; backend unchanged, frontend only). Relay backup:
  `/var/www/backups/mis-sim-20261226-153105.tgz`. Public smoke: `/api/health` 200,
  `/login` 200, `/version.json` = `35b1561`; deployed `DesignScreen` asset contains both
  real SPA link paths and the `Powerhouse.dc` asset contains `Implement a new program`
  (10), no purchase labels (0), and `glyphByKey`/`glyphSrc` for list/calendar images.
  Docs/evidence sync commit deployed; `deploy/deploy.sh --check` reports in sync. See
  `deploy-35b1561.log`.
- **Follow-up release `8dc9009`** deployed 2026-12-26 17:27:23 +08:00 via `deploy/deploy.sh`
  (production before: `c3cea1b`; backend unchanged, frontend only). Relay backup:
  `/var/www/backups/mis-sim-20261226-172729.tgz`. Public smoke: `/api/health` 200,
  `/login` 200, `/version.json` = `8dc9009` (`built_at` 17:27:29 +08:00); deployed
  `DesignScreen-Cnjn8pCF.js` served 200 and contained `Save rollout plan`,
  `Select an application` and `Select IT infrastructure` with no guide links; `Rollout.dc`
  and `Lab.dc` served 200; `Lab.dc-BCVGzcHQ.js` contained `Lab illustration`. Logs:
  `deploy-8dc9009.log`, `smoke-8dc9009.log`. Docs/evidence sync commit deployed and
  `deploy/deploy.sh --check` reports in sync.
