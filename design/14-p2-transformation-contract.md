# 14 — P2 contract: the transformation model engine

**Decided 2026-12-10 (user):**
- **Port the design/10 model** (`design/10-battery-case/market_model.py` v2, reviewed
  2026-12-08) into the engine. It is not a bridge to today's 16 products and 7 processes.
- **10 quarterly rounds**, as designed.

The live game keeps today's engine (pack `quellis_energy` 0.3.x, 6 rounds) until the switch
in S6.

## What the model is

The chain, per round, for all teams of a section together. The market and suppliers are
shared, so teams cannot advance one at a time.

1. **Decisions.** Buy an option with a rollout approach, training share, licences and
   cut-over; audit, cleanse or govern a data entity; hire. Budget is $1.5M a round and
   carries over. Capex is paid in instalments.
2. **Data quality** per entity (vendor, item, bill of materials, customer, production,
   employee).
3. **Effective use E** per capability (about 25, e.g. AP three-way match, MRP). Built from
   Bass adoption, which is 4P fit-driven; a capacity ratio (licences, training, support
   hours, platform); and a data-quality factor.
4. **Unit KPIs** (15 rules feeding K1–K23). Each closes its gap from base to best by the
   weighted use of its capabilities. Legacy drift applies until the right capability is in
   use, plus AI-on-dirty-data risk.
5. **Customer attractiveness**, turned into share of a growing, seasonal market against
   incumbents.
6. **Forecast, plan and material orders.**
7. **Supplier allocation**, supplier by supplier: visibility, payment discipline, stability.
8. **Production, sales, stock and P&L.** Revenue is earned, not fixed.

## Slices

| Slice | Delivers | Proof |
|---|---|---|
| **S1 Model core** (DONE 2026-12-10) | All constants as pack content (`transformation.yaml`, generated from the reference by `backend/scripts/build_transformation_content.py`); a pure engine `backend/app/transformation/model.py` (`run_round` for a whole section). S2 moved that file onto `quellis_transformation`. | `tests/test_transformation_golden.py` loads `quellis_transformation`: engine = reference to 1e-12 for N=6/10 mixed, all-competent, all-median, perfect forecast; over-budget refused; design targets met; a nudged constant is detected |
| **S2 Decisions and state** (LOCAL PASS 2026-12-11) | Commands `model_buy`, `model_data`, `model_hire` on the sheet; model state in sibling table `transformation_round_v1`; `transformation.yaml` inside the digest of pack `quellis_transformation` (10 rounds). Live packs do not carry the file. | Per-command refusal on save; a scripted game through `SimulationService` equals `run_scripts`; a pack without the file refuses the commands |
| **S3 Section market step** (LOCAL PASS 2026-12-11) | Round advance runs the shared market once all teams are locked; one `transformation_round_v1` row; each team's result stores its record | 3 teams × 10 rounds equals `run_scripts`; a retried advance reuses `state_digest`; 10 teams × round 1 equals `run_round` and the ten advances finish within 30s |
| **S4 Scoring and why** (LOCAL PASS 2026-12-11) | Causal why on every computed KPI. K4, K5, K19 and K22 added from design/10. Four perspectives at one quarter each; T6 weights inside a perspective. K4 is reported and left out of the index. Revenue, margin and cost are indexed against their opening level and cannot score above 1. | `tests/test_transformation_why.py` and `tests/test_transformation_score.py`. Six-team mix mean firm score: competent 0.626, median 0.400, negligent 0.287. |
| **S5 Decision screens** (LOCAL PASS 2026-12-11) | Marketplace at /market: option choice, rollout, data audit, cleansing, governance, and hiring, plus a model debrief. Names and figures come from the pack display block and the same decision rules as the round. Packs without the model keep today's decision pages. | Disposable browser proof: the live pack is unchanged; a plan saves; an over-budget plan names the dollar shortfall and is not stored; the debrief after advance shows the firm score, revenue, and learning and growth with no raw keys. Not deployed. Not the live case. |
| **S6 Calibrate and switch** | Rehearsal of 10 rounds with archetypes; instructor tools for 10 rounds; live switch | Readiness proof for 10 rounds; switch script |

