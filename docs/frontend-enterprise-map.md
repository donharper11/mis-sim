# Enterprise map — dedicated live canvas

Current since 2026-12-16. The Enterprise Nervous System concept is implemented as a
dedicated route, `/map`, linked from the AppShell sidebar and from every design-screen
sidebar (`Map.dc.html` resolves to `/map`). It is a React page
(`frontend/src/pages/EnterpriseMap.jsx`) outside the design-screen shadow DOM so the canvas
can scale to fit, highlight selection and open a console drawer reliably.

## Backend graph

`backend/app/transformation/map.py` builds `view["map"]` from the pack content and the
team's model state:

- **Node kinds:** external world, value-chain units, inherited estate assets, option
  systems (shared enterprise infrastructure, planned/live purchases, locked blockers) and
  the decision hub.
- **Statuses:** `live`, `planned` (current-round decision or on order), `inherited`,
  `available`, `locked`; locked nodes expose the pack unlock reason as a blocker.
- **Drawer context:** real capital/operating cost text and notes, lead time, go-live round,
  capabilities, units, data entities, feeds/depends, connected flows and an action route to
  `/infrastructure` or `/applications` (or Dashboard for the decision layer).
- **Edges:**
  - material value-chain flows labelled from real model **MWh / round** quantities;
  - legacy manual links for inherited Sage/Excel/Exchange/SQL;
  - Integration → MDM → warehouse/lake data spine;
  - pack unlock dependencies (blocked when prerequisites are not live);
  - analytics/AI → decision hub inputs;
  - platform hosting edges only when a platform option is planned/live.
- **Volumes are real model quantities only:** MWh per round, system-user pools, six master
  entities and 23 KPI measures. No synthetic event counts.

## Frontend canvas

- The 1040×620 logical board scales to fit the available canvas; the right console drawer
  opens on node click and the canvas resizes/refits so nodes stay visible.
- Clicking a node highlights it and its neighbours, dims unrelated nodes/edges, shows
  connected edge labels and opens the drawer; clicking another node switches the drawer.
- Flow lenses: All flows, Material, Data, Master data, Decisions, Platform.
- Active/planned links animate small SVG packets along the arrow paths; blocked/legacy
  links stay dashed. Pause/Resume and `prefers-reduced-motion` are supported.
- Edge labels are collision-placed against conservative node rectangles and already placed
  labels using a fine perpendicular offset grid; a label is only drawn when it has strict
  zero overlap (otherwise the drawer's connected-flow list still shows its label/volume).
  The responsive proof asserts zero label-vs-node intersections at supported widths.
- Responsive: at narrow widths the header controls wrap, the canvas stacks above the
  drawer, and the page avoids negative-margin overflow. Compact nodes have wrapping names
  and short labels where appropriate.
- Accessibility: node buttons expose `aria-pressed`, the drawer is a labelled dialog, Esc
  or the close button clears selection, and flow-lens/pulse buttons use `aria-pressed`.

## Proofs and evidence

- Backend: `backend/tests/test_transformation_enterprise_map.py` covers estate/backbone/
  blocker nodes, material MWh flows, blocked dependencies and planned-buy appearance.
- Browser: `frontend/scripts/prove_enterprise_map.py` covers navigation, selection/
  neighbour/dim states, drawer contents, flow lenses, pulse pause/resume, switching nodes,
  inherited action navigation and Esc close. It passed locally and read-only on production.
- Responsive: `frontend/scripts/prove_responsive_visual.py` includes `/map` at 1440, 1280,
  1024 and 720 with zero overflow/clipping (see
  [`responsive-visual-2026-12-16.md`](responsive-visual-2026-12-16.md)).
- Contract detail: [`design/14-p2-transformation-contract.md`](../design/14-p2-transformation-contract.md).

## Not yet implemented

Interactive round replay/scrubber beyond the current round-timeline display, and free
zoom/pan controls. These are future bounded enhancements; the current canvas uses real
Round/current-plan state and auto-fit.
