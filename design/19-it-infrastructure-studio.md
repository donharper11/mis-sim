# 19 — IT Infrastructure Studio: interaction specification (Phase 3)

Status: **detailed proposal for approval**, 2026-12-28
Depends on: [18 — Shared 3D world model](18-3d-world-model.md) and the approved decisions:
- visual tone: **light living cutaway + command HUD**
- data basis: **live option payload + existing transformation save contract**
- route: existing `/infrastructure` (no new route or nav item)

---

## 1. What the studio is

The IT Infrastructure Studio is the firm's **architecture command table** inside the
Systems Hall of the living cutaway.

The student does not browse a catalogue of cards and fill a wizard. They see:

1. the current IT estate as machines in the firm;
2. live infrastructure options as **blueprints** they can place into the architecture;
3. the dependencies, gates, units and roles those blueprints connect to;
4. the existing live purchase fields (rollout, cut-over, training, licences, tier,
   add-ons) and the existing save contract.

The studio must be built from the **live transformation payload**, not from the
hardcoded POC catalogue currently inside `Platform.dc.html`. The POC catalogue/wizard is
retired as the decision basis.

---

## 2. Visual frame: light cutaway + command HUD

- **Page chrome:** existing standard topbar (`round · budget · decisions lock`) and
  `DesignPageHeader` (`IT infrastructure`).
- **Main 3D stage:** light architectural cutaway (same palette and object grammar as the
  Enterprise Map).
  - Camera focuses the **Systems Hall**; Flow Floor is visible below/front; Control Gallery
    is visible above/back.
  - Current estate is solid; inherited systems keep their legacy silhouettes and manual
    loops; ordered/planned systems keep blue wireframe styling.
  - Candidate blueprints sit in a **Blueprint Bay** at the front edge of the Systems Hall,
    grouped by need. Selecting a candidate raises it as the active blueprint and draws its
    connections into the architecture.
- **HUD rails (dark console-style panels around the light model):**
  - **Left: Parts Rail** — live infrastructure options grouped by existing `need_name`.
  - **Right: Item Console** — facts, dependencies/gates, configuration fields and actions
    for the selected blueprint or existing system.
  - **Bottom: Plan Tray** — `Now / Plan / At go-live` mode switch, current-round plan
    items, existing budget figures, save/discard state and server message/problem.
- The dark HUD is used for command-table legibility and contrast; the 3D world stays light
  and consistent with Enterprise Map and Process Walk.

---

## 3. Data contract (existing payload only)

The screen receives the existing infrastructure `props.live` built by `DesignScreen.jsx`:
`mapLive(response.data)` plus `baseline` and `platform`. Phase 3 adds existing raw
`response.data.map` (and existing `system_types`/roles if needed) to this same prop so
the studio can draw existing dependency edges and role links; no API response or schema
changes.

| Studio element | Existing source |
|---|---|
| Candidate options | `products` where `assetClass === "infrastructure"` (from `options[].asset_class`) |
| Candidate order/grouping | `needs` order via `needId` / `needName`; existing option `kind_label`, `category_name` |
| Candidate status | `option.status` (`live / ordered / available / locked`), `status_text` |
| Candidate facts | `label`, `risk_label`, `capex_text`, `opex_text`, `lead_text`, `golive_round`, `capabilities[]`, `units[]`, `fit_text`, `slip_text`, `adoption_text`, `role_tags[]`, `role_tooltip`, `requires_objectives[]`, `objective_gate` |
| Candidate summary/entities/blocker | raw map node `opt:<key>` → `summary`, `entities`, `blocker`, `status_label` (if present) |
| Dependency / unlock edges | raw `map.edges` where `from` or `to` is `opt:<key>`; existing `state` and `label` |
| Current estate | `baseline.assets`, `baseline.units`; raw map inherited/live nodes and legacy edges |
| Current-round plan | `buys` (from existing `model_buy` decisions), `data`, `hires`, `training`, `decisions` |
| Budget / round state | `budget.available_text`, `per_round_text`, `after_decisions_text`, `problem`; `round`, `totalRounds`, `locked` |
| Purchase fields | `rollouts[]`, `cutovers[]`; train % and licences % fields; `decisionFields.tiers[]`, `decisionFields.addons[]`, `decisionFields.addon_scale` |
| Role stations / KPI wall | raw `map.diagnostics.system_types.roles`, existing map KPI/meta data |