## Rules for every slice

- **Constants are pack content** (GOVERNANCE §4.6); formula shapes are engine code,
  documented against design/10 section numbers.
- **Riverside and the live Quellis 0.3.x stay unchanged** until S6. The model is opt-in by
  the presence of `transformation.yaml`.
- **The digest serialises absent fields as null** (`canonical_json`, `exclude_none=False`).
  So adding a `Casepack` field changes every pack's digest, and live instances need a
  version bump and switch. S1 therefore keeps the content outside `Casepack`; S2 folds it
  in together with the new pack version.
- **The reference model stays the specification.** If design/10 changes, regenerate the
  content and keep the golden test green.

## Questions S2 and S3 must answer first

1. **Advance.** Where can a section-wide market step hook into round advance? Today
   `SimulationService.advance` runs per team, atomically, and round control advances a
   section. The step needs every team's step-4 results before any team's step 5.
2. **Checkpoint state.** `CheckpointStateV1` is strict. Does the model's state (go-live,
   adoption, errors, inventory, pending capex, market memory such as churn, last order and
   a0) go into a new versioned field or a sibling table?
3. **Old decision types.** Which of today's decision categories survive in a model pack
   (strategy? policies? events?), and how do events interact with the model's KPIs?
4. **Ten rounds** in setup, scheduling and grading, which today assume the pack's round
   count; the Quellis pack has 6.

## Answers recorded with S2 and S3 (2026-12-11)

1. **Advance.** `SimulationService.advance` calls `ensure_section_round` when the pack has the model. The market round is written once, after every team is locked, and every later advance of that round reuses the row. Instructor round-control locks every team still on the round, then advances.
2. **State.** The model state is the sibling table `transformation_round_v1` (alembic `20261210_0016`), not a new checkpoint field. The row holds the section state, each team's record, and a `state_digest`.
3. **Old decision types.** Model commands are an added sheet category. Today's categories still save on the model pack. They do not feed the model's KPIs. That coupling is not part of S2.
4. **Ten rounds.** Only `quellis_transformation` has 10 rounds. `quellis_energy` and `quellis_isolation_fixture` stay on 6. Their `transformation.yaml` files were removed, and because that file was never in their digest, the digest is the one they had. The model pack's digest includes the file. No Casepack field was added.

S5 decision screens are a local pass (2026-12-11). The order from here is design/15-screen-and-launch-sequence.md. The model pack is not the live case, and this slice is not deployed.

## Firm score recorded 2026-12-11

The four perspectives count one quarter each. That headline was not in design/10 §3.2; it was chosen for this build. Inside a perspective the T6 weights still apply. A KPI with a start and a best is indexed between them. A KPI that is already a fraction uses that fraction. Revenue, operating margin and cost per kWh have no best, so each is indexed against its opening level and cannot score above 1. K4 is an absolute amount with a zero start, so it is reported and left out of the index, and its weight is spread across the other financial KPIs. K5 is adoption share (§4.1). K19 is users trained once per unit divided by all 273 (§8.6). K22 is catalog needs that went live on the promised date, divided by all 8 needs (§8.4).

## Rich decision fields — packs 0.5.0–0.6.0 (2026-12-16)

Design/09 S35, S36, S39/S40 and S44 fields were promoted onto the existing `model_buy`
command as optional fields. Absent fields, and explicit neutral values, reproduce the
calibrated design/10 model exactly (golden parity remains 1e-12). The pack carries the
vocabularies, costs, levels and multipliers in `transformation.yaml` `decision_fields`;
the engine reads them, never literals in code.

### 0.5.0 to 0.6.0: one shared set of add-on sliders

The binary `features` / `modules` list fields from 0.5.0 are replaced by one `addons`
field: a map of add-on key to integer level 0–100 (UI step 5). There is one shared core
catalogue; the UI and validation hide an add-on when it does not make sense for the
option's component need.

