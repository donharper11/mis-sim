# 18 — Shared 3D world model: the firm as a living cutaway

Status: **design proposal for approval**, 2026-12-28
Scope: Enterprise Map, Process Walk and Decisions (starting with IT Infrastructure)
Runtime: frontend-only; existing routes, payload fields, scoring and decision rules unchanged

---

## 1. The outcome we are designing for

A student should never experience the simulation as a set of forms and diagrams that
describe a company. They should experience **one company running**, and move between
lenses on that same company:

- **Enterprise Map** — the whole firm as a spatial, layered working model.
- **Process Walk** — one real order/document moving through the firm, step by step.
- **Decisions** — interventions in the model: placing systems and capabilities into the
  architecture and seeing what they connect to, serve, unlock and cost.

The test for every visual is:

> Can a student point at it and explain, in plain language, **what is happening under
> the hood**, **why it is there**, and **what would change if the firm made a decision**?

If a visual is only decorative, it does not belong in the scene.

---

## 2. The metaphor: one firm, three storeys

The shared spatial model is a **cutaway of the company**, not a network graph. The same
three storeys appear on every screen, with the camera moving between them.

```
  CONTROL GALLERY      [TPS] [MIS] [DSS] [ESS] [KMS]    KPI instruments / scorecard
        ▲  data lineage (records → stores → measures)   ▼  decisions descend as blueprints
  ─────────────────────────────────────────────────────────────────────────────────────
  SYSTEMS HALL         [Sage 300] [Excel copies] [Outlook trays] [SQL store] [Fusion]
                       integration conduit → MDM registry → warehouse/lake → analytics
                       legacy loops and paper trails are physically different
  ─────────────────────────────────────────────────────────────────────────────────────
  FLOW FLOOR           Suppliers → Inbound → Operations → Outbound → Customers
                       units, people, hand-offs, trucks, stock, orders, POs, invoices
```

### 2.1 Flow Floor (physical / operational reality)

- Value-chain units sit as distinct coloured platforms (real unit names and unit colours).
- External world sits on the perimeter as gates: suppliers, customers, bank, regulators.
- Material flows are channels carrying real model quantities (`MWh / round`).
- The one order being followed can be shown as a token on the same floor; the Process
  Walk is the zoomed-in view of this storey.

### 2.2 Systems Hall (information machinery)

- Live/inherited systems are **machines**, not equal nodes:
  - Exchange/Outlook = inbox trays with envelopes;
  - Excel/Access = stacks of local spreadsheets and copies;
  - Sage 300 = old ERP cabinet with duplicated supplier records;
  - SQL Server 2016 = stock silo with a copied planner sheet;
  - paper = binders/forms and a phone loop;
  - Fusion/cloud = newer, connected systems;
  - integration, MDM, warehouse/lake = conduits, master registry and reservoirs.
- A system has a **position relative to the units it serves** (`options[].units`), so
  Procurement sits near Procurement, Operations near Operations.
- Legacy/manual loops are drawn as visible loops: inbox approval, re-keying a stock
  figure into a spreadsheet, copying a receipt next morning. These come from existing
  legacy edges and Process Walk records/warnings, not invented data.
- Missing foundations appear as **unconnected conduit ends or empty sockets** (for
  example, an integration layer that is not live, an MDM registry that does not exist yet).

### 2.3 Control Gallery (management / decisions)

- Roles TPS, MIS, DSS, ESS and KMS are stations on the gallery, driven by the existing
  `system_types_view` role state.
- Locked stations are visibly empty mounts; their requirements are drawn as cables to
  the exact missing foundations from the existing `failed` list.
- KPI/scorecard instruments sit on the gallery and are fed by visible lineage lines from
  the systems/data stores that produce them (existing decision hub metrics/edges).
- Decisions descend into the Systems Hall as **blueprints**, never as abstract cards.

The Bullwhip/CRM/IT Lab diagnostic text currently stripped from the map header stays off
the map; only concepts that belong to the firm architecture are represented spatially.
Their detailed screens remain the source of truth.

---

