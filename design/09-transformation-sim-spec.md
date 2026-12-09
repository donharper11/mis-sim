# 09 — The Transformation Simulation: product and implementation spec

**Status:** DRAFT for user agreement (2026-12-08). Nothing here is built except the P0
clickable prototype. Authored under `SPEC_PROTOCOL.md`; evidence tags `[V]` verified /
`[A]` assumption apply to every claim about existing code. Decisions marked **S#** are
settled by the user in conversation on 2026-12-08; **O#** are open.

---

## 0. Why this spec exists

The current build is a working, audited simulation engine with a static, form-based UI.
The user's verdict (2026-12-08): the pedagogical objective and the student role were never
pinned down, and the screens are "literally dead". This spec re-frames the product around
one concrete job students will actually do, keeps the parts of the engine that serve it,
and defines the new parts: stakeholder-segment preferences, build-or-buy, a data layer, AI,
hireable staff agents, and pages that feel alive. It is the agreement of record; the P0
prototype illustrates it and is not the agreement.

---

## 1. Spec basis

Read in full or directly inspected for this draft:

- `backend/app/engine/score.py`, `rollup.py`; docstrings and weight tables of
  `technology.py`, `organisation.py`, `management.py` [V]
- `backend/app/simulation/organisation.py` `_preference_alignments` (lines ~123–200) [V]
- `backend/packs/riverside_grocery/preferences/*.yaml` (archetype ideal points) [V]
- `backend/app/casepack/models.py` `Stakeholder`, `PersonaContentV1` [V]
- `backend/packs/riverside_grocery/catalog.yaml` item keys, `serves`, `deployment_modes` [V]
- `backend/app/simulation/types.py` `COMMAND_FIELDS` op names [V]
- `docs/student-guide.md`, `design/08-implementation-north-star.md` (scoring sections) [V]
- `~/litellm/README.md` and `config.yaml` route list (fleet model proxy) [V]

Extraction sufficiency: **covered the load-bearing surfaces for a product-level spec.**
Engine-level contracts for each build phase are deferred to pre-flight rows in §10 and to
the per-phase contracts required by `GOVERNANCE.md`.

---

## 2. Pedagogical frame

### 2.1 Core objective (S1)
Students learn to **lead the business side of an information-systems transformation**:
find where data lives and how good it is, understand what users need, choose and integrate
systems (build, buy or hybrid), govern data, design reports/alerts/exception handling, and
get people to adopt the result. Success is measured by whether the firm **runs better**.

### 2.2 The student role (S2)
**Decisions belong to the whole team.** Any team member can view and make any decision;
the system never locks a decision to one student. The user's experience: in role mode,
students leave decisions to whoever holds the role, and when that person misses something,
blame goes around. Team ownership forces discussion and collaboration.

**Roles are an optional team tool.** A team may choose to divide the work using suggested
roles. A role is a label and a reading guide (which units, KPIs and screens to watch); it
grants no permissions and never blocks another member. Teams can ignore roles, change them,
or share them. Suggested roles, covering all 11 segments:

| Suggested role | Watches |
|---|---|
| CEO / transformation lead | Firm infrastructure (administration & management); Balanced Scorecard and budget |
| CIO / technology lead | Technology; platforms, data layer, AI |
| Supply chain lead | Inbound logistics, Procurement, **Suppliers** |
| Operations lead | Operations (cell and pack production), Outbound logistics |
| Sales & marketing lead | Sales & marketing, Service, **Customers** |
| Finance & HR lead | Finance reporting and Human resources |

Roles are not matched to majors: the course runs in single-major cohorts, so everything
must be playable by any business major. Teams are 5–6 students.

### 2.3 Scenario (S3, details O1)
A fictional mid-size **new-energy battery manufacturer**, #3 or #4 in a competitive market
(cells and packs for EVs and energy storage), runs on legacy, siloed systems: spreadsheets,
an aging on-premises ERP, no data link to suppliers, inconsistent master data from years of
adding plants. It launches a **digital transformation** to compete with the two
non-player market leaders. The team runs it over **ten rounds** (quarters).

The post-merger version (three divisions to integrate) is the user's preferred story but is
deferred to keep the first build straightforward; it can return as a case variant.

### 2.4 Textbook coverage (S4)
| Chapter | Where students meet it |
|---|---|
| 5 IT infrastructure | Cloud / on-prem / virtualised / hybrid placement, capacity, reliability, platform marketplace |
| 6 Data & databases | Source inventory, data quality audits, warehouse vs lake vs marts, ETL pipelines, OLAP, data mining, governance |
| 9 Enterprise applications | ERP, CRM, SCM, HRMS, KMS; build vs buy; integration; process redesign; adoption |
| 11 AI | AI tools (forecasting, invoice-matching ML, anomaly detection, assistants) whose value depends on data quality; AI risks as events |

### 2.5 Round / phase arc (S5)
| Round | Phase | Dominant decisions |
|---|---|---|
| 1 | Discover | interview stakeholders, inventory data sources, audit data quality, pick strategy |
| 2 | Architect | target architecture, infrastructure placement, hire staff |
| 3 | Platforms | infrastructure build/buy/hybrid, capacity, reliability |
| 4 | Core enterprise systems | ERP build/buy/hybrid, process redesign, integration |
| 5 | Supply chain & customers | SCM, EDI/extranet with suppliers, CRM |
| 6 | Data foundation | data store design (warehouse/lake/marts), ETL, data ownership and quality rules |
| 7 | Roll out & adopt | training, process change, communication, champions; capacity vs demand |
| 8 | Decide better | reports, alerts, exception rules, OLAP, data mining |
| 9 | AI | AI tools and AI risks, depending on data quality and governance |
| 10 | Operate & review | tune, respond to events, final review |
Phases guide, not gate: any decision type is available in any round unless the case content
says otherwise (O2).

---

## 3. Simulation model

### 3.1 Principle: every number has a rule (S6)
No metric may be set by hand or randomly. Every displayed figure is produced by an authored
rule from decisions and state, and every rule can explain itself ("why is AP match rate 81%?
→ vendor master duplicates 14% → no data-quality audit on vendor entity; ERP AP module
adopted by 62% of AP clerks → basic training only"). This is the existing engine's causal
trace principle (`score.py` "a number without its decomposition is not a deliverable") [V],
extended to operations KPIs.

### 3.2 Stakeholders as segments — the "4 Ps" of information systems (S7)
The 4 Ps are a **frame, not a literal transfer** (S18): they are the template for how
stakeholders respond to IS decisions, the way consumers respond to a marketing mix. Each
group behaves like a consumer segment with **ideal points** and **importance weights** on
four dimensions:

| P | Meaning in mis-sim | Example attributes |
|---|---|---|
| **Product** | features of the platforms/apps they use | functional fit %, ease of use, mobile access, reporting, automation |
| **Price** | what it costs them | budget charge, effort to learn, process disruption |
| **Place** | where/how it runs and is reached | cloud / on-prem / virtualised, uptime, speed, device, location |
| **Promotion** | how it is introduced | training depth, communication channel, champions, feedback loops |

Segments follow **Porter's value chain** (S21), 11 in all:
- **Primary activities:** Inbound logistics, Operations, Sales & marketing, Outbound
  logistics, Service.
- **Support activities:** Firm infrastructure (administration and management, which
  includes finance/AP), Human resources, Technology, Procurement.
- **External:** Customers, Suppliers.

Roles such as AP clerks or warehouse staff are people *inside* a value-chain segment (they
may become sub-groups or personas), not segments of their own.

**Fit → adoption → performance.** For each segment and each system it touches, the rules
engine computes a fit score (weighted distance from ideal on the four Ps). Fit drives
adoption rate and workaround behaviour; adoption plus data quality plus system capability
drive the operating KPIs. Raising a price, cutting training or putting a system on a slow
platform moves specific segments in traceable ways — the marketing analogy the user gave.

Reuse: archetype ideal points and weights already exist (`preferences/*.yaml`, 14
archetypes, e.g. `operations: {ideal_reliability: 0.99, weight: 0.8}`) and an alignment
function already measures distance on training, reliability, cost posture, placement,
support, integration and communication (`organisation.py` `_preference_alignments`) [V].
The new model generalises this into explicit segments × 4P attributes.

#### Adoption demand, share and capacity (S19)
Stakeholder response follows the Markstrat-style demand chain, with Bass-style diffusion:

1. **Population.** Each segment has a population that may drift slightly up or down each
   round by authored rule (hiring, plant expansion, customer growth) — never randomly.
2. **Adoption pool.** Each round the engine computes each segment's potential demand for an
   IS product (e.g. "AP clerks who could be using an AP-matching system"). Growth follows a
   Bass curve: innovators adopt on their own (coefficient *p*), imitators adopt in
   proportion to those already using it (coefficient *q*). Promotion decisions (training,
   champions, communication) raise *p* and *q* for that segment.
3. **Attractiveness.** For every team's offering in that segment (the application or
   platform serving that need), the engine scores attractiveness from 4P fit (§3.2).
