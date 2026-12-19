# Fix — blank page flash and disappearing Decisions sidebar on navigation

Date: 2026-12-19. Scope: student design-canvas navigation in the published frontend.

## Symptoms

1. Clicking a sidebar item such as **Research** or **Applications** from Dashboard left a
   completely blank white page for a noticeable time (worse on slower connections) before the
   screen appeared.
2. During those transitions, and permanently on **Enterprise map** (and **Debrief**), the
   design-canvas **Decisions** sidebar group disappeared or was replaced by the legacy
   `YOUR DECISIONS` navigation.

## Root causes

1. **Blank loading state:** `DesignScreen` rendered only an empty host `<div>` while its
   `useEffect` awaited data requests and only then dynamically imported the screen's raw
   `.dc.html` chunk. The previous screen was already unmounted, so no sidebar or content was
   painted. The chunk import was sequential after the API calls; on a slow link the blank
   period could last several seconds.
2. **Legacy shell on map/debrief:** `frontend/src/pages/Shell.jsx` only mounts design-canvas
   screens for `DESIGN_VIEWS`; `map` and `debrief` are React pages and fell through to the
   legacy `AppShell`. The legacy sidebar labels the group `YOUR DECISIONS` and in model mode
   only shows `Marketplace`, so the design-canvas `Decisions` group and its Strategy,
   IT infrastructure, Applications, Training and Rollout links disappeared.

## Fix

- **Persistent loading shell:** `DesignScreen` now renders the design-canvas sidebar
  immediately while a screen is loading, with a centered `Loading <Screen>…` status in the
  main area. The status remains accessible (`role="status"`, `aria-live="polite"`) and the
  screen is replaced in place when ready.
- **Parallel data + chunk loading:** `DesignScreen` starts `loader()` at the beginning of the
  open effect and awaits it after the API requests, so screen chunks and data download in
  parallel. The loader promise is guarded so early error returns cannot cause unhandled
  rejections.
- **Idle prefetch:** after the first design screen mounts, the remaining screen chunks are
  prefetched when the browser is idle, making subsequent sidebar navigation immediate.
- **Shared design shell for map and debrief:** added `DesignShell.jsx` / `DesignShell.css`
  with `DesignSidebar` (same brand, links, open Decisions group, conditional 0.8.0
  Inbox/IT Lab/IT Powerhouse links and active state) and a workspace topbar. The loading shell
  uses the same sidebar, and `Shell.jsx` wraps `map` and `debrief` in `DesignShell` when the
  transformation model is enabled. Non-transformation legacy cases still use `AppShell`.
- No backend, pack, registry or data changes were needed; 0.7.0 and 0.8.0 digests are
  unchanged.

## Verification

- New browser proof `frontend/scripts/prove_navigation_loading.py` — **6 checks, clean
  diagnostics** under simulated latency (CDP 500-600 ms latency / 300 KB/s):
  - login lands on the design-canvas dashboard;
  - clicking Research shows `Loading Research…` while the Decisions sidebar stays visible,
    then the Research content;
  - clicking Applications shows `Loading Applications…` while the Decisions sidebar stays
    visible, then the Applications content;
  - repeat navigation refreshes without a blank page;
  - Enterprise map shows the design sidebar with open Decisions group and no legacy
    `YOUR DECISIONS` label;
  - Debrief uses the same design sidebar.
  Evidence: [`findings/navigation-loading-sidebar-fix-2026-12-19/navigation-loading-proof.log`](../findings/navigation-loading-sidebar-fix-2026-12-19/navigation-loading-proof.log).
- Regression proofs passed after the changes:
  - 0.8: objectives, governance, Ch 9, Ch 2 roles, Inbox, IT Powerhouse, IT Lab and
    challenges;
  - 0.7: company, decision screens, enterprise map, 96-check responsive visual proof;
  - B6 rehearsal exact **81.7% / 49.6% / 24.8%**, grades **0.8173 / 0.4958 / 0.2483**.
- `npm run lint` and `npm run build` passed.
- Backend was not changed by this fix; the full local gate from the preceding backend release
  `afba8c4` remains **1044 passed, 49 skipped, all guards green**.

## Deployment record

- Pending: code release, public navigation/sidebar proof and production sync are recorded
  here after `deploy/deploy.sh`.
