# Design 16 — Laudon & Laudon curriculum alignment expansion (DRAFT)

**Status:** queued expansion in `quellis_transformation` **0.8.0**. Captured 2026-12-16
from the user's curriculum review and tracked in `TODO.md` as `CURRIC-01`–`CURRIC-09`.
**C16-0 (0.8.0 schema/versioning), C16-1 (Ch 1 IS Strategic Objectives), C16-2 (Ch 6
governance/audit/data foundations), C16-3 (Ch 9 Bullwhip/CRM) and C16-4 (Ch 2 system
roles + Power BI/Tableau) are implemented on 2026-12-19** — see
[`docs/laudon-ch1-objectives-2026-12-19.md`](../docs/laudon-ch1-objectives-2026-12-19.md),
[`docs/laudon-ch6-governance-2026-12-19.md`](../docs/laudon-ch6-governance-2026-12-19.md),
[`docs/laudon-ch9-bullwhip-crm-2026-12-19.md`](../docs/laudon-ch9-bullwhip-crm-2026-12-19.md) and
[`docs/laudon-ch2-system-roles-2026-12-19.md`](../docs/laudon-ch2-system-roles-2026-12-19.md)
C16-5 (Ch 2 management levels + Inbox/personas), C16-6 (Ch 5 IT Powerhouse), C16-7 (Ch 5
IT Lab LB-01–LB-04) and C16-8 (Ch 4 ethics/social challenges) are implemented on 2026-12-19 — see
[`docs/laudon-ch2-inbox-personas-2026-12-19.md`](../docs/laudon-ch2-inbox-personas-2026-12-19.md),
[`docs/laudon-ch5-it-powerhouse-2026-12-19.md`](../docs/laudon-ch5-it-powerhouse-2026-12-19.md),
[`docs/laudon-ch5-it-lab-2026-12-19.md`](../docs/laudon-ch5-it-lab-2026-12-19.md) and
[`docs/laudon-ch4-challenges-2026-12-19.md`](../docs/laudon-ch4-challenges-2026-12-19.md).
C16-9 builder calibration, full PostgreSQL gate, browser/responsive proofs and the
pack-version switch plan are complete on 2026-12-19 — see
[`docs/laudon-080-calibration-review-2026-12-19.md`](../docs/laudon-080-calibration-review-2026-12-19.md)
and [`docs/laudon-080-release-readiness-and-switch-plan-2026-12-19.md`](../docs/laudon-080-release-readiness-and-switch-plan-2026-12-19.md).
The independent audit of 0.8.0 at code `f042709` passed for new sections on 2026-12-19
(all required checks Pass; the minor documentation finding `AUD-2026-12-19-002` is
corrected in [`docs/audit-response-080-2026-12-19.md`](../docs/audit-response-080-2026-12-19.md)).
After the audit closed, the user authorized making 0.8.0 live: Sections A/B/C were migrated
to clean 0.8.0 round 1 and Showcase section S was added at round 6 (see
[`docs/live-080-migration-and-showcase-2026-12-19.md`](../docs/live-080-migration-and-showcase-2026-12-19.md)).
QA-05 final acceptance remains external/open; 0.7.0 remains the frozen calibration baseline.

**Audience:** engine, pack-content and UI builders; independent reviewer.

---

## 0. Locked user decisions

| Topic | Decision |
|---|---|
| Ch 1 IS objectives | Teams choose **up to 3 of 4** selectable objectives. **Competitive Advantage is derived** (not selectable). **Survival** is excluded from selection. Selecting 0 objectives is the neutral legacy state for calibration; playable sections encourage/require 1–3 when the feature is used. |
| Specialized assets | **Hard gate**: specialized applications/infrastructure tied to an objective are unavailable to teams that did not select that objective. |
| IT Powerhouse & IT Lab | **Revive both in the next pack expansion.** Prototypes exist in `frontend/src/design/screens/` and `mockups/p0-layered/project/`. |
| Ch 2 DSS/ESS | Use **both**: derive DSS/ESS from existing data/BI/AI/portal configuration **and** add named products such as **Power BI** and **Tableau**. |
| Ch 6 governance | Compact **governance policy configuration** plus **recurring data-quality audit** each cycle; **deterministic engine scoring**; AI may narrate/interpret only. |
| Ch 9 Bullwhip | Simple supporting diagnostic KPI: it should affect **business turnover (sales/revenue)**, **supplier reliability**, and/or **demand forecasting accuracy**; it is not directly weighted in the Balanced Scorecard. |
| Textbook guide | Qdrant `mis_textbook` at `192.168.50.186:6333` (1,049 chunks, chapters 1–14) is the reference; verified chapter content for 1, 2, 4, 5, 6 and 9. Existing mappings: `design/11-layered-flow/laudon-inventory.md`, `docs/curriculum-coverage.md`. |

This document specifies the **next expansion**; it does not change the audited candidate.
Anything marked **(provisional)** is a first-pass value for pack authoring/calibration and
must be reviewed before release.

---

## 1. Cross-cutting principles and compatibility

1. **Pack version:** all changes land in `quellis_transformation` **0.8.0** (digest-pinned;
   0.7.0 remains registered for existing instances and prior proofs). No new pack version is
   created for UI-only fixes.
2. **Neutral-state parity:** with no objectives, no programs, no lab deployment, no
   governance policy/audit, no new products and no Bullwhip-relevant changes, the ten-round
   output must reproduce 0.7.0 exactly (calibration invariant; B6 remains 81.7% / 49.6% /
   24.8% and grades 0.8173 / 0.4958 / 0.2483). New mechanisms only activate from authored
   pack rules and explicit decisions.