### Explicitly unavailable data — must not be fabricated

- No per-option capacity, throughput, ROI, latency or probability fields.
- No automatic replacement/decommission mapping for inherited assets.
- No simulated future role state or score effects for unsaved blueprints.
- No draft budget total beyond what the server returns.
- No option eligibility/gates beyond existing `status`, `status_text`, `blocker`,
  `objective_gate`, `requires_objectives`, map edge states and role tags.

---

## 4. Parts Rail (left)

- Built dynamically from live infrastructure `products`; **no hardcoded POC catalogue**.
- Group headings use existing `needs` names (in payload order); only needs with
  infrastructure options appear.
- Each candidate row shows: name, `kind_label`/category, `status_text`, and a compact
  status badge:
  - **Live** — already in service (inspect only)
  - **On order / Planned** — in the current plan (inspect/edit/remove before close)
  - **Available** — can be configured and added
  - **Locked** — inspect only; why it is locked appears in the Item Console
- Selecting a row:
  - puts a highlight/ghost in the Blueprint Bay;
  - opens the Item Console;
  - highlights the matching map node/machine if it already exists (live/ordered);
  - draws its dependencies, gate sockets, unit links and role contributions.
- Existing accessible DOM button list is the primary keyboard path; the 3D scene raycast
  selects the same candidates by clicking blueprint ghosts/current machines.

---

## 5. 3D Blueprint grammar

### Current estate
- Same machines as Enterprise Map: inherited legacy silhouettes with manual loops, live
  systems, ordered systems as wireframe ghosts.
- Clicking a current machine opens its facts in the Item Console (read-only; existing
  drawer data if available). It does not change the selected candidate.

### Selected candidate
- **Available:** bright blue blueprint wireframe + construction grid/marker on the
  Blueprint Bay, with floor ring; label shows candidate name and `Available`.
- **Ordered:** blue wireframe with filled translucent panels, labelled
  `On order · go-live round N`.
- **Locked:** amber/red outline blueprint with lock sockets for missing prerequisites.
- **Live:** solid machine (no buy action).

### Dependencies, gates and connections (all from existing fields)
- **Prerequisite/system dependency edges:**
  - Draw conduits from the raw map edges touching `opt:<key>`.
  - Existing prerequisite → candidate: connect prerequisite machine to the blueprint.
  - Candidate → existing enabled/dependent system: connect blueprint to that machine.
  - Edge state `blocked` ends in a red/amber socket; existing `blocker`/`status_text`
    wording is shown in the Item Console, not invented.
  - If an expected option node is absent from raw map, show only the existing status/gate
    text as a dangling socket label; do not invent an edge.
- **Strategy gate:** `requires_objectives` / `objective_gate` draws an amber gate socket
  from the blueprint toward the Strategy gate; the console shows the existing gate text
  and objective labels.
- **Units served:** highlight Flow Floor unit platforms matching `product.units`
  (existing names). No unit is added or removed.
- **Capabilities:** listed in the console from `product.capabilities` (`label ·
  level_text`); no extra capacity estimate.
- **Entities:** if raw map node has `entities`, show as chips in the console and highlight
  the matching data machine when it exists.
- **Roles:** highlight Control Gallery stations whose key/name/label corresponds to
  `product.roleTags` / option `system_roles` (existing fields). This is a contribution
  highlight only: active/locked state remains the current payload state; the studio never
  claims a role will unlock until the backend confirms it.

### Blueprint Bay
- Candidate ghosts live in a row/grid at the front of the Systems Hall so current estate
  arrangement stays stable and readable.
- Selecting a candidate brings its ghost forward with a leader line to its dependency
  sockets, units and roles; other candidates recede.
- When added to the plan, the ghost gets a filled "planned" treatment; in `At go-live`
  mode, it resolves to a solid machine (see §7).

---

## 6. Item Console (right)

The console is a dark HUD panel with existing data only. Sections appear in this order:

1. **Identity & status:** option name, `kind_label`/category, need name, status badge,
   `status_text`, existing summary (raw map node if present).
