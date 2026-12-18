# Responsive and visual comparison — 2026-12-16 (UX-02)

**Scope:** compare the current live UI against the supplied reference screenshots and the
settled Atlassian-style visual system, then verify supported widths and fix layout defects.

The supplied images in `sample_screen_images/` (multi-column dashboard, marketing-mix
controls, R&D feature sliders, sales/commercial tables) guided information hierarchy,
control clarity and chart/table treatment. The product deliberately uses the **current
Atlassian-style system** documented in `CLAUDE.md` (locally served Inter, navy `#172b4d`,
blue `#0c66e4`, light sidebar, white top bar, hairline borders, no zebra tables) rather
than the earlier Barlow/teal styling. This comparison therefore checks hierarchy,
legibility, control access and responsive fit against the current system; it is not a
pixel-copy of the reference images.

## Route and viewport coverage

`frontend/scripts/prove_responsive_visual.py` was run on a disposable seeded stack
(`M2-301` Section C transformation, `M2-101` Section A legacy, instructor A workspaces):

- **Transformation design screens at 1440/1280/1024/720:** Dashboard, Research, Strategy,
  IT infrastructure, Applications, Training, Rollout, Marketplace, Data hub, Enterprise
  map, Debrief.
- **Legacy React student routes at 1440/1280/1024/720:** `/`, Strategy, Infrastructure,
  Rollout, Review, Debrief, Research, Data, Market, Training.
- **Instructor workspaces at 1440/1024/720:** Setup, Round control, Monitoring, Grading.

Final result: **96 route/viewport checks — PASS**:

- zero document/body horizontal overflow;
- zero interactive controls offscreen outside intentional horizontal-scroll table wraps;
- zero clipped headings, controls or labels (the check includes compact map node labels);
- body font contains locally served **Inter** and body colour is navy `rgb(23, 43, 77)`;
- zero external font requests (`fonts.googleapis.com`/`fonts.gstatic.com`);
- zero page errors during the sweep.

Machine-readable evidence:
[`../screenshots/responsive-2026-12-16/responsive-results.json`](../screenshots/responsive-2026-12-16/responsive-results.json).
Selected screenshots at 1440/1024/720 are in the same directory.

## Defects found and fixed during the comparison

1. **Enterprise map overflow at 720px (16px document overflow; Pause pulse offscreen).**
   The map page used desktop negative margins inside the narrow content padding. Fixed in
   `frontend/src/pages/EnterpriseMap.css` with a narrow-width reset of page margin/padding,
   full-width title wrapping, wrapping lenses and tools, and stacked body layout.
2. **Map node labels and statuses clipped.** Compact unit names, system names, locked-node
   blocker sentences and the decision-layer status exceeded their node boxes. Fixed by:
   - unit `short_label` removing parentheticals and two-line wrapped names;
   - two-line wrapping for system node names;
   - compact inherited-asset labels in `backend/app/transformation/map.py` (full names stay
     in the node title and drawer);
   - short node statuses (`Blocked`, `Decision layer`) while the full blocker/detail stays
     in the drawer;
   - two-line wrapping on compact map nodes.
3. **Map edge labels overlapped nodes and each other.** Added collision-aware label
   placement in `EnterpriseMap.jsx` and a **Connected flows** list with labels and real
   volumes to the console drawer. Independent audit follow-up: conservative node/label
   rectangles, finer perpendicular offsets (`-132..132` step 6), strict zero-overlap
   acceptance, and a responsive-proof assertion for label-vs-node intersections.
4. **Instructor grading table action offscreen at 1024/720.** The 12-column table scrolls
   horizontally by design. Independent audit follow-up: the initial sticky right Action
   column covered the Learning/growth header at 1024/720, so it was removed; the Edit
   action now lives inside a **sticky-left Team column** (`.sticky-team`), keeping Edit
   horizontally visible without overlaying right-hand headers/cells at initial scroll.
   The responsive proof now detects header/header and row cell/cell overlaps and checks
   Edit visibility.
5. **Debrief was not reachable from the transformation sidebar.** Added a **Debrief** link
   to every design-screen sidebar and mapped `Debrief.dc.html` → `/debrief` in
   `dcRuntime.js`; the rehearsal and responsive proof now exercise it through normal
   navigation.
6. **Enterprise map unit/system labels did not wrap** and compact inherited labels were
   longer than their pills; handled under items 1–2. The map proof and map backend tests
   were re-run after the fixes; the public read-only map proof also passed.

## Screenshots captured (selected)

- `design-dashboard-1440.png`, `design-dashboard-1024.png`, `design-dashboard-720.png`
- `design-strategy-1440.png`, `design-infrastructure-1440.png`, `design-infrastructure-720.png`
- `design-applications-1440.png`, `design-applications-720.png`
- `design-rollout-1440.png`, `design-rollout-720.png`, `design-training-720.png`
- `design-market-1440.png`, `design-data-720.png`, `design-debrief-1440.png`, `design-debrief-720.png`
- `design-map-1440.png`, `design-map-1024.png`, `design-map-720.png`
- `legacy-rollout-1440.png`, `legacy-review-720.png`
- `instructor-instructor-grading-1440.png`, `instructor-instructor-grading-720.png`,
  `instructor-instructor-setup-720.png`

## Residuals and limits

- Supported widths verified are 1440, 1280, 1024 and 720. Widths below 720 are not claimed.
- Modal/wizard/slider responsive behavior is covered separately by `prove_wizard_modal.py`,
  `prove_slider_ux.py`, `prove_decision_screens.py` and `prove_training_targets.py`.
- Visual comparison is based on structured layout/style checks and captured screenshots,
  not human aesthetic acceptance; the observed human pilot remains post-readiness.
- Tables with many columns intentionally scroll inside `.setup-table-wrap`; controls inside
  those scroll containers are excluded from the offscreen-control assertion only when the
  container is genuinely horizontally scrollable. The grading Edit action is inside the
  sticky-left Team column and is checked separately for horizontal visibility.
- **Independent audit follow-up (2026-12-16):** `AUD-001` (map labels over nodes) and
  `AUD-002` (sticky Action over headers) were fixed as above; the 96-check proof was
  extended with `mapLabelOverlaps`, `headerOverlaps`, `rowCellOverlaps` and
  `editHorizontallyVisible` assertions and passed. Awaiting independent re-test; see
  [`audit-response-2026-12-16.md`](audit-response-2026-12-16.md).
