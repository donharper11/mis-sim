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

## Rich decision fields — pack 0.5.0 (2026-12-16)

Design/09 S35, S36, S39/S40 and S44 fields were promoted onto the existing
`model_buy` command as **optional** fields. Absent fields, and explicit neutral values,
reproduce the calibrated design/10 model exactly (golden parity remains 1e-12). The pack
carries the vocabularies, costs and multipliers in `transformation.yaml`
`decision_fields`; the engine reads them, never literals in code.

| Screen | Fields on `model_buy` | Cost and scoring effect |
|---|---|---|
| Applications | `tier` (basic / standard / advanced / premium), `features` (analytics, mobile, portal, automation, integration, ai_copilot) | Tier multiplies capex and per-round opex and scales the option's capability effect (×0.85/0.90 basic … ×1.55/1.20 premium). Each feature adds one-off capex, per-round opex and a weighted capability bonus when the system is live. |
| IT infrastructure | `tier`, `modules` (integration, master_data, security, plant_connectivity, analytics_ai, mobile_portal) | Same tier rule; each module adds capex/opex and a weighted capability bonus when the platform option is live. |
| Training | `training_format` (class / online / vendor / job), `training_provider` (hr / vendor / integrator), `training_hours` (2–40), `training_practice` (0–100), `training_coach` (0–100) | Baseline (classroom, in-house HR, 12h, 40% practice, 20% coaching) is neutral. Format, provider and depth scale training cost and the effective training share used for initial adoption and capacity (clamped 0.5–1.5 effect, 0.4–4.0 cost). |
| Rollout | `rollout_redesign`, `rollout_rights`, `rollout_project_team`, `rollout_sponsor`, `rollout_power_users`, `rollout_incentives` (each 0–100; 0 is neutral) | Each slider charges `cost_max × percent / 100` to a `rollout assets` spend line. Governance/managerial assets lift initial adoption and Bass growth; redesign/rights lift value capture; project team adds support capacity while live. Effects are bounded so capability and adoption never exceed 1. |

Validation: `CommandV1` rejects unknown tiers/formats/providers, out-of-range numbers,
duplicate list keys and optional fields on other operations; the pack's `_known`
rejects keys not present in the pack vocabularies; `check_content` validates the
`decision_fields` block and its capability references. The student view exposes labels,
costs and ranges only, never outcome multipliers or effect weights.

Calibration and tests: `app/transformation/calibrate.py` adds three checks (neutral fields
reproduce the calibrated model; rich fields cost more and lift adoption/capability without
exceeding caps; extreme choices stay bounded). `tests/test_transformation_fields.py` covers
command validation, pack validation, neutral parity, tier/feature/module/training/rollout
effects and the student view. The old 6-round tables remain untouched and are not used by
this model.

### Decision-screen popups (2026-12-16)

Every View Existing decision modal is actionable rather than read-only. Round 1 existing
records are inherited from Round 0 and later rounds show previously ordered systems; both
open with the page's factual record above an editable "Plan a replacement or addition for
the next round" form. The form offers an available system selector plus the real page
fields: tier and features (Applications), tier and modules (IT infrastructure), training
format/provider/hours/practice/coaching (Training), and rollout/cut-over/training/licences
plus complementary rollout assets (Rollout). "Save plan for this round" writes or replaces a
`model_buy` decision on the round sheet; the inherited/ordered record itself stays in
service. Planned cards keep the inline edit modal. Rollout's empty View state keeps its
direct Add action. `frontend/scripts/prove_inherited_plans.py` verifies fields, save,
reopen and remove for Applications, IT infrastructure and Training plus the Rollout empty
action.