| Add-on | Applies to | Level 0–100 bands (cost and effect scale linearly) | Max capex / per-round opex |
|---|---|---|---|
| `integration` — Integration and master data | All applications and infrastructure | Basic 1–25 batch exchange · Standard 26–50 scheduled interfaces · Advanced 51–75 real-time APIs and master data · Leading 76–100 event-driven governed integration | $60k / $6k |
| `analytics` — Analytics and AI | All applications and infrastructure | Basic reports · Standard cross-system forecasting · Advanced AI forecasting/matching/vision · Leading predictive planning | $80k / $8k |
| `automation` — Workflow automation | All applications and infrastructure | Basic alerts/manual routing · Standard approvals/documents · Advanced rules-driven production and supplier exceptions · Leading adaptive end-to-end workflows | $50k / $5k |
| `security` — Security and monitoring | All applications and infrastructure | Basic SSO/roles · Standard monitoring and backups · Advanced failover and identity governance · Leading zero-trust and tested resilience | $60k / $6k |
| `mobile_portal` — Mobile and portal access | Business, data and AI options (needs 2–8); **excluded** on platform/hardware options (need 1: servers, firewalls, cloud/on-premises/hybrid platform) | Basic mobile view · Standard customer/supplier portal · Advanced mobile transactions and cases · Leading omnichannel partner integration | $50k / $5k |

At level `L` the add-on charges `max_capex × L/100` and `max_opex × L/100` and adds
`cap_bonus × L/100` to each capability when the system is live. Level 0 and an absent key
are neutral. The old infrastructure-only module effects (integration/master data, AI
quality, monitoring, plant execution/SPC, customer/supplier portals) are covered by these
five add-ons, so no new add-on choices were introduced and no capability is orphaned.

The student view exposes the add-on label, description, max cost, level bands and
`exclude_needs` so the UI can hide inapplicable add-ons and show the cost/offer as the
slider moves; it never exposes capability weights or effect multipliers. The client shows
live add-on cost, component cost (base option × tier × cut-over + add-ons) and whole-round
plan estimate; the budget check on save remains authoritative.

### Training and rollout design

Training keeps its program fields (`training_format`, `training_provider`,
`training_hours`, `training_practice`, `training_coach`) with the same calibrated scoring;
hours, practice and coaching are now range sliders with pack-defined level bands and a
live training-cost estimate. Rollout keeps the six complementary assets
(`rollout_redesign`, `rollout_rights`, `rollout_project_team`, `rollout_sponsor`,
`rollout_power_users`, `rollout_incentives`), each a 0–100 slider with a level band,
description and cost; `cost_max × percent / 100` is charged to `rollout assets` and the
same bounded adoption/value-capture/support effects apply.

Validation: `CommandV1` accepts `addons` as a map of up to 10 keys with integer levels
0–100 and rejects unknown fields, including the retired `features`/`modules`; the pack's
`_known` rejects keys not in the pack catalogue, levels outside 0–100, and add-ons listed
in the option's `exclude_needs`; `check_content` validates the add-on catalogue, cost
fields, level bands (contiguous coverage of 1–100), capability references and exclusion
needs. The student view never exposes outcome multipliers or effect weights.

Calibration and tests: `app/transformation/calibrate.py` checks neutral fields reproduce
the calibrated model, rich fields cost more and lift adoption/capability without exceeding
caps, and extreme choices stay bounded. `tests/test_transformation_fields.py` covers
command and pack validation, add-on applicability (core add-ons on platform and
applications; mobile_portal excluded on platform), linear level cost/effect, neutral
parity, training/rollout effects and the student view. The old 6-round tables remain
untouched and are not used by this model.

### Slider layout and interaction (2026-12-16)

Add-on sliders are presented as a compact four-column grid — Add-on, Level, What this level
offers, Cost — rather than separate cards; the same four-column table is used for rollout
assets and a three-column table (Setting, Level, What this level offers) for training
sliders. Rows have stable minimum heights so moving a slider does not shift the modal
layout. Range inputs use a larger 18px thumb and reset margins.

