# 10 — P1 Case and content design: the battery maker (v2)

**Status:** DRAFT v2 for user agreement and independent re-review (2026-12-08). Phase **P1**
of `design/09-transformation-sim-spec.md`. Paper only: no engine, schema or UI change.
Authored under `SPEC_PROTOCOL.md`; `[V]` verified / `[A]` assumption tags apply to claims
about existing code. Every number is **AUTHORED** calibration content unless tagged
otherwise; P8 may move any of them, never silently.

**v2 answers the independent review** (`design/10-battery-case/REVIEW-2026-12-08.md`,
verdict *fail*). §15 maps every finding to its fix. The main change: the companion model
`design/10-battery-case/market_model.py` no longer takes any team's capability curves as
given. Each archetype is a **decision script** run through the rules in this document, and
the model rejects any script that breaks a rule (budget, unlock gate).

Run: `python3 -I design/10-battery-case/market_model.py` (exit 1 on any failed check;
`-v` for round-by-round detail).

---

## 0. What P1 must deliver (spec 09 §7)

> Scenario, roles, segments × 4P ideals, catalog with build/buy/hybrid options, entities
> with quality, KPIs and their rule chains, as authored case content.
> Verify: independent spec review; every KPI traces to decisions on paper.

Implements settled decisions S2, S3, S5, S6, S8, S12, S19, S21–S30 of spec 09. Choices
this document had to make are listed as **P1-O#** in §14.

---

## 1. Spec basis

Read for this draft:

- `design/09-transformation-sim-spec.md` in full [V]
- `backend/packs/riverside_grocery/` file list; heads of `catalog.yaml`, `stakeholders.yaml`,
  `entities.yaml` (row shape `key` + `provenance: {source, note}`; lead-time band 0/1/2
  described in the `catalog.yaml` header comment) [V]
- `GOVERNANCE.md` §4.6, §6.3; `SPEC_PROTOCOL.md` §1, §2, §9–§11 [V]
- `design/02-traceability-matrix.md` header and section A [V]
- `backend/app/models/platform.py:64`, `backend/app/api/platform.py:49` (`max_teams`
  default 8, `gt=0` only) [V]
- The independent review, including its reading of `backend/app/engine/rollup.py`
  (`balanced_scorecard()` returns four perspectives per capability; `firm_score()` is a
  separate strategy-weighted sum) — **not re-read by the author**, so used as [A] in §3.2
  and pre-flight row 4.

Extraction sufficiency: **sufficient for content design**; mapping onto the casepack schema
and engine is deferred to pre-flight rows 1–7 (§13).

**Gate tier (`GOVERNANCE.md` §6.3): Heavy** — this content parameterises scoring.

---

## 2. The firm

**Working name: Quellis Energy Systems** (fictional; P1-O1).

| Fact | Value |
|---|---|
| Business | lithium-ion **cells and packs** for energy storage and light electric vehicles |
| Position | #3–#4; two larger non-player leaders hold most of the market (S28) |
| Revenue | about **$15M per round**, $60M a year (S28) |
| Sites | 2 cell plants, 1 pack-assembly plant, head office |
| People | 614 |
| Operating margin | 5.2% at start |

**Legacy estate at round 1:** a 12-year-old customised on-premises accounting/ERP package
(support ending; 12-day close); paper travellers and spreadsheets in production; batch stock
updates; orders to suppliers by email and PDF; sales in reps' spreadsheets and a shared
service inbox; HR in spreadsheets; one server room with no monitoring or disaster recovery;
no warehouse; nobody owns master data.

**Doing nothing is not neutral.** Legacy systems decay each round (§8.3) and the two leaders
improve 1.5% per round (§4.1).

---

## 3. Value-chain units (S21)

### 3.1 Units, people and running cost (T3, part 1)

"System users" is each unit's **adoption pool** (S19).

| Unit | Headcount | System users (pool) | Running cost $M/round | Work |
|---|---|---|---|---|
| Inbound logistics | 36 | 30 | 0.32 | receive, store and issue materials |
| Operations | 410 | 90 | — (conversion, §5) | cells, packs, quality |
| Outbound logistics | 28 | 22 | 0.36 (incl. freight) | pick, ship, track |
| Sales & marketing | 32 | 30 | 0.72 | accounts, quotes, campaigns |
| Service | 26 | 24 | 0.41 (incl. warranty) | claims, field service, support |
| Firm infrastructure | 40 | 35 | 0.54 | finance, AP, management |
| Human resources | 12 | 12 | 0.15 | hiring, records, training |
| Technology | 16 | 16 | 0.37 | IT operations and projects |
| Procurement | 14 | 14 | 0.15 | suppliers, purchase orders |
| **Total** | **614** | **273** | **3.02** | |

### 3.2 Unit KPIs and the Balanced Scorecard map (T6; S30)

One home unit and one BSC perspective per KPI; weights sum to 1.0 per perspective. Type:
**OEU** (cost, time or errors removed), **DMU** (better decisions), `—` outcome.
"Rule" points to the formula.