4. **Share.** Attractiveness is compared across competing teams to give each team a
   **share** of the segment (working name "adoption share"; final name O11). Expected
   demand for a team = share × adoption pool.
5. **Capacity — the "units available" (S29).** Without production or inventory, a team's
   supply is what it has provisioned for each internal unit, for each system it uses. The
   same four parts apply to every unit; only the authored volumes differ:
   - **Access:** licences or accounts provisioned (how many people *can* use it);
   - **Skills:** people trained to use it, and to what level;
   - **Support:** help-desk and key-user hours per round;
   - **Throughput:** transactions, reports or queries the platform can process per round
     (set by infrastructure placement and sizing).

   **Usable capacity is the smallest of the four (the bottleneck).** 200 licences with 40
   trained people is capacity for about 40. Each unit's "why" names the binding part, so
   the fix is obvious: buy licences, train, add support, or scale the platform. For
   decision-oriented units (management, analytics) throughput is counted in reports and
   queries; how fresh and accurate the data is stays a data-quality effect (T4), not
   capacity. Customers and Suppliers use their pools instead (S19, S25).
6. **Mismatch tells the story.**
   - **Demand > capacity — the positive disappointment.** Users want the system more than
     the team prepared for: queues, licence shortages, help-desk backlog, workarounds and
     shadow IT. Signal: expand capacity.
   - **Demand < capacity — wasted investment.** Paid-for licences sit idle; training and
     capacity were spent on users who do not adopt. Signal: invest in more training,
     testing or better features, depending on which P is furthest from the segment's ideal.
7. **Actual use feeds the operating KPIs** (§3.3): used = min(demand, capacity). The "why"
   chain names each step (population → pool → attractiveness → share → capacity → KPI).

Existing code has per-deployment adoption, training and resistance
(`engine/organisation.py`) [V], but no adoption pool, Bass diffusion or comparison across
teams [V, grep 2026-12-08]. Those are new P2 work.

#### External segments make value visible (S20)
Modules and stakeholders are added **only where they show how IS adds value** in this case,
never to fill out the textbook. Examples:
- **CRM → Customers segment.** Customers buy products; the firm gains insight about them
  (purchase history, churn risk), which feeds sales and service KPIs.
- **SCM → Suppliers segment.** Goods tracking, inventory monitoring, on-time supplier
  shipments; EDI or an extranet links suppliers and changes their fit and the firm's
  inventory accuracy.

Test for adding anything: it must drive at least one decision **and** one KPI students can
see move. If the impact can't be shown, it is left out, because otherwise the simulation
falls back to an abstract textbook exercise.

#### What each segment competes for (S22; mechanics O12)
Every team runs its own copy of the firm. What a segment "buys" with its adoption
differs by type of segment:

| Segment type | Earns / decides | Competes across teams? |
|---|---|---|
| **Internal units** (9 value-chain units) | **Operational Efficiency Units (OEU)** from systems that cut cost, time or errors; **Decision-Making Units (DMU)** from systems that improve information for decisions | No direct competition: each unit earns points from its own firm's systems. Other teams are only a benchmark shown in the debrief |
| **Customers** | Purchases, and the insight the firm gains about them (CRM) | **Yes, a real shared market.** One customer pool is split between teams by attractiveness share |
| **Suppliers** | How much product, how fast and how accurately they ship to each team | **Yes, for limited supplier capacity.** Suppliers favour the firms that share sales and demand data with them (SCM features, EDI, extranet), up to the supplier's own capacity |

The supplier mechanic teaches the SCM lesson directly: suppliers can only plan what to
make, how much, and when to ship if they see the firm's sales. Better visibility gets a team
more of a limited supply, delivered faster.

**Points work like game points (S22).** OEU and DMU are not just a score. They trigger
things, the way points in a game unlock the next stage:
- each point is backed by a traceable real-world quantity (OEU: hours, cost or errors
  removed; DMU: better forecast accuracy, stock-outs avoided, faster decisions), so S6
  holds;
- points convert into effects: savings that come back as next round's budget, thresholds
  that unlock options (enough DMU unlocks OLAP, forecasting or AI tools), and phase
  milestones;
- the capacity mismatch (§ above) shows up as points lost: an under-provisioned unit earns
  fewer points than its demand would have produced, and an over-provisioned one has paid
  for points it never earned.

#### The calibration chain: linked tables (S24; contents are P1 work)
How much a point is worth, and what it triggers, is not set by a flat rule such as "50% of
savings returns as budget". It comes from a chain of authored, linked tables. Each link is
data in the case pack, so it can be reviewed, tested and tuned in the calibration harness
(`backend/app/calibrate/`) [V]:

| # | Table | Maps | Example row |
|---|---|---|---|
| T1 | **Capability catalog** | each platform/app option (build, buy, hybrid) → the capabilities it provides, with a level | SCM suite "B" → demand-signal sharing: 0.8; EDI: yes; supplier portal: 0.6 |
| T2 | **Unit needs** | each value-chain unit → the capabilities it cares about, ideal level and weight, grouped by the 4 Ps | Inbound logistics → demand-signal sharing ideal 0.9, weight 0.7 (Product) |
| T3 | **Baseline cost and value** | each unit's starting cost base, cycle times, error rates and revenue drivers for the chosen firm | Inbound logistics: $1.2M/round handling cost; 6% receiving errors |
| T4 | **Effect rules** | capability *actually used* (fit × adoption × data quality) → change in a T3 driver | demand-signal sharing used at 0.7 → receiving errors −40% of gap to floor; expediting cost −$X |
| T5 | **Unlocks** | thresholds on points or capabilities → the option unlocked → the capabilities it adds (back to T1) | data warehouse in place + DMU ≥ threshold → OLAP option appears |
| T6 | **Unit KPIs → BSC map** | each KPI → its one home unit, its one BSC perspective and weight | churn → Sales & marketing → Customer, weight 0.3 |

Savings and revenue changes are therefore **computed from the firm's own cost and revenue
base (T3)**, which is why the industry choice (O1) must come first. They are recorded in an
operations report and a financial report (P&L lines by value-chain unit), each line with its
"why" chain.

**The Balanced Scorecard stays the headline composite KPI (S23).** Financial, customer,
internal-process and learning-and-growth perspectives are fed by the operating KPIs and
the financial report. OEU and DMU are the explanatory currency underneath it, not a second
score.

### 3.3 Unit KPIs and the Balanced Scorecard — the win condition (S8, S30)
Each value-chain unit has **its own goals and KPIs**, the way real departments do. A
system is aimed at the units it serves (a CRM targets Sales & marketing and Service), so
students see its impact first on those units' KPIs, and then on the Balanced Scorecard.

**Counted once, shown twice.** Every KPI has exactly **one home unit** and maps to exactly
**one BSC perspective** (with a weight). It is computed once and stored once under one id.
The unit page and the BSC both display that same number; neither adds it again. A KPI that
matters to several units (inventory accuracy matters to Sales as well as Operations) still
has one home; other units show it as a reference, not as their own.

Draft unit KPIs (contents are P1 work):

| Unit | Example KPIs | BSC perspective | Systems that move them |
|---|---|---|---|
| Sales & marketing | sales revenue; customer churn; NPS | Financial; Customer; Customer | CRM, analytics |
| Service | first-time fix rate; warranty claim cycle time | Customer; Internal process | CRM service module, knowledge base |
| Operations | yield/scrap rate; cost per kWh produced | Internal process; Financial | ERP/MES, quality analytics |
| Inbound logistics | inventory accuracy; receiving error rate | Internal process | SCM, scanners, ERP |
| Outbound logistics | on-time delivery | Customer | SCM, ERP, carrier integration |
| Procurement | supplier on-time %; purchase price variance; AP match rate | Internal process; Financial; Internal process | SCM, EDI/extranet, ERP AP |
| Firm infrastructure (admin, finance, management) | budget variance; ROI on IT spend; days to close; forecast accuracy | Financial; Financial; Internal process; Internal process | ERP GL, BI/OLAP, forecasting (predictive) tools |
| Human resources | time to hire; training completion; staff turnover | Learning & growth | HRMS, LMS |
| Technology | uptime; incidents; projects delivered on time | Internal process; Internal process; Learning & growth | platforms, monitoring, staffing |

Finance's needs show how T2 works: forecast accuracy improves only with predictive
capabilities, which need a data store and clean data, so the KPI ties chapters 6, 9 and 11
together.

**How a unit's page reads:** its capacity for each system (§3.2, S29: access, skills,
support, throughput, with the bottleneck named) → its KPIs and their "why" → which BSC
perspective each KPI feeds. OEU and DMU are the explanation of KPI movement (an OEU is a
cost/time/error KPI improvement; a DMU is a decision-quality KPI improvement), not extra
points on top of it.

The BSC rolls up the unit KPIs by perspective into the firm score (realised value =
Technology × Organisation × Management, strategy-weighted [V]); the exact mapping is P2's
contract (pre-flight row 4).

