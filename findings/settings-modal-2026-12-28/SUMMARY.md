# Add/upgrade large settings modal — 2026-12-28

**Production:** code release `3062380` (rail toolbar overlap fix; modal introduced in `10753f9`); `/version.json` = `3062380`, health/login 200, `deploy/deploy.sh --check` in sync. Deploy/smoke logs: `deploy-3062380.log`, `smoke-3062380.log`.

## Decision

Chose the **optional large-panel modal** over auto-opening a modal on every left-rail click.

- Selecting a platform in the left rail still opens the persistent right rail (context, lifecycle, facts, quick edits).
- A visible **`Open settings in large panel`** button in the right rail opens a large modal with the same settings.
- Auto-modal on every click was rejected because the left rail is also used to browse Live/Locked platforms and compare options; a modal every click would interrupt browsing, hide context and add a close step for inspect-only platforms.

## What changed

- The entire right-rail configuration body is rendered through one shared `renderSettings()` function, so the rail and modal always read and edit the same draft state (`addons`, `tierKey`, purchase fields, plan actions) with no duplicate state.
- Added **`Open settings in large panel`** button in the right configuration console (for editable platforms) and an accessible modal dialog (`role="dialog"`, `aria-modal="true"`, `aria-label="Platform settings"`):
  - width up to 960px (vs 304px rail), max-height 88vh;
  - module cards use a 2-column grid (458px each at 1440 viewport), giving sliders and dynamic costs much more room;
  - modal header with platform name + visible blue **`× Close`** pill;
  - footer note “Changes stay in this round’s draft until you save the plan.” + **`Done`** button;
  - closes via Done, `× Close`, Escape, or clicking the backdrop;
  - closes automatically if the page switches between View estate and Add/upgrade.
- The rail Close button and `Open settings in large panel` now live in one top toolbar row (`studio-console__toolbar`) instead of the close button floating absolutely over the expand button; proof asserts their bounding boxes do not overlap.
- Right rail, plan tray, save/remove behaviour and all validation unchanged.

## Proof
- `scripts/prove_infrastructure_studio.py`: 8/8 pass — verifies the expand button is visible; modal opens with width at least rail + 300px; 4 modules in a 2-column grid; Close settings removes the dialog and keeps the rail; reopening at Integration 50% / Analytics 75% shows matching live costs `$30k/$3k` and `$60k/$6k`; Done closes the dialog; all existing card/cost, save/remove, responsive and fallback checks pass.
- `scripts/prove_cockpit_090.py`: 17 functional + 34 responsive checks pass.
- `npm run lint`, `npm run build` pass.

## Screenshots
- `settings-rail-open.png` — right rail with `Open settings in large panel` button
- `settings-modal.png` — 960px modal with two-column module cards, sliders and live costs