## 3. Object grammar (what everything means)

| Object | Visual | Source data (existing) |
|---|---|---|
| Operating unit | Coloured floor platform + people/users badge | `map` unit nodes; `baseline.units`; `options[].units` |
| External world | Perimeter gate | `map` external nodes |
| Material flow | Wide channel with freight pulses, `MWh / round` label | `map` edges `lens=material`, `volume_label` |
| Data flow | Thin conduit with record pulses, entity/user label | `map` edges `lens=data/master/platform/decisions` |
| Live system | Solid machine of its type (cabinet, trays, silo, etc.) | `options[]` (status live/ordered), `baseline.assets`, map nodes |
| Inherited system | Solid, worn legacy machine with visible manual loop | `map` inherited nodes, `baseline.assets`, `edges[].state=legacy` |
| Planned/on-order system | Blue wireframe ghost + scaffold, go-live label | `options[].status=ordered`, `golive_round`, `status_text` |
| Available/locked option | Empty blueprint ghost + lock sockets (Plan view only) | `options[].status`, `objective_gate`, `requires_objectives`, map blockers |
| Integration / MDM / warehouse / lake | Conduit, registry, reservoir | options + map data-core nodes/edges + unlock rules |
| Record / entity | Canister or sheet on a vault/shelf | `options[].capabilities/entities`, Process Walk `records` |
| Warning / data error | Red leak or flagged line on the record | Process Walk `records[].warn`, `data` error/audit fields |
| Process step | Numbered station + worker badge + hand-off gate | Process Walk `steps[]`, `zones[]`, `handoffs` |
| Tracked item | One labelled object; follows the route | Process Walk `steps[]` carrier/icon labels, `stage` |
| System role | Gallery station, live/locked | existing `map.diagnostics.system_types.roles` |
| KPI / score | Gallery instrument fed by lineage cable | existing decision-hub metrics/edges, dashboard values |
| Decision | Blueprint sheet / ghost assembly | `options[]` costs, lead, golive, capabilities, roles, gates |
| Cost | Construction scaffold (capex) vs upkeep crew (opex) | `options[].capex_text/opex_text/lead_text` |
| Focus path | Bright route through the company | current selection + existing edges |

### 3.1 Colour and status discipline

- Unit colours come from the existing unit colour palette.
- Status is consistent everywhere: live = solid green/neutral; inherited/legacy = solid
  warm grey/amber with worn detail; planned = blue wireframe; blocked/missing = dark
  outline + red/amber socket; warning = red.
- No random glowing particles. Every pulse represents an existing flow or tracked item.

### 3.2 Truthful visualisation rules

1. Every displayed number, label and status must come from the current API payload.
2. No invented throughput, latency, probability, money or event counts.
3. If a relationship or quantity does not exist in the payload, show a symbolic state
   (connected / missing / locked) or leave it out — never fabricate a metric.
4. Plan/Go-live views only re-place or restyle existing `planned`/`ordered` options and
   existing `golive_round`/lead data; they do not run a new simulation.
5. The detailed drawer/panel still uses the existing textual values.

---

## 4. Shared runtime architecture

### 4.1 One front-end world kernel

Add a shared front-end module (working name `frontend/src/world/`) used by all 3D screens:

- `worldModel.js` — pure adapter that turns existing props/data into a `WorldSnapshot`:
  - `nodes` (id, kind, layer, status, label, unit, capabilities, entities, blockers)
  - `links` (from, to, kind, state, real volume text)
  - `track` (process steps, records, warnings, stage actors, carrier labels)
  - `plan` (live/ordered/available/locked options, gates, costs, leads, capabilities,
    roles, units)
  - `focus` (selected object, route, state)
- `WorldStage.jsx` / `worldScene.js` — shared Three.js lifecycle:
  - camera rig (orbit, zoom, focus glide), layers/visibility, picking, label sprites,
    selection/hover, animation clock, reduced-motion support, WebGL fallback, disposal,
    DPR/pixel budget.
  - persistent canvas across `.dc.html` repaints via the existing `dcRuntime` bridge
    (already proven by Process Walk).