3. **No cosmetic fields:** every new decision has a cost, persistence, a validation path,
   a round-close effect (or a deterministic diagnostic), a `why`/debrief explanation and a
   test. New telemetry must come from model state, never invented numbers.
4. **Deterministic scoring:** all scored outcomes come from engine state and authored pack
   rules. AI is optional narration/role-play with grounded facts and disabled-provider
   fallback; AI never computes scores or recommends a plan.
5. **Taxonomy discipline:** keep `asset_class` = `infrastructure | application` for
   ownership/capex/rollout/map semantics. Strategic objectives add an **objective gate and
   strategic layer**, not a third top-level asset class. System types (TPS/MIS/DSS/ESS)
   are **roles/capabilities**, not a replacement for asset class.
6. **No double counting on the Balanced Scorecard:** Competitive Advantage and Bullwhip
   Index are supporting/derived diagnostics. Objective alignment is a bounded multiplier
   on authored capability effects; it is not an extra score block.
7. **State persistence:** new team state lives in the transformation team-state dataclass
   serialized into `transformation_round_v1`; new commands are stored in the existing sheet
   command list. No new relational tables are required for this expansion.
8. **Deferred but recorded:** `design/15` temporarily parked Inbox, IT Lab and IT
   Powerhouse for finish lines A/B; this expansion explicitly reopens them.

---

## 2. Chapter 1 — IS Strategic Objectives layer

Laudon ch. 1 §1.4 (`ch01_s005_c000`) lists six strategic business objectives:
operational excellence; new products, services, and business models; customer and
supplier intimacy; improved decision making; competitive advantage; survival.

### 2.1 Selectable objectives (hard-gated layer)

Four selectable objectives, **1–3 selected** (`max 3`):

| Key | Display name | Textbook wording | Focus |
|---|---|---|---|
| `operational_excellence` | Operational Excellence | Operational excellence | Cost, throughput, quality, process automation |
| `innovation` | New Products, Services & Business Models | New products, services, and business models | Innovation, R&D, digital twin, new/service business models |
| `customer_supplier_intimacy` | Customer & Supplier Intimacy | Customer and supplier intimacy | Customer/supplier insight, collaboration, portals, analytical CRM |
| `improved_decision_making` | Improved Decision Making | Improved decision making | DSS, forecasting, analytics/AI decision support, executive reporting |

- **Survival** is a displayed baseline obligation (security, continuity, compliance,
  privacy), not a selectable slot. Below-baseline states are handled by existing
  security/data/governance and Ch 4 challenge consequences.
- **Competitive Advantage** is derived (see 2.4), not selectable and has no gate.
- The selected set is an **umbrella/portfolio mandate** underneath the positioning
  strategies (Cost Leadership, Differentiation, Focus, Laggard), not a replacement.

### 2.2 Decision contract and timing

New sheet command:

```json
{"key":"objectives_current","op":"model_objectives","objectives":["operational_excellence","improved_decision_making"]}
```

- `objectives`: unique list, valid keys only, length 1–3 when the command is present.
- Absent command = neutral/empty objective set. The engine accepts 0 objectives for
  legacy/0.7.0 compatibility and for calibration.
- The sheet's objective set is treated as the **effective objective set for gating in that
  round** (declaring an objective and buying its specialized asset in the same round is
  allowed); model-state effects apply from the round close onward.
- **Timing (provisional):** free selection/change through end of round 2; one change in
  rounds 3–5 with `objective_change_cost` (provisional `$0.25M`) and alignment disruption
  for 2 rounds; locked from round 6. Pack-driven, same cadence as the positioning strategy.
- Validation errors: invalid key, duplicates, >3, too late, already changed, locked round.
  No partial save.

### 2.3 Hard-gated specialized assets

- Pack option field:
  ```yaml
  objective_gate:
    any_of: [operational_excellence]   # team must hold at least one listed objective
    # optional: all_of: [...]          # if a future asset needs multiple objectives
  ```
- Gate is evaluated server-side for every `model_buy` in the sheet; client cannot bypass.
- UI: gated cards show a lock chip “Requires IS objective: Operational Excellence” and are
  not selectable; Enterprise map shows the same blocker. Map drawer action stays discoverable.
- **No existing core 0.7.0 option is hard-gated retroactively** (to preserve compatibility).
  New specialized assets carry the gates.

**Provisional specialized catalogue (first-pass names/costs/caps; authoring/calibration
will refine):**

| Objective | Key | Name | Asset class / need | Units | Capex / opex / lead | Caps |
|---|---|---|---|---|---|---|
| Operational Excellence | `process_automation_kit` | Process automation kit | application / 3 | operations, inbound_logistics, outbound_logistics | $0.30M / $0.035M / 1 | `process_automation` 0.85, `quality_spc` 0.40 |
| Operational Excellence | `quality_control_tower` | Quality control tower | application / 3 | operations, procurement | $0.26M / $0.030M / 1 | `quality_spc` 0.80, `production_execution` 0.40 |
| Innovation | `innovation_lab` | Innovation lab & digital twin | application / 8 | technology, operations, finance | $0.40M / $0.045M / 2 | `digital_twin` 0.80, `innovation_pipeline` 0.65 |
| Innovation | `servitization_platform` | Product-service platform | application / 5 | sales_marketing, technology, service | $0.34M / $0.040M / 1 | `servitization` 0.80, `customer_portal` 0.45 |
| Customer & Supplier Intimacy | `supplier_exchange` | Supplier collaboration exchange | infrastructure / 4 | procurement, inbound_logistics, outbound_logistics | $0.28M / $0.035M / 1 | `supplier_collaboration` 0.90, `supplier_visibility` 0.75 |
| Customer & Supplier Intimacy | `customer_value_platform` | Customer value & co-creation platform | application / 5 | sales_marketing, service | $0.30M / $0.035M / 1 | `customer_analytics` 0.80, `customer_360` 0.45 |
| Improved Decision Making | `decision_modeler` | Decision modelling suite (DSS) | application / 7 | finance, operations, sales_marketing | $0.28M / $0.035M / 1 | `dss_decision_support` 0.85, `demand_forecasting` 0.45 |
| Improved Decision Making | `executive_cockpit` | Executive strategy cockpit (ESS) | application / 7 | finance, sales_marketing, operations | $0.36M / $0.045M / 1 | `ess_executive` 0.85, `reporting_olap` 0.45 |

