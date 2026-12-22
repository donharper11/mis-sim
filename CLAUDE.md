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

## Current build state (2026-12-22)

- **Live case:** Quellis Energy Systems on **`quellis_transformation` 0.8.0**, **10 rounds**;
  production Sections A/B/C are on 0.8.0. Showcase S was archived and **Section C is a
  six-company pilot** (M2-301 on Ampfield Energy plus five calibrated AI rivals); A/B/C are
  clean round 1. `M2-301` password is rotated and stored host-side; Instructor Setup has a
  password reset to student ID. QA-08 profile complete; 2026-12-20 bug sweep gate 1097
  passed / 0 skipped and 17/17 browser proofs green.
  `0.7.0` remains the frozen calibration baseline. 0.8.0 adds Chapter 1 IS Strategic Objectives, Chapter 2
  system roles + Power BI/Tableau + restored Inbox/personas, Chapter 5 IT Powerhouse
  programs and IT Lab modules (LB-01–LB-04), Chapter 4 ethics/social challenges, Chapter 6
  governance/audit/data foundations and Chapter 9 Bullwhip/CRM. C16-9 builder
  calibration/proofs and switch plan are complete; the independent audit of 0.8.0 at
  `f042709` passed for new sections on 2026-12-19 with `AUD-2026-12-19-002` corrected, and
  the post-audit user-authorized live migration/showcase is recorded in
  `docs/live-080-migration-and-showcase-2026-12-19.md`; QA-05 final acceptance remains
  external/open. Legacy `quellis_energy` 0.3.1 and isolation fixture remain for
  compatibility/tests.
- **Competitive 0.9.0 candidate (re-audit Partial; remediation branch prepared):**
  `quellis_transformation@0.9.0` implements the competitive causal model (closed pools,
  deterministic operating agents, derived statements, genuine opening scorecard,
  competition cockpit). Initial audit `c47f184` produced `AUD-CW-2026-12-20-001..007`;
  remediation `ca61bd4` re-audit passed with a 1169-test PostgreSQL gate. The 2026-12-22
  re-audit of `ca61bd4`–`994306e` returned **Partial**: 001–007 closed, four new
  non-blocking findings `AUD-CW-2026-12-22-001..004` open. Read-only production observation
  2026-12-22: build `994306e`, 0.9.0 registered, Section D active round 1; A/B 0.8.0 active,
  C/S archived. Remediation for 001–004 is consolidated on branch
  `build/competitive-remediation-20261222` (docs merged at `5e8da8f`): full disposable
  PostgreSQL gate 1172 passed / 13 guards green, 0.8 bind and responsive proofs green,
  `prove_cockpit_090.py` 10 functional + 12 responsive checks, 41/41 calibration, 18
  prototype tests, frontend lint/build. Fresh independent re-audit and human acceptance
  remain open. See `docs/competitive-causal-model-0.9.0-2026-12-22.md` and
  `docs/competitive-remediation-2026-12-22.md`.
- **Student UI:** transformation views mount design-canvas screens in
  `frontend/src/design/screens/` through `DesignScreen` + `dcRuntime` (shadow root):
  Dashboard, Research, Strategy, IT infrastructure, Applications, Training, Rollout,
  Marketplace, Data hub, plus the React **Enterprise map** at `/map` and **Debrief** at
  `/debrief`. Navigation includes Enterprise map and Debrief links. Fonts/colors: locally
  served Inter, navy `#172b4d`, blue `#0c66e4` (Atlassian-style); no external font requests.
  The Barlow/Google Fonts/teal notes later in this file are history.
- **Decision content:** four strategies; 28 options split into shared enterprise
  infrastructure vs department applications; shared add-on sliders (0–100, cost and effect
  move together); Rollout for new systems only; Training for new and existing systems;
  explicit capital-over-lead-time and per-round operating cost semantics.
- **Verification:** full backend gate includes pytest + all guards + fixture matrix, with
  dedicated disposable PostgreSQL targets when env URLs are supplied; browser proofs in
  `frontend/scripts/` include `prove_b6.py` (full ten-round rehearsal),
  `prove_responsive_visual.py` (96 route/viewport checks),
  `prove_enterprise_map.py`, decision/training/rollout/wizard/slider proofs. Current
  evidence reports are linked from `README.md` / `TODO.md`.
- **Open gates:** fresh independent re-audit of consolidated remediation branch
  `build/competitive-remediation-20261222` (docs merged at `5e8da8f`; full PostgreSQL gate
  1172 passed, 0.8 proofs green) after the 2026-12-22 Partial re-audit of `994306e`
  (001–007 closed; four new non-blocking findings 001–004); QA-05 final acceptance decision
  (external/user); user
  acceptance and authorization for any 0.9.0 deploy, registration or binding (production
  observation: build `994306e`, 0.9.0 registered, Section D active round 1, not accepted);
  PILOT-03 human playthrough on live 0.8.0 Section C; AI-01–04; substantive second
  vertical PACK-01/03/04; observed human pilot. QA-08 and OPS-05 are complete (2026-12-20).
  Do not claim independent acceptance from builder logs.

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