| # | KPI | Home unit | Start | Best | Perspective (weight) | Type | Rule |
|---|---|---|---|---|---|---|---|
| K1 | Revenue ($M/round) | Sales & marketing | 15.0 | — | Financial (.35) | — | §4.6 |
| K2 | Operating margin | Firm infrastructure | 5.2% | — | Financial (.25) | — | §5 |
| K3 | Cost per good kWh (materials + conversion) | Operations | $74.7 | — | Financial (.20) | OEU | §5 |
| K4 | Net transformation value ($M, cumulative) | Firm infrastructure | 0 | — | Financial (.20) | — | §5 |
| K5 | Customer adoption share | Sales & marketing | 1/(3N) | — | Customer (.20) | — | §4.1 |
| K6 | Customer churn (accounts lost/round) | Sales & marketing | 6% | 2% | Customer (.15) | DMU | §8.2 |
| K7 | Net Promoter Score | Service | +12 | +48 | Customer (.25) | — | §8.2 |
| K8 | On-time delivery | Outbound logistics | 82% | 98% | Customer (.20) | OEU | §8.2 |
| K9 | Order fill rate (sold ÷ demand) | Outbound logistics | 100% | 100% | Customer (.20) | DMU | §4.6 |
| K10 | Warranty claim cycle (days) | Service | 21 | 5 | Internal (.10) | OEU | §8.2 |
| K11 | Production yield | Operations | 88% | 96% | Internal (.15) | OEU | §8.2 |
| K12 | Inventory record accuracy | Inbound logistics | 85% | 99% | Internal (.10) | OEU | §8.2 |
| K13 | Receiving error rate | Inbound logistics | 6% | 1% | Internal (.05) | OEU | §8.2 |
| K14 | Supply fill rate (received ÷ ordered) | Procurement | 100% | 100% | Internal (.10) | — | §4.5 |
| K15 | AP three-way match rate | Procurement | 70% | 97% | Internal (.10) | OEU | §8.2 |
| K16 | Days to close | Firm infrastructure | 12 | 4 | Internal (.10) | OEU | §8.2 |
| K17 | Forecast accuracy | Firm infrastructure | ≈99% in R1–R3, then falls with the seasons | 100% | Internal (.15) | DMU | §4.3 |
| K18 | Critical system uptime | Technology | 93% | 99.5% | Internal (.15) | OEU | §8.2 |
| K19 | Training coverage (trained users ÷ all 273) | Human resources | 0% | 100% | L&G (.30) | — | §8.6 |
| K20 | Staff turnover (/round) | Human resources | 4.5% | 2.0% | L&G (.25) | — | §8.2 |
| K21 | Time to hire (days) | Human resources | 60 | 30 | L&G (.10) | OEU | §8.2 |
| K22 | Projects on time (on-time go-lives ÷ 8 needs) | Technology | 0 | 1.0 | L&G (.15) | — | §8.4 |
| K23 | Data quality index (information capital) | Technology | 0.72 (hidden) | 1.0 | L&G (.20) | DMU | §9.2 |

- **Denominators use the full scope** (review S7): K19 divides by all 273 system users, K22
  by all 8 needs in §7, and K4 is an absolute amount, so buying one cheap system cannot max
  a ratio.
- K3 includes conversion and downtime, so it carries information yield alone does not
  (review N3): start = (8.52 + 2.40 + 4.0 × 0.07) ÷ 150 MWh = $74.7 per kWh.
- **How the four perspectives combine** into one headline score is **new work**: the
  existing `balanced_scorecard()` computes perspectives per capability from
  technology/organisation/management sub-scores, and `firm_score()` is a separate sum [A,
  from the review; confirm in pre-flight row 4]. The T6 map above replaces those
  per-capability perspective formulas for this case.

---

## 4. The round: evaluation order and the market chain

### 4.0 Evaluation order (review S14)

Every round is evaluated in this order. A link to an earlier step is **same-round**; a link
to a value from the previous round is **lagged** and named so.

1. **Decisions**: budget added, capex instalments paid, new purchases placed (rejected if
   over budget or an unlock gate is not met), hires, audits, cleansing and governance.
2. **Data quality** updated (§9).
3. **Effective use** `E` per capability (§8.2), from go-lives, adoption, capacity and DQ.
4. **KPIs** in this order: K12, K13, K11, K8 (uses K12, same round), forecast quality *q*,
   K15, supplier visibility, service, order ease, K18, K16, K10, K6 (uses service, same
   round), K20, K21. Then the AI-risk adjustment to K15 (§9.3), NPS and K23.