2. **Blueprint dependencies:**
   - dependency list from raw map edges with existing edge labels/state,
   - strategy gate (`objective_gate` / `requires_objectives`) when present,
   - missing prerequisites list with existing text,
   - entities / capabilities / units / role contributions.
3. **Existing purchase fields** (only for `available` or `ordered` candidates; disabled
   when round is `locked`):
   - **Rollout** — existing `rollouts[]` chips (`label` + `training_text`)
   - **Cut-over** — existing `cutovers[]` chips (`label` + `capital_text`)
   - **People trained %** and **Licences %** — existing numeric percent fields
   - **Tier** — existing `decisionFields.tiers[]` (label + `cost_text`; default
     `standard` when the engine default applies)
   - **Add-ons** — existing `decisionFields.addons[]` filtered by `exclude_needs`
     (excluding the option's need when listed), with level 0–100 in
     `decisionFields.addon_scale` steps; show existing addon `capex_text`/`opex_text`
   - These are the **same fields the live buy contract already requires/supports**; no
     new decision fields are introduced.
4. **Existing cost/time facts:** `capex_text`, `opex_text`, `lead_text`, `golive_round`,
   `adoption_text`, `slip_text`, `fit_text` (where present). No derived total.
5. **Actions:**
   - `Add to plan` (available, fields complete, not locked) — appends/updates the draft
     buy in the plan tray; validation mirrors Marketplace's existing required-field check.
   - `Update plan item` (ordered/draft edit) — updates draft fields.
   - `Remove from plan` (ordered/draft only, not locked) — removes the current-round buy.
   - `Open in Strategy` only when `objective_gate` blocks; uses existing route
     `/strategy`. (A gate-link action, not a new decision.)
   - Live options show `In service` and no add/remove.

---

## 7. Plan Tray (bottom) and modes

### Mode switch: Now | Plan | At go-live

- **Now:** current estate only; ordered/planned ghosts are dimmed; selected candidate is
  still previewed as a proposal outline. Roles/KPIs show current payload state.
- **Plan (default when a candidate/plan item is selected):** current estate + committed
  plan + draft plan ghosts; selected blueprint and dependencies fully lit.
- **At go-live:** planned/ordered/draft blueprints resolve to solid machines at their
  existing `golive_round`; construction duration is represented from `lead_text`; the tray
  shows `Scheduled go-live: round N`. Current estate remains; no decommission is shown
  because the payload has no replacement mapping. Control Gallery/KPI values do not
  simulate future effects; they remain labelled as current/scheduled.

### Plan list and save

- Plan tray lists current-round infrastructure buys from `buys` plus unsaved studio edits,
  with option name, status (`In plan` / `Draft`), `golive_round` and existing cost strings.
- Footer shows existing `budget.available_text`, `budget.per_round_text`,
  `budget.after_decisions_text` (last saved) and `budget.problem`; `Save plan` and
  `Discard edits`.
- **Save contract:**
  - Uses existing `props.onSave(plan)` / `saveMarket` → existing transformation endpoint.
  - The studio preserves all existing non-infrastructure buys and other plan arrays
    (`data`, `hires`, `training`) from `props.live`, editing only infrastructure options'
    `buy` rows. Existing `commandsFrom` builds the same commands; no new op or field.
  - Server response updates `props.live` exactly as today; errors/problems render verbatim.
  - `Save plan` is disabled when `locked`, when there are no changes, or while saving.
  - After save, draft state is reconciled to the returned `buys`; existing success/error
    message patterns are kept.

---

## 8. Interaction storyboard (Round 1 example)

1. Student opens **IT infrastructure**. The light cutaway is focused on the Systems Hall:
   inherited Excel/Outlook/Sage/SQL/paper machines with manual loops; Flow Floor units
   below; Control Gallery roles above, DSS/KMS locked.
2. Parts Rail lists the live infrastructure options grouped by **Platform**, **Supply
   chain** and **Data**. Student selects **Cloud warehouse** (available).
3. Blueprint appears in the bay. Existing dependency edges from raw map draw to/from it;
   missing integration/MDM prerequisites appear as red/amber sockets with their existing
   labels. Data entities and the units served light up.
4. Item Console shows `Cloud warehouse`, `Available`, capabilities, capex/opex/lead/
   go-live facts, and required rollout/cut-over/train/licences fields plus tier and
   add-ons from existing decision fields.
5. Student instead selects **Integration platform** and configures it; its sockets are
   clearer, and it lights the conduit toward data options. `Add to plan` adds a blue
   ghost to the plan tray.
6. Student can add **Cloud warehouse** after integration; `Plan` shows both blueprints
   and the connecting conduit. `At go-live` shows the scheduled resolution at the
   listed round. `Save plan` commits via the existing endpoint; the server returns the
   authoritative budget/problem and the plan list reconciles.
7. Back on **Enterprise Map** (existing route), the committed system appears as
   ordered/planned; after go-live it is solid; role state follows the backend rules only.

---

## 9. Fallback, accessibility and constraints

- **WebGL fallback:** if the 3D stage cannot start, render a structured DOM workbench:
  grouped Parts Rail, selected-item facts/dependencies/gates, Blueprint relation list,
  current plan list, same configuration fields and save actions. No decision capability
  is lost without WebGL.
- **Accessibility:** all candidate buttons, chips, inputs, add/remove/save controls are
  real DOM controls in the shadow screen with labels; scene selection mirrors DOM
  selection; hidden DOM lists expose dependency and unit relationships for screen readers.
- **Reduced motion:** stop conduit/construction particle motion; camera moves are instant
  or reduced; orbit remains user-driven.
- **Performance:** reuse `worldKernel`, lazy-load the studio chunk, dispose on leave, cap
  DPR, pause offscreen.
- **Existing route:** `/infrastructure` only; no sidebar changes; no new business fields,
  scoring/pack/backend changes; the hardcoded POC modules/items/MULT/tier definitions are
  removed from the decision path.

---

## 10. Proof and acceptance criteria

### Playwright (new `prove_infrastructure_studio.py` or extension of the cockpit proof)
- `/infrastructure` renders the studio with live infrastructure candidates grouped by
  live need names; none of the retired POC strings (e.g. `VMware vSphere`, `Wix`) appear
  as the decision catalogue.
- Candidate states reflect live payload: locked option cannot be added; available option
  requires rollout/cut-over/train/licences before `Add to plan`.
- Selecting a candidate shows existing facts (`capex_text`, `opex_text`, `lead_text`,
  `golive_round`, capabilities, units, entities) and dependency/gate text from the
  existing payload; no fabricated capacity/ROI appears.
- `Now / Plan / At go-live` controls switch aria state and DOM status (`Golive round N`)
  without changing data.
- Add to plan → plan tray shows Draft; Save plan calls existing save path; after save,
  ordered item persists; remove + save persists removal; other existing decisions
  (non-infrastructure buys/data/hires) are preserved.
- Locked round disables save/add; responsive sweep at 1440/1280/1024/720 has no overflow,
  clipped labels or offscreen controls; WebGL fallback DOM path passes add/remove/save
  smoke; no unexpected console errors.
- Existing cockpit proof, Enterprise Map cutaway, Process Walk and backend tests remain
  green; no backend/API/schema/pack/scoring changes.

### Manual/visual checks
- Light 3D cutaway with dark HUD rails; blueprint bay, ghost, sockets, unit highlights,
  role highlights, plan tray and Item Console are legible.
- Map/Studio visual identities match (same machine silhouettes and unit colours).

---

## 11. Assumptions and non-goals

1. **Assumption:** infrastructure options for the studio are `products` with
   `assetClass === "infrastructure"` from the live payload; no separate POC item list.
2. **Assumption:** rollout/cut-over/train/licences are required by the existing buy
   contract and therefore shown in the Item Console; tier/add-ons are the existing
   optional fields from `decisionFields` and are persisted only when selected.
3. **Assumption:** the studio does not compute budget totals or future role outcomes
   locally; server responses are authoritative.
4. **Non-goal:** reworking Applications/Data/Training/Rollout screens in this phase.
5. **Non-goal:** adding new decision rules, simulations, scoring, backend endpoints or
   fields.
6. **Non-goal:** changing routes, navigation order or the existing topbar/page header;
   the studio replaces the content of the existing `/infrastructure` route.