New capabilities are wired to real KPI rules and `why` explanations; no capability is
display-only. Unlock rules can further require data/platform prerequisites.

### 2.4 Derived Competitive Advantage

- Not a selectable objective, no hard gate, **not a BSC weight**.
- Computed at round close as a diagnostic from the team's relative performance in the
  section:
  - components: firm score percentile, market-share percentile, operating-margin
    percentile (provisional formula: mean of peer percentile ranks across the three;
    solo-section fallback uses normalized firm score, share vs opening and margin vs
    target, documented and tested);
  - displayed on Strategy, Dashboard and Debrief as `Competitive advantage: Leader /
    Contender / Follower` with component breakdown and the question “what produced it?”
  - does not change scores or gates; may be used in later narrative/diagnostics.
- Exact percentile/by-round formula is a pack/engine function with deterministic tests.

### 2.5 Objective alignment effect (bounded, pack-driven)

- Pack options/capabilities carry `objective_fit` mapping objective → 0..1.
- At round close, when objectives are active, a bounded alignment multiplier is applied
  to authored capability raw values before KPI aggregation:
  `cap_eff = cap * (1 + alignment_bonus * alignment_score)` where
  `alignment_score = sum(fit[c, ob] for selected objectives)`, capped by
  `objective_alignment_cap` (provisional `alignment_bonus = 0.10`,
  `cap = 0.18`). With no objectives, multiplier is exactly 1.0 (golden parity).
- Hard gates enforce specialized access; alignment makes objective-aligned portfolios pay
  off more. Mismatch with positioning strategy is allowed and explained in debrief.
- Tests: no objectives = exact 0.7.0 outputs; same portfolio with/without matching
  objective differs only where pack rules specify; bounds hold; no NaN/negative effects.

### 2.6 Strategy UI

- Positioning strategy cards/section stay.
- Under it, **IS Strategic Objectives** section: four cards with textbook wording, “up to
  3” counter, why-it-matters description, selected-objective fit summary, link to gated
  assets, provisional change rules, and a **Competitive Advantage** derived card plus a
  **Survival baseline** obligations card.
- Objective selection saves through `transformation` sheet command, survives reload, and
  appears in debrief/report.

---

## 3. Chapter 2 — management levels, AI personas/Inbox and IS system types

### 3.1 Management levels, personas and Inbox

- Restore **Inbox** (`/inbox`) as the unified request/conversation surface; reverse the
  A7 hiding of Inbox.
- Persona roster (pack `personas`) includes:
  - `management_level`: `operational | tactical | strategic`;
  - unit/function, role, authored ground facts, communication style;
  - scoped facts only from engine state; AI provider optional, deterministic authored
    replies as fallback.
- Authored round requests arrive in Inbox and are tagged by level:
  - operational (TPS): shift/stock/quality incidents, data-entry corrections;
  - tactical (MIS/DSS): variance reports, forecast/plan questions, vendor/process choices;
  - strategic (ESS): portfolio/strategy/risk/ethics decisions.
- Structured responses are sheet commands (e.g. `model_request_response` with request ID,
  choice, optional note) that drive real state/KPIs; AI conversation/notes are
  non-scoring narration. No free-text AI scoring; no plan recommendations.
- AI-01 is the delivery vehicle for the grounded persona turn UI; this expansion defines
  the level-aware roster and inbox request types. Disabled-provider fallback must work.
- Level coverage test: at least one operational, tactical and strategic request per 10-round
  game; responses visible in debrief.

### 3.2 TPS / MIS / DSS / ESS classification and derivation

Each option declares authored **system roles** for display and rules:
`tps`, `mis`, `dss`, `ess`, `kms` (KMS/collaboration where applicable).

- **TPS:** ERP/MES/SCM operational modules, CRM operational modules, WMS/payroll etc.
- **MIS:** reporting/monitoring from transaction systems; BI/OLAP, Power BI, Tableau,
  ERP MIS reports.
- **DSS:** derived when the team has a live data foundation (warehouse, lake or mart) +
  integration/master-data foundation + an analytical capability (BI/OLAP, Power BI,
  Tableau, forecasting, `decision_modeler`) + Analytics & AI add-on ≥ pack threshold
  (or an authored AI decision feature). This is the “drop AI into something to enable a
  DSS” mechanic.
- **ESS:** derived when DSS or MIS foundation is present + executive presentation/portal
  (Power BI/Tableau/`executive_cockpit` + Mobile & portal add-on ≥ pack threshold or
  authored executive module) + security/SSO threshold, with executive use/support.
- Derived states are computed deterministically each round and exposed in
  `present.build_student_view` and round results; tags shown in Applications, Marketplace,
  Enterprise map and Debrief.
- New capabilities/rules:
  - `dss_decision_support` affects forecast accuracy, inventory accuracy, margin/decision
    quality and scenario choices (pack KPI rules);
  - `ess_executive` affects strategic/decision oversight (bounded portfolio/alignment
    effectiveness, e.g., objective alignment realization or management-quality rule; no
    double-counted flat bonus);
  - TPS/MIS remain anchored to operational accuracy/cost/control KPIs.

### 3.3 Named products: Power BI and Tableau