- `HUD` components — existing DOM controls and drawers stay; new HUD elements are
  **view controls only**:
  - layer selector: `All · Flow · Systems · Control`
  - state switch: `Now · Plan · At go-live` (available where plan data exists)
  - focus breadcrumb (`Firm › Unit › System → Process` / `Clear focus`)
  - these never mutate decisions, costs or scores.

### 4.2 Cross-screen focus

Selecting an object can carry focus to another existing screen without adding routes:

- `sessionStorage` key `mis.world.focus` (kind/id/layer) is written before navigating to
  an existing route (for example `Map → /infrastructure` via the existing drawer action,
  or `System → /research` for the Process Walk).
- The destination screen consumes and clears it to select/zoom the same object.
- Browser back/forward and deep links still work without focus.

### 4.3 Performance and accessibility

- Lazy-load each 3D scene; dispose geometry/material/texture and animation loop on route
  change; pause when tab/offscreen hidden; cap DPR and object counts.
- All interactive objects have a DOM equivalent (existing buttons/pills/lists); keyboard
  users can select via those; canvas has an accessible label; selection is exposed via
  the existing drawers/panels.
- `prefers-reduced-motion` stops automatic flow/token motion; user-driven orbit remains.

---

## 5. Screen blueprints

### 5.1 Enterprise Map — the company cutaway

**Purpose:** answer “what does this company look like right now, how does work flow, and
where is the information machinery holding it together or failing?”

**Default view:** current estate + committed plan (inherited/live/planned systems, units,
external world, real flows). No available/locked option nodes, no decision hub node, no
diagnostics header.

**Scene composition:**

1. Flow Floor: 4 external gates, 9 unit platforms, material channels (MWh/round), and
   a thin optional overlay of the two existing process routes (P2P and O2C) mapped to the
   units they pass through.
2. Systems Hall: inherited and live systems as type-specific machines, grouped by the
   units they serve; legacy loops between Sage/Excel/Outlook/SQL/paper visible; live or
   planned integration/MDM/warehouse/data platforms as conduits/registry/reserviors.
3. Control Gallery: TPS/MIS/DSS/ESS/KMS stations, locked ones showing their exact
   missing foundations as sockets/cables; KPI instrument cluster fed by lineage cables.

**Behaviours:**

- Hover: label, status, one-line “what/why” from existing summary/status.
- Click unit → focus unit, highlight its machines, people/users, owned KPIs, and the
  process steps/orders that touch it; drawer shows existing unit detail.
- Click system → focus machine; legacy system shows its manual loop and records it holds;
  if it appears in a Process Walk, the panel offers “Follow it in Process Walk” (existing
  route, focus carried); if it has an action route, existing button remains.
- Click locked role → focus gallery socket and list exact prerequisites (existing `failed`
  values) with links to the relevant existing decisions.
- Lens row: existing flow lenses; show only lenses with visible flows.
- Pulse: existing Pause/Resume controls flow pulse animation.
- Planned/on-order systems appear as blue wireframe ghosts in the current map; they become
  solid at their go-live round.

**No longer present:** diagnostic text strip, all future option nodes as estate, and
permanent decorative flow beads.

### 5.2 Process Walk — one object through the firm

Migrate the existing 3D floor onto the shared kernel and align its objects with the map:

- Keep the full-width floor, compact stacked stop details and existing playback controls.
- Keep one clearly labelled tracked item (`Tracking N: PO-3312` etc.) with ring/beam; the
  route is a quiet line; truck/lifts/goods remain physical context.
- Clicking systems highlights steps and shows existing record/warning details (already
  implemented in the latest pass); add a “See this system in the firm” action that opens
  the existing map/infrastructure route focused on the same system.
- Visual identities match the map: same machine silhouettes, same unit colours, same
  record/warning language.

### 5.3 IT Infrastructure — the architecture planning studio

**Purpose:** make infrastructure decisions spatial and causal.

