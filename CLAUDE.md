# MIS Simulation — Build Status & Context

> Historical UI notes below. Current status is in [BATTLECARD.md](BATTLECARD.md),
> [TODO.md](TODO.md), and the [paused handoff](handoffs/readiness-2026-10-06/NEXT-AGENT.md).
> **Design (2026-12-08):** the UI uses the Atlassian-style look ported from
> `~/projects/aide-platform` (`src/theme/aide-theme.css`): Inter served locally,
> navy text `#172b4d`, one blue accent `#0c66e4`, light sidebar, white top bar,
> hairline borders, no table zebra. Barlow/teal-navy/green below is history; do
> not restore it or any external Google Fonts request.
> **Deployment:** live at https://mis-sim.camdani.com. API = `docker compose` on
> this host (port 8211, frp tunnel `~/.config/frpc-mis-sim.toml`); frontend =
> `frontend/dist` copied to `/var/www/mis-sim` on the relay `47.86.57.36`
> (`ssh -i ~/.ssh/alibaba2.pem root@…`). Rebuild the API image after backend changes.
> **Database (2026-12-10):** Postgres is published on 127.0.0.1 only (port 5440); its
> password is in the git-ignored `.env` (`POSTGRES_PASSWORD`, `DATABASE_URL`), with no
> default in `docker-compose.yml`. Never print it. Demo users need `MIS_SIM_ALLOW_DEMO_USERS=1`.
> **Dashboard charts (2026-12-10):** done — firm score and operating margin by round,
> scorecard sparklines, adoption by unit (`frontend/src/components/DashboardCharts.jsx`,
> plain SVG, data from the dashboard API's per-round `history`). The "deferred" notes
> below are history.
> Adoption share (segment share × Bass adoption pool) is approved in
> `design/09-transformation-sim-spec.md` S19 but not implemented yet; do not show it as real.

## Current build state (2026-12-25)

- **Live case:** Quellis Energy Systems on **`quellis_transformation` 0.9.0**, **10 rounds**,
  deployed 2026-12-25 at the exact audited commit `010e957`. Production Sections A/B remain
  active on 0.8.0 at clean round 1; C and Showcase S are archived on 0.8.0; old Section D is
  archived (data preserved); **Section E (0.9.0 Latest)** is active round 1 of 10 for
  continued demo/observation with six opening-company teams and `M2-301` on Ampfield Energy.
  `0.7.0` remains the frozen calibration baseline; 0.8.0 remains byte-frozen. Legacy
  `quellis_energy` 0.3.1 and isolation fixture remain for compatibility/tests.
- **Competitive 0.9.0 released:** independent audit of `010e957` is **PASS** (no findings
  open); user accepted model semantics, plant constants (`conversion_fixed = 1.4`,
  `unit_run_base = 2.9`) and 41/41 calibration on 2026-12-25. See
  `docs/competitive-0.9.0-release-record-2026-12-25.md` and
  `docs/launch-readiness-2026-12-25.md`. `deploy/deploy.sh --check` reports in sync at
  `010e957`.
- **Launch-readiness first wave (2026-12-25):** QA-03 contract residues closed; 0.9
  rival-team round helper (`backend/scripts/advance_pilot_round.py` + `pilot_common.py`)
  and seeded demo section tool (`backend/scripts/seed_demo_section_090.py`) implemented and
  verified through 6 rounds plus a full 10-round automated check on disposable SQLite and
  PostgreSQL; healthcheck now supports alert webhooks/email and auto-restarts unhealthy
  mis-sim containers, and compose/running containers use `restart: unless-stopped` (alert
  destination/credentials still need configuration); sections are capped at 10 teams /
  60 students based on QA-08.
- **Student UI:** transformation views mount design-canvas screens in
  `frontend/src/design/screens/` through `DesignScreen` + `dcRuntime` (shadow root):
  Dashboard, Research, Strategy, IT infrastructure, Applications, Training, Rollout,
  Marketplace, Data hub, plus the React **Enterprise map** at `/map` and **Debrief** at
  `/debrief`. The 0.9 competitive section adds the `CompetitionCockpit`. Navigation
  includes Enterprise map and Debrief links. Fonts/colors: locally served Inter, navy
  `#172b4d`, blue `#0c66e4` (Atlassian-style); no external font requests. The
  Barlow/Google Fonts/teal notes later in this file are history.
- **Decision content:** four strategies; 28 options split into shared enterprise
  infrastructure vs department applications; shared add-on sliders (0–100, cost and effect
  move together); Rollout for new systems only; Training for new and existing systems;
  explicit capital-over-lead-time and per-round operating cost semantics.
- **Verification:** full backend gate includes pytest + all guards + fixture matrix, with
  dedicated disposable PostgreSQL targets when env URLs are supplied; browser proofs in
  `frontend/scripts/` include `prove_b6.py` (full ten-round rehearsal),
  `prove_responsive_visual.py` (96 route/viewport checks), `prove_cockpit_090.py`,
  `prove_enterprise_map.py`, decision/training/rollout/wizard/slider proofs. Current
  evidence reports are linked from `README.md` / `TODO.md`.
- **Launch feature scope implemented (2026-12-25):** AI-01–04 are implemented and verified
  with deterministic tests, a live local-LiteLLM/Qdrant probe and a browser proof: provider
  adapter/wiring disabled by default, student `/coach` textbook coach (chapter-filtered
  `mis_textbook`) and stakeholder interviews, grounded debrief narration with chapter links,
  and refreshed grounding/policy/adversarial checks. PACK-01/03/04 are implemented as the
  `northgate_appliances` light-manufacturing vertical with validation, six-round replay,
  calibration and digest/isolation checks; it is not registered or bound in production.
  **Still open:** OPS alert destination/credentials configuration (deferred by user), the
  production rollout decision, and the human gates which remain deliberately last
  (seeded rerun is done; PILOT-03 human walkthrough, QA-05 final acceptance, independent
  AI/PACK review, observed human pilot and formal sign-off on post-audit production
  changes). Student password self-service is not offered; instructor reset to student ID
  remains the process. QA-08 and OPS-05 are complete. Do not claim independent acceptance
  from builder logs.

## Project Overview
Markstrat-style MIS simulation app. React frontend (Vite + Ant Design) with a Python backend.
The UI is being iteratively refined to match a set of sample screenshots in `sample_screen_images/`.

## What Has Been Completed (UI Refinement Rounds 1 & 2)

### Round 1 (prior commits)
- Green primary action buttons, rounded corners (4px radius), card shadows
- Sidebar with lucide icons for nav items, teal-navy color scheme
- Phase-based sidebar navigation with numbered/icon items
- Modal-based application editing (replaced separate detail page)
- Antd Slider for rollout controls (replaced radio buttons)

### Round 2 (commit `2f73b9e`)
- **A. Font**: Switched to Barlow Semi Condensed via Google Fonts (`index.html` link + `theme.css` var)
- **B. Page titles**: Topbar h1 → 28px/600, section h2s → 17px
- **C. Table striping**: Alternating row colors on `.setup-table` and `.detail-table`
- **D. Page icons**: Topbar shows lucide icon next to page title. `Shell.jsx` has `viewIcons` map → passes `pageIcon` prop to `AppShell.jsx`
- **E. Rollout cards**: Refactored `RolloutSlider.jsx` from flat 4-column grid rows to 3-column card layout (icon + label + numeric 0-100 slider + live description + cost/coverage + budget input)
- **F. Centered buttons**: Modal, wizard, and rollout action buttons are centered. Rollout has "Reset" + "Save Changes" buttons
- **G. Dashboard charts**: Deferred (donut/line/bar charts not yet implemented)

## What Remains

### Deferred from Round 2
- **Dashboard charts** — The Dashboard page currently shows placeholder cards. The sample images (`sample1.png`, etc.) show donut charts, line charts, and bar charts. These are deferred to a future iteration.

### Known Items to Verify Against Sample Images
- Compare all pages against `sample_screen_images/` for any remaining gaps
- Mobile responsiveness at 720px breakpoint (cards stack, sidebar collapses)
- Font rendering — Barlow Semi Condensed should appear lighter/semi-condensed vs the old IBM Plex Sans

### Potential Future Work
- Dashboard visualization charts (donut for market share, line for trends, bar for comparison)
- Any remaining color/spacing tweaks after visual comparison with samples
- Performance: DONE 2026-12-10. Student pages load on demand; React/router/axios/i18next/icons
  sit in a `vendor` chunk (`vite.config.js` `manualChunks`), so releases don't invalidate them.
  Ant Design loads only with the Rollout page: its ConfigProvider wraps the slider
  (`src/antdTheme.js`), not the app. Don't put ConfigProvider back in `main.jsx`, because that
  pulls Ant Design into every page. First visit is ~170 KB compressed (was ~261 KB).

## Key Files

| File | Role |
|------|------|
| `frontend/index.html` | Google Fonts link for Barlow Semi Condensed |
| `frontend/src/styles/theme.css` | All design tokens, component CSS. Single file — no CSS modules |
| `frontend/src/components/AppShell.jsx` | Main layout shell: sidebar + topbar + content. Accepts `pageIcon` prop |
| `frontend/src/pages/Shell.jsx` | Route-level wrapper. Fetches data, maps `view` → component. Has `viewIcons` and `viewTitles` maps |
| `frontend/src/components/RolloutSlider.jsx` | Rollout category cards (Training/Process/Communication) with sliders, Reset, Save |
| `frontend/src/pages/Rollout.jsx` | Rollout page with app tabs + ownership tab |
| `frontend/src/pages/Dashboard.jsx` | Dashboard page (charts deferred) |
| `frontend/src/components/index.js` | Barrel exports for shared components (StatusBadge, ContextBanner, RolloutSlider, etc.) |
| `sample_screen_images/` | Reference screenshots the UI is being matched against |

## Architecture Notes
- No CSS modules or styled-components — all styles in `theme.css` using BEM-ish class names
- Design tokens in `:root` as CSS custom properties (primitives `--p-*`, semantic `--surface-*`, `--text-*`, etc.)
- Lucide React for all icons
- Antd used selectively (Slider, Select, Table) — not as full design system
- API client in `frontend/src/api/client.js` (axios-based)