Add two application options (available to all; not gated), in need domain 7
(Data/BI; display category Analytics/BI) and units finance/sales_marketing/technology:

| Key | Name | Asset class | Capex / opex / lead (provisional) | Caps |
|---|---|---|---|---|
| `power_bi` | Microsoft Power BI | application | $0.14M / $0.018M / 1 | `visual_analytics` 0.85, `reporting_olap` 0.45 |
| `tableau` | Tableau | application | $0.24M / $0.032M / 1 | `visual_analytics` 0.90, `reporting_olap` 0.40 |

- They are strong BI/visualisation products; **DSS/ESS still requires the data + AI +
  portal configuration above**, not just the purchase.
- Existing `bi_olap` remains; clear display names prevent duplicate/cosmetic confusion.
- Pack prices/tiers remain provisional; market cards show real cost, lead and prerequisites.

### 3.4 System-type UI and debrief

- Applications/Marketplace cards show role chips: `TPS`, `MIS`, `DSS-enabled`,
  `ESS-enabled`, `Operational CRM`, `Analytical CRM` (as applicable) with prerequisite
  tooltips.
- Enterprise map edges/labels reflect data → BI → DSS/ESS flows and show blockers.
- Debrief/why panel explains how each enabled type contributed and what was missing when a
  DSS/ESS was not enabled.

---

## 4. Chapter 4 — ethics and social issues in round challenges

- The 10-round transformation engine currently has no challenge/event subsystem; the old
  pack’s `events.yaml` privacy event is not loaded by `transformation.yaml`. This expansion
  adds a real challenge layer.
- Pack content `challenges` (authored per round; 1–2 per round across 10 rounds) with:
  `id`, `round`, `chapter` (4 + linked chapter), `moral_dimension`
  (`information_rights_privacy`, `property_rights`, `system_quality`,
  `quality_of_life`, `accountability_control`, plus `ai_bias_surveillance`,
  `sustainability_ewaste`), management level, prompt, response options, costs/delays, and
  deterministic effects.
- Coverage requirement: across the 10 rounds every moral dimension is exercised at least
  once; each challenge has at least one response with a real tradeoff (cost vs risk/trust/
  adoption/compliance/KPI).
- Effects can touch NPS/trust, churn, adoption, turnover, regulatory cost/delay, security/
  data-governance risk, and debrief causal explanations. No quiz-only or cosmetic options.
- UI: Inbox request cards (with Inbox) and/or Dashboard “Open challenges” linked card;
  structured response saved in sheet; outcomes in round result/Debrief with chapter tag.
- AI may narrate the scenario or explain the outcome from structured facts; deterministic
  engine computes effects. No free-text scoring.
- Source references: `design/11-layered-flow/laudon-inventory.md` §5f; Qdrant chunks
  `ch04_s002_c003`, `ch04_s002_c005` etc.

---

## 5. Chapter 5 — restore IT Lab (LB-01–LB-04) and IT Powerhouse

### 5.1 IT Powerhouse (programs/boosters)

**History:** `design/09` S39, S45, S56, S62; prototypes
`mockups/p0-layered/project/Powerhouse.dc.html` and
`frontend/src/design/screens/Powerhouse.dc.html`. Hidden by `design/15` A7 and
`dcRuntime.js`/`DesignScreen.jsx`. Revive in 0.8.0.

- **Navigation:** restore `Powerhouse.dc.html` → `/powerhouse` after Rollout; remove from
  hidden nav removal and A7 hidden list; live view from `/transformation` (no sample data).
- **Pack catalogue:** eight programs from S45, first-pass names/costs/durations:

| ID | Program | Complement (Table 1.3) | Target | Duration | Cost |
|---|---|---|---|---|---:|
| PB-01 | Process redesign sprint | Organizational | One go-live | 1 round | $0.12M |
| PB-02 | Decision-rights workshop | Organizational | One unit | 1 round | $0.03M |
| PB-03 | Executive roadshow | Managerial | Firm-wide | 2 rounds | $0.06M |
| PB-04 | Power-user bootcamp | Managerial | One unit | 2 rounds | $0.08M |
| PB-05 | Innovation challenge | Managerial | Firm-wide | 1 round | $0.04M |
| PB-06 | Technical college partnership | Social | Firm-wide | 2 rounds | $0.10M |
| PB-07 | Vendor implementation partner | Social | One go-live | 1 round | $0.15M |
| PB-08 | Industry standards group | Social | Firm-wide | 2 rounds | $0.05M |

- **Decision command:** `model_program` with `program`, optional `target` (`unit` key or
  go-live option key); save replaces/plan; max **2 programs committed per round**; one
  purchase per same program per round; budget must cover cost; target validated; repeat
  purchases allowed across rounds with diminishing effect (repeat multiplier pack-driven;
  provisional `0.6^prior_count`, floor `0.25`).
- **Timing/cancellation:** committed in round t, paid from round-t IT budget (one-off
  expense, not amortized capital); can be removed (cancelled) from the sheet before round
  close at no charge; after close starts at **t+1** for `duration_rounds`; status
  `Planned → Active → Expired`; active programs cannot be cancelled mid-duration.
- **Effects (declarative pack modifiers, bounded and tested):**
  - PB-01 `rollout_capture` boost for targeted go-live (process/redesign capture).
  - PB-02 `rollout_capture`/`decision_rights` boost for targeted unit's systems.
  - PB-03 sponsor adoption rate/initial sponsor boost firm-wide.
  - PB-04 power-user adoption boost for targeted unit.
  - PB-05 innovation alignment/pipeline boost for innovation objective/assets (pack rule).
  - PB-06 hiring lead time −1 round (floor 1) and/or turnover improvement for 2 rounds.
  - PB-07 delivery-risk mitigation and implementation capture boost for targeted go-live.
  - PB-08 supplier/data standards boost (visibility/governance drift) for 2 rounds.
  - Exact coefficients are pack-driven, first-pass provisional; no effect if target/condition
    is never active (show the reason in `why`).