**Honest starting point:** the current IT Infrastructure `.dc.html` screen contains a
hardcoded POC catalogue and wizard; the live decision model is in the payload
(`options`, `baseline`, `budget`, `decisions`, `map`). The studio must be built on the
**live option payload and existing save contract** — not on the POC catalog. This is a
prerequisite (see §8).

**Studio composition:**

- Same cutaway, zoomed to the Systems Hall; Flow Floor and Control Gallery visible in
  the background for context.
- Left/right DOM panel keeps the existing module list and option details; the 3D scene
  is the main canvas.
- **Now:** current architecture with inherited/live machines and visible manual loops and
  pain points from real data.
- **Plan:** selecting an option or adjusting a tier/add-on places a **ghost component**
  in the architecture:
  - dependencies drawn from the map's existing unlock edges and the option's
    `requires_objectives` / gate fields;
  - missing prerequisites shown as red/amber sockets with the existing requirement text;
  - the units and capabilities it serves highlighted (`options[].units`,
    `capabilities`, `system_roles`);
  - existing capex scaffold and opex upkeep labels shown as physical cost cues, using
    `capex_text`, `opex_text`, `lead_text`;
  - systems it enables unlock visually (existing unlock rules) without inventing scores.
- **At go-live:** planned/ordered components resolve from wireframe to solid at their
  listed `golive_round`; nothing is simulated beyond the fields already supplied.
- Existing tier / add-on / budget / save controls remain the only inputs and save through
  the existing transformation endpoint. No new fields, no scoring changes.

**Acceptance:** a student can place a system, see where it goes, what it connects to,
which units/processes it serves, what it unlocks or still needs, what it costs and when
it arrives — then save exactly as today.

---

## 6. Storyboard: a round-1 student journey

1. **Enterprise Map (Now):** The company appears as a cutaway. The inherited estate sits
   on the Flow Floor and Systems Hall: Excel stacks, Outlook trays, Sage cabinet, SQL
   silo, paper binders, servers, desktops, phones, robots. There are no ghost systems.
   Material channels show real MWh/round. Control Gallery stations (MIS/DSS/ESS/KMS) are
   empty mounts with missing foundations drawn below them.
2. **Follow one object:** Student selects “Procure-to-pay” → the same order token moves
   along Process Walk; click Excel at the planning step → the spreadsheet lines are
   highlighted, including “stock 2,400 (old)” warning. Click “See this system in the
   firm” → back to the cutaway focused on Excel and its local copies.
3. **Decisions → IT Infrastructure:** Student enters the planning studio. Selects a
   warehouse/integration option. A blue wireframe appears in the Systems Hall, conduits
   draw to the inherited stores and units it serves, and a missing MDM/foundation appears
   as a red socket with the existing blocker text. Capex/opex/lead are shown as cost cues;
   tier/add-ons adjust the ghost. Nothing is bought until the existing save/commit flow.
4. **After save / next round:** the ghost turns solid at go-live; the control gallery
   socket for DSS/analytics shows the dependency now satisfied (when the existing rules
   say so); the process walk step that used a spreadsheet now highlights the new system
   when data supports it.

---

## 7. Building order and proof

| Phase | Deliverable | Proof |
|---|---|---|
| **0. Approve** | This document + decisions in §8 | User sign-off; no code |
| **1. Kernel + Enterprise Map cutaway** | `world/` adapter + scene kernel + `/map` cutaway with layers, machine silhouettes, legacy loops, control gallery, focus/drill. Current-estate filtering retained. | Playwright: no diagnostics/locked nodes; inherited systems clickable; unit/system/role focus; drawers and existing actions; lens/pulse; WebGL fallback; 1440/1280/1024/720; no console errors. |
| **2. Process Walk alignment** | Migrate floor to kernel; cross-screen focus with map/infrastructure; one tracked item + clickable systems retained. | Proof: tracked label/state changes; system card; focus handoff; playback keeps canvas; no regression in 2D fallback. |
| **3. IT Infrastructure studio** | Live-option architecture studio with Now/Plan/Go-live, ghost placement, dependency/gate lines, units/capabilities, costs, existing tier/add-on/save behavior. | Proof: live options only; ghost placement/dependencies from existing data; save round-trips via existing endpoint; no backend change; responsive. |
| **4. Reuse** | Applications/Data/Training/Rollout reuse kernel where appropriate; no route/feature change without separate approval. | Per-screen proof. |