The design-canvas runtime keeps the live DOM and scroll position intact while a range input
is active or being dragged: it patches nodes in place (DOM morph) during range interaction
and keeps the same input node and event handler, so pointer drags follow smoothly, track
clicks work, and the modal does not move or jump. Other state changes still use the normal
full render. `frontend/scripts/prove_slider_ux.py` performs a real mouse drag and asserts
node continuity, focus, unchanged modal position and unchanged scroll position, live cost
updates and track-click behaviour.

### Create wizard as a modal dialog (2026-12-16)

The + Add wizard on Applications, Training, Rollout and IT infrastructure opens in the same
fixed-overlay dialog pattern as the edit modal: a 1040px max-width card with header title
and step line, close control in the header, scrollable body containing the step indicator,
step content and add-on/rollout slider tables, and a sticky footer with Close, Previous,
Next/Save actions. The underlying landing or list page stays visible and in place behind
the overlay while the wizard is open, and closing the wizard returns to that view without
discarding the page context. Range sliders inside the wizard use the same stable in-place
morph path, so drags and track clicks remain smooth and the dialog does not move.
`frontend/scripts/prove_wizard_modal.py` verifies the dialog role, fixed overlay,
background page presence, slider drag stability inside the wizard, close behaviour and
1024/720 fit.

### Wizard identity and per-screen field ownership (2026-12-16)

Wizard steps after system selection show a persistent selected-system banner at the top of
the dialog body: code tile, name, category, sourcing type, fit, upfront cost, per-round cost
and lead time. This confirms the system being configured before its tier/add-ons or
training/rollout settings are edited.

To stop asking for the same shared delivery fields on every screen, field ownership is now
split by screen while the underlying `model_buy` contract is unchanged:

- **Applications / IT infrastructure** edit only the system choice, tier and add-ons. The
  delivery inputs (rollout approach, cut-over, training coverage, licences) are not shown;
  new plans start with Basic training, Big bang, 80% trained and 100% licences until changed
  on Rollout or Training. The delivery note says where those settings live.
- **Rollout** edits rollout approach, cut-over, licences and complementary rollout assets.
  Training coverage is shown read-only and is set on Training.
- **Training** edits people trained coverage and training program design (format, provider,
  hours, practice, coaching). Rollout approach, cut-over and licences are shown read-only
  context and are set on Rollout.
- Inherited replacement forms follow the same ownership rules.

The backend still requires rollout, cut-over, training and licences on every `model_buy`
because each is a real model input, not decoration: rollout approach changes promotion,
Bass adoption parameters and training cost per person; cut-over changes customer price
score and phased cut-over carries a capital multiplier; people trained plus training-program
quality drive initial adoption and capacity; licences drive the capacity ratio and per-round
opex. They are therefore kept in the engine and sheet contract, just edited on their owning
screens instead of duplicated everywhere.

### Pack 0.7.0 — asset classes, new shared-enterprise options and existing-system training (2026-12-16)

**Asset class is separate from need.** The model's need ids (1 Platform, 2 ERP, 3 MES,
4 Supply chain, 5 CRM, 6 HR, 7 Data, 8 AI) are business-capability domains used by
capabilities, unlocks and scoring. They are not the catalog split. Every option now carries
an explicit `asset_class`:

- `infrastructure` — shared enterprise services: Public cloud, On-premises refresh, Hybrid
  platform, Cloud warehouse, Data lake, Integration platform, Master data management,
  Collaboration and email suite, Knowledge and content management.
- `application` — department applications: ERP (enterprise-scoped: SAP, NetSuite, Kingdee,
  Custom ERP, Hybrid ERP), MES, supply chain, CRM, HR, BI and OLAP, Department data mart,
  and the AI use cases (forecasting, vision inspection, invoice matching, churn prediction).

