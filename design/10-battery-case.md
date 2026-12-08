# 10 — P1 Case and content design: the battery maker

**Status:** DRAFT for user agreement and independent review (2026-12-08). Phase **P1** of
`design/09-transformation-sim-spec.md`. Paper only: no engine, schema or UI change is made
here. Authored under `SPEC_PROTOCOL.md`; `[V]` verified / `[A]` assumption tags apply to
claims about existing code. Every number in this document is **AUTHORED** calibration
content unless tagged otherwise; P8 (calibration) may move any of them, and none may be
changed silently.

Companion file: `design/10-battery-case/market_model.py`, a deterministic,
dependency-free paper model of the outer market chain (§4). Run it with
`python3 -I design/10-battery-case/market_model.py`; it prints `TARGETS MET` or exits 1.

---

## 0. What P1 must deliver (from spec 09 §7)

> Scenario, roles, segments × 4P ideals, catalog with build/buy/hybrid options, entities
> with quality, KPIs and their rule chains, as authored case content.
> Verify: independent spec review; every KPI traces to decisions on paper.

Settled decisions this document implements: S2, S3, S5, S6, S8, S12, S19, S21–S30 of
spec 09. Nothing here re-opens a settled decision. New choices this document has to make
are listed as **P1-O#** in §14 with a proposed default.

---

## 1. Spec basis

Read for this draft:

- `design/09-transformation-sim-spec.md` in full (this session's author) [V]
- `backend/packs/riverside_grocery/` file list; heads of `catalog.yaml`, `stakeholders.yaml`,
  `entities.yaml` (shape of authored rows: `key`, `provenance: {source, note}`, lead-time
  band comments) [V]
- `GOVERNANCE.md` §4.6 (casepack-agnostic engine), §6.3 (gate tiering) [V]
- `SPEC_PROTOCOL.md` §1, §2, §9–§11 [V]
- `design/02-traceability-matrix.md` header and section A [V]
- `backend/app/models/platform.py:64`, `backend/app/api/platform.py:49` (`max_teams`
  default 8, no upper cap) [V]

Extraction sufficiency: **sufficient for content design.** How this content maps onto the
casepack schema and engine is deferred to pre-flight rows 1–6 (§13): the new sections
(units, KPIs, market, supply) do not exist in the schema today.

**Gate tier (`GOVERNANCE.md` §6.3):** this content parameterises scoring, so it is treated
as **Heavy**: independent review before any P2 builder uses it.

---

## 2. The firm

**Working name: Quellis Energy Systems** (fictional; name to confirm, P1-O1).

| Fact | Value |
|---|---|
| Business | Lithium-ion **cells and battery packs** for energy-storage systems (ESS) and light electric vehicles (buses, forklifts, delivery vans) |
| Market position | #3–#4. Two larger non-player leaders hold most of the market (spec 09 S28) |
| Revenue | about **$15M per round** (quarter), $60M a year (S28) |
| Sites | 2 cell plants, 1 pack-assembly plant, 1 head office |
| People | about 620 |
| Operating margin | about 5% at start: competitive but thin |
| The problem | growth has outrun its systems |

**The legacy estate at round 1** (what students inherit):

| Area | Today |
|---|---|
| Finance & procurement | a 12-year-old on-premises accounting/ERP package, heavily customised, vendor support ending; month-end close takes 12 days |
| Production | paper travellers and spreadsheets; quality data typed in at shift end |
| Inventory | ERP stock records, updated in batches; cycle counts disagree with the system |
| Suppliers | orders by email and PDF; suppliers see nothing of Quellis's demand |
| Customers | sales reps' own spreadsheets and email; no shared customer record; service cases in a shared inbox |
| HR | payroll outsourced; everything else in spreadsheets |
| IT | one server room, 16 IT staff, no monitoring, no disaster recovery |
| Data | no warehouse; every report built by hand from exports; nobody owns the master data |

**Doing nothing is not neutral (legacy drift).** Each round the status quo gets a little
worse: the old ERP goes further out of support, manual workarounds pile up, and the two
leaders keep improving. Base values drift down by authored amounts (§8.3). This is what
makes the negligent path lose ground instead of standing still.

---

## 3. Value-chain units (S21)

### 3.1 Units, people and running cost (T3, part 1)

"System users" is each unit's **adoption pool** for the systems that serve it (S19): the
people who could use them. Running cost is the unit's own cost per round, excluding
materials and plant conversion (§5).

| Unit | Headcount | System users (pool) | Running cost $M/round | What the unit does |
|---|---|---|---|---|
| Inbound logistics | 36 | 30 | 0.35 | receive, store and issue cathode, anode, separator and cell materials |
| Operations | 410 | 90 (supervisors, technicians, quality staff; operators use shared terminals) | — (conversion, §5) | cell production, pack assembly, quality |
| Outbound logistics | 28 | 22 | 0.40 (incl. freight) | pick, pack, ship, track deliveries |
| Sales & marketing | 32 | 30 | 0.80 | accounts, quotes, campaigns, pricing desk |
| Service | 26 | 24 | 0.45 (incl. warranty) | warranty claims, field service, customer support |
| Firm infrastructure | 40 | 35 | 0.60 | finance, accounting, AP, management, legal |
| Human resources | 12 | 12 | 0.15 | hiring, records, training, payroll liaison |
| Technology | 16 | 16 | 0.40 | IT operations, support, projects |
| Procurement | 14 | 14 | 0.15 | supplier selection, purchase orders, supplier performance |
| **Total** | **614** | | **3.30** | |

Customers and Suppliers are external segments with **pools** (§4) instead of headcount.

### 3.2 Unit KPIs and the Balanced Scorecard map (T6; S30)

Each KPI has **one home unit** and **one BSC perspective** with a weight. Weights sum to
1.0 within each perspective. Type says whether an improvement counts as an **OEU**
(cost, time or errors removed) or a **DMU** (better decisions); `—` = an outcome KPI that
is neither.

| # | KPI | Home unit | Start | Best | BSC perspective (weight) | Type |
|---|---|---|---|---|---|---|
| K1 | Revenue ($M/round) | Sales & marketing | 15.0 | — | Financial (0.35) | — |
| K2 | Operating margin | Firm infrastructure | 5.2% | — | Financial (0.25) | — |
| K3 | Material cost per good kWh | Operations | $56.8 | $52.1 | Financial (0.20) | OEU |
| K4 | Return on transformation spend | Firm infrastructure | — | — | Financial (0.20) | — |
| K5 | Customer adoption share | Sales & marketing | 1/3N | — | Customer (0.20) | — |
| K6 | Customer churn (% accounts lost/round) | Sales & marketing | 6% | 2% | Customer (0.15) | DMU |
| K7 | Net Promoter Score | Service | +12 | +50 | Customer (0.25) | — |
| K8 | On-time delivery | Outbound logistics | 82% | 98% | Customer (0.20) | OEU |
| K9 | Order fill rate (sold ÷ demanded) | Outbound logistics | 100% | 100% | Customer (0.20) | DMU |
| K10 | Warranty claim cycle time (days) | Service | 21 | 5 | Internal process (0.10) | OEU |
| K11 | Production yield | Operations | 88% | 96% | Internal process (0.15) | OEU |
| K12 | Inventory record accuracy | Inbound logistics | 85% | 99% | Internal process (0.10) | OEU |
| K13 | Receiving error rate | Inbound logistics | 6% | 1% | Internal process (0.05) | OEU |
| K14 | Supply fill rate (material received ÷ ordered) | Procurement | 100% | 100% | Internal process (0.10) | — |
| K15 | AP three-way match rate | Procurement | 70% | 97% | Internal process (0.10) | OEU |
| K16 | Days to close the books | Firm infrastructure | 12 | 4 | Internal process (0.10) | OEU |
| K17 | Forecast accuracy | Firm infrastructure | 80% (last year's history) | 97% | Internal process (0.15) | DMU |
| K18 | Critical system uptime | Technology | 93% | 99.5% | Internal process (0.15) | OEU |
| K19 | Training completion (of target users) | Human resources | 0% | 100% | Learning & growth (0.30) | — |
| K20 | Staff turnover (%/round) | Human resources | 4.5% | 2.0% | Learning & growth (0.25) | — |
| K21 | Time to hire (days) | Human resources | 60 | 30 | Learning & growth (0.10) | OEU |
| K22 | Projects delivered on time | Technology | — | 100% | Learning & growth (0.15) | — |
| K23 | Data quality index (information capital) | Technology | revealed by audit | 1.0 | Learning & growth (0.20) | DMU |

Notes:
- K9 and K14 start at 100% because round 1 is in balance; they fall when demand outruns
  planning (K9) or suppliers favour rivals (K14). The paper model shows both happening (§4.4).
- K17 has no round-1 value of its own (round 1 starts in balance); the 80% start is the
  firm's history shown at round 1. It is defined as `1 − |planned − actual demand| ÷ actual demand`. It is the measurable
  form of the model's forecast quality `q` (§4.2).
- K23 is in Learning & growth because Kaplan and Norton place information capital there.
- Inventory accuracy (K12) matters to Sales too; Sales shows it as a reference, never as
  its own KPI.

**How the perspectives combine** into one Balanced Scorecard score uses the existing
strategy weighting (`realised value = Technology × Organisation × Management`,
strategy-weighted, spec 09 §3.3 [V]). Exact rollup is P2's contract (§13 row 4).

---

## 4. Market and supply (S19, S25, S27, S28)

### 4.1 Customers: the shared market

| Parameter | Value | Why |
|---|---|---|
| Unit of sale | MWh of cells/packs | one product family keeps the IS lesson in front |
| Price, round 1 | $100 per kWh ($0.1M per MWh) | ESS/light-EV pack price band |
| Price trend | −1.5% per round | battery prices fall; nobody controls it |
| Market volume, round 1 | `N × 150 × 3` MWh | each team's equal share is 150 MWh = $15M |
| Market growth | +2.5% per round | |
| Incumbents | 2 non-player leaders, weighted as **2 slots per team** | teams together hold 1/3 at the start; scales with N (S27) |
| Incumbent improvement | +1.5% attractiveness per round | standing still loses share |
| Share sensitivity *k* | 2 | Markstrat-style: share ∝ attractiveness^k |

Price is **not** a student decision. The 4P "Price" for Customers is the cost of doing
business with Quellis (ordering effort, order accuracy), not the sticker price.

**Customer attractiveness** (the Customers segment's 4P fit):

| P | Measured by | Weight |
|---|---|---|
| Product | field quality, from yield K11 | 0.30 |
| Place | on-time delivery K8 × last round's fill rate K9 | 0.30 |
| Price | order ease: customer portal, EDI with customers | 0.15 |
| Promotion | service and relationship: case handling, customer 360, portal | 0.25 |

**Adoption share** of team *i* = `A_i^k ÷ (Σ_j A_j^k + 2N × A_incumbent^k)`.
**Demand** = adoption share × market volume.

### 4.2 Planning: where DMU shows up in money

Students do not type a production number. The firm's planning process sets it, and how
good that process is depends on the systems:

`plan = q × actual demand + (1 − q) × last round's demand − finished stock on hand`

`q` is forecast quality (0.20 with spreadsheets, up to 0.90 with forecasting tools on clean
data). It is a rule, not randomness: a team with poor forecasting plans from last quarter,
so in a growing market it **runs short** (lost sales, K9 falls, Place score falls next
round), and in a shrinking one it **overbuilds** (stock carried at 3% per round).

### 4.3 Suppliers: limited capacity (S25)

| Parameter | Value |
|---|---|
| Supplier pool, round 1 | `N × 182` MWh of material (about 7% above round-1 need) |
| Pool growth | +2.5% per round |
| Supplier attractiveness | 0.50 demand visibility (SCM, EDI, extranet) + 0.25 payment reliability (AP match K15) + 0.25 order stability (forecast quality) |
| Allocation | each team's share of the pool ∝ attractiveness^2; unclaimed material is passed to teams still short, in proportion to their shortfall |
| Received | `min(ordered, allocated)` |

Order = plan ÷ yield. Production = `min(received × yield, plant capacity × uptime)`, with
plant capacity 260 MWh per round at round 1 growing 2.5% per round. Sales =
`min(demand, production + stock)`.

### 4.4 Calibration result (paper model, run 2026-12-08)

```
=== N=6  mix: competent 2, median 2, negligent 2 ===
competent  cumulative revenue $ 202.7M  round1 $15.00M  round10 $26.46M  gross margin 33.6%
median     cumulative revenue $ 156.2M  round1 $15.00M  round10 $18.34M  gross margin 28.7%
negligent  cumulative revenue $ 120.7M  round1 $15.00M  round10 $ 9.97M  gross margin 23.0%
=== N=10 mix: competent 3, median 4, negligent 3 ===
competent  cumulative revenue $ 202.9M  round1 $15.00M  round10 $26.47M  gross margin 33.6%
median     cumulative revenue $ 156.4M  round1 $15.00M  round10 $18.35M  gross margin 28.7%
negligent  cumulative revenue $ 120.7M  round1 $15.00M  round10 $ 9.86M  gross margin 23.0%
=== N=10 all median ===  everyone $157.0M
S27 scaling check (competent at N=6 vs N=10 within 2%): pass
TARGETS MET
```

- **Targets** (user, 2026-12-08: $100–200M cumulative, about $15M per round): met. The
  checks are a band per archetype (competent 175–225, median 130–170, negligent 85–125)
  and the N=6 vs N=10 scaling check.
- **Both checks fail on planted defects:** with supply not scaling with N, the scaling check
  fails; with legacy drift removed, the negligent team stays above the band and the run
  prints `TARGETS MISSED`.
- **Behaviour that emerged, not scripted:**
  - competent teams **stock out in rounds 3–7** (demand 185 vs sold 164 MWh in round 4)
    because demand grows faster than their forecasts. This is the "positive
    disappointment" of S19 at the customer level, and it fades as forecasting improves;
  - negligent teams are **squeezed by suppliers in rounds 8–10** (ordered 146, received
    127 MWh in round 8) because rivals share demand data and pay on time. This is the SCM
    lesson of S25, appearing without a scripted event.
- **What the model does not cover:** it takes each archetype's effective capability use
  `E(t)` as given. Turning decisions into `E` (option bought → fit × adoption × data
  quality, §6–§9) is the inner chain that P2 builds and tests.

---

## 5. Baseline P&L per round (T3, part 2)

| Line | Round 1 | Driver |
|---|---|---|
| Revenue | 15.00 | 150 MWh × $0.1M |
| Materials | (8.52) | 150 ÷ 0.88 yield × $0.05M per MWh input; falls with yield (K11, K3) |
| Plant conversion | (2.40) | labour, energy, depreciation; fixed per round; uptime (K18) cuts lost hours |
| **Gross margin** | **4.08 (27%)** | |
| Unit running costs | (3.30) | §3.1; each unit's KPIs move its own cost lines (§8.2) |
| **Operating profit** | **0.78 (5.2%)** | K2 |
| Inventory carrying | 0.00 | 3% per round of stock at cost |
| Transformation spend | (budget, §10) | below the line in the operations report; in ROI K4 |

The financial report shows each line with its "why" chain. Savings are never a flat rate:
they come from a unit's own cost line changing because one of its KPIs moved (§8.2).

---

## 6. Capabilities (T1, part 1)

Capability keys are **NEW** identifiers. Each option in the catalog (§7) provides some
capabilities at a level from 0 to 1.

| Key | What it does | Main units served |
|---|---|---|
| `gl_consolidation` | general ledger, close, consolidation | Firm infrastructure |
| `budgeting_planning` | budgets, variance reporting | Firm infrastructure |
| `ap_three_way_match` | match PO, receipt and invoice | Procurement, Firm infrastructure |
| `mrp_planning` | material requirements planning from the plan | Operations, Procurement |
| `inventory_tracking` | real-time stock by location (scanners) | Inbound, Outbound |
| `production_execution` | MES: work orders, genealogy, traceability | Operations |
| `quality_spc` | statistical process control on the line | Operations |
| `demand_forecasting` | statistical and ML forecasting | Firm infrastructure, Sales |
| `supplier_collaboration` | share forecasts and orders with suppliers (portal, extranet) | Procurement, Inbound, Suppliers |
| `edi_customer` | EDI order and invoice exchange with large customers | Sales, Outbound, Customers |
| `transport_management` | carrier booking, shipment tracking | Outbound |
| `customer_360` | one shared customer record | Sales, Service |
| `sales_pipeline` | opportunities, quotes, pipeline reporting | Sales |
| `service_case_mgmt` | warranty and service cases, field service | Service |
| `customer_portal` | self-service ordering, order status, claims | Customers, Sales, Service |
| `hr_core` | employee records, org structure | Human resources |
| `recruiting` | applicant tracking | Human resources |
| `learning_mgmt` | course assignment and tracking (LMS) | Human resources, all units |
| `data_integration` | ETL and integration pipelines | Technology |
| `data_store` | warehouse / lake / marts | Technology |
| `master_data_mgmt` | data-quality rules, matching, stewardship | Technology, all owners of master data |
| `reporting_olap` | BI dashboards, OLAP cubes | Firm infrastructure, all units |
| `it_monitoring` | monitoring, alerting, service desk | Technology |
| `platform_redundancy` | failover, backup, disaster recovery | Technology |
| `ai_vision_quality` | camera-based defect detection | Operations |
| `ai_invoice_matching` | ML invoice matching and exception routing | Procurement |
| `ai_churn_prediction` | flags accounts likely to leave | Sales |

---

## 7. Catalog: build, buy or hybrid (T1, part 2; S9, S10)

Vendor names appear as text with a category and a generic tile (S10). Costs are $M;
capex once, opex per round from go-live. Lead = rounds from decision to go-live (the
existing band: 1 = one department, 2 = touches the ledger or every site [V, catalog.yaml
header]). Fit = functional fit to Quellis's processes before configuration. Risk = delivery
risk (chance-free: it sets how much a lead time slips when skills are short, §8.4).

| Need | Option | Type | Capex | Opex | Lead | Fit | Lock-in | Risk | Capabilities (level) |
|---|---|---|---|---|---|---|---|---|---|
| **Platform** | Public cloud IaaS (AWS / Microsoft Azure / Alibaba Cloud / Tencent Cloud) | Buy | 0.30 | 0.10 | 1 | — | M | L | `it_monitoring` .7, `platform_redundancy` .8 |
| | On-prem refresh (own server room) | Build | 0.90 | 0.04 | 2 | — | L | M | `it_monitoring` .5, `platform_redundancy` .4 |
| | Hybrid: plant systems on-prem, enterprise apps in cloud | Hybrid | 0.60 | 0.07 | 2 | — | M | M | `it_monitoring` .8, `platform_redundancy` .9 |
| **ERP** | SAP S/4HANA Cloud | Buy | 1.80 | 0.12 | 2 | 75% | H | M | `gl_consolidation` .9, `ap_three_way_match` .8, `mrp_planning` .8, `inventory_tracking` .6, `budgeting_planning` .7 |
| | Oracle NetSuite | Buy | 1.20 | 0.10 | 2 | 70% | H | L | `gl_consolidation` .8, `ap_three_way_match` .7, `mrp_planning` .6, `inventory_tracking` .6, `budgeting_planning` .7 |
| | Kingdee Cloud | Buy | 0.90 | 0.08 | 2 | 68% | M | L | `gl_consolidation` .8, `ap_three_way_match` .7, `mrp_planning` .6, `inventory_tracking` .5, `budgeting_planning` .6 |
| | Custom-built ERP | Build | 2.60 | 0.06 | 4 | 95% | L | H | same capabilities at .7–.8; needs 4+ developers |
| | Buy core + build extensions (MRP for cell chemistry, AP rules) | Hybrid | 2.10 | 0.13 | 3 | 88% | H | M | buy-core levels +.1 on `mrp_planning`, `ap_three_way_match` |
| **MES & quality** | Siemens Opcenter | Buy | 0.90 | 0.06 | 2 | 72% | H | M | `production_execution` .8, `quality_spc` .8 |
| | Custom MES | Build | 1.20 | 0.03 | 3 | 92% | L | H | `production_execution` .8, `quality_spc` .6 |
| | Buy MES + build line integrations | Hybrid | 1.10 | 0.06 | 2 | 85% | M | M | `production_execution` .9, `quality_spc` .8 |
| **Supply chain** | Kinaxis / SAP IBP / Oracle SCM Cloud | Buy | 0.70 | 0.07 | 2 | 72% | H | M | `supplier_collaboration` .7, `transport_management` .7, `demand_forecasting` .4 |
| | Supplier extranet portal | Build | 0.40 | 0.02 | 2 | 90% | L | M | `supplier_collaboration` .6 |
| | EDI service (VAN) | Buy | 0.15 | 0.02 | 1 | — | M | L | `edi_customer` .8, `supplier_collaboration` +.2 |
| **CRM** | Salesforce | Buy | 0.40 | 0.06 | 1 | 78% | H | L | `customer_360` .9, `sales_pipeline` .9, `service_case_mgmt` .8, `customer_portal` .7 |
| | Microsoft Dynamics 365 | Buy | 0.35 | 0.05 | 1 | 75% | H | L | `customer_360` .8, `sales_pipeline` .8, `service_case_mgmt` .8, `customer_portal` .6 |
| | HubSpot | Buy | 0.15 | 0.03 | 1 | 65% | M | L | `customer_360` .7, `sales_pipeline` .8, `service_case_mgmt` .4, `customer_portal` .4 |
| | Custom CRM | Build | 0.70 | 0.02 | 3 | 90% | L | H | all four at .7 |
| **HR** | Workday | Buy | 0.35 | 0.04 | 2 | 80% | H | L | `hr_core` .9, `recruiting` .8, `learning_mgmt` .8 |
| | SAP SuccessFactors | Buy | 0.30 | 0.04 | 2 | 78% | H | L | `hr_core` .9, `recruiting` .7, `learning_mgmt` .8 |
| | Spreadsheets + LMS subscription | Hybrid | 0.05 | 0.01 | 1 | 60% | L | L | `learning_mgmt` .6 |
| **Data foundation** | Cloud warehouse (Snowflake / Google BigQuery / Azure Synapse) | Buy | 0.25 | 0.05 | 1 | — | M | L | `data_store` .8 |
| | Data lake on cloud storage | Build | 0.20 | 0.03 | 2 | — | L | M | `data_store` .6 (raw data; ML-friendly, weaker for reporting) |
| | Integration platform (Informatica / Fivetran) | Buy | 0.20 | 0.04 | 1 | — | M | L | `data_integration` .8 |
| | Master data management + stewardship | Buy | 0.25 | 0.03 | 2 | — | M | M | `master_data_mgmt` .8 |
| | BI and OLAP (Power BI / Tableau) | Buy | 0.10 | 0.03 | 1 | — | M | L | `reporting_olap` .8 (unlock, §9) |
| **AI** | Forecasting ML (Azure ML / AWS SageMaker / Alibaba Cloud PAI) | Buy | 0.30 | 0.04 | 1 | — | M | M | `demand_forecasting` .9 (unlock, §9) |
| | Vision quality inspection | Buy | 0.50 | 0.04 | 2 | — | M | M | `ai_vision_quality` .9 (unlock, §9) |
| | Invoice-matching ML | Buy | 0.15 | 0.02 | 1 | — | M | M | `ai_invoice_matching` .9 (unlock, §9) |
| | Churn prediction | Build | 0.20 | 0.01 | 1 | — | L | M | `ai_churn_prediction` .8 (unlock, §9) |

**Design intent (D3 of spec 09: each of build, buy and hybrid wins somewhere):**
- **Buy wins** where the process is standard and speed matters: CRM, HR, data platform.
- **Build wins** where fit matters and the team has developers and time: the supplier
  extranet (cheap, high fit, no lock-in).
- **Hybrid wins** where the core is standard but Quellis is different: ERP (cell-chemistry
  MRP) and MES (line integration).
- A full custom ERP is the trap: highest fit, four rounds, high delivery risk.

---

## 8. Unit needs and effect rules (T2, T4)

### 8.1 Unit needs: each unit's 4P ideal (T2)

Fit for a unit and a system is the weighted closeness of the system's attributes to the
unit's ideal on four Ps (S7, S18). Weights sum to 1 per unit.

| Unit | Product (what it must do) | Price (effort it will tolerate) | Place (how it must run) | Promotion (how it wants to be brought in) | Weights P / Pr / Pl / Pm |
|---|---|---|---|---|---|
| Inbound logistics | `inventory_tracking` ≥ .7, `supplier_collaboration` ≥ .6 | low: shift work, no time for long screens | handheld scanners on the dock; works through Wi-Fi drops | hands-on training at the dock; a super-user per shift | .35 / .20 / .30 / .15 |
| Operations | `production_execution` ≥ .8, `quality_spc` ≥ .7 | very low: line cannot stop for a cut-over | on-prem or hybrid: line systems must run if the internet fails | supervisors trained first; champions on each line | .35 / .25 / .25 / .15 |
| Outbound logistics | `transport_management` ≥ .6, `inventory_tracking` ≥ .6 | low | mobile and carrier links | short task-based training | .35 / .20 / .30 / .15 |
| Sales & marketing | `customer_360` ≥ .8, `sales_pipeline` ≥ .7 | medium: will log calls only if it saves time | mobile and laptop, anywhere | peer champions; leaders using it visibly | .40 / .20 / .15 / .25 |
| Service | `service_case_mgmt` ≥ .7, `customer_360` ≥ .6 | medium | mobile for field engineers | role-based training | .40 / .20 / .20 / .20 |
| Firm infrastructure | `gl_consolidation` ≥ .8, `budgeting_planning` ≥ .6, `demand_forecasting` ≥ .6, `reporting_olap` ≥ .6 | high tolerance if it closes faster | cloud fine; audit trail required | formal training; parallel run before cut-over | .45 / .15 / .15 / .25 |
| Human resources | `hr_core` ≥ .7, `learning_mgmt` ≥ .7 | medium | cloud fine; personal data protected | vendor training | .40 / .25 / .15 / .20 |
| Technology | `it_monitoring` ≥ .7, `platform_redundancy` ≥ .7, `data_integration` ≥ .6 | high | any; dislikes lock-in | technical certification | .40 / .15 / .30 / .15 |
| Procurement | `ap_three_way_match` ≥ .7, `supplier_collaboration` ≥ .6 | medium | cloud fine | formal training | .40 / .20 / .15 / .25 |
| Customers | quality, delivery, ease, service (§4.1) | — | — | — | .30 / .15 / .30 / .25 |
| Suppliers | demand visibility, payment reliability, order stability (§4.3) | — | — | — | (supplier attractiveness weights, §4.3) |

### 8.2 Effect rules: capability used → KPI → money (T4)

**Effective use** of a capability by a unit (the `E` the paper model takes as given):

`E = level (catalog) × fit (unit, §8.1) × adoption (Bass, §8.5) × usable-capacity ratio (§8.6) × data-quality factor (§9.2)`

**Gap closure.** Each KPI starts at its drifting base and closes part of the gap to its best
value: `KPI = base(t) + (best − base(t)) × min(1, Σ weight_c × E_c)`. Every term shows in
the "why" ("yield 91.2% = base 87.1% + 24% of the gap: `production_execution` E .45 ×
weight .40 …").

| KPI | Capability weights (sum ≤ 1) | Money effect (§5 lines) |
|---|---|---|
| K11 Yield | `production_execution` .40, `quality_spc` .35, `ai_vision_quality` .25 | materials cost (÷ yield) → K3 |
| K8 On-time delivery | `mrp_planning` .40, `inventory_tracking` .30, `transport_management` .30 | customer attractiveness (Place) |
| K17 Forecast accuracy (via q) | `demand_forecasting` .60, `sales_pipeline` .25, `reporting_olap` .15 | plan → stock-outs or overstock |
| K15 AP match | `ap_three_way_match` .60, `supplier_collaboration` .20, `ai_invoice_matching` .20 | Firm infrastructure cost −$0.05M per 10 points; supplier attractiveness |
| Supplier visibility | `supplier_collaboration` .70, `demand_forecasting` .30 | supplier allocation (K14) |
| K7 NPS / service | `service_case_mgmt` .40, `customer_360` .35, `customer_portal` .25 | customer attractiveness (Promotion); K6 churn |
| Order ease | `customer_portal` .60, `edi_customer` .40 | customer attractiveness (Price) |
| K18 Uptime | `it_monitoring` .50, `platform_redundancy` .50 | plant capacity × uptime |
| K12 Inventory accuracy | `inventory_tracking` .60, `master_data_mgmt` .25, `mrp_planning` .15 | Inbound cost −$0.02M per point; K8 |
| K16 Days to close | `gl_consolidation` .55, `data_integration` .20, `reporting_olap` .25 | Firm infrastructure cost −$0.015M per day saved |
| K10 Warranty cycle | `service_case_mgmt` .60, `customer_portal` .20, `customer_360` .20 | Service cost −$0.01M per day saved |
| K6 Churn | `ai_churn_prediction` .40, `customer_360` .30, NPS gap closed .30 | lost accounts reduce next round's attractiveness |
| K20 Turnover | `learning_mgmt` .40, `hr_core` .30, unit fit average .30 | HR cost: replacing a leaver $0.008M |
| K21 Time to hire | `recruiting` .70, `hr_core` .30 | vacancies slow capacity (§8.6) |

The weights for yield, on-time, forecast, AP match, visibility, service, order ease and uptime
are the ones in `market_model.py`; the rest are new here and are first exercised in P2.

### 8.3 Legacy drift (status-quo decay)

Per round, while a KPI's gap stays open, its base worsens by: on-time −1.2 points,
uptime −0.4, service −1.2, yield −0.3 (as in the paper model); days to close +0.3 days;
inventory accuracy −0.5 points. Replacing the legacy system for that area stops its drift.

### 8.4 Delivery risk (no randomness)

Risk is not a dice roll (S6). An option's lead time slips by one round when **both** its
risk is H (or M with a Build) **and** the team lacks the required skills at go-live (too
few developers or no hired integration specialist). The "why" names the missing skill.

### 8.5 Adoption (Bass, S19)

For each unit and system: `A(t+1) = A(t) + fit × (p + q × A(t)) × (1 − A(t))`, starting
from 0 at go-live. Promotion decisions set `p` and `q`:

| Rollout approach | p | q | Adoption after 2 / 4 / 6 rounds (fit shown) |
|---|---|---|---|
| No training, announcement only | .03 | .30 | 3% / 7% / 12% (fit .5) |
| Basic training | .08 | .35 | 13% / 30% / 50% (fit .75) |
| Role-based training + champions | .15 | .55 | 31% / 70% / 93% (fit .9) |

(Computed 2026-12-08 with the formula above.) Adoption is the share of the unit's pool
(§3.1) that uses the system. It is the **demand** side of S19 for internal units.

### 8.6 Capacity: the supply side for internal units (S29)

Usable capacity = `min(access, skills, support, throughput)` per unit and system.
**Usable-capacity ratio** in §8.2 = `min(1, usable capacity ÷ adopting users)`.

| Part | How it is provisioned | Authored volume |
|---|---|---|
| Access | licences bought, per unit | each option's opex is per 100 users; licences are bought in blocks of 10 |
| Skills | users trained (HR's K19) | role-based training $0.6k per user; basic $0.2k |
| Support | help-desk and key-user hours | 1.0 hour per adopting user per round for two rounds after go-live, then 0.3; 1 IT staff ≈ 400 hours |
| Throughput | platform sizing | transactions per round: AP invoices 4,200; purchase orders 1,500; goods receipts 1,800; work orders 2,600; sales orders 900; service cases 650; journal entries 9,000 (all grow with volume) |

**The mismatch (S19), unit by unit:**
- **Adopting users > usable capacity** (positive disappointment): the ratio < 1 cuts `E`;
  the "why" names the bottleneck (for example "skills: 40 of 90 trained").
- **Usable capacity > adopting users** (wasted investment): idle licences and unused
  training appear as a waste line in the operations report, and in K4.

---

## 9. Data entities and unlocks (T5; S11, S12)

### 9.1 Master data with hidden quality

Quality is **hidden until audited** (the Data hub shows only symptoms). An audit costs
$0.03M per entity and takes one round.

| Entity | Owner unit | Hidden starting error | Symptom students see before an audit |
|---|---|---|---|
| Vendor master | Procurement | 14% duplicate or stale vendors | AP mismatches; double payments |
| Material / item master | Inbound logistics | 9% inconsistent units of measure | stock counts disagree with the system |
| Bill of materials | Operations | 8% inaccurate | material shortages mid-run |
| Customer master | Sales & marketing | 11% duplicate accounts | two reps calling the same buyer |
| Production records | Operations | 15% gaps (shift-end typing) | quality reports that cannot trace a defect |
| Employee records | Human resources | 7% errors | training records wrong |

Cleansing removes 40% of the remaining errors per round while funded ($0.04M per entity).
Without a governance rule (owner + quality rule + `master_data_mgmt`), errors regrow by
0.5 points per round.

### 9.2 Data-quality factor

`DQ factor = 1 − 2 × error rate` of the entity a capability depends on (floor 0.3). Vendor
master at 14% gives 0.72; cleaned to 3% gives 0.94. K23 is the mean DQ factor across the
six entities.

### 9.3 Unlocks (T5)

| Unlock | Condition | Adds | Risk if forced early |
|---|---|---|---|
| BI and OLAP | `data_store` live and `data_integration` ≥ .5 | `reporting_olap` | — (not purchasable before) |
| Forecasting ML | `reporting_olap` live, item and customer master error ≤ 5%, K17 ≥ 85% | `demand_forecasting` .9 | — |
| Invoice-matching ML | ERP AP live; **vendor master error ≤ 5% is advised, not required** | `ai_invoice_matching` | with vendor error > 5%, ML **amplifies** bad matches: K15 falls by twice the error rate (AI-risk event, S12) |
| Vision quality | MES live, production records error ≤ 5% | `ai_vision_quality` | — |
| Churn prediction | CRM live, customer master error ≤ 5% | `ai_churn_prediction` | — |
| Vendor-managed inventory | SCM live, EDI live, supplier visibility ≥ .8 | supplier attractiveness +.1 | — |

The invoice-matching row is the one deliberate trap: it is available early so that a team
that skipped the vendor audit can learn the chapter 11 lesson by experience.

---

## 10. Budget and staff

| Item | Value | Note |
|---|---|---|
| Transformation budget | $1.5M per round | capex, opex, training, audits, hires |
| Reinvestment | P1-O3 | how improved profit raises later budgets is open |
| Full competent estate | about $12.4M over 10 rounds (the §11 competent path: options' capex + opex from go-live, audits, cleansing, training, two developers and an integration specialist) | fits a $15M budget with about $2.5M for mistakes; buying everything at once does not fit any single round |
| Hireable staff (agents, spec 09 §3.7) | developer $0.03M/round, data engineer $0.035M, integration specialist $0.035M, trainer $0.02M | profiles and pseudo-rules are P5 content |

---

## 11. Playthrough (paper)

**Competent path** (matches the paper model's `competent` archetype):
1. R1 Discover: audit vendor and item masters (finds 14% and 9%); interview Procurement and
   Operations.
2. R2 Architect: hybrid platform; hires an integration specialist.
3. R3 Platforms → R4 ERP: hybrid ERP; vendor cleansing funded; role-based training planned.
4. R4–R5: stock-outs appear (demand 185 vs sold 164 MWh): the "why" points at
   forecast accuracy 80% and no forecasting capability.
5. R5 SCM + EDI: suppliers now see demand; supplier attractiveness rises.
6. R6 Data foundation: warehouse, integration, MDM with owners.
7. R7 Roll out: training completion 85%; ERP adoption 70% in Procurement.
8. R8 OLAP; R9 forecasting ML and invoice ML on clean data.
9. R10: revenue $26.5M per round, cumulative $203M; supplier fill 100%.

**Negligent path:**
1. Buys a custom ERP in R5 with no developers: lead time slips (skills missing, §8.4).
2. No audits; turns on invoice-matching ML in R9: AP match **falls** (AI-risk event).
3. No supplier collaboration: in R8 it ordered 146 MWh and received 127.
4. R10: revenue $10.0M per round, cumulative $121M; the "why" for every fall names a
   decision not taken.

---

## 12. Definition of done for P1

| # | Criterion | Evidence |
|---|---|---|
| P1-D1 | Every KPI K1–K23 has a home unit, one BSC perspective and a weight; weights sum to 1 per perspective | §3.2 |
| P1-D2 | Every KPI traces to at least one decision (option, rollout, audit, hire) through §8.2 or §4 | §8.2, §9 |
| P1-D3 | Calibration targets met at N = 6 and N = 10; checks fail on planted defects | §4.4; `market_model.py` |
| P1-D4 | Build, buy and hybrid each have a situation where they win | §7 design intent |
| P1-D5 | Every number is deterministic and authored; nothing random | §8.4; model has no random calls |
| P1-D6 | Independent review recorded | review file in `design/10-battery-case/` |

---

## 13. Pre-flight register (for P2/P3)

| # | Assumption [A] | Confirmation step |
|---|---|---|
| 1 | The casepack schema can gain sections for units, KPIs (T6), market and supply parameters without breaking the Riverside pack or the validator | P2 contract against `backend/app/casepack/models.py` and the validator |
| 2 | The existing `capabilities.yaml` / `catalog.yaml` shapes can carry capability levels per option, or need a new field | P3 contract review |
| 3 | `_preference_alignments` generalises to the §8.1 unit needs | spec 09 pre-flight row 1 |
| 4 | Unit KPIs roll into the BSC through `rollup.py` with the T6 weights | spec 09 pre-flight row 4 |
| 5 | Market and supplier shares need all teams' state at round lock | spec 09 pre-flight row 7 |
| 6 | Nothing in this content requires engine branching on case identity (`GOVERNANCE.md` §4.6) | P2 review: every constant here must be pack content, not code |

**Scoring factors touched (`SPEC_PROTOCOL.md` §9):** Technology (capabilities, uptime),
Organisation (adoption, training, fit), Management (governance, data ownership), plus the
new unit KPIs and market chain, which are additions to `design/02-traceability-matrix.md`
that P2 must record. **Instance scoping:** no tables here; P2 states it. **Business
language:** KPI and unit names above are student-facing and are plain business terms.

---

## 14. Open items for the user (P1-O#)

| # | Question | Proposed default |
|---|---|---|
| P1-O1 | Firm name | "Quellis Energy Systems" (fictional; to be checked against real companies before use) |
| P1-O2 | One customer market, or two (energy storage vs light EVs)? | One market. Two would add marketing decisions the course is not about |
| P1-O3 | How later budgets respond to performance | Budget(t) = $1.5M + 25% of operating-profit improvement over round 1 (computed from §5, so never a flat savings rate) |
| P1-O4 | Should students control price? | No. Price follows the market (−1.5% per round); IS decisions move cost and attractiveness |
| P1-O5 | Strategy choice in round 1 (cost leader vs service leader) | Keep the existing strategy weighting: it shifts BSC perspective weights, not the market |
