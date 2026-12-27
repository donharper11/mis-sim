# Firm index gauge pointer/value overlap fix (2026-12-27)

## Fix

- The Firm index gauge on Dashboard → Overview positioned its `41.0%` value as an absolute
  overlay at the bottom of the gauge, covering the central needle hub and pointer base.
- The SVG viewBox is now cropped to the gauge itself (`0 0 284 152`) and `.dash-gauge-value`
  flows below the SVG as a centered static block, so the needle hub and center pointer are
  fully visible above the value.
- `prove_cockpit_090.py` adds a geometry assertion that the SVG hub circle's bottom edge stays
  above the value text.

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py`: 16 functional checks + 34 responsive/tab checks passed; the gauge
  hub/value clearance assertion passed.
- Production release `e10865a` deployed; `/version.json` = `e10865a`, `/api/health` 200,
  `/login` 200.
- `quellis_transformation@0.9.0` unchanged.

Logs: `deploy-e10865a.log`, `smoke-e10865a.log`, `cockpit-proof.log`, `responsive-results.json`.