The Applications and IT infrastructure catalogs filter by `asset_class`, not by need.
Inherited classification follows the same rule: Exchange email and SQL Server are
infrastructure (collaboration and data); Excel/Access and Sage 300 are applications.

New options in 0.7.0:

- `collab` — Collaboration and email suite: need 1 Platform, category Collaboration,
  infrastructure, capex $0.30M, opex $0.05M/round, lead 1, capability
  `enterprise_collaboration` 0.85, all nine units.
- `knowledge` — Knowledge and content management: need 1 Platform, category Knowledge,
  infrastructure, capex $0.20M, opex $0.03M/round, lead 1, capability `knowledge_mgmt` 0.85,
  all nine units.
- `data_mart` — Department data mart: need 7 Data, category Data mart, application, capex
  $0.12M, opex $0.02M/round, lead 1, capabilities `reporting_olap` 0.55 and `data_store`
  0.45; unlocks when a warehouse or data lake is live.

Collaboration and knowledge contribute additive weights to K20 staff turnover
(`enterprise_collaboration` 0.10, `knowledge_mgmt` 0.10). Existing scripts do not buy these
options, so the additive terms are zero and design/10 golden parity, calibration targets and
the ten-round 81.7% / 49.6% / 24.8% outcomes are unchanged.

**Training existing systems.** A new transformation command `model_training` carries
`target` (an inherited baseline asset key such as `email`, `stock_database`, `spreadsheets`
or `erp`, or a previously owned option key), a training share `train`, and the same optional
training-program fields (`training_format`, `training_provider`, `training_hours`,
`training_practice`, `training_coach`) as a buy. The runtime maps it to an
`existing_training` decision. The engine:

- rejects unknown targets and options not already owned before this round;
- charges training at `decision_fields.training.existing_per_user` (0.0002 $M per user),
  the target units' system-user pool, the training share and the program cost multiplier;
- stores the plan on `Team.existing_training` and includes its effective trained share
  (program quality multiplier applied) in K19 training coverage for the target units.

Inherited baseline assets carry `training_units` (mapped to pack unit keys), and the student
baseline payload exposes `training_unit_names` and `training_pool`.

**Rollout and Training scopes.**

- Rollout lists only new systems planned for the current round, across both asset classes,
  with an Application/Infrastructure filter. It no longer shows inherited or prior-owned
  systems and does not offer an Add action; delivery is configured on the new system's plan.
