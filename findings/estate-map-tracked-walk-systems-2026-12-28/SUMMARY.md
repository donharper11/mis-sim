# Current-estate Enterprise Map, tracked Process Walk item and clickable systems (2026-12-28)

Follow-up to the 3D release after user review:

- The Enterprise Map header carried unrelated Chapter 9/2/IT Lab diagnostics and the
  round-1 map showed all available/locked future options as if they were installed.
- Process Walk showed several identical blue route beads plus a blue token, making it
  impossible to tell which object was being tracked.
- Excel/Outlook/Sage/SQL/Fusion/Paper pedestals in Process Walk were decorative only.

## Changes (frontend only, no backend/API/schema/pack/scoring changes)

### Enterprise Map

- Removed the `em-diagnostics` header (Bullwhip/CRM/system roles/IT Lab) from `/map`;
  those diagnostics remain available on their owning screens.
- Default map now shows **current estate + committed plan only**: inherited/live systems,
  operating units, external world and planned/on-order systems, with their real flows.
  Available/locked future options and the conceptual decision hub are filtered out on the
  front end; the option data remains intact for the decision pages.
- Dynamic layout compresses the visible rows to fill the board (external, units, live/
  planned systems, inherited estate) instead of leaving a blank middle when future
  options are hidden.
- Flow-lens buttons are derived from visible flows, so empty lenses do not appear; the
  legend no longer advertises Blocked nodes that cannot appear in this view.
- Inherited systems (PowerEdge, Exchange, Excel/Access, SQL Server, Sage 300, etc.) remain
  first-class, clickable 3D nodes with drawer details and action links.

### Process Walk

- Removed the 7 ambient blue route beads. There is now **one tracked item**: a larger
  colour-coded orb with a floor ring, vertical beam and persistent label
  `Tracking N: <existing carrier label>` (Email, PO-3312, PDF confirmation, 3,000 kg,
  Lot L-88, Stock: 6,400 kg, Invoice, Payment). The route remains a quiet line.
- Process motion still works on Walk the floor via the existing Play/Pause/Prev/Next/Speed
  controls; truck, lifts and goods remain physical context.
- **Systems are now interactive**:
  - Click a 3D system pedestal (raycast) or the existing system pill in the stop/IPOS
    panel to select it.
  - The selected system gets a 3D ring, steps that use/store it stay bright and link to it
    with 3D lines, other steps dim, and the other systems recede.
  - A compact "System details" card below the floor shows existing data only: system
    name, product ID, what it holds, count of stops, each step's role
    (`Data stored here` / `Used here`), and the record lines it writes with warning lines
    highlighted. Clear toggles selection off; clicking the system again also clears.
  - Process switch clears the system selection.

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py`: **17 functional + 34 responsive/tab checks passed**:
  - Enterprise Map has no diagnostics strip, shows inherited systems (e.g. Sage 300), has
    no `available`/`locked` nodes, no Blocked legend; drawer/height/pulse/lens checks pass.
  - Process Walk Excel pill opens the system card with existing record lines
    (`Planning_stock_v7`) and clears; layout/3D/playback checks pass.
- Manual browser verification:
  - Section F map: 34 visible nodes, statuses `inherited/live/planned`, zero
    `available/locked`, inherited labels present.
  - Walk the floor: clicking Excel pill opens "Microsoft Excel files" card with 4 stops and
    record/warning lines; Clear closes it; clicking the 3D systems row selects
    "Microsoft Outlook / Exchange"; playback keeps canvas alive; no page errors.
- Production code release **`35dad45`** deployed; `/version.json` = `35dad45`,
  `/api/health` 200, `/login` 200.
- `quellis_transformation@0.9.0` unchanged.

## Evidence

- `cockpit-proof.log`, `responsive-results.json`
- `enterprise-map-current-estate.png`
- `process-walk-tracked.png`, `process-walk-tracked-playing.png`,
  `process-walk-system-selected.png`
- `deploy-35dad45.log`, `smoke-35dad45.log`