- **UI:** restore landing (View existing / Programs on calendar / Buy a program), shop
  with filters by Table 1.3 asset, program modal (what it involves, cost, target, budget
  left, repeat note), Programs table with status/cancel, and derived firm-calendar/events
  view. Calendar invitations/attendance in first slice are derived narrative from real
  program/unit state and **non-scoring**; no sample records. If event choices later affect
  scoring, they get a separate decision contract.
- **Persistence/debrief:** program plan in sheet `commands`; state/results in team record;
  debrief shows active/expired programs and what they changed; map can show active
  program badges on the decision hub/targets.

### 5.2 IT Lab (LB-01–LB-04)

**History:** `design/09` S47–S52; `design/11-layered-flow/it-lab-ideas.md`;
`frontend/src/design/screens/Lab.dc.html`; hidden by A7.

- **Navigation:** restore `Lab.dc.html` → `/lab`; live data; remove from hidden nav/A7.
- **Lifecycle:** bought hardware/services arrive **Pending** (paid, no effect) →
  configured **In lab** → **Tested** against last quarter’s real events (no forecast) →
  **Deployed**; a config change after test clears Tested; only Deployed configuration
  affects the engine from the next round close.
- **Lab modules in 0.8.0:**
  - **LB-01 Server virtualization:** hosts/VMs, OS images/licences (Windows Server,
    Ubuntu, RHEL — Linux/open-source TCO), vCPU/RAM/disk/host/network, HA failover;
    month-end replay and host-failure replay; deployed effect: reduces old-server
    energy/support cost, uptime depends on HA/headroom, close/capacity performance.
  - **LB-02 Edge box on Line 2:** requires edge computer/sensors (purchased via IT
    infrastructure/Marketplace, matching `HW-035`/`HW-034` or pack 0.8.0 equivalents);
    sensor wiring, edge-vs-cloud processing, data sent mode (raw/summary/alerts), alert
    rules (threshold/duration/action); failure replay; deployed effect: mitigates
    next-round Line 2 failure events, affects uptime/yield/cost; no effect while pending.
  - **LB-03 Defect detection at the edge:** requires LB-02 deployed; model size, hardware
    (CPU/NPU/GPU), labeled images/retraining, confidence threshold; deterministic
    confusion/error model; deployed effect: yield/quality/scrap/warranty.
  - **LB-04 Quantum chemistry pilot:** in-browser Grover simulation; qubits/steps/shots/
    hardware/service; cloud job submission costs; requires at least one cloud job to
    deploy; deployed two-round pilot has uncertain long-term payoff via deterministic
    seeded draw/authored event (small breakthrough chance, no guaranteed return); **hard
    gated by the `innovation` objective** (provisional; it is a specialized R&D tool).
- **Commands/state:** `model_lab` command (typed module config + `test` / `deploy`
  actions; server-side validation). Team state `Team.lab` stores per-module config,
  status, tested revision, deployed round; results include lab status/effects.
  Costs: hardware/licences from existing purchase catalogue; lab add-ons (NPU/GPU cards,
  RHEL licences, quantum cloud jobs) pack-priced and charged once/round as specified.
- **Dependencies:** LB-03 needs LB-02 deployed; LB-04 needs cloud quantum service/job;
  LB-01 needs purchased hosts/licenses. UI shows prerequisites and disabled invalid
  actions; Enterprise map shows lab-derived flows/status.
- **Coverage note:** Ch 5 green computing (power/CO2) can be surfaced through LB-01
  consolidation/licence/green metrics; AI hardware through LB-03; open-source/Linux
  through LB-01; if a richer green module is desired, add LB-05 later as a separate slice.
- **Neutral parity:** no lab hardware/deployed config = no model change.
- **Proofs:** unit tests for each module's deterministic replay/effect; browser proof for
  Pending→In lab→Tested→Deployed, config-change clears test, hidden link restored, no
  sample data, 720/1024/1440 layout; regression proof shows 0.7.0 calibration when
  lab absent.

---

## 6. Chapter 6 — data governance policy, recurring audit and database concepts

### 6.1 Current state to preserve

Live 0.7.0 already has:
- Data hub per-entity **audit**, **cleansing**, **governance** actions; audit/cleanse costs;
  error rates, ungoverned drift, cleansing reduction, DQ index;
- Warehouse, lake, data mart, Integration, MDM, BI/OLAP, forecasting, AI, plus inherited
  SQL Server / Excel / Access; DQ affects capability/value rules.
- Prototype-only: query console, supplier cleanup exercise, five-rule governance sample;
  no NoSQL/Hadoop/data-mining live options.

### 6.2 Compact governance policy configuration

New sheet command `model_governance` (one compact policy object for the firm) with
pack-authored options/costs:

| Field | Options (provisional) | Cost/round | Real effect |
|---|---|---|---|
| `ownership` | `none` / `assigned` | small | activates owner accountability; improves cleansing/DQ response and audit remediation |
| `access` | `open` / `role_based` / `least_privilege` | tiered | reduces privacy/security risk and Ch 4 consequences; may restrict convenience (no free win) |
| `quality_gate` | `none` / `validation` / `master_match` | tiered | reduces new error/ungoverned drift, improves data quality at source; requires MDM for strongest level |
| `retention` | `none` / `statutory` | small | meets retention/compliance obligations, reduces regulatory risk |

- Replaces per-entity `govern` toggles in the 0.8.0 UI (legacy per-entity commands remain
  accepted for 0.7.0 compatibility and tests). Governance policy applies firm-wide,
  persists in `Team.governance`, and is evaluated at round close.