---

## 8. Decisions and prerequisites to confirm

1. **Metaphor:** the three-storey “living cutaway” above is the shared visual language.
2. **View controls:** allow layer switch (`Flow / Systems / Control / All`), state
   (`Now / Plan / At go-live`), and follow/focus controls as view-only navigation on
   existing screens. No new business inputs.
3. **IT Infrastructure data source (critical):** the current `.dc.html` wizard uses a
   hardcoded POC catalogue and does not save through the live transformation endpoint.
   To make the studio authentic, it should be re-based on the **live `options` payload**
   and existing save contract. Confirm that this replacement is in scope before Phase 3.
4. **First build slice:** Kernel + Enterprise Map cutaway first (recommended), because it
   sets the grammar the studio and Process Walk reuse.

## 9. Explicitly out of scope for this design

- New backend endpoints, tables, pack fields, scoring formulas, or decision rules.
- Invented simulation results (latency, throughput, probabilities, ROI) not present in
  the payload.
- New routes or navigation items; the existing sidebar and routes remain.
- Replacing the detailed drawers/forms; they remain the source of truth and accessibility
  mirror.

## Firm building convergence (2026-12-28)

- Enterprise Map and IT Infrastructure View estate now share one firm-building world with two lenses: **Operations** (units, material flows, systems/apps, control room) and **Infrastructure** (rack-room with five zoning bays, owned/provisioning platforms as-built).
- Progressive focus replaces the three-storey cutaway: overview shows 3-5 large zone labels only; clicking zooms/enlarges the selected object and dims the rest; the right panel carries details/integrations; infrastructure close-up reuses the read-only platform workbench.
- Unowned/Available catalogue items are excluded from the building; they live in Add or upgrade.

### Firm building review correction (2026-12-28)

- The right inspector is hidden until a component is clicked and is closeable (`×`/Escape); closing restores a full-width canvas. Clicking zooms/enlarges the selected object (1.95×) and dims the rest.
- Only the firm's own live integrations and an application status summary appear in the rail; unowned/planned items and individual app lists do not.
- The building is a solid cutaway server room (walls, cable trays, ventilation, ceiling soffits/lights, rack bays) and signs the current team's firm name from `map.company`; the hardcoded Quellis sign is gone.

### Layout & command-center correction (2026-12-28)

- No standing dividers in the rack room; floor plaques name zones so bays can fill without occlusion. Sparse set dressing (abstract monitor wall, control panel, extinguisher, cooling unit, UPS, floor vents) may decorate but must not carry fabricated data or numbers.
- Inspector rails are explicitly hidden until selection everywhere and use a high-contrast `× Close` control; desktop layout is sized to fit the window without body scroll.

### Add/upgrade console close control (2026-12-28)

- The Add or upgrade workbench reuses the same visible `× Close` control for its right configuration console; closing frees the third grid column for the workbench and a `Show configuration` control restores it without losing edits.

### Platform cards & slider-scaled module costs (2026-12-28)

- Infrastructure platform cards are single-line, meta-free labels (short UI names; pack names unchanged). Module costs scale with the 0–100 level slider from a $0 baseline, using pack capex/opex fractions — no fixed costs in descriptions.

### Optional large settings modal (2026-12-28)

- IT Infrastructure Add/upgrade keeps the right rail but adds an optional large settings dialog for module sliders/costs and purchase fields; both views share the same state. Selection does not auto-open the modal, so browsing live/locked platforms remains uninterrupted.

### Add-ons-only rail/modal (2026-12-28)

- IT Infrastructure configuration rail/modal is strictly add-ons (module cards/sliders/costs + compact platform header). Plan actions live in the workbench header; legacy rollout/tier/dependency/facts/apps sections are removed from the rail; hidden buy defaults follow case-engine values so saves remain valid.