### 3.4 Build, buy or hybrid — the marketplace (S9)
Each platform or application need can be met by:
- **Buy** (SaaS / licensed): fast, proven, lower fit to local process, vendor lock-in, subscription cost.
- **Build** (in-house): high fit, slow, needs hired developer capacity, delivery risk.
- **Hybrid** (buy core + build extensions/integrations): middle on each axis.

Options carry authored attributes: capex, opex, time to deliver (rounds), functional fit %,
customisability, lock-in, delivery risk, skills required, placement options, and the
4P attributes segments care about. Vendors appear with **generic names or real vendor
names as text, a category and a colourful generic image** — no trademarked logos needed
(S10). Categories include cloud/infrastructure (e.g. AWS, Azure, Alibaba Cloud, Tencent
Cloud), ERP (SAP, Oracle, Kingdee), CRM (Salesforce), HRMS, SCM, data/analytics, AI.

### 3.5 Data layer — chapter 6 (S11)
- **Sources:** each division's systems hold entities (vendor, item, customer, employee, GL)
  with authored quality attributes: completeness, accuracy, duplication, timeliness.
- **Audits:** a data-quality audit decision reveals true quality (before it, students see
  only symptoms such as mismatches).
- **Stores:** operational DBs, data warehouse, data lake, data marts — each with cost,
  latency, and what it enables (OLAP needs a warehouse/mart; mining needs history volume).
- **Pipelines:** ETL/ELT jobs move data; schedule and quality rules set report freshness.
- **Governance:** entity owners, quality rules, retention/privacy policies. Reuse the
  existing information-policy mechanism (`set_policy`, policy alignment) [V].

### 3.6 AI — chapter 11 (S12)
AI tools are marketplace items (demand forecasting, invoice-matching ML, anomaly
detection, chatbot/assistant, document extraction). Their benefit is a rule over data
quality, data volume, governance and adoption — bad data makes AI worse, not better. AI
risks (bias, wrong answers, privacy breach, over-reliance) are authored events whose
likelihood depends on governance decisions.

### 3.7 Staff agents — the firm's people (S13, the middle ground)
The user accepts agents influencing outcomes, under tight reins. The design:

1. **Students hire staff** (e.g. AP lead, data engineer, developer, change manager,
   IT ops lead). Each candidate has a **profile**: role, skill levels, diligence, risk
   appetite, communication style, salary, and a set of **pseudo-rules** — the policy the
   person follows ("escalates exceptions over $5k", "prefers automation", "skips
   documentation under pressure"). Hiring a profile is hiring its risk.
2. **Agents act only after the round locks**, never during it.
3. **Agents choose; the engine computes.** Each agent picks actions from a **bounded menu**
   for its role (e.g. exception-handling priority, reorder threshold within ±20%, which
   reports to run, whether to delay a go-live). The engine validates every action against
   the menu, numeric bounds and budget, then computes consequences with the same rules as
   student decisions. An agent can never write a score, a KPI or a cost directly.
4. **Every action carries an explanation** in the agent's voice, shown to students.
5. **Students tune agents** within bounds: instructions, priorities, approval thresholds,
   autonomy level (manual approval / auto within limits).
6. **Determinism for grading:** each round's agent decisions are stored as a decision log
   (action, parameters, explanation, model route, prompt version, timestamp). The log is
   the record of truth: scores are recomputed from the log, never by re-asking a model.
   If the model fails, times out or returns an invalid action, the agent follows its
   profile's pseudo-rules deterministically (the **fallback policy**), and that is logged.
7. **Instructor control:** agents on, or profile-rules-only (no model), per section.
8. **Models:** calls go through the Camdani LiteLLM fleet proxy
   (`http://192.168.50.220:4100/v1`, OpenAI-compatible) with a mis-sim virtual key [V];
   purpose routes such as `analyst`/`reasoner` for decisions and `tutor`/`fast` for
   conversational text (O4). No cloud providers.

This keeps the existing rule that AI never produces scored values [V: BATTLECARD "AI ... must
not produce scored values"], because agents produce *decisions*; the engine produces values.

### 3.8 What the engine keeps
Kept as-is [V]: typed decision sheets, atomic round progression, scoped persistence, casepack
registry, Technology × Organisation × Management scoring with causal decomposition, Balanced
Scorecard, financial model, events/signals, information policies, instructor setup/start/
round control/grading, auth and isolation. Extended: stakeholder preferences (§3.2),
catalog (§3.4), entities/data (§3.5). New: KPI rule chains (§3.3), agents (§3.7), case
content for the battery-maker scenario (O1).

---

## 4. Experience: pages that feel alive (S14)

### 4.1 Principle
Not every page needs motion (S15). A few pages are **"buzzing"** during the round, derived
from the current state; the rest are made vivid with colour, icons, imagery and status.
There is no live simulation running continuously: buzzing pages animate a plausible stream
consistent with current state (e.g. order rate, failure rate and exception rate taken from
the last computed KPIs), and the **Quarter Report** replays the last round's computed
results as a timeline after advancement.

### 4.2 Screens
| Screen | Alive how |
|---|---|
| **Operations floor** (buzzing) | ticking transaction feeds (orders, invoices, receipts), AP match pass/fail stream, data-pipeline runs, exception queue, KPI tiles with trend sparklines |
| **System map** (buzzing) | cards per platform/app with icon, placement badge, status light (green online / amber degraded / red down), integration lines with flowing dots; click for detail and "why" |
| **Marketplace** | colourful category cards, vendor tiles, Build / Buy / Hybrid comparison, add to plan |
| **Data hub** | sources with quality gauges, pipelines with last-run status, warehouse/lake/mart builder, audit results |
| **People** | stakeholder segments with 4P fit bars and mood; staff agent cards (hire, tune, decision log with explanations) |
| **Quarter report** | post-round timeline replay: events, agent actions, KPI movement, causal "why" links |
| Strategy, Review & lock, Debrief | existing pages restyled to the same visual language |

Visual language: the Atlassian base already shipped (Inter, navy text, blue accent) plus a
vivid category palette, icon tiles and status colours. Motion respects
`prefers-reduced-motion`.

---

## 5. Settled decisions (S#) — from the user, 2026-12-08

| # | Decision |
|---|---|
| S1 | Objective: lead the business side of an IS transformation; win = the firm runs better |
| S2 | Decisions belong to the whole team; any member can make any decision. Suggested roles are optional, team-chosen, grant no permissions, and are not matched to majors; teams of 5–6 |
| S3 | Scenario: a straightforward digital transformation of one firm for now; the merger story is deferred as a later case variant |
| S4 | Core coverage: chapters 5, 6, 9, 11 |
| S5 | Ten rounds (quarters) framed as project phases |
| S6 | A rules / inference engine produces every number with a traceable cause; no random or hand-set figures |
| S7 | Stakeholders modelled as segments with ideal points on Product / Price / Place / Promotion |
| S8 | Operating KPIs are the win condition, organised per value-chain unit and rolled up into the Balanced Scorecard |
| S9 | Build / Buy / Hybrid is a real decision via a marketplace |
| S10 | Vendor names as text + category + generic colourful image; logos not required |
| S11 | Data layer covers sources, quality audits, warehouse/lake/mart, pipelines, OLAP/mining, governance |
| S12 | AI tools and AI risks depend on data quality and governance |
| S13 | Staff agents with profiles and pseudo-rules may influence outcomes, post-round only, bounded, explained, logged; local models via LiteLLM |
| S14 | Pages must feel alive: icons/images/colour, status lights, activity |
| S15 | Only a few pages buzz during the round; others are vivid but static; round results replay as a timeline rather than a live simulation |
| S16 | A clickable prototype (P0) precedes implementation |
| S17 | Every user-visible error is a defect to fix at the source |
| S18 | The 4 Ps are a frame or template for stakeholder response, not a literal transfer from marketing |
| S19 | Stakeholder demand follows a Bass-style adoption pool per segment; attractiveness compared across teams gives a share; share × pool = demand; demand compared with provisioned capacity shows under-provisioning (positive disappointment) or wasted investment |
| S20 | Modules and stakeholders (e.g. CRM + Customers, SCM + Suppliers with EDI/extranet) are added only where they show measurable IS value through decisions and KPIs |
| S21 | Segments follow Porter's value chain: 5 primary + 4 support activities as internal units, plus Customers and Suppliers |
| S22 | Internal units earn Operational Efficiency Units (OEU) and Decision-Making Units (DMU), each unit from its own firm's systems; Customers are a shared market split between teams; Suppliers allocate limited capacity, favouring firms that share sales data (SCM/EDI/extranet); points trigger effects the way game points do |
| S23 | The Balanced Scorecard is the main composite KPI, front and centre; savings and revenue are recorded in operations and financial reports |
| S24 | Effects come from a linked table chain (capability catalog → unit needs → baseline cost/value → effect rules → unlocks), calibrated in the harness; no flat conversion rates |
| S25 | Suppliers mirror Customers: a supplier pool with total capacity (the supply-side "market size"), split between teams by attractiveness to suppliers (data sharing, EDI/extranet, terms), each supplier capped by its own capacity |
| S26 | "Adoption share" is the name for share among stakeholders |
| S27 | A session runs up to 10 teams in one shared market (sections of 30–60 students, 5–6 per team); customer and supplier pools scale with the number of teams so each team has room to reach the revenue target whether there are 6 teams or 10 |
| S31 | The decision flow is layered: (1) firm strategy/positioning → (2) host platform built or bought over rounds 1–4 from the starting estate, with 5–6 platform features/add-ons that boost the value of applications → (3) applications per business unit, built or bought after talking to unit managers (AI personas), with their own features/add-ons for internal capacity or customer/supplier needs → (4) rollout → (5) stakeholder response: strategy + platform features + application features + rollout together set each stakeholder group's attractiveness, and the rules engine computes the response from there. Each layer has cost and time. The items in each layer are to be revisited; the logic stays. User direction 2026-12-08; design/10 v2 calibration paused until P1 is restructured around it |
| S28 | Starting revenue about $60M a year (≈$15M per round); two non-player leaders hold most of the market |
| S29 | Internal capacity = min(access, skills, support, throughput) per unit and system; the binding part is named in the "why" |
| S30 | Each unit has its own KPIs; each KPI has one home unit and one BSC perspective; shown on the unit page and on the BSC, computed and counted once |
| S32 | Layer contents agreed: (a) strategy = Laudon ch. 3's four generic strategies: low-cost leadership, product differentiation, focus on a market niche, customer & supplier intimacy; (b) host platform = up to six features: integration layer/APIs, shared data and master data, security and identity, plant connectivity (sensors/IoT), analytics and AI services, mobile/portal access; (c) attractiveness = one score per stakeholder group built from strategy + platform + application features + rollout (4P frame). Worked example and open questions in design/11. User direction 2026-12-08 |
| S33 | Strategy is chosen by the end of round 2; it may be changed once, no later than round 5, at a significant (painful) cost. Three customer groups. Strategy tilts the Balanced Scorecard toward its signature KPIs. Change charge $5M for now, a parameter not tied to profit (a loss-making team must not change cheaply); may become dynamic after calibration. Three customer groups confirmed: energy-storage integrators, light-EV makers, home-storage installers. Proposed mechanics in design/11 §2 and §7. User direction 2026-12-09 |
| S34 | The Laudon & Laudon MIS textbook (Qdrant collection `mis_textbook`, 192.168.50.186:6333) is the build guide for the selections students make (platform features, applications, add-ons, sourcing) and for the challenges set. The course syllabus is ch. 1–12; typically 1, 2, 4, 5, 6, 9, 11 and 12 are taught. Items are drawn mainly from those eight; key elements from other chapters may be used, flagged, and must be self-explanatory in game (no chapter 13–14 knowledge assumed). Ch. 3 strategy content (Porter, the four generic strategies, value chain) is fine to use as is: students meet it in other courses. Ch. 7 (networking) and ch. 8 (security) items enter as pre-selected default add-ons (design/11 §3B). Unit scope follows Porter as the user's reference gives it (umbrex.com, Porter's value chain): Technology development = R&D, product and process engineering, data/analytics and IT; Firm infrastructure = general management, planning, finance, legal, compliance. Application architecture is a choice: one ERP suite, composable ERP (Laudon ch. 9) or custom builds, with needs always met by features. Each unit has five needs (three core, two lighter). User direction 2026-12-09 |
| S35 | Platform screen design protocol (user, 2026-12-09): undergraduate level, do not overwhelm. Every sidebar section opens on two landing cards, View existing and + Create new. Creating is a step-by-step wizard: a friendly name, then mostly drop-downs, checkboxes and radio buttons (build is also possible). Each step is a shopping list of options to buy, build or modify, with tiers (basic → premium, 4–5 levels) that set both spend and stakeholder effect; a running budget; Save per step. Content follows the textbook: the platform wizard follows Laudon ch. 5's IT infrastructure components (mentioned in ch. 2); the data step follows ch. 6 (relational, NoSQL, warehouse, mart, lake as core; Hadoop, OLAP, data mining etc. as add-ons). Show nothing we don't teach. The current Host platform artboard is an exploration, not the final layout. Settled 2026-12-09: one active infrastructure per team, built from modules (Laudon ch. 5's seven components); one draft allowed; any module can be modified in any round (open its card, swap items in or out, save, and the system updates); networking stays a light step (design/11 §3C). View existing: module cards, each opening a clean table (Type · Item · Vendor · Tier · Add-ons · Base cost · Created; a performance rating is a nice-to-have); clicking a row opens a pop-up window to modify or swap in/out; Save closes it, the table refreshes, and the change takes effect when the round closes. Create: sentence case; steps unlock in order, no skipping (a locked step says e.g. "Please select your hardware components first"); the data step is split into storage and tools (user, 2026-12-09) |
| S36 | Applications screen follows the same protocol (prototype 2026-12-09, for the user's review): landing cards View existing applications / Add a new application; existing apps by unit in a table (Application · Approach · Vendor · Tier · Add-ons · Needs met · Base cost · Created), a row opens a pop-up to change vendor, tier and add-ons. Adding is six steps unlocked in order: unit → talk to the manager (AI persona; five needs labelled Most important / Important / Nice to have from the strategy) → approach (suite module, composable best-of-breed, custom build; coverage bars per need; Laudon ch. 9) → product and tier (or which needs to build; customisation up to two needs with the Kennametal warning) → add-ons (ch. 9, 11, 12; each shows what it lifts, what it relies on and how much of its value it delivers on the current infrastructure; gated ones locked with the reason) → review (needs met after the boost, a strategy-weighted fit score, the manager's reaction). Rollout is a separate step after this |
| S37 | Tables on the infrastructure and applications screens (user review 2026-12-09): a Rating column (Weak / Fair / Good / Strong) replaces "x of 5 needs met"; for applications it is the strategy-weighted fit after the infrastructure boost (≥ .75 Strong, ≥ .55 Good, ≥ .35 Fair). "Created" becomes "Implemented": Round 0 for what the firm had at takeover, otherwise the round it goes live. A "Used for" column is added. Items carry specific names (product and vendor, e.g. Microsoft Excel, Sage 300, Windows Server 2019, Dell PowerEdge, HP EliteDesk), never descriptions like "patchy" or "old"; condition shows in the rating. Starting inventory adds company phones, Android, and plant equipment (automated assembly, 2 robot cells). The accounting package moves to Applications (Sage 300). Email and collaboration (Exchange → Microsoft 365 / Google Workspace) and knowledge management (document management and search; expert directory and wiki; Laudon ch. 2) are firm-wide infrastructure in step 3; the HR and Technology development knowledge needs are met from there, not by an application add-on. Default add-ons (ch. 7/8) start ticked |
| S38 | Naming protocol and one product catalogue (design/11-layered-flow/catalogue.md): item and application names are the product as sold (brand + product, version only when it matters), never descriptions; condition in Rating, purpose and quantity in Used for; Type (and Module for applications) from fixed lists; vendor derived from the product; services named by provider; `None` when nothing is installed; custom builds `Quellis <Module>`. Product IDs HW / CL / SW / SV-nnn shown in an ID column; one product can be installed many times (Excel SW-040). Installed-item (instance) table comes with the engine build |
| S39 | Rollout is built on Laudon ch. 1 complementary assets (Table 1.3), planned per application (the unit comes with the application). Organizational choices set how much of the delivered value is captured (process redesign, decision rights, project team; business model shown as a check against the strategy); managerial choices set adoption speed (senior sponsor, training tier, super-users, incentives). Culture is not a decision: it is a firm-wide score on the balanced scorecard (learning and growth), derivation later. Social assets are not bought: they are scripted "Outside world" news (2–3 events in 10 rounds, same for all teams, announced ahead) that change the value of other choices. Separate **IT Powerhouse** page (after Rollout): one-off firm-wide boosters for 1–2 rounds, each tied to a Table 1.3 item (incl. tapping social assets), max 2 per round, diminishing returns on repeat. Menu names: Rollout, IT Powerhouse |
| S40 | Rollout screen revised (user review 2026-12-09): a rollout has a friendly name, one application, and its own budget taken from the round's IT budget; every choice spends from it (over budget blocks saving). Organizational and managerial items are 0–100% sliders whose cost moves with them (job and process redesign, decision rights, project team in-house ↔ integrator-led, senior sponsorship, power users (Laudon's term), incentives); training is picked from programs set up on a new **Training** page (menu item before Rollout). Cards and pop-ups describe what a choice is, never its outcome; results show after go-live. Table: ID · Rollout · Application · Unit (codes IL OP OL SM SV FI HR TC PR) · Go-live (round number) · Training program · Status (None / Draft / Active) · Users (x / staff) · Score /100 · Budget. All tables: one-line rows, light-blue alternate rows, scores as numbers out of 100 with a bar (replaces Weak/Fair/Good/Strong on infrastructure and applications), Implemented as a round number, Vendor moved into the pop-up |
| S41 | Decision pages are for building only (user review 2026-12-09): no manager personas, quotes or reactions on the infrastructure, applications or rollout wizards. Finding out what units need is the team's own research, through an Inbox (as in aide-platform) and/or a later **Research** page with business-unit profiles. Applications wizard is five steps: Select the unit → Select source → Select the product and tier → Select features → Review; the needs-and-importance page is gone, and the Review step is the prediction page (expected fit per need with importance, after the infrastructure boost). Rollout sliders show a level name and a short line on what that level involves (five bands: 0, 5–30, 35–60, 65–85, 90–100), never the outcome. Tiers shown like a subscription: four cards, each with price and "Everything in <tier below>, plus …" features; costs move with the tier |
| S42 | Applications wizard: Select the application (one per unit, shown with unit code) → Select the product from a **marketplace** (suite modules, best-of-breed products and custom-build options side by side, each tagged and filterable; the ch. 9 suite / composable / build choice is made by picking a product, not as an abstract step; no coverage bars) → Select the tier (or the needs to build) → Select features → Review. Table shows the approach as Suite module / Best-of-breed / Custom. A suite module card is marked "In use in <module> (<unit code>)" when the team already runs that suite in another unit. Marketplace cards reuse the original P0 Marketplace vendor-card design (coloured banner, monogram, badge, 2×2 key figures, tags) |
| S43 | Sequence (user, 2026-12-09): finish the remaining prototype screens first (Training, IT Powerhouse, Research/Inbox, Quarter report and any others), then write the implementation spec as design/12 before any code: (1) gap analysis of every new concept against the existing engine and casepack schema (reuse / extend / new); (2) field dictionary (table, field, type, source, screen); (3) screen-to-field-and-rule traceability for every value on every prototype screen; (4) API contracts per screen; (5) engine rules with IDs, formulas and test cases (including the first-guess numbers now inside the prototype code); (6) work packets in the plan-index format with acceptance tests, plus the battery casepack content plan; then an independent review. Prototype source is kept in `mockups/p0-layered/project/` |
| S44 | Training page (prototype 2026-12-09), menu item before Rollout: programs are set up once and picked by rollouts. A program has a name, what it covers (one application or any new system), audience (frontline staff, team leads, managers, power users), format (classroom, online self-paced, vendor-led, on the job), provider (in-house HR trainers, the application vendor, Accenture SV-002), and sliders for length (2–40 hours), hands-on practice and follow-up coaching, each with level text. Cost per person moves with the settings and sets the tier (Basic < $300, Standard < $500, Advanced < $700, Premium ≥ $700); a rollout pays it for every member of staff in its unit. Online self-paced needs the learning-system add-on (HR1). Table: ID · Program · Covers · Audience · Format · Hours · Cost / person · Tier · Used in · Status |
| S45 | IT Powerhouse page (prototype 2026-12-09), menu item after Rollout; a shop, not a wizard (one decision: pick, target, buy). Eight boosters, one per Laudon Table 1.3 item: organizational — PB-01 Process redesign sprint (one go-live, 1 round, $0.12M), PB-02 Decision-rights workshop (one unit, 1, $0.03M); managerial — PB-03 Executive roadshow (firm-wide, 2, $0.06M), PB-04 Power-user bootcamp (one unit, 2, $0.08M), PB-05 Innovation challenge (firm-wide, 1, $0.04M); social — PB-06 Technical college partnership (firm-wide, 2, $0.10M), PB-07 Vendor implementation partner (one go-live, 1, $0.15M), PB-08 Industry standards group (firm-wide, 2, $0.05M). At most 2 a round; paid from the round's IT budget; starts when the round closes and can be cancelled until then; buying the same booster again counts for less (shown as a note, no numbers). Cards say what the booster involves, never what it achieves. Purchases get IDs BO-nn. Table: ID · Booster · Asset · Target · Bought · Works in · Cost · Status (Planned/Active/Expired). Costs are first guesses |
| S46 | Research page (prototype 2026-12-09), menu item before IT infrastructure; managers' needs and quotes live here, not on build pages (S41). Three parts: (1) Inbox — two-pane list and reading pane; tags Board, Manager, IT, Vendor, Interview; filters; unread state; messages may link to a unit profile or a follow-up interview; vendor messages are sales pitches students must judge. (2) Unit profiles — table Code · Unit · Manager · Staff · Uses today · Priorities known (of 5) · Interviewed; pop-up shows what the unit does, what it uses, its five needs, and priorities (Most important / Important / Can wait) only after the Q2 interview, plus all interview notes. (3) Request an interview — one manager, up to two of five questions (Q1 biggest problem, Q2 which needs matter most, Q3 what is used today and what goes wrong, Q4 readiness for a new system, Q5 what would make it fail); 4 interviews a round; answer arrives in the inbox and is saved to the profile. Rule: Q2's ranking must match the engine's strategy weights — lead need = Most important (.40), two other core needs = Important (.20 each), two = Can wait (.10 each); answers change with the strategy. Q4/Q5 answers hint at complementary assets for Training and Rollout |
| S47 | Parked idea (user, 2026-12-09), not yet designed: an advanced 'IT Lab' module where students set up simulated versions of Laudon ch. 5 technologies (virtualization, cloud, edge computing, green computing, open-source Linux, quantum, AI hardware/software) and see them work inside Quellis. See design/11-layered-flow/it-lab-ideas.md |
| S48 | IT Lab (user, 2026-12-09), menu item after IT infrastructure. Lab items bought on IT infrastructure arrive Pending: paid for, no effect, until set up in the lab, tested and deployed (Pending → In lab → Tested → Deployed). The engine uses the deployed configuration, not just the purchase. Test runs replay last quarter's real events on the student's setup (no forecasts). Aim: the real feel — simulated consoles that answer from the student's settings, live traces, and small real computations (few-qubit Grover simulation, in-browser AI model) where cheap; no real servers per student. LB-01 Server virtualization prototyped (Hyper-V on two Dell PowerEdge R760 hosts; Windows Server 2022 / Ubuntu 24.04 / RHEL 9 VMs with vCPU, memory, disk, host, network; boot console with commands; HA cluster; month-end and host-failure replay; deploy checklist; live licence cost). LB-02 Edge box on Line 2, LB-03 Defect detection at the edge, LB-04 Quantum chemistry pilot designed in design/11-layered-flow/it-lab-ideas.md |
| S49 | IT Lab VM desktop view (user, 2026-12-09): a VM connection opens on a simulated desktop for desktop images (Windows Server 2022 with lock screen, taskbar, Start, Server Manager, File Explorer, Task Manager; new image Ubuntu Desktop 24.04 with top bar, dock, Files, System Monitor, Settings › About) and on the terminal for server images (Ubuntu Server, RHEL: 'no desktop', a teaching point). macOS listed but blocked (Apple licence: macOS VMs only on Apple hardware). Desktop needs ≥ 4 GB memory. Every value shown comes from the VM's settings; CPU graphs move live. Own visual style, no vendor logos |
| S50 | IT Lab LB-02 Edge box on Line 2 prototyped (2026-12-09): live animated coating line with three sensors (temperature, vibration, motor current) wired by click to a SIMATIC IPC127E edge box with LEDs, ports, CPU and a scrolling reading log; edge vs cloud decisions with live latency; data sent (raw / one-minute summaries / alerts only) with GB a month, plant-link share and cloud cost; one rule per wired sensor (threshold, duration, action: alert supervisor / slow / stop). Test replays last quarter's three Line 2 failures (heater fault, bearing wear, coolant pump during an internet outage) and a normal week of false-alarm risks, with animated replay charts. Event data, reaction times and downtimes in design/11-layered-flow/it-lab-ideas.md are first guesses for the engine spec |
| S51 | IT Lab LB-03 Defect detection at the edge prototyped (2026-12-09): live camera stream of drawn cells with defects (scratch, dent, coating void, contamination speck, tab misaligned), the model's verdict, score and box, and the inspector's label; choose model size (Small/Medium/Large) and hardware (edge CPU / Hailo-8 NPU card / NVIDIA RTX A2000 GPU card) with live speed vs the 12 cells-a-second line, load and power; label Line 2 images and retrain with an epoch log; confidence-threshold slider driving a score histogram and live confusion matrix with costs ($14 per good cell scrapped, ~$900 per missed defect). Test = last quarter's 10,000-cell hand audit with per-type recall and a gallery of mistakes. Deploy needs LB-02 deployed. Score model and numbers in design/11-layered-flow/it-lab-ideas.md are first guesses |
| S52 | IT Lab LB-04 Quantum chemistry pilot prototyped (2026-12-09): a real in-browser state-vector simulation of Grover's search (4–10 qubits); circuit diagram; race (normal computer one candidate per step vs quantum grid brightening on the answer); chart of the answer's chance per step showing the optimum and the overshoot; noise levels (perfect / today's / older hardware); measurement shots; 'quantum leap' table up to a trillion candidates; honest note that list search is a teaching example and molecule simulation is the real long-term use. Test submits the circuit to a cloud service (IBM Quantum, Amazon Braket, Azure Quantum; illustrative prices and noise) with a queue log and jobs table. Deploy = a two-round pilot with uncertain, long-term payoff |
| S53 | Quarter report for the battery case (prototype 2026-12-09, `Report.dc.html`; the old P0 QuarterReport stays for the P0 board). Header: firm score / 100, change, rank among teams. Four tabs: (1) Replay — reuses the P0 week-by-week replay: KPI tiles (each with its unit code) moving week by week, a timeline tagged Decision / Rollout / IT Lab / Booster / Event / Outside world, and a Why panel tracing each number through decision → rule → data → result; the panel ends with **questions for the team**, not advice or predictions. IT Lab items left Pending appear in the timeline as having had no effect. (2) Balanced Scorecard — four perspectives with strategy weights (low-cost: Financial .35, Internal process .30, Customer .20, Learning & growth .15), score / 100, change, and the KPIs feeding each; culture score sits in Learning & growth; financial summary (revenue, COGS, IT spend vs budget, other costs, operating profit, cash); all teams in the shared market ranked by firm score. (3) Unit KPIs — one-line table: unit code, KPI, last round, this round, change, perspective, Why link (S30, counted once). (4) Outside world — scripted news (social complementary assets, S39), same for every team, announced ahead: round 2 battery passport rule (applies from round 6), round 4 technical-college battery-skills program, round 7 lithium supply squeeze; each with source, what it is and who it touches, never what to do. All figures are sample data |
| S54 | Look and feel, two rules (2026-12-09, user review). (1) **Foundation:** every screen is built on the AIDE Atlassian frame from `~/projects/aide-platform` — Inter served with the page (never a name with no font behind it), light sidebar `#F7F8F9` with section labels (Understand · Build · Change · Track), white top bar with round, budget and lock time, page header card with a blue icon tile, title and one-line purpose, one 4 px radius, hairline borders with the AIDE card shadow, white modal headers, navy text `#172B4D`, one blue accent `#0C66E4`. Applied to all layered prototype pages. (2) **Hands-on, not passive:** an MIS screen must not stop at forms and tables. Each decision page also shows the thing a real project team would touch — a live diagram, a vendor demo, a runbook, a ticket queue, a calendar — built from this firm's data and last quarter's events (never a forecast, S-no-predictions holds). IT Lab, the marketplace cards and the report replay are the reference. Dry pages are revisited one by one (plan in design/11-layered-flow/hands-on-pages.md) |
| S55 | Platform frame and navigation (2026-12-09, user review). Platform brand **MIS-BNBU** (logo + name above the sidebar; "MIS simulation" beneath). The case name, **Quellis Energy Systems**, sits in the top bar of every page with team and strategy; budget, lock time and round stay right. Sidebar: Dashboard · Inbox · Research · **Decisions** (collapsible: IT infrastructure, IT Lab, Applications, Training, Rollout, IT Powerhouse) · Marketplace · Data hub · People & agents (still unsettled). Page header follows aide's WorkbenchHeader: icon tile + bold title, one short line on what the page is for; list views put the primary **+ New** button top right of the table; tables follow aide's clean style (uppercase quiet header, hairline rows, hover, no zebra). **Dashboard** replaces Operations floor and Quarter report: Scorecard tab (scorecard index as a ring meter, weights provisional — low-cost .35/.30/.20/.15 shown until decided; four colour perspective meters; units at a glance; key metrics with sparklines rounds 0–2; all teams), Operations tab (the firm running live: counters, plant and IT status strip, activity stream, data flows; no forecasts), Reports tab (round report = KPI tiles + what happened + Why chain ending in questions, with no replay controls; unit KPIs; financial statements; outside world). Market research, competitor and industry reports are listed as **to be decided**. Rounds are not called quarters (a round may be a fiscal year). **Inbox** is its own page |
| S56 | Strategy page, Marketplace for Quellis, programs (2026-12-09, user). (1) **Strategy** is the first item under Decisions (it had never been built as a prototype page): Laudon ch. 3's four strategies as cards (meaning at Quellis, customer group it suits, teams playing it); per-unit lead need under the selected strategy against today's (lead 40, other core 20, lighter 10); scorecard signature KPIs (design/11 §2.2); customer-group need weights with the suited group highlighted; niche focus names one group. Rounds 1–2 free choice; rounds 3–5 one change behind a confirm step listing the S33 rules ($5M, lead needs switch, unit and customer response × 0.85 for two rounds, turnover +1.5, scorecard tilt moves); locked from round 6. (2) **Marketplace** (`Market.dc.html`; the P0 Tri-Valley board is kept): reuses the original vendor-card design over the product catalogue (IDs from design/11 catalogue.md, 34 products, sample prices). Hands-on per S54: a product pop-up (what it needs to work, Quellis today, peer reviews from fictional similar firms, scores / 100); a shortlist of up to 4 compared side by side with a five-round cost chart (price arithmetic, not a forecast of value); **quote requests** (3 a round) that come back as vendor quote documents with line items, discount and terms to read (minimum terms, price rises, egress charges, Pending in IT Lab); build, buy or hybrid for two Quellis needs with coverage out of 100 from the add-on rules and the manager's own words. Buying still happens on IT infrastructure or Applications; a received quote's price then applies. (3) IT Powerhouse **boosters are renamed programs** |
| S57 | Data hub for Quellis (2026-12-09, user). `Data.dc.html` reuses the P0 Data hub design (quality rings, symptoms until audited, data owners, stores, unlocks, flows); the P0 board is kept. Laudon ch. 6. Four tabs. **Overview**: six data sets, one per unit that owns it (supplier master PR, material master IL, customer master SM, cell batch records OP, employee records HR, chart of accounts FI); audit $25k shows complete / accurate / unique out of 100; owner picker (No owner shown in red); stores from operational databases and spreadsheets to warehouse, mart and lake (not built; products in the Marketplace); unlocks tied to add-on gates (analytical CRM needs a warehouse or lake, design/11 add-ons SM2). **Query console**: table, filter, group-by; SQL written live; four starter questions; results from sample records (a missing batch ID recorded as yield 0 is a deliberate data-quality lesson). **Clean supplier data**: six likely-duplicate pairs after the Oracle Fusion migration; merge or keep apart; tax ID differences highlighted; supplier uniqueness +3 per right call, −4 per wrong merge (first guesses). **Governance**: five rules as switches with cost and benefit, applied at round close. All scores, records and effects are sample first guesses |
| S58 | Applications hands-on layer: vendor demos and fit-gap (2026-12-09, user; plan in design/11 hands-on-pages.md). A third landing card and a link from the wizard's product step (when the product has a demo; Back returns to the wizard with its state). Three click-through demos with Quellis records, each replaying an inbox message: **Salesforce Sales Cloud (SW-126), Sales** — Leila's Voltway double quote (M3): account record, duplicate-quote warning, price book and discount approval over 5%, pipeline forecast; **Oracle Fusion Cloud ERP (SW-111), Procurement** — tests the vendor's own pitch (M4): three-way match, price-variance hold over a 2% tolerance, supplier scorecard; **Siemens Opcenter (SW-122), Operations** — Line 2 down (M5): live line with a coater temperature warning (needs the edge gateway HW-035 pending in IT Lab), alert naming the batch, quality hold and batch genealogy. Each screen has one highlighted action and a 'What you are seeing' caption. **Fit-gap checklist**: the unit's five needs from Research, each marked Fits / Configure / Add-on / Gap; then compared with the vendor's answers (with reasons and the demo step that showed it) and a count of agreements, with the reminder that vendor answers are claims. Demo screens are illustrations made for the case, not the vendors' real screens; no effect on the model yet (fit-gap could later feed the fit estimate) |
| S59 | IT infrastructure hands-on layer: live infrastructure map (2026-12-09, user; plan in design/11 hands-on-pages.md). A third landing card opens the map. Zones: head office, server room, plant (Lines 1–2), cloud and internet, partners. Nodes and links are drawn from the setup: **Today** (legacy estate, or the active setup once one is made active) or **Your plan** (the wizard's picks). Clicking a node shows the item (product ID, use, load) and its swap options from the wizard's group; a swap edits the plan and the map redraws (e.g. Amazon EC2 retires the racks, moves the database and Exchange to the cloud and raises the internet link). 'Add to the plan' chips for optional items (sensors, the IT Lab edge box, tablets, warehouse, lake, portals, VPN, EDI). **Replay last round's month-end**: eight dated moments from last round (close starts, Line 2 copies, 31 °C server room, the peak, the 7-hour backup, the Line 2 link full and logs lost, the 6-day close) animate the load on servers, database, Line 1/2 links, internet and plant Wi-Fi; under 70 green, 70–89 amber, 90+ red, with a 'over 90% now' line. Loads are last round's demand carried by the chosen setup (capacity arithmetic, first guesses), not a forecast; raw sensor data without the edge box fills the line links, the edge box sends summaries. A **purchase orders** table lists what the plan needs, with upfront cost and arrival round (lead times); sensors land in IT Lab as Pending, the edge box is already there |
| S60 | Rollout hands-on layer: the go-live room (2026-12-09, user; plan in design/11 hands-on-pages.md). A third landing card. Three tabs for RO-02 Procurement on Oracle Fusion (round 3). **Cutover runbook**: nine steps given shuffled (tell suppliers and staff, freeze, back up, migrate suppliers and open POs, reconcile, smoke test, go/no-go, switch over, hypercare desk Monday 07:00), each with a duration; the team orders them (up/down) and assigns owners (Mei Lin, Grace Liu as sponsor, in-house IT SV-001, Accenture SV-002, power users, Oracle support); start times run on a clock from Friday 18:00. 'Check the runbook' lists order faults (a step before what it depends on, with the reason), missing or odd owners, the same people migrating and signing off the reconciliation, and owners the rollout plan does not pay for (Accenture when RO-02's project team slider is 0%, power users at 0%). **Hypercare queue**: twelve tickets from the first ten days of RO-01 (Finance on Fusion, round 2), with caller, unit, priority and hours open; the team picks a cause per ticket (training, data, process, access, system) and compares with support's notes; then tickets per day and by cause (2 of 12 were software faults; the rest organizational and managerial, Table 1.3). **Go-live email**: recipients (units and suppliers), subject and text; a live checklist (freeze and opening times, open POs, where to get help, training, that it is Fusion); after sending, replies from the people left out or left unsure (Marco Reyes if Inbound logistics is missing, Grace Liu if Finance is missing, a supplier asking about Saturday deliveries, Mei Lin on help and timing). Case material and rules are first guesses; nothing feeds the model yet |
| S61 | Training hands-on layer: calendar and sample lesson (2026-12-09, user; plan in design/11 hands-on-pages.md). A third landing card. **Training calendar** for round 3: a need table per unit (Procurement 20 for the RO-02 go-live at the end of week 2; Inbound logistics 12 receiving clerks from week 3; Finance 8 refresher after RO-01's tickets; Operations none yet) with suggested program, seats booked, hours away (seats × program hours) and cover cost (overtime at $38 an hour, sample). A four-week grid of half-day slots; the team picks a slot, unit, active program and seats (the room holds 16) and books a class, which occupies program hours ÷ 4 half-days. Checks per class: room double-booked, runs past Friday, Finance in its month-end week 4, Procurement after its go-live, Inbound logistics after week 3 starts, Procurement more than three weeks before go-live (people forget). **Try a lesson**: two minutes of TR-01 as a receiving clerk gets it (three screens on receiving in Oracle Fusion, then three questions on short deliveries, the 2% price tolerance and unapproved orders); the score is the student's, not the unit's. Case material and rules are first guesses; nothing feeds the model yet |
| S62 | IT Powerhouse hands-on layer: programs on the firm calendar (2026-12-09, user; plan in design/11 hands-on-pages.md). A third landing card. Every bought program (BO-) becomes an event from a template per program (town hall hosted by Helena Varga for PB-03, partner kick-off for PB-07, bootcamp for PB-04, …), invitees from its target (firm-wide = all nine units). A round-3 calendar shows the events with firm dates (Procurement go-live Saturday of week 2, Line 2 maintenance week 3 Wednesday, month-end close week 4). The team sets week, day and time, picks the units, can run it twice for the two shifts, and sends invitations. **Replies by unit** follow the calendar: Finance declines in month-end week (sends one person), Procurement declines the go-live Thursday and Friday, Operations declines the maintenance day and is tentative unless run twice (night shift 180 of 400), Sales tentative on Monday mornings, Outbound logistics tentative on Fridays; others accept (80%). **Hold the event** turns replies into attendance by unit. **Follow-up note**: questions raised on the day (jobs in Finance, who to call on day one, night-shift training) each assigned to the person who should answer (Helena or Ana for jobs, the hypercare desk, Ana for training per M6), checked when sent. Case material and rules are first guesses; nothing feeds the model yet |
| S63 | Research hands-on layer: process walk, starting with procure-to-pay (2026-12-09, user). The user's point: a problem seen in isolation teaches little; students first need to know what the units do and the end-to-end process. Research gains a 'Walk a process' card with three steps. **1 Know the units**: a brief per unit in the process (OP, PR, IL, FI: head, staff, role in the process, takes in, hands on, systems today, judged on). **2 The process**: a 2D floor plan (planning, procurement and finance offices, the supplier, receiving dock, QC lab, stores) with the eight-step route of one order (PO-3312, 4,000 kg lithium carbonate), hand-off markers between units, a token that plays the order on a day clock (17 days, 6 hand-offs, all by email, paper or phone), and a step table (who, system, arrives by, days, running total). **3 Walk the floor**: each stop shows the working material there (email, ERP screen, PDF, paper delivery note, QC form, spreadsheet, payment run); students flag lines, then check the stop: spotted, missed, false alarm or fine, with the reason, the unit need it points to, links to other pages (Data hub pair 1, the TR-01 lesson, the Fusion demo) and 'Ask the manager' into an interview. 15 real problems, 13 red herrings. A score panel, a field note grouped by unit need, and 'How one mistake travels': four links (split delivery → wrong receipt → wrong stock / matched invoice → $13,800 overpaid) that connect only when both ends are spotted. The process is shared data in `design/11-layered-flow/processes/p2p.json` (zones, steps, artefacts, spots, chain) so a later 3D rendition (camdani-simulation-studio, Warehouse 02 style) can reuse it. Next: plan-to-produce, order-to-cash, issue-to-resolve once this one is reviewed |
| S63a | Process walk, illustrated (2026-12-09, user: 'still pretty flat … slow it down'). The floor plan is now a drawn scene: walled rooms with doors onto a corridor, desks and screens, people in their unit's shirt colour (Kofi, Tomás, Mei Lin, Wen, Lena, Jun), storage racks, forklifts, drums on pallets, a truck backed onto Dock D01, the supplier's plant by a road, the 212-invoice pile. The order travels as an icon that changes form (email, PO, PDF, truck, drum, spreadsheet, invoice, payment) with a caption per step, through doors and along the corridor (waypoints `via` in p2p.json). Pace: 3.4 s held at each step, about 1 s per corridor leg, about 40 s for the whole order; ← → buttons step by hand. In the walk tab the marker reads 'You are here'. The scene is generated by `design/11-layered-flow/processes/p2p-scene.py` from the zones in p2p.json |
| S63b | Process walk: data cycle and systems, slow travel, moving vehicles (2026-12-09, user). (1) Each step now shows the data processing cycle (Laudon ch. 1): Input, Processing, Storage, Output, plus a row of the six Quellis systems marked 'Data stored here', 'Used at this step' or 'Not used here': Outlook/Exchange SW-035, Excel files SW-040, Sage 300 (old ERP) SW-100, SQL Server 2016 stock database, Oracle Fusion SW-111, paper and phone. Shown under the map for the current step and in each walk stop. A green badge on every pin shows where that step's data is stored; the step table gains 'Data lands in'. Data: `ipos`, `systems`, `stores` per step and a `systems` list in p2p.json. (2) The order moves at a constant speed along every stretch (distance ÷ speed, linear): Slow 38, Medium 70, Fast 130 plan units a second, plus 2.6 s held at each step. A full run takes about 112 s at Slow (default), about 65 s at Medium and about 53 s at Fast. While moving, the caption says how it travels ('On the way to step 3: PO sent as PDF by email'). (3) The token sits below-right of the route point, so it is no longer clipped at the top. (4) The truck waits on the supplier's road, drives along it, turns and backs in through Door 1 while the order travels to step 4; the dock forklift goes to the truck and back after it docks; the stores forklift goes to the rack at step 6. Moving parts are drawn by p2p-scene.py into p2p-movers.json |
| S63c | Process walk, living 2D (2026-12-09, user: 'trucks and forklifts doing something, and the systems coming alive with docs and processing'). A systems strip along the bottom of the plan: six tiles (Outlook, Excel files, Sage 300, SQL Server 2016, Oracle Fusion, Paper & phone). At each step during play: Input (the step's incoming document, e.g. 'Email from Kofi', flies from the stop to the system where the data is stored), Processing and storage (each system used at that step lights up and types its record line by line, e.g. 'UPDATE stock / Li2CO3 2,400 → 6,400 / true figure 5,400'), Output (a chip at the stop with the step's output). The data-cycle panel highlights the matching box. Lines where the mistake enters the data are red. At step 4 the truck's doors open and the forklift makes three trips, two drums each, onto the pallets before Jun's note is written. Records per step are `records` (+ `warn`) and `inDoc` in p2p.json. Full run: about 170 s at Slow, 93 s at Medium, 64 s at Fast |
| S64 | Process walk: order-to-cash (2026-12-09, user: 'plan the move … first; then go ahead with the order-to-cash walk'). Research gains a process picker (Procure-to-pay · Order-to-cash); flags, checks and position are kept per process. One order traced over 9 stops and 58 days: Voltway asks for 400 QP-48 light-EV packs (pack name is sample content). (1) Sam Lee quotes $108,900 (8% off, no approval) in his own Excel sheet, not knowing Marco Ruiz sent Q-0412 at $118,400 that morning; promises 2 weeks. (2) Voltway's PO VW-PO-2231 at $272.25, 'your quote of 14 Mar'. (3) Nina Park keys SO-5108 in Sage 300 at Marco's $296; credit check (limit $100,000) skipped; no acknowledgement. (4) Kofi: Line 2 full to 31 Mar, ready 9 Apr; new date only in email. (5) Line 2 builds 400, 12 fail end-of-line test, recorded on paper only. (6) Luis picks 388, pencils the shortage, Sage confirmed 400. (7) Aisha: shipping note says 400; UN3480 class 9 form missing watt-hours, truck held 2 days. (8) Ana invoices INV-8820 400 × $296 = $118,400 in Sage, keys it again in Oracle Fusion. (9) Voltway pays 388 × $272.25 = $105,633; $12,767 in suspense, dispute with no owner. 36 spots, 19 real; 6 chain links. Living 2D: crates fill the Line 2 pallet, one goes to rework, the finished-goods forklift moves 8 pallets to the store exit, the dock forklift loads the truck, doors close and the truck drives off. Vehicles and goods are scripted per process in a `stage` block (init, travel, acts by step) in the JSON; p2p.json gained the same block with its old choreography. Full run about 233 s at Slow. Scene: `processes/scene.py` (replaces p2p-scene.py) writes p2p-scene.svg, o2c-scene.svg and movers.json |
| S65 | Research process walks live in the app (2026-12-09, user: 'wire up what you need and make everything live'). Sidebar group 'Learn' → Research (/research): both walks (procure-to-pay, order-to-cash) ported to React (`frontend/src/pages/ResearchPage.jsx`, model `frontend/src/learning/walkModel.js`, content copied by `processes/scene.py` into `frontend/src/learning/processes/`). Progress (flags, checked stops, current stop) is saved per student, instance and process in a new `learning_progress` table (migration 20261209_0014) through `GET /api/instances/{id}/learning` and `PUT /api/instances/{id}/learning/{item}` (items `walk.p2p`, `walk.o2c`; 32 KB cap). No score effect yet (D2 pending). Not ported: the 'Ask the manager' interview buttons and 'See also' links, because interviews and vendor demos are not in the app yet |

## 6. Open decisions (O#)

| # | Question | Proposed default |
|---|---|---|
| O1 | ~~Industry and size~~ Settled by S3 and S28: fictional new-energy battery maker (cells and packs for EV and energy storage), #3 or #4, about $60M a year at start, no merger | — |
| O2 | Are phases gates or guidance? | Guidance; a few prerequisites (e.g. OLAP needs a warehouse/mart) |
| O3 | ~~Seat list~~ Settled by S2: optional suggested roles only | — |
| O4 | LiteLLM routes for agent decisions vs dialogue; mis-sim virtual key | `analyst` for decisions, `tutor` for dialogue; request `MIS_SIM_LITELLM_KEY` |
| O5 | How much agents can move the grade | Agent actions affect KPIs like any decision; instructor can switch to rules-only |
| O6 | Grade composition | Firm score (Balanced Scorecard) + team deliverables (requirements, rationale); optional peer evaluation for individual credit |
| O7 | Fate of the Riverside pack | Keep as regression fixture; new battery-maker pack becomes the default case |
| O8 | ~~Team size~~ Settled by S2 and S27 | — |
| O9 | ~~Who competes for share?~~ Settled by S22 | — |
| O10 | ~~Internal capacity~~ Settled by S29 | — |
| O11 | ~~Name for share~~ Settled by S26 | — |
| O12 | Table contents for T1–T6 and the calibration targets | P1 work once O1 is settled; targets from O1 (≈$15M revenue per round, room to grow) |
| O13 | ~~Number of rounds~~ Settled by S5: ten | — |

---

## 7. Build phases (each with verify steps)

| Phase | Scope | Verify |
|---|---|---|
| **P0** Prototype | Clickable HTML prototype of Operations floor, System map, Marketplace, Data hub, People/agents, Quarter report with sample data. No backend. Built 2026-12-08: https://claude.ai/artifact/5kwQ1y6DjwkgRphtPp2kMG (private to the owner) | User reviews; decides go / adjust / stop |
| **P1** Case & content design | Merger scenario, seats, segments × 4P ideals, catalog with build/buy/hybrid options, entities with quality, KPIs and their rule chains — as authored case content | Independent spec review; every KPI traces to decisions on paper |
| **P2** Rules engine: segments & KPIs | Generalise preferences to segments × 4P; segment populations, Bass adoption pools, cross-team attractiveness → adoption share, capacity vs demand (S19); fit → adoption → KPI rule chains; connect KPIs to BSC/firm score; causal "why" for every KPI | Unit tests per rule; golden playthroughs (competent vs negligent) show expected KPI direction; existing 886 tests stay green |
| **P3** Marketplace & build/buy/hybrid | New decision types and costs/lead times/risks; marketplace API | Decisions persist, cost and timing correct; delivery risk reproducible |
| **P4** Data layer | Entities, audits, stores, pipelines, governance, OLAP/mining enablement | Quality drives KPIs as specified; audits reveal hidden quality |
| **P5** Staff agents | Profiles, hiring, bounded action menus, LiteLLM calls, validation, fallback policy, decision log, explanations, instructor switch | Invalid/unsafe actions refused; log replays to identical scores; model outage → fallback logged; cost/latency measured |
| **P6** Living UI | The §4.2 screens on real data, buzzing pages driven by current KPIs, quarter replay | Browser walkthrough at four widths; zero console errors; reduced-motion respected |
| **P7** AI chapter content | AI tools and AI-risk events | AI value tracks data quality in playthroughs |
| **P8** Calibration & rehearsal | Tune magnitudes; full seeded instructor + student rehearsal | Competent > negligent on every KPI; no dominant strategy found; zero errors |

## 8. Definition of done (product level)

| # | Criterion |
|---|---|
| D1 | Every KPI and score on screen has a "why" that names the decisions and rules behind it |
| D2 | A student can explain their seat's KPI movement from the Quarter report alone |
| D3 | Build, buy and hybrid each win in some plausible situation |
| D4 | Agents' decisions are bounded, explained, logged and replay to identical scores |
| D5 | Each of chapters 5, 6, 9, 11 drives at least one decision and one KPI |
| D6 | The buzzing pages visibly reflect the team's actual state (bad data → visible mismatches) |
| D7 | Zero user-visible errors in the final rehearsal |
| D8 | Under-provisioning and wasted investment each appear in calibration playthroughs, with a "why" pointing to the fix |

## 9. Playthrough script (target experience)

> Written for the earlier six-round merger draft; P1 rewrites it for the ten-round battery
> maker. The mechanics it shows still apply.

1. Round 1, AP seat: interviews the AP clerk persona → learns invoices fail matching →
   orders a vendor-master data-quality audit → sees 14% duplicate vendors.
2. Round 2, Data seat: chooses cloud warehouse (buy) + hires a data engineer whose profile
   "prefers automation, cuts corners on documentation".
3. Round 3, Finance seat: buys a SaaS ERP core, builds a custom AP-matching extension
   (hybrid); Ops seat buys SCM.
4. Post-round 3: the data engineer agent schedules nightly ETL and explains why; System map
   shows the ERP amber during cut-over; Operations floor shows match failures falling.
5. Round 4: HR seat runs role-based training and champions; AP clerk segment fit rises;
   adoption 62% → 85%.
6. Round 5: adds invoice-matching ML; because vendor data was cleaned, match rate climbs;
   a rival team that skipped the audit sees the ML amplify bad matches (AI-risk event).
7. Debrief: KPI "why" chains, agent decision log, segment fit — each seat presents its
   function's result.

## 10. Pre-flight register

| # | Assumption [A] | Confirmation step |
|---|---|---|
| 1 | `_preference_alignments` can be generalised to segments × 4P without breaking existing alignment tests | Read full function + tests before P2 contract |
| 2 | Catalog/command model can express build and hybrid (new ops or option attributes) without breaking digest/registry contracts | P3 contract review of `COMMAND_FIELDS`, casepack schema, registry |
| 3 | LiteLLM proxy will issue a mis-sim virtual key with access to the chosen routes | Ask the fleet owner (user); test a call |
| 4 | KPIs can feed BSC/firm score through `rollup.py` with authored weights | P2 contract; calibration harness |
| 5 | Agent post-round step fits inside the round-advance transaction or a separate pre-advance stage without breaking atomic progression | P5 contract against `SimulationService.advance` and scheduling |
| 6 | Local-model latency allows all agents for a section to act within an acceptable advance window | Measure in P5 with the chosen route |
| 7 | Cross-team share needs every team's decisions at round lock; the round runner can compute shares section-wide without breaking per-team atomic advance | P2 contract against `SimulationService.advance` and the round runner |
| 8 | Sections hold up to 10 teams: `max_teams` has no upper cap but defaults to 8 (`models/platform.py`, `api/platform.py`) [V]; the share and round-advance computation must stay fast at 10 teams | Raise the default to 10; time a 10-team advance in P2 |