- **Neutral default:** no policy fields set = current drift/error behavior (calibration
  preserved).

### 6.3 Recurring deterministic data-quality audit

- New field/command (`model_audit` or `governance.audit`): `audit_cadence` =
  `none | sample | full` (provisional costs; `sample` cheaper, covers a deterministic
  subset/aggregate with stated confidence; `full` audits all six entities).
- Scheduled at round commit; at round close the deterministic engine produces an
  **audit report** from true model error/quality values: entity complete/accurate/unique
  scores, issues found, comparison to prior round, remediation suggestions (content only).
  Results persist and appear in Data hub/Debrief next round.
- `sample` and `full` both reveal real computed values (sample may reveal sampled entities
  or aggregate with explicit sample notation; exact rule pack-driven and tested).
- Keep per-entity `cleanse` as corrective action; keep one-off targeted audit only as a
  compatibility/extra action if pack allows; recurring audit is the primary 0.8.0 flow.
- AI may narrate/interpret the audit report from grounded report fields; **no AI scoring**
  and disabled fallback must return authored deterministic summary.

### 6.4 File-silo problems and Ch 6 option gaps

- Surface the textbook file-environment problems on Data hub/Overview as **derived
  diagnostics**, not invented numbers:
  - data redundancy/inconsistency (e.g., duplicate spreadsheet copies / no MDM),
  - program-data dependence (legacy apps sharing files / spreadsheet edits),
  - inflexibility, poor security, no sharing (derived from integration/MDM/governance/
    stores).
  - Each maps to real engine state and is resolved by cleansing/governance/integration/
    MDM/warehouse.
- Add real 0.8.0 options where they have a business need (provisional):

| Key | Name | Asset class / need | Caps / role | Provisional cost |
|---|---|---|---|---|
| `nosql_store` | NoSQL document/sensor store | infrastructure / 7 | `nosql_store` 0.85 | $0.16M capex / $0.020M opex / 1 |
| `hadoop_platform` | Big-data processing platform (Hadoop) | infrastructure / 7 | `big_data_processing` 0.80 | $0.22M / $0.030M / 2 |
| `data_mining_workbench` | Data-mining workbench (e.g., SPSS-type) | application / 7 | `data_mining` 0.75, `demand_forecasting` 0.30 | $0.15M / $0.018M / 1 |

- Real prerequisites/effects: edge/vision/sensor data uses NoSQL/unstructured store and
  big-data processing; analytical CRM/forecasting/AI can require clean data + store;
  OLAP remains BI/OLAP + warehouse/mart; relational remains inherited/cloud DB choices.
  No cosmetic catalog entries and no duplicate of existing `warehouse`/`lake`/`datamart`.
- Query console/supplier cleanup can remain prototype-only or be revived later; if revived,
  queries must read real persisted model data with no scoring unless specified.

---

## 7. Chapter 9 — Bullwhip Index, operational/analytical CRM and enterprise effects

### 7.1 Bullwhip Index (supporting diagnostic KPI)

- Add `K23_bullwhip` / display name **Bullwhip Index**:
  - computed in the engine from round history: raw amplification
    `Var(ordered) / Var(demand)` (population variance; if demand variance is 0,
    define `1.0` when order variance is 0 else cap);
  - SCM visibility/data-sharing dampening reduces amplification:
    `BW = 1 + (raw - 1) * (1 - damp)` where `damp` is a pack-driven function of
    `supplier_collaboration`/SCM/extranet/EDI/visibility and forecast accuracy (clamped
    0..0.8), so collaboration reduces bullwhip; no SCM = raw amplification.
  - Round 1 baseline = 1.0. Use the **prior round's settled BW** for same-round causal
    effects; compute and display the current round's BW at round close (clean lagged
    determinism).
- **Supporting diagnostic:** not in `scoring.kpis` firm-score weights; shown on Dashboard,
  Debrief/why, supply-chain/Enterprise map diagnostics and reports.
- **Real effects (pack-driven; provisional coefficients, calibrate):**
  - **Supplier reliability:** high BW (prior round) adds a stability penalty to supplier
    allocation/supplier fill `K14` (suppliers favour stable, shared demand signals);
    SCM/extranet/EDI reduce BW and improve visibility.
  - **Business turnover/revenue:** high BW adds buffer inventory/carrying cost and
    stockout mismatch (affects operating profit and sold/revenue through the existing
    supply/inventory chain); no artificial direct KPI constant.
  - **Demand forecast accuracy:** forecast accuracy `K17` feeds future BW reduction;
    prior high BW adds a bounded penalty to next-round forecast accuracy/decision
    effectiveness (or is reflected in forecast planning); exact rule pack-driven.
  - **Staff turnover:** not the intended meaning (confirm; user’s “turnover” is treated as
    business sales/revenue). If you meant staff turnover `K20`, put it behind a separate
    pack coefficient; default no effect on K20.
