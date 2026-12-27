# UI headers, Business Units and Ethics & challenges layout — 2026-12-27

## Changes

- **Ethics & challenges page**
  - Replaced the oversized single-column challenge card with a readable two-pane layout:
    left **Scenario** (metadata, title, round, prompt, **Facts**) and right **Your response**
    (saved response, **Choose a response** options, optional note, save action).
  - Reduced the page header to a compact standard bar and aligned the header/cards to a
    1080 px reading column.
- **Standard topbar and page headers**
  - React `DesignShell` pages now use the same topbar structure as the `.dc.html` design
    screens: case label, team/strategy, IT budget, decisions lock and round chip.
  - Dashboard, Strategy and Enterprise map now have the standard blue-icon page header
    with a 20 px title and brief subtitle below; removed the old `cc-topbar`
    (“Competition cockpit / Rank / share / Budget left”) and Enterprise map's custom
    `Enterprise Nervous System` heading.
  - Removed duplicate page padding in the competitive cockpit content.
- **Business Units**
  - Moved the old Research item below Marketplace in the sidebar (React and embedded
    `.dc.html` navigation) and renamed it **Business Units** with a building icon.
  - Landing page header is **Business Unit Profiles**; unit view header and landing card are
    **Department briefs**. Reports Unit KPI button/dialog and Orientation copy follow the
    same naming.
- **Production delivery**
  - Relay nginx HTML caching was corrected before this release (`Cache-Control: no-store,
    no-cache, must-revalidate` for HTML/SPA routes; immutable hashed assets retained) so
    browsers do not keep stale app shells after deployments.

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py`: 15 functional checks + 32 responsive/tab checks at
  1440/1280/1024/720 passed, including two-pane Scenario/Your response separation, standard
  headers on Dashboard/Strategy/Enterprise map, Business Units after Marketplace, and
  Department brief labels/dialog.
- Production release `a51b889` deployed; `/version.json` = `a51b889`, `/api/health` 200,
  `/login` 200 with `Cache-Control: no-store, no-cache, must-revalidate`.
- `quellis_transformation@0.9.0` content/digest unchanged.

Logs: `deploy-a51b889.log`, `smoke-a51b889.log`, `cockpit-proof.log`, `responsive-results.json`.
