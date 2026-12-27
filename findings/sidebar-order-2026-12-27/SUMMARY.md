# Sidebar navigation reorder (2026-12-27)

## Changes

- **React `DesignShell` and embedded `.dc.html` sidebars** now share the same order:
  1. Dashboard
  2. Enterprise map
  3. AI coach (0.9) / AI coach & interviews (0.8)
  4. Decisions:
     - Strategy
     - IT infrastructure
     - Applications
     - Data quality & governance
     - Training
     - Rollout
     - IT Powerhouse (when present)
     - IT Lab (when present)
  5. Ethics & challenges (0.9) / Inbox (0.8) — immediately above Marketplace
  6. Marketplace
  7. Business Units
- Embedded navigation is reordered deterministically by `dcRuntime.ensureChrome`
  (moves Data into Decisions, reorders the Decisions children, moves Inbox/Ethics after
  Decisions, places Coach before Decisions, Business Units after Marketplace).

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py` passed 16 functional + 34 responsive/tab checks, including exact
  React and embedded order assertions for top-level links and all eight Decisions items.
- Production release `9c7cd2e` deployed; `/version.json` = `9c7cd2e`, `/api/health` 200,
  `/login` 200.
- `quellis_transformation@0.9.0` unchanged.

Logs: `deploy-9c7cd2e.log`, `smoke-9c7cd2e.log`, `cockpit-proof.log`, `responsive-results.json`.