- Tests: BWI math cases (stable demand, amplified orders, dampened SCM), supplier
  allocation difference, revenue/cost difference, no BW-impact when SCM neutral/zero? Wait
  even baseline order variance from forecasting can produce BW >1; ensure 0.7.0 scripts
  with new pack 0.8.0 neutral calibration? If BWI effects always apply in 0.8.0, existing
  scripted outcomes may change even with no new options. For 0.7.0 parity tests use 0.7.0
  pack; for 0.8.0 calibration either set formula such that baseline orders/demand produce
  BW≈1? Existing forecast/order behavior may produce BW>1. **Important:** neutral-state
  parity claim should apply to engine features with absent/neutral options, but adding a
  global BW effect would change 0.8.0 scripted outcomes. We can gate BW effects behind a
  pack flag `bullwhip.enabled` / `impact_weight` and calibrate scripts; or keep BWI
  diagnostic-only in 0.8.0 until scripts recalibrated. To honour "supporting diagnostic
  KPI" and "affects turnover/supplier reliability/forecast accuracy", we should recalibrate
  0.8.0 scripts with BW effects (new expected outcomes) while old 0.7.0 pack maintains
  exact calibration. State this explicitly: **0.7.0 parity preserved via pack version**;
  0.8.0 scripted calibration re-run and golden values updated/reviewed; neutral option
  checks separate from global BWI rule. Good catch. We'll include this nuance in spec:
    - Core engine calibration tests run against 0.7.0 and remain exact.
    - 0.8.0 introduces BW effects enabled by pack; scripted outcomes are recalibrated and
      reviewed (not silently changed). If user wants exact 81.7/49.6/24.8 in 0.8.0 too,
      set BW effect weights to zero initially or calibrate order so BWI has effect only
      when amplification beyond threshold; note as calibration decision.
- UI: show Bullwhip Index as a supporting diagnostic card/chart with components (order
  vs demand variance, dampening, prior-round effect), supplier reliability/forecast
  linkage, and debrief explanation “how our order pattern amplified demand.”

### 7.2 Operational vs analytical CRM

- Classify existing CRM options:
  - Operational CRM: Salesforce/HubSpot operational capabilities — `sales_pipeline`,
    `service_case_mgmt`, `customer_360`, `customer_portal` (sales force automation,
    service, marketing operations).
  - Analytical CRM: derived when customer data is clean + data store/warehouse/lake +
    analytical capability (BI/OLAP, Power BI, Tableau, forecasting, Analytics & AI add-on
    or data-mining workbench) + `ai_churn` or `customer_analytics` capability. New
    capability `customer_analytics` (pack rules).
- Distinct effects:
  - Operational CRM: quote/order accuracy, service case resolution, customer 360,
    NPS/churn service handling; depends on adoption/rollout.
  - Analytical CRM: segments, CLV, churn prediction/cross-sell; affects K6 churn, customer
    share/NPS/margin, and requires clean customer data/warehouse/lake; no effect without
    data prerequisites.
- UI tags: “Operational CRM” / “Analytical CRM (enabled)” / prerequisites; debrief shows
  which CRM capability contributed and data dependencies.
- Tests: operational CRM without data foundation still yields operational effects but
  analytical capabilities stay locked; with warehouse + clean customer data + analytics,
  analytical CRM enables churn/segment effects; no duplicate counting with `ai_churn`.

### 7.3 ERP / MES / SCM / CRM outcome wiring

- ERP: AP match `K15`, close days `K16`, inventory accuracy `K12`, procurement.
- MES: yield `K11`, downtime `K18`, batch traceability/quality.
- SCM: supply fill `K14`, bullwhip, inventory, supplier allocation; extranet/EDI/suite
  distinct visibility/automation effects; `supplier_exchange` specialized asset stronger
  when objective held.
- CRM: operational vs analytical above; customer share/NPS/churn.
- Each enterprise family must show specific causal evidence in `why`/Debrief and
  Enterprise map flow labels; avoid generic “capability boost” with no explanation.

---

## 8. Screen, API and persistence changes

| Area | Change |
|---|---|
| Strategy | Positioning strategy retained; add IS objectives selector (≤3), derived Competitive Advantage card, Survival baseline card, change rules; save via sheet command. |
| Applications | New specialized/gated assets, Power BI/Tableau, Ch6 options, system role chips (TPS/MIS/DSS/ESS, Operational/Analytical CRM), gate blockers, prerequisite info. |
| Marketplace | New products and gates with same tags; costs/lead/prereqs; no fake sample rows. |
| IT infrastructure | Ch5 edge/sensor/hardware prerequisites; Ch6 governance policy/audit; gated infrastructure specialized assets. |
| Data hub | Compact governance policy form; recurring audit cadence + last audit report; file-silo diagnostics; new stores/tools; existing cleanse/legacy actions preserved. |
| Rollout | Powerhouse active program modifiers visible; training/rollout capture links; no change to new-only rule. |
| IT Powerhouse | Restore `/powerhouse` live page: landing, shop, programs table, cancel, derived calendar/events; no sample data. |
| IT Lab | Restore `/lab` live page: LB-01–LB-04 status/config/test/deploy, real dependencies, no sample data. |
| Inbox / Challenges | Restore `/inbox`; level-aware AI persona requests and Ch4 ethics/social challenges; structured responses. |
| Dashboard / Debrief | Supporting diagnostics (BWI, derived CA, system roles, audit findings, program/lab effects), challenge outcomes; no raw keys. |
| Enterprise map | Add nodes/edges/badges for new assets, system roles, objective gates/blockers, lab/program state; real derived flow labels only. |
| API `/transformation` | Add view sections: `objectives` (catalog/selected/derived CA), `system_roles`, `governance`/`audit_report`, `programs`, `lab`, `diagnostics` (BWI), `challenges`; live views for restored screens. |
| Commands/types | Add `model_objectives`, `model_program`, `model_lab`, `model_governance`, `model_audit` (or fields), `model_request_response`/challenge response; validate in `types.py`, allowlist in `games.py`/`service.py`/`consequences.py`/`runtime.py`; update `present.py`, `model.py`, `map.py`. |
| Pack content | `quellis_transformation` 0.8.0: objectives/fit/rules, specialized options & gates, Power BI/Tableau, BWI config, CRM/SCM config, governance/audit, `programs`, `lab`, `challenges`, `personas` levels, system-role metadata, KPI/why rules. |

No DB migration expected unless new normalized tables are chosen; team/sheet/results JSON
state stores the new state. If any new table is used, add Alembic migration and update
inventory checks.

---

