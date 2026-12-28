# Add/upgrade console close — 2026-12-28

Follow-up to the inspector close work: the Add or upgrade page now also has a visible, closeable right rail.

**Production:** code release `2fc9c71`; `/version.json` = `2fc9c71`, health/login 200, `deploy/deploy.sh --check` in sync. Deploy/smoke logs: `deploy-2fc9c71.log`, `smoke-2fc9c71.log`.

## What changed

- Added a high-contrast **`× Close`** button on the Add/upgrade right configuration console (`.studio-console`), styled identically to the View estate / Enterprise Map inspector close control: blue pill, white text, white border, shadow, hover/focus states.
- Closing the console:
  - removes it from the 3-column grid;
  - switches `.studio-command` to a 2-column layout (`rail + workbench`) so the 3D workbench expands into the freed width;
  - still keeps the selected platform, edits and plan tray intact.
- A **`Show configuration`** button appears in the workbench header whenever the console is closed; it restores the console with the same selected option and configuration.
- Responsive overrides keep the closed layout valid at 1024px (rail + world) and 760px (stacked).
- No backend, save, lifecycle or plan changes.

## Proof
- `scripts/prove_infrastructure_studio.py`: 8/8 pass — checks the Add/upgrade console close button is visible, labelled “Close”, ≥30px tall with solid blue background; closing removes `.studio-console` and widens the workbench canvas by >80px; `Show configuration` restores the console with Public cloud selected. All existing View estate, save/remove, responsive (1440/1366/1280/1024/720) and WebGL fallback checks still pass.
- `scripts/prove_cockpit_090.py`: 17 functional + 34 responsive checks pass.
- `npm run lint`, `npm run build` pass.

## Screenshots
- `console-close-open.png` — Add/upgrade workbench with visible `× Close` in the configuration console
- `console-close-closed.png` — console closed, workbench widened, `Show configuration` button visible