- Training can target both new and existing systems. Its picker shows:
  - new systems planned this round (saving edits that buy's training fields), and
  - existing inherited assets or previously owned options (saving a training-only
    `model_training` plan).
- Training View Existing lists planned/owned buys, training-only existing-system programs,
  and the inherited on-the-job baseline; both Rollout and Training expose All / Applications /
  Infrastructure filters and asset-class badges.

Proofs: `frontend/scripts/prove_training_targets.py` covers the existing/new training target
flow, filters, modal edits, persistence and removal; `prove_decision_screens.py`,
`prove_inherited_plans.py`, `prove_rollout.py`, `prove_company.py` and responsive checks are
updated for asset classes, Rollout new-only and the new shared-infrastructure options.
Backend coverage lives in `backend/tests/test_transformation_asset_classes.py`.

### Cost clarity — capital vs recurring operating cost (2026-12-16)

Decision pages now state the cost policy instead of relying on an assumed budget note:

- Every Applications, IT infrastructure, Rollout and Training page header carries a short cost
  policy note: capital costs are paid in equal parts over each system's lead time, starting
  this round; operating costs per round start at go-live and are charged every round while
  the system remains live.
- Option picker cards show capital cost and how it is paid over the lead time, plus
  operating cost per round from go-live with the go-live round (planning round + lead) and
  that the charge repeats every round while live.
- The wizard selected-system banner shows the same separation, and the wizard shows a
  dynamic note with the selected system's exact capital, lead time, operating cost and
  go-live round.
- Edit modals label the figures **Capital cost (paid over lead time)** and **Operating cost
  per round from go-live**, and repeat the policy note with the system's actual go-live
  round.
- The student API exposes `capex_note`, `opex_note` and `golive_round` on each option and
  `operating_note` alongside `capital_note` on the budget; `opex_text` reads as
  "$30,000 operating cost per round from go-live". Marketplace footers/notes include both
  the capital and operating notes.

`frontend/scripts/prove_cost_clarity.py` verifies the IT infrastructure picker card, wizard
banner/note and edit modal for Master data management ($250,000 capital paid over 2 rounds;
$30,000 operating cost per round from go-live, starting round 3).

The wizard and edit modal now use a **1220px** dialog so the cost information has room.
Cost strips show each figure on two readable lines — capital first, then operating cost per
round from go-live — at 13px/12.5px rather than wrapping long combined strings in narrow
columns. Wizard delivery/summary notes sit in a spaced `.dc-plan-notes` panel, and the
bottom cost-strip note only reminds that figures update live and saving runs the budget
check; the full capital/operating policy is presented once in the wizard callout or modal
Commercials section rather than repeated in a cramped line.

### Enterprise map — dedicated live canvas (2026-12-16)

The Enterprise Nervous System concept is now a real dedicated route, `/map`, linked from the
AppShell sidebar and from every design-screen sidebar (`Map.dc.html` resolves to `/map`).
It is a React page (`frontend/src/pages/EnterpriseMap.jsx`) outside the design-screen shadow
DOM, so the live canvas can pan/scale cleanly and open a console drawer.

**Backend graph.** `backend/app/transformation/map.py` builds the map from the pack content
and the team's model state and returns it as `view["map"]`:

- Node kinds: external world, value-chain units, inherited assets, option systems (shared
  enterprise infrastructure, planned/live purchases, locked blockers), and the decision hub.
- Node status: `live`, `planned` (current-round decision or on order), `inherited`,
  `available` or `locked`; each option carries its real capital/operating cost strings,
  lead time, go-live round, capabilities, units, data entities, feeds/depends and an action
  route to the owning decision screen.
- Edges: material value-chain flows labelled from model MWh per round; legacy manual links
  for inherited Sage/Excel/Email/SQL; integration/MDM/warehouse/lake spine; pack unlock
  dependencies (blocked when prerequisites are not live); analytics/AI decision inputs to
  the scorecard hub; platform hosting edges when a platform option is planned/live.
- Volumes are real model quantities only — MWh per round, system-user pools, six master
  entities and 23 KPI measures — with no synthetic event counts. Blockers come from pack
  unlock reasons.

**Frontend canvas.** The 1040×620 logical board scales to fit the available canvas; the
right console drawer opens on node click and the canvas resizes/refits so no node is
covered. Clicking a node highlights it and its neighbours, dims unrelated nodes/edges and
shows connected flow labels. Flow lenses (All, Material, Data, Master data, Decisions,
Platform) filter the network; active/planned links animate small SVG packets along their
arrow paths, with Pause/Resume and `prefers-reduced-motion` support; blocked/legacy links
stay dashed. Edge labels are collision-placed against node rectangles so they do not cover
nodes; the drawer also lists the selected node's connected flows with their labels and
real volumes. Esc or the drawer close button clears selection. The footer shows the round
timeline and real live-model quantities.

Proofs: `backend/tests/test_transformation_enterprise_map.py` covers nodes, material MWh
volumes, locked blockers, dependencies and planned-buy appearance;
`frontend/scripts/prove_enterprise_map.py` covers navigation, selection/neighbour/dim
states, drawer contents, flow lenses, pulse pause/resume, switching nodes, inherited action
navigation and Esc close.

### Enterprise map release verification (2026-12-16)

Public read-only verification passed on https://mis-sim.camdani.com: navigation via the
design sidebar, all 39 Round-1 nodes, node selection and neighbour/dim states, drawer
contents, flow lenses, pulse pause/resume, node switching, inherited action navigation and
Esc close. Backend full gate: 969 passed, 49 PostgreSQL-only skipped, all guards green.