## 9. Delivery slices and acceptance gates

Each slice is independently testable and deployed behind pack 0.8.0 features; do not
deploy partial 0.8.0 to live sections without a reviewed switch plan.

1. **C16-0 — 0.8.0 schema & neutrality gate**
   - Add pack schema fields/validators; neutral defaults; run 0.7.0 calibration proofs
     unchanged; add 0.8.0 neutral script parity tests where applicable.
2. **C16-1 — Ch 1 IS objectives**
   - `model_objectives`, cap 3, four selectable, CA derived display, hard gates, specialized
     8-asset catalogue, alignment multiplier; Strategy UI; map blockers; tests/browser proof.
3. **C16-2 — Ch 6 governance/audit/data gaps**
   - `model_governance`, recurring `audit_cadence`, deterministic audit report, file-silo
     diagnostics, NoSQL/Hadoop/data-mining options, Data hub UI; compatibility tests for
     legacy per-entity commands; deterministic vs AI narration test.
4. **C16-3 — Ch 9 Bullwhip + CRM split**
   - BWI formula/config/lag/effects, supplier/revenue/forecast linkage, supporting
     diagnostic UI/chart; operational vs analytical CRM derivation/effects/tags; SCM
     visibility effects; calibration review of 0.8.0 scripts.
5. **C16-4 — Ch 2 system roles + DSS/ESS + Power BI/Tableau**
   - Power BI/Tableau options, system role tags, DSS/ESS derivation from data/AI/portal
     configuration, prerequisite/blocker UI, KPI rules/debrief; tests with/without
     data/AI/portal.
6. **C16-5 — Ch 2 management levels + Inbox/personas**
   - Restore Inbox, level-tagged persona roster, round requests, structured response
     commands, AI-01 grounded conversation/fallback, debrief state effects; browser proof.
7. **C16-6 — IT Powerhouse**
   - `model_program`, pack program catalogue, active/expired/repeat/diminish/cancel,
     budget/validation/effects, restored `/powerhouse` UI/calendar derived, tests/browser
     proof; neutral parity when no programs.
8. **C16-7 — IT Lab (LB-01–LB-04)**
   - `model_lab` state/commands, pending→tested→deployed lifecycle, deterministic effects/
     replay for virtualization/edge/vision/quantum, restored `/lab` live UI, map
     integration, tests/browser proof. Split LB modules across sub-slices if needed.
9. **C16-8 — Ch 4 ethics/social challenges**
   - Challenge engine + 10-round authored bank covering all moral dimensions + AI ethics/
     sustainability; structured responses/effects; Inbox/Dashboard surfacing; debrief/
     chapter tags; coverage tests.
10. **C16-9 — Calibration, proof, review, deploy**
    - Re-run full gate, 10-round rehearsal/competent-median-negligent scripts, responsive
      visual proof, new browser proofs, independent review, deploy with backup and
      pack-version switch plan; Sections only moved when authorized.

Each slice gate: `make check` green with PostgreSQL targets when applicable, neutral
calibration unchanged (or explicitly re-baselined with reviewer approval), browser proof
zero unexpected diagnostics, responsive proof at 1440/1280/1024/720, no raw keys on
student screens, documentation updated.

---

## 10. Open items to confirm before build

Locked decisions above are assumed; these small implementation defaults should be
confirmed/calibrated:

1. Objective change timing/cost: free through round 2, one change in rounds 3–5,
   provisional $0.25M and 2-round disruption, locked from round 6.
2. Provisional specialized asset names/costs/caps/need mappings in §2.3.
3. Whether LB-04 Quantum pilot is hard-gated by `innovation` (proposed yes); whether LB-05
   green server room is included now or a later slice.
4. Powerhouse repeat multiplier/effect magnitudes and whether the derived event calendar
   stays non-scoring in the first slice (proposed yes).
5. Ch 6 governance policy options/prices and whether `audit_cadence` is optional or
   required each round (proposed optional but default-on for live play? user said ability
   to set up each cycle — default `none`, UI prompts; confirm).
6. Bullwhip: confirm “turnover” means business sales/revenue (not staff turnover), exact
   formula/dampening/lag coefficients, and whether 0.8.0 scripted golden outcomes are
   re-baselined with BWI effects enabled.
7. Named products: keep both Power BI and Tableau; confirm costs/tiers. Whether to add any
   other Ch9 named products is out of scope for 0.8.0.
8. Whether Ch 4 challenges live in restored Inbox, a dedicated Challenges route, or both
   (proposal: Inbox cards + Dashboard link; no new permanent nav item unless needed).

---

## 11. Risks / guardrails

- **Scope weight:** this is a large expansion spanning engine, pack, 5+ screens and
  browser proofs. Slice it; do not fold into a readiness hotfix. Keep 0.7.0 live sections
  untouched until 0.8.0 is fully reviewed and the user authorizes switching.
- **Calibration drift:** hard gates/objective alignment/BWI/lab effects all risk changing
  the calibrated scores. Isolate via pack version and tests; re-baseline 0.8.0 explicitly
  with reviewer evidence; never silently adjust constants.
- **Catalog filler:** add NoSQL/Hadoop/data mining/Edge/Quantum only with real needs,
  prerequisites, costs and effects. Concept-only Laudon terms (packet switching, TCP/IP,
  analog signals, etc.) stay coach/debrief material per `docs/curriculum-coverage.md`.
- **AI role:** keep deterministic scoring and structured responses; AI narration must be
  grounded and disabled-safe. Do not let AI judge ethics or score decisions.
- **UX load:** Strategy page could become dense; use progressive disclosure/cards; keep
  every new control clearly tied to its cost, effect and evidence.
- **Audit cleanliness:** this draft does not modify the audited working tree; land it only
  after the auditor reports.
