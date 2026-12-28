# Phase 3: IT Infrastructure Studio (2026-12-28)

Approved spec: `design/19-it-infrastructure-studio.md` (light cutaway + command HUD;
live option payload; full live purchase fields in Item Console).

## What shipped (frontend only; no backend/API/schema/pack/scoring changes)

### Route and data basis

- `/infrastructure` now renders the **Infrastructure Studio** (React page inside the existing
  `DesignShell`), using the existing `transformation` payload and save contract.
- The hardcoded POC catalogue/wizard in `Platform.dc.html` is **retired as the decision
  basis** (the file is no longer mounted for `/infrastructure`).
- Live infrastructure options are read from `products` filtered by
  `assetClass === "infrastructure"`, grouped by live `needs` (Platform, Supply chain, Data).
  No POC product strings (VMware vSphere, Wix, Amazon EC2, etc.) are rendered.
- `DesignScreen.jsx` passes the existing raw `map` and `systemTypes` alongside
  `mapLive(...)` plus the existing `saveMarket`/`onSave` path; `saveMarket` now refreshes
  the raw map when the screen started with one. No API change.
- `marketLive.js` exposes existing `system_roles` and `risk_label` fields to the studio.

### Studio screen (`frontend/src/studio/`, `frontend/src/world/studioModel.js`)

- **Command table layout:** light 3D cutaway in the centre, dark HUD Parts Rail (left),
  Item Console (right), Plan Tray (bottom), existing standard topbar/page header.
- **3D living cutaway (`InfrastructureStudio3D.jsx`):**
  - Flow Floor units, Systems Hall current estate (inherited/live/ordered), Blueprint Bay
    for available/locked candidates, Control Gallery roles and scorecard wall.
  - Shared machine/unit/role builders extracted to `frontend/src/world/mapObjects.js` and
    shared with Enterprise Map.
  - Selecting a candidate highlights its blueprint, draws existing raw-map dependency
    conduits (red sockets for blocked edges), Strategy gate socket from existing
    `objective_gate`/`requires_objectives`, highlights units served (`option.units`) and
    contributing role stations (`role_tags`/`system_roles`).
  - `Now` hides/dims unselected blueprints and planned ghosts; `Plan` shows the architecture
    + draft/ordered blueprints; `At go-live` resolves planned/draft blueprints to solid at
    their existing `golive_round` (locked options show "Locked · not scheduled").
  - Camera supports orbit/zoom; real existing estate machines and blueprints are clickable.
- **Parts Rail:** live option statuses (Live / On order / Draft / Available / Locked),
  grouped by need; status is derived from live option status and saved vs draft plan.
- **Item Console:** existing summary, status/status text, blocker, dependency list with
  existing edge labels/states, Strategy gate + "Open in Strategy", entities, capabilities,
  units served, role contribution; existing option facts (capex, opex, lead, go-live,
  risk, adoption, skill risk, fit).
- **Purchase fields (existing live contract):** rollout and cut-over chips from
  `live.rollouts`/`live.cutovers`, people-trained %, licences %, tier from
  `decisionFields.tiers`, and add-ons from `decisionFields.addons` (filtered by
  `exclude_needs`, levels using `decisionFields.addon_scale`). Add/Update/Remove manage
  draft buys; locked/live options cannot be added; locked rounds and saving disable actions.
- **Plan Tray:** `Now | Plan | At go-live`, current-round infrastructure buys plus drafts
  with saved/draft state and existing go-live/capex strings, existing budget
  available/per-round/after-saved figures, Save plan/Discard edits, server status/problem.
- **Save contract:** builds the existing `plan` from `live.buys/data/hires/training` and
  edits only infrastructure buy rows; calls the existing `onSave`/`saveMarket`; existing
  objectives/governance/supply-chain/inbox/program/lab commands are kept by the existing
  save path. Optional `tier`/`addons` persist in the existing `model_buy` command.
- **Fallback/accessibility:** WebGL failure shows a DOM workbench with current estate and
  blueprint bay while keeping selection and purchase fields usable; hidden current-estate
  buttons expose existing systems to assistive tech; reduced motion stops pulses/camera
  glide; responsive layouts at ≤1024 and ≤760.

## Verification

- `npm run lint` and `npm run build` passed.
- New `frontend/scripts/prove_infrastructure_studio.py` passed 8 checks:
  1. 13 live infrastructure options in Platform/Supply chain/Data groups, statuses
     available/live/locked/ordered, no retired POC catalogue strings.
  2. Live option (`integration`) shows existing dependency edges and status, no purchase
     action, no fabricated ROI/latency/throughput/probability text.
  3. Locked option (`supplier_exchange`) shows its existing Strategy gate and cannot be
     added.
  4. Available option (`lake`) validates required rollout/cut-over/train/licences, shows
     existing tier/add-ons, drafts in plan tray, switches Now/Plan/At go-live.
  5. Save persisted the existing `model_buy` contract (rollout, cut-over, train 0.6,
     licences 0.8, tier `standard`, add-on levels) and dropped no existing
     non-infrastructure decisions.
  6. Reload showed the saved plan (`In plan`, On order badge); remove + save persisted
     removal without dropping other decisions.
  7. Responsive sweep at 1440/1280/1024/720: no overflow, no offscreen controls, no clipped
     text, 3D canvas present.
  8. WebGL-blocked fallback renders the workbench and keeps Data lake selection and
     purchase fields usable.
- `frontend/scripts/prove_cockpit_090.py` passed 17 functional + 34 responsive/tab checks
  after the studio change (no regression to Dashboard/Reports, Map cutaway, Process Walk,
  navigation, AI coach or responsive cockpit).
- Note: the POC-specific infrastructure proofs that targeted the old
  "View existing infrastructure / Add a new infrastructure" prototype are superseded by
  this approved re-base and were not used as acceptance gates.

## Evidence

- `studio-proof.log`, `studio-responsive.json`
- `cockpit-regression-proof.log`
- `studio-blueprint-plan.png` (Data lake blueprint, Plan mode, purchase fields)
- `studio-blueprint-golive.png` (At go-live mode with draft in plan tray)
- `studio-dependencies-integration.png` (live option dependencies)
- `studio-webgl-fallback.png`
- Production code release and smoke logs are added after deploy.