5. **Customer attractiveness** per team (uses **last round's** fill rate K9: lagged).
6. **Demand** per team: needs every team's attractiveness (section-wide), times the
   retention factor from **last round's** churn (lagged).
7. **Forecast, plan, order** per team.
8. **Supplier allocation**, supplier by supplier (section-wide), using **last round's**
   order for committed capacity (lagged).
9. **Production, sales, stock, P&L**, then this round's K9, K14, K17, K3, K2 are recorded.

No same-round link points backwards, so nothing is circular.

### 4.1 Customers: the shared market

| Constant | Value |
|---|---|
| Unit of sale | MWh |
| Price | $0.100M per MWh in R1, −1.5% per round; not a student decision |
| Seasonality | R1 = Q2; factors 1.00, 1.03, 1.07, 0.90, repeating |
| Market volume | `N × 150 × 3 × 1.025^(t−1) × season(t)` MWh |
| Incumbents | weighted as **2 slots per team** (teams hold 1/3 at the start, for any N) |
| Incumbent attractiveness | `A0 × 1.015^(t−1)`, where **A0 = a team's round-1 attractiveness** (identical for all teams) |
| Share sensitivity *k* | 1.6 |

**Customer attractiveness** `A = .30 × quality + .30 × place + .15 × order ease + .25 × service`:

| P | Term | Normalisation |
|---|---|---|
| Product | quality | `(K11 − 0.80) ÷ 0.18` |
| Place | place | `K8 × K9(previous round)` |
| Price | order ease | gap-closure index 0.40 → 0.90 (§8.2) |
| Promotion | service | gap-closure index 0.45 → 0.90 (§8.2) |

**Adoption share** (K5) `= A_i^k ÷ (Σ_j A_j^k + 2N × A_inc^k)`.
**Demand** `= share × market × (1 + 6% − K6(previous round))`: a team that loses fewer
accounts than the 6% baseline keeps that much more demand.

### 4.2 Why demand can outrun a strong team

As a team's attractiveness rises its demand jumps, and a forecast that leans on last round
under-plans. That is the "positive disappointment" of S19 at the customer level (§4.7).

### 4.3 Forecast and plan (where DMU turns into money)

- `forecast = q × demand + (1 − q) × demand(previous round)`
- **K17** `= 1 − |forecast − demand| ÷ demand` (on the forecast, before stock is netted;
  review S1)
- `plan = max(0, forecast − stock on hand)`; `order = plan ÷ K11`

*q* is forecast quality, a KPI index from 0.20 (spreadsheets) to 0.90 (§8.2). With
seasonality, the naive method misses every quarter turn, so K17 separates teams that have
forecasting tools from those that do not. **K17 does not separate the median from the
negligent team** (both forecast naively); the checks assert only that competent beats both.

### 4.4 Production

`production = min(received × K11, 230 × 1.025^(t−1) × K18)` MWh. The plant limit binds for
the competent team in R10 (283 MWh), so uptime caps a growing firm (review S3).

### 4.5 Suppliers: three named suppliers, each with its own capacity (S25; review S13)

Cathode material is the binding input. **Base capacity** = `N × 172` MWh per round, flat
(suppliers do not expand on spec). Each supplier also **commits dedicated capacity** to a team
it can see: `0.35 × visibility(this round) × that team's order(previous round) × supplier's share`.

| Supplier (fictional) | Share of base | Weights: visibility / payment reliability / order stability |
|---|---|---|
| Northfield Cathode | 40% | .60 / .20 / .20 |
| Baylin Materials | 35% | .20 / .60 / .20 |
| Corrow Chemicals | 25% | .20 / .20 / .60 |

Supplier attractiveness `B = w_v × visibility + w_p × (K15 − 0.6) ÷ 0.4 + w_s × q`. Each
supplier allocates its base capacity ∝ `B^2`, adds commitments, caps each team at what it
ordered from that supplier (order × share), and passes unclaimed material to teams still
short in proportion to their shortfall. **K14** = received ÷ ordered.

### 4.6 Sales

`sold = min(demand, production + stock)`; K9 = sold ÷ demand; revenue K1 = sold × price;
leftover stock is carried (§5).

### 4.7 Calibration result (model v2, verbatim, run 2026-12-08)

```
=== N=6 mixed ===
competent  cumulative revenue $ 185.3M  R1 $15.00M  R10 $24.70M  gross margin 30.8%  operating profit $ 29.7M  transformation spend $13.54M
median     cumulative revenue $ 130.3M  R1 $15.00M  R10 $13.13M  gross margin 22.8%  operating profit $  0.1M  transformation spend $ 6.55M
negligent  cumulative revenue $ 118.8M  R1 $15.00M  R10 $ 8.83M  gross margin 19.2%  operating profit $ -8.1M  transformation spend $ 3.24M

=== N=10 mixed ===
competent  cumulative revenue $ 185.7M  R1 $15.00M  R10 $24.70M  gross margin 30.8%  operating profit $ 29.9M  transformation spend $13.54M
median     cumulative revenue $ 131.1M  R1 $15.00M  R10 $13.26M  gross margin 22.9%  operating profit $  0.5M  transformation spend $ 6.55M
negligent  cumulative revenue $ 119.8M  R1 $15.00M  R10 $ 8.93M  gross margin 19.4%  operating profit $ -7.7M  transformation spend $ 3.24M

=== N=10 all competent === each $160.9M
=== N=10 all median    === each $135.5M
```

**Checks (all 20 pass; each shown to fail on a planted defect where one is named):**

| Check | Planted defect that makes it fail |
|---|---|
| Revenue bands N=6: competent 175–225, median 130–170, negligent 85–125 | legacy drift removed |
| S27 scaling: competent at N=6 vs N=10 within 2% | supplier base fixed at 6 slots; incumbents fixed at 12 slots |
| All-competent section: each team ≥ $130M | supplier base fixed at 6 slots |
| Competent > median > negligent, rounds 6–10 mean, on K11, K8, K15, NPS, K23, K18, K16, K6, K13, operating margin; competent > both on K17 | perfect forecasting for all (K17 ties) |
| Negligent revenue falls ≥ 15% R1 → R10 | — (direct assertion; replaces the thin-margin band check, review N2) |
| Supplier squeeze: negligent receives less than it orders in some round R6–R10 | — |
| Positive disappointment: competent loses ≥ 5% of demand R4–R7 to under-planning (8.0%) | perfect forecasting for all (1.5%) |
| Planning matters: perfect forecasting lifts competent revenue ≥ 3% (5.5%) | perfect forecasting for all (0.0%) |
| AI-risk event: negligent K15 in R10 (0.621) below R8 (0.700) | AI-risk term removed (0.706) |
| Budget enforced: an overspending script is rejected | budget check removed |

**Honest notes on the result:**
- **The median team sits at the bottom edge of its band** ($130.3M at N=6, band 130–170). A
  median script one notch weaker falls out. Whether the median band should be lower is
  P1-O6.
- **All-competent sections earn less** ($160.9M each) than a competent team among weaker
  rivals ($185M), because they split the share taken from incumbents. Absolute revenue bands
  therefore hold for a **mixed** section only (review S2; P1-O6).
- **Over ten rounds** the competent firm makes $29.7M operating profit, the median firm
  breaks even ($0.1M) and the negligent firm loses $8.1M. Intended: a #3–#4 maker that does
  not modernise falls behind.

---

## 5. P&L per round (T3, part 2)

| Line | Round 1 | Rule |
|---|---|---|
| Revenue K1 | 15.00 | sold × price |
| Materials | (8.52) | sold × material cost ÷ K11; material cost $0.050M per MWh in R1, **−1.5% per round** (review S5) |
| Conversion | (2.68) | $2.40M fixed + $4.0M × (1 − K18) downtime cost (review S3) |
| **Gross margin** | **3.80 (25.3%)** | revenue − materials − conversion (one definition; review N8) |
| Unit running costs | (3.02) | §3.1, less the KPI savings below |
| Carrying cost | 0.00 | stock × material cost × 3% |
| **Operating profit** | **0.78 (5.2%)** | K2 |

(v2 adds downtime cost to conversion, so unit running costs were re-based from 3.30 to 3.02
to keep the 5.2% starting margin.)

**Savings come from a unit's own cost line moving with its KPI** (never a flat rate):

| KPI | Cost line | Rule |
|---|---|---|
| K15 AP match | Firm infrastructure | −$0.005M per point above 70% |
| K16 Days to close | Firm infrastructure | −$0.015M per day below 12 |
| K12 Inventory accuracy | Inbound logistics | −$0.02M per point above 85% |
| K10 Warranty cycle | Service | −$0.01M per day below 21 |
| K20 Turnover | Human resources | −$0.008M per leaver avoided (614 staff × turnover drop) |
| K11 Yield, K18 Uptime | Materials, conversion | through the formulas above |

**K4 net transformation value** = Σ rounds (operating profit(t) − operating profit(R1)) −
Σ transformation spend. Absolute, so small scope cannot inflate it.

---

## 6. Capabilities (T1, part 1)

Keys are **NEW**. Each catalog option provides capabilities at a level from 0 to 1.

`gl_consolidation`, `budgeting_planning`, `ap_three_way_match`, `mrp_planning`,
`inventory_tracking`, `production_execution`, `quality_spc`, `demand_forecasting`,
`supplier_collaboration`, `edi_customer`, `transport_management`, `customer_360`,
`sales_pipeline`, `service_case_mgmt`, `customer_portal`, `hr_core`, `recruiting`,
`learning_mgmt`, `data_integration`, `data_store`, `master_data_mgmt`, `reporting_olap`,
`it_monitoring`, `platform_redundancy`, `ai_vision_quality`, `ai_invoice_matching`,
`ai_churn_prediction`. (Units served are listed per option in §7.)

---

## 7. Catalog: build, buy or hybrid (T1, part 2; S9, S10)

Costs in $M. **Capex is paid in equal instalments over the lead rounds**, starting in the
decision round; a phased cut-over adds 10% (review B2). **Opex** is per round from go-live,
at full licences; licensing a share of the pool pays that share. **Lead** extends the
existing 0–2 band (`catalog.yaml` header [V]) to 4 for this case: an ERP built from scratch
is a multi-quarter project (review N5). **Fit** is the Product score in unit fit (§8.1).
**Risk** drives slips (§8.4). Units served = the pools whose adoption counts.

| Need | Option (key) | Type | Capex | Opex | Lead | Fit | Risk | Units | Capabilities (level) |
|---|---|---|---|---|---|---|---|---|---|
| 1 Platform | Public cloud IaaS: AWS / Azure / Alibaba Cloud / Tencent Cloud (`cloud`) | Buy | .30 | .10 | 1 | — | L | Technology | `it_monitoring` .7, `platform_redundancy` .8 |
| | On-prem refresh (`onprem`) | Build | .90 | .04 | 2 | — | M | Technology | `it_monitoring` .5, `platform_redundancy` .4 |
| | Hybrid: plant systems on-prem, enterprise apps in cloud (`hybrid_plat`) | Hybrid | .60 | .07 | 2 | — | M | Technology | `it_monitoring` .8, `platform_redundancy` .9 |
| 2 ERP | SAP S/4HANA Cloud (`sap`) | Buy | 1.80 | .12 | 2 | .75 | M | Firm infra, Procurement, Inbound, Operations | GL .9, AP .8, MRP .8, inventory .6, budgeting .7 |
| | Oracle NetSuite (`netsuite`) | Buy | 1.20 | .10 | 2 | .70 | L | same | GL .8, AP .7, MRP .6, inventory .6, budgeting .7 |
| | Kingdee Cloud (`kingdee`) | Buy | .90 | .08 | 2 | .68 | L | same | GL .8, AP .7, MRP .6, inventory .5, budgeting .6 |
| | Custom ERP (`custom_erp`) | Build | 2.60 | .06 | 4 | .95 | H | same | GL .75, AP .75, MRP .8, inventory .7, budgeting .7 |
| | Buy core + build cell-chemistry MRP and AP rules (`hybrid_erp`) | Hybrid | 2.10 | .13 | 2 | .88 | M | same | GL .9, AP .9, MRP .9, inventory .6, budgeting .7 |
| 3 MES | Siemens Opcenter (`siemens_mes`) | Buy | .90 | .06 | 2 | .72 | M | Operations | `production_execution` .8, `quality_spc` .8 |
| | Buy MES + build line integrations (`hybrid_mes`) | Hybrid | 1.10 | .06 | 2 | .85 | M | Operations | `production_execution` .9, `quality_spc` .8 |
| | Custom MES | Build | 1.20 | .03 | 3 | .92 | H | Operations | `production_execution` .8, `quality_spc` .6 |
| 4 Supply chain | Kinaxis / SAP IBP / Oracle SCM Cloud (`scm_suite`) | Buy | .70 | .07 | 2 | .72 | M | Procurement, Inbound, Outbound | `supplier_collaboration` .7, `transport_management` .7, `demand_forecasting` .4 |
| | Supplier extranet (`extranet`) | Build | .40 | .02 | 2 | .90 | M | Procurement, Inbound | `supplier_collaboration` .6 |
| | EDI service (`edi`) | Buy | .15 | .02 | 1 | — | L | Sales, Outbound, Procurement | `edi_customer` .8, `supplier_collaboration` .2 |
| 5 CRM | Salesforce (`salesforce`) | Buy | .40 | .06 | 1 | .78 | L | Sales, Service | 360 .9, pipeline .9, cases .8, portal .7 |
| | Microsoft Dynamics 365 | Buy | .35 | .05 | 1 | .75 | L | Sales, Service | 360 .8, pipeline .8, cases .8, portal .6 |
| | HubSpot (`hubspot`) | Buy | .15 | .03 | 1 | .65 | L | Sales, Service | 360 .7, pipeline .8, cases .4, portal .4 |
| | Custom CRM | Build | .70 | .02 | 3 | .90 | H | Sales, Service | all four .7 |
| 6 HR | Workday (`workday`) | Buy | .35 | .04 | 2 | .80 | L | HR | `hr_core` .9, `recruiting` .8, `learning_mgmt` .8 |
| | SAP SuccessFactors | Buy | .30 | .04 | 2 | .78 | L | HR | `hr_core` .9, `recruiting` .7, `learning_mgmt` .8 |
| | LMS subscription only | Hybrid | .05 | .01 | 1 | .60 | L | HR | `learning_mgmt` .6 |
| 7 Data | Cloud warehouse: Snowflake / BigQuery / Azure Synapse (`warehouse`) | Buy | .25 | .05 | 1 | — | L | Technology | `data_store` .8; **enables BI/OLAP** |
| | Data lake on cloud storage (`lake`) | Build | .20 | .03 | 2 | — | M | Technology | `data_store` .6; **enables ML but not BI/OLAP** |
| | Integration platform: Informatica / Fivetran (`integration`) | Buy | .20 | .04 | 1 | — | L | Technology | `data_integration` .8 |
| | Master data management (`mdm`) | Buy | .25 | .03 | 2 | — | M | Technology | `master_data_mgmt` .8 |
| | BI and OLAP: Power BI / Tableau (`bi_olap`) | Buy | .10 | .03 | 1 | — | L | Firm infra, Sales | `reporting_olap` .8 (gated, §9.3) |
| 8 AI | Forecasting ML: Azure ML / SageMaker / Alibaba PAI (`ml_forecast`) | Buy | .30 | .04 | 1 | — | M | Firm infra, Sales | `demand_forecasting` .9 (gated) |
| | Vision inspection (`ai_vision`) | Buy | .50 | .04 | 2 | — | M | Operations | `ai_vision_quality` .9 (gated) |
| | Invoice-matching ML (`ai_invoice`) | Buy | .15 | .02 | 1 | — | M | Procurement | `ai_invoice_matching` .9 (gated) |
| | Churn prediction (`ai_churn`) | Build | .20 | .01 | 1 | — | M | Sales | `ai_churn_prediction` .8 (gated) |

Rows with a key are in the model. The five without one (Dynamics, custom MES, custom CRM,
SuccessFactors, LMS only) are catalog choices the archetype scripts do not use.

**Where each type wins (D3; review N6):** Buy wins on standard processes and speed (CRM,
HR, data platform). Hybrid wins where the core is standard but Quellis is not (ERP with
cell-chemistry MRP, MES with line integration); the competent script uses both. Build wins
on the cheap, high-fit supplier extranet, and the **data lake wins an AI-first path**: it
is cheaper and satisfies the ML gates but cannot feed BI/OLAP. The custom ERP is the trap:
four rounds, high risk, slips without skills (the negligent script).

---

## 8. Unit fit, effect rules, adoption and capacity (T2, T4)

### 8.1 Unit fit: each unit's 4P ideal (T2)

**Fit is used once** (in adoption, §8.5), never again in `E` (review S9). For a unit and an
option: `fit = w_Product × catalog fit + w_Price × cut-over score + w_Place × placement score
+ w_Promotion × rollout score`. For an option serving several units, fit is the pool-weighted
mean. Infrastructure, data and AI rows have no catalog fit; their Product score is 0.80.

| Unit | Product needs (what the option must do) | Weights P / Price / Place / Promotion |
|---|---|---|
| Inbound logistics | `inventory_tracking`, `supplier_collaboration` | .35 / .20 / .30 / .15 |
| Operations | `production_execution`, `quality_spc` | .35 / .25 / .25 / .15 |
| Outbound logistics | `transport_management`, `inventory_tracking` | .35 / .20 / .30 / .15 |
| Sales & marketing | `customer_360`, `sales_pipeline` | .40 / .20 / .15 / .25 |
| Service | `service_case_mgmt`, `customer_360` | .40 / .20 / .20 / .20 |
| Firm infrastructure | `gl_consolidation`, `budgeting_planning`, `demand_forecasting`, `reporting_olap` | .45 / .15 / .15 / .25 |
| Human resources | `hr_core`, `learning_mgmt` | .40 / .25 / .15 / .20 |
| Technology | `it_monitoring`, `platform_redundancy`, `data_integration` | .40 / .15 / .30 / .15 |
| Procurement | `ap_three_way_match`, `supplier_collaboration` | .40 / .20 / .15 / .25 |

| P | Score | Values |
|---|---|---|
| Price (effort and disruption) | cut-over | big bang .45; phased .90 (+10% capex) |
| Place (where it runs) | platform in place | Operations: legacy .5, cloud .5, on-prem 1.0, hybrid .95 (the line must run if the internet fails). Others: legacy .5, cloud 1.0, on-prem .75, hybrid .95 |
| Promotion (how it is introduced) | rollout | none .20; basic training .60; role-based training + champions .95 |

### 8.2 Effect rules (T4)

**Effective use** of a capability: `E = level × adoption × usable-capacity ratio × DQ factor`.
When two live options provide the same capability, E is the larger of the two, except
`supplier_collaboration`, where options add up (capped at 1): an extranet plus EDI together
give suppliers more visibility.

**Gap closure:** `KPI = base(t) + (best − base(t)) × min(1, Σ weight × E)`. A weight on
another KPI (`@K12`) uses the fraction of that KPI's gap already closed this round.

| KPI | Base → best | Weights |
|---|---|---|
| K12 Inventory accuracy | 85% → 99% | `inventory_tracking` .60, `master_data_mgmt` .25, `mrp_planning` .15 |
| K13 Receiving errors | 6% → 1% | `inventory_tracking` .50, `supplier_collaboration` .30, `master_data_mgmt` .20 |
| K11 Yield | 88% → 96% | `production_execution` .40, `quality_spc` .35, `ai_vision_quality` .25 |
| K8 On-time delivery | 82% → 98% | `mrp_planning` .35, `transport_management` .25, `inventory_tracking` .20, **@K12** .20 |
| Forecast quality *q* | 0.20 → 0.90 | `demand_forecasting` .60, `sales_pipeline` .25, `reporting_olap` .15 |
| K15 AP match | 70% → 97% | `ap_three_way_match` .60, `supplier_collaboration` .20, `ai_invoice_matching` .20 |
| Supplier visibility | 0.10 → 0.95 | `supplier_collaboration` .60, `edi_customer` .10, `demand_forecasting` .30 |
| Service index | 0.45 → 0.90 | `service_case_mgmt` .40, `customer_360` .35, `customer_portal` .25 |
| Order ease | 0.40 → 0.90 | `customer_portal` .60, `edi_customer` .40 |
| K18 Uptime | 93% → 99.5% | `it_monitoring` .50, `platform_redundancy` .50 |
| K16 Days to close | 12 → 4 | `gl_consolidation` .55, `data_integration` .20, `reporting_olap` .25 |
| K10 Warranty cycle | 21 → 5 days | `service_case_mgmt` .60, `customer_portal` .20, `customer_360` .20 |
| K6 Churn | 6% → 2% | `ai_churn_prediction` .40, `customer_360` .30, **@service** .30 |
| K20 Turnover | 4.5% → 2.0% | `learning_mgmt` .40, `hr_core` .30, average fit of live options .30 (scaled (fit − .45) ÷ .5) |
| K21 Time to hire | 60 → 30 days | `recruiting` .70, `hr_core` .30 |

**K7 NPS** `= round(80 × service index − 24)`: +12 at start, +48 at best (review S6).

### 8.3 Legacy drift

While a KPI's replacing capability has `E < 0.3`, its base drifts each round: K8 −1.2
points, K18 −0.4, service −1.2, K11 −0.3, K12 −0.5, K16 +0.3 days. Replacing capabilities:
`mrp_planning`, `platform_redundancy`, `service_case_mgmt`, `production_execution`,
`inventory_tracking`, `gl_consolidation`.

### 8.4 Delivery risk and K22 (no randomness)

A **risky** option (risk H, or risk M with Build) slips **one round** when a required skill
is missing when it is decided: Build or Hybrid needs at least one developer; Hybrid or risk H
needs an integration specialist. The "why" names the missing skill. **K22** counts go-lives
on the date promised at decision, divided by the 8 needs.

### 8.5 Adoption (Bass, S19)

At go-live, **trained users start using the system**: `A = 0.5 × share trained × fit`. Each
later round: `A ← A + fit × (p + q × A) × (1 − A)`.

| Rollout | Promotion score | p | q | Training $ per user | Adoption at go-live / +2 / +4 rounds, at fit .75 |
|---|---|---|---|---|---|
| None, announcement only | .20 | .03 | .30 | 0 | 0% / 5% / 12% (0% trained) |
| Basic training | .60 | .08 | .35 | $200 | 30% / 50% / 68% (80% trained) |
| Role-based training + champions | .95 | .15 | .55 | $600 | 38% / 70% / 90% (100% trained) |

(Same fit in every row, review S9; computed 2026-12-08 with the formulas above.)

### 8.6 Capacity (S29)

**Usable-capacity ratio** = `min(1, licences ÷ adoption, skills ÷ adoption, support ratio,
throughput)`, per option:
- **Access:** share of the pool licensed.
- **Skills:** share trained, plus on-the-job learning `0.5 × (1 − trained) × Promotion score`.
- **Support:** available hours ÷ needed hours, across all live options. Available = 2,000
  + 400 per support or integration hire. Needed = adopting users × 1.0 hour in the first two
  rounds after go-live, 0.3 after.
- **Throughput:** 0.6 while the legacy server room is the platform, 1.0 after a new
  platform goes live.

**Mismatch (S19):** ratio < 1 is the **positive disappointment** (users want more than was
provisioned; the "why" names the binding part). Licences or training beyond adoption is
**waste**, shown as idle spend in the operations report and in K4.

**K19 training coverage** = users trained across all units (each person once) ÷ 273.

---

## 9. Data quality and unlocks (T5; S11, S12)

### 9.1 Master data with hidden quality

| Entity | Owner | Hidden error at start | Symptom before an audit |
|---|---|---|---|
| Vendor master | Procurement | 14% | AP mismatches, double payments |
| Item master | Inbound logistics | 9% | counts disagree with the system |
| Bill of materials | Operations | 8% | mid-run material shortages |
| Customer master | Sales & marketing | 11% | two reps calling one buyer |
| Production records | Operations | 15% | defects that cannot be traced |
| Employee records | Human resources | 7% | wrong training records |

- **Audit:** $0.03M per entity; reveals the true error rate.
- **Cleansing:** $0.04M per entity per round while the error is above 2%; removes 40% of the
  remaining error each round (floor 2%).
- **Without governance** (an owner + a quality rule), error regrows 0.5 points per round
  (cap 30%).
- **MES writes production records at source:** once an MES is live with adoption > 50%,
  production-record error drops to 3%.

### 9.2 DQ factor and K23

`DQ factor = max(0.3, 1 − 2 × error)` of the entity a capability depends on (forecasting
uses the mean of item and customer; BI/OLAP uses the mean of all six). **K23** = mean DQ
factor over the six entities: 0.72 at the start.

| Capability | Depends on |
|---|---|
| `ap_three_way_match`, `ai_invoice_matching`, `supplier_collaboration` | vendor |
| `mrp_planning` | bill of materials |
| `inventory_tracking` | item |
| `production_execution`, `quality_spc`, `ai_vision_quality` | production records |
| `customer_360`, `sales_pipeline`, `customer_portal`, `ai_churn_prediction` | customer |
| `demand_forecasting` | item + customer |
| `reporting_olap` | all six |
| `hr_core`, `learning_mgmt`, `recruiting` | employee |

### 9.3 Unlock gates (T5)

A purchase before its gate is met is **refused** (the model raises an error).

| Option | Gate |
|---|---|
| BI and OLAP | warehouse live and integration live |
| Forecasting ML | a data store (warehouse **or** lake) live, integration live, item and customer error ≤ 5% (no K17 threshold; review S1) |
| Vision inspection | an MES live and production-record error ≤ 5% |
| Churn prediction | a CRM live and customer error ≤ 5% |
| Invoice-matching ML | an ERP live. **Vendor error ≤ 5% is advised, not required** |

**The deliberate trap (S12):** invoice-matching ML on dirty vendor data. While vendor error
is above 5%, K15 loses `2 × vendor error × invoice-ML adoption` (rate units: in R10 the
negligent team has 18.5% vendor error and 23% adoption, so −8.6 points). In the model the negligent team's K15 goes 0.700 (R8) →
0.647 (R9) → 0.621 (R10).

---

## 10. Budget and staff

| Item | Value |
|---|---|
| Transformation budget | $1.5M per round; **unspent budget carries over** (review B2) |
| Capex | paid in equal instalments over the lead rounds (§7) |
| Staff | developer $0.03M/round, data engineer $0.035M, integration specialist $0.035M, support $0.02M |
| Performance link | none in v1 (P1-O3) |

**Competent estate, line by line (model `-v`, review S12): $13.54M** of the $15.0M
available, about $1.5M to spare.

| Group | $M | Lines |
|---|---|---|
| Capex | 8.085 | hybrid ERP 2.31, hybrid MES 1.21, SCM .77, hybrid platform .66, vision .55, Salesforce .44, Workday .385, ML forecasting .33, warehouse .275, MDM .275, integration .22, churn .22, EDI .165, invoice ML .165, BI .11 (all phased, +10%) |
| Opex | 3.60 | hybrid ERP .91, hybrid platform .56, Salesforce .42, hybrid MES .30, SCM .28, warehouse .25, integration .20, BI .12, EDI .12, ML forecasting .12, Workday .12, MDM .09, invoice ML .06, vision .04, churn .01 |
| Cleansing | 0.76 | vendor, item, BOM, customer, production |
| Staff | 0.56 | integration specialist R1–R10 .35, developer R4–R10 .21 |
| Training | 0.445 | role-based on every purchase |
| Audits | 0.09 | vendor, item, customer |
| **Total** | **13.54** | |

---

## 11. Playthroughs (= the model's decision scripts)

**Competent** (go-lives in brackets): R1 audit vendor, item and customer; hire an
integration specialist; hybrid platform [R3]. R2 hybrid ERP, phased, role-based [R4];
cleanse vendor, item, BOM. R3 Salesforce [R4]; govern vendor and item; cleanse customer. R4
hybrid MES [R6]; EDI [R5]; hire a developer; cleanse production. R5 SCM suite [R7];
warehouse and integration [R6]; govern customer, BOM, production. R6 BI/OLAP [R7]; MDM [R8];
Workday [R8]. R7 forecasting ML and invoice ML [R8]. R8 vision inspection [R10]. R9 churn
prediction [R10].
*What happens:* demand outruns the plan in R5–R7 (R6: demand 226.9, sold 203.2 MWh); the
"why" points at forecast quality 0.32. From R8 forecasting closes the gap. In R10 the plant
limit binds (283 MWh sold of 296 demanded). Revenue $24.7M in R10, $185.3M in total.

**Median:** cloud R2 [R3]; vendor audit R3, cleansing R4; NetSuite R3 [R5]; HubSpot R4 [R5];
Siemens MES R5 [R7]; SCM R6 [R8]; warehouse and integration R7 [R8]; BI R8 [R9]. Basic
training (80%), mostly big-bang cut-overs. MES on cloud fits Operations poorly (Place .5).
$130.3M in total.

**Negligent:** custom ERP in R3 with no developer: slips one round, live in R8. HubSpot R6
[R7], no training. Invoice ML R8 [R9] on vendor data at 18.5% error: K15 falls 0.700 →
0.621. No audits, no supplier collaboration: suppliers short it in R6, R7 and R10 (R7:
ordered 149.6, received 141.0). $118.8M in total; $11.8M of budget never spent.

---

## 12. Definition of done for P1

| # | Criterion | Evidence |
|---|---|---|
| P1-D1 | Each KPI K1–K23 has one home unit, one perspective, a weight; weights sum to 1 per perspective | §3.2 |
| P1-D2 | Each KPI traces to a decision through a written rule | §3.2 "Rule" column → §4, §5, §8, §9 |
| P1-D3 | Calibration targets met at N = 6 and 10 by decision scripts run through this document's rules; every check fails on a planted defect | §4.7; `market_model.py` |
| P1-D4 | Build, buy and hybrid each win somewhere | §7 |
| P1-D5 | Deterministic: no random numbers anywhere | model has no random calls; §8.4 |
| P1-D6 | Independent re-review passes | `design/10-battery-case/REVIEW-*.md` |

---

## 13. Pre-flight register (for P2/P3)

| # | Assumption [A] | Confirmation step |
|---|---|---|
| 1 | The casepack schema can gain sections for units, KPIs (T6), market, suppliers, decision gates without breaking Riverside or the validator | P2 contract vs `backend/app/casepack/models.py` and the validator |
| 2 | Catalog rows can carry capability levels, units served, fit, risk | P3 contract review |
| 3 | `_preference_alignments` generalises to §8.1 | spec 09 pre-flight row 1 |
| 4 | The four BSC perspectives can be combined into one headline from the T6 map, replacing the per-capability perspective formulas in `rollup.py` | read `rollup.py` and `score.py` in full; P2 contract |
| 5 | Market and supplier steps need every team's state at round lock (§4.0 steps 6 and 8) | spec 09 pre-flight row 7 |
| 6 | Every constant here is pack content, not engine code (`GOVERNANCE.md` §4.6) | P2 review |
| 7 | The model's v2 numbers will be reproduced by the engine within tolerance from the same content | P2 golden test: port the three scripts as fixtures |

**Scoring factors touched:** Technology, Organisation, Management, plus the new unit KPIs and
market chain; P2 records them in `design/02-traceability-matrix.md`. **Instance scoping:**
no tables here; P2 states it. **Business language:** KPI and unit names are plain business
terms; capability keys are internal and must not reach student screens.

---

## 14. Open items for the user (P1-O#)

| # | Question | Proposed default |
|---|---|---|
| P1-O1 | Firm name | "Quellis Energy Systems" (fictional; check against real companies first) |
| P1-O2 | One customer market, or two? | One |
| P1-O3 | Should later budgets respond to performance? | **No link in v1**: $1.5M per round plus carry-over. Any link would be authored as a table, not a flat rate (review S10) |
| P1-O4 | Should students set price? | No; price follows the market |
| P1-O5 | Round-1 strategy choice | shifts BSC perspective weights only |
| P1-O6 | Revenue targets are absolute for a mixed section only; in an all-competent section everyone earns about $161M. Should grading be relative (rank or BSC) rather than against absolute bands? And is $130M the right floor for a median team? | Grade on the BSC and rank; keep the bands as calibration checks |

---

## 15. Review findings and their fixes

| Finding | Fix in v2 |
|---|---|
| B1 competent curves not producible | Model rebuilt: archetypes are decision scripts run through §7–§9; no `E` is given (§11, §4.7) |
| B2 capex above per-round budget | Capex in instalments over the lead; unspent budget carries over; model rejects overspending scripts (§7, §10) |
| S1 K17 inverted; ML gate trivial | K17 on the forecast before netting; seasonality; ML gate on data store + DQ only; K17 ordering asserted only as competent > both (§4.3, §9.3) |
| S2 absolute targets vs strong sections | All-competent run added (each $160.9M, ≥ $130M check); put to the user as P1-O6 |
| S3 uptime has no money effect | Downtime cost in conversion; plant limit lowered to 230 and binds in R10 (§4.4, §5) |
| S4 checks blind to planning | Positive-disappointment and perfect-forecast checks; both fail on the reviewer's own defect (§4.7) |
| S5 unstated formulas | Every normalisation, the incumbent baseline and the material-cost decline written out (§4.1, §4.5, §5) |
| S6 K13, K4, K22, NPS, churn, K12→K8 | All have rules (§5, §8.2, §8.4) |
| S7 ratio KPIs gameable | Full-scope denominators; K4 absolute (§3.2) |
| S8 negligent playthrough contradictions | Playthrough = the model's script; AI-risk term in the model (§11, §9.3) |
| S9 fit used twice | Fit only in adoption; one definition; Bass table at one fit (§8.1, §8.5) |
| S10 flat 25% budget rule | Withdrawn; no performance link in v1 (P1-O3) |
| S11 wrong [V] on BSC combination | Retagged [A]; pre-flight row 4 extended (§3.2, §13) |
| S12 estate cost not reproducible | Line-by-line from the model: $13.54M (§10) |
| S13 one pooled supplier | Three named suppliers with own capacity and preferences (§4.5) |
| S14 no evaluation order | §4.0, with same-round and lagged links named |
| N1 stock-out window | Stated from the model: competent short in R2–R7, R9 and R10 (R10 by the plant limit) |
| N2 thin planted-defect margin | Direct assertion that negligent revenue falls ≥ 15%; drift removal still fails the bands |
| N3 K3 duplicates yield | K3 includes conversion and downtime; start $74.7 per kWh (§3.2) |
| N4 notation | 1/(3N) |
| N5 lead band | Extension to 4 stated (§7) |
| N6 lake never wins | Lake satisfies ML gates at lower cost; warehouse needed for BI (§7, §9.3) |
| N7 output not verbatim | §4.7 pasted verbatim |
| N8 two gross-margin definitions | One definition (§5) |
