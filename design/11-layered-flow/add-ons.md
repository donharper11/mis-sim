# Add-ons: how each need is met (draft for the user's check)

Part of [design/11](../11-layered-flow.md). Status: draft, 2026-12-09. Needs are in §7.1
of design/11 (agreed by the user 2026-12-09). **All costs and levels are first guesses to
show the structure, not calibration.** Textbook sources are in
[laudon-inventory.md](laudon-inventory.md); ★ = from outside the usual eight chapters.

---

## 1. Three rules

1. **A need's level is the best feature serving it.** The feature can come from the unit's
   core application (suite module, composable module or custom build) or from an add-on.
   The level is then multiplied by the platform boost (design/11 §3):
   `delivered = level × (0.5 + 0.5 × average readiness of the platform features it relies on)`.
2. **The architecture sets the core application's starting levels** (§2 below).
3. **Some add-ons serve several units at once** (marked ⇄). Buying one once lifts needs in
   every unit it serves. That is the enterprise view Laudon ch. 9 argues for, and it makes
   these add-ons good value.

---

## 2. Core applications: what each architecture covers out of the box

Each unit's core application covers each of its five needs as **S** (standard: packages do
this well), **P** (partial) or **—** (not covered; needs an add-on).

| | Suite module | Composable module | Custom build |
|---|---|---|---|
| **S** need | 0.65 | 0.75 | 0.85 |
| **P** need | 0.30 | 0.40 | 0.85 |
| **—** need | 0 | 0 | 0.85 |
| Relies on | P2 only (its own modules share one database) | P1 and P2 (each module must be linked) | P1 and P2 |
| Cost (first guess) | one suite for all units: $3.0M capex, $0.25M a round; core finance first, then 1 module a round | ~$0.45M capex and $0.04M a round per module; 1–2 rounds each | ~$0.25M per need built; 3–4 rounds; slips without skills |
| Customising | +0.10 on one need, at most two per module; adds running cost and upgrade-slip risk (the Kennametal warning) | same | — |

A custom build covers **only the needs the team pays to build**. That is the way to reach
0.85 on a need no package covers well, such as cell-to-batch traceability.

| Unit | Core application | C1 | C2 | C3 | L4 | L5 |
|---|---|---|---|---|---|---|
| Inbound logistics | inventory / warehouse management | S | P | S | — | — |
| Operations | production planning and costing | S | — | P | — | S |
| Outbound logistics | sales and distribution / warehouse | S | P | — | S | — |
| Sales & marketing | CRM (sales) | S | P | P | S | — |
| Service | CRM (service) | S | — | P | P | — |
| Firm infrastructure | ERP financials | S | P | P | — | — |
| Human resources | HR / human capital management | S | P | S | P | — |
| Technology development | IT service management | S | — | **platform** | P | — |
| Procurement | ERP purchasing | S | — | P | — | — |

**"Platform":** Technology development's C3 (trusted data and analytics for every unit) is
met directly by the platform. Its level is the average readiness of P2 and P5.

---

## 3. The add-on catalogue

Serves: `unit need → level`. Cost: capex $M / opex $M a round / lead rounds.
**DEFAULT** = pre-selected (design/11 §3B). **Gate** = cannot be bought before the condition holds.

### 3.1 Supply chain (Inbound, Procurement, Operations)

| Key | Add-on | Serves | Relies on | Cost | Gate / note | Ch. |
|---|---|---|---|---|---|---|
| SC1 ⇄ | Supplier portal with advance shipping notices | Procurement C2 → .85 · Inbound C2 → .80 | P1, P3, P6 | .30 / .03 / 1 | suppliers favour firms that share data (design/10 §4.5) | 2, 9, 10★ |
| SC2 ⇄ | Supply-chain planning and control tower | Inbound C3 → .90 · Operations C1 → .80 · Procurement L4 → .80 | P1, P2, P5 | .60 / .06 / 2 | | 9 |
| IN1 | Barcode / RFID lot tracking | Inbound L4 → .85 | P4, P6 | .15 / .02 / 1 | **DEFAULT** | 7★ |
| IN2 | Camera-based stock counts | Inbound L5 → .80 | P4, P5 | .25 / .02 / 1 | gate: P4 and P5 ≥ 0.6 | 9, 11 |
| PR1 | Automatic three-way matching rules | Procurement C1 → .90 | P1, P2 | .10 / .01 / 1 | | 9 |
| PR2 | Invoice-matching AI | Procurement C1 → .95 | P2, P5 | .15 / .02 / 1 | **trap:** vendor data error above 5% *lowers* match rate (design/10 §9.3) | 9, 11 |
| PR3 | Supplier scorecards and AI supplier selection | Procurement C3 → .85 | P2, P5 | .15 / .02 / 1 | | 3 |

### 3.2 Operations

| Key | Add-on | Serves | Relies on | Cost | Gate / note | Ch. |
|---|---|---|---|---|---|---|
| OP1 ⇄ | Manufacturing execution system (MES) | Operations C1 → .85 · Operations L4 → .60 · Service C2 → .50 | P2, P4 | .90 / .06 / 2 | writes production records at source, so production-data error drops (design/10 §9.1). Not in Laudon; from industry practice | — |
| OP2 | Machine data capture and live plant dashboard | Operations L4 → .90 · Operations C3 → .50 | P4, P5 | .30 / .03 / 1 | | 12 |
| OP3 | Predictive maintenance AI | Operations C3 → .90 | P4, P5 | .35 / .04 / 1 | gate: OP2 live | 9, 12 |
| OP4 | Vision inspection | Operations C2 → .90 | P4, P5 | .50 / .04 / 2 | gate: P4 and P5 ≥ 0.6 and production-data error ≤ 5% | 11 |
| OP5 | Robotic automation cell | Operations C1 → +.10 and conversion cost −8% | P4 | 1.20 / .05 / 2 | gate: OP2 live | 11 |

### 3.3 Outbound logistics

| Key | Add-on | Serves | Relies on | Cost | Gate / note | Ch. |
|---|---|---|---|---|---|---|
| OB1 | Customer track and trace | Outbound C2 → .90 | P1, P6 | .15 / .02 / 1 | raises "easy ordering and tracking" for customers | 9 |
| OB2 | Route and load optimisation AI | Outbound C3 → .90 | P5 | .20 / .02 / 1 | | 9, 11 |
| OB3 ⇄ | Batch traceability (chain of custody; blockchain option) | Outbound L5 → .90 · Service C2 → .85 · Procurement L5 → .80 | P2, P4 | .30 / .03 / 2 | gate: OP1 live | 6 |

### 3.4 Sales & marketing and Service

| Key | Add-on | Serves | Relies on | Cost | Gate / note | Ch. |
|---|---|---|---|---|---|---|
| SM1 ⇄ | Demand-forecasting AI | Sales C2 → .90 · Firm infrastructure C2 → .80 · Operations C1 → +.05 | P2, P5 | .30 / .04 / 1 | gate: item and customer data error ≤ 5% | 9, 12 |
| SM2 | Analytical CRM: segments, lifetime value, churn | Sales C3 → .90 | P2, P5 | .20 / .03 / 1 | gate: P5 ≥ 0.5 (a warehouse or lake) | 9, 11 |
| SM3 | Quote, configuration and pricing optimisation | Sales L4 → .90 | P5 | .15 / .02 / 1 | | 9 |
| SM4 ⇄ | B2B ordering portal with EDI | Sales L5 → .90 · Service C3 → .50 | P1, P3, P6 | .30 / .03 / 1 | EDI link is **DEFAULT** inside it; C1 customers value it most | 10★, 7★ |
| SV1 | Self-service portal and chatbot | Service C3 → .90 | P3, P5, P6 | .20 / .03 / 1 | | 9 |
| SV2 | Field-service scheduling and mobile app | Service L4 → .90 | P5, P6 | .15 / .02 / 1 | | 9 |
| SV3 ⇄ | Connected packs: monitor batteries in use | Service L5 → .85 · Technology C2 → +.10 (field data for design) | P4, P5 | .40 / .04 / 2 | | 12 |

### 3.5 Support units

| Key | Add-on | Serves | Relies on | Cost | Gate / note | Ch. |
|---|---|---|---|---|---|---|
| FI1 | BI dashboards and balanced scorecard | Firm infrastructure C3 → .90 | P2, P5 | .10 / .03 / 1 | gate: P5 ≥ 0.5 | 12 |
| FI2 | Planning and what-if forecasting | Firm infrastructure C2 → .90 | P2, P5 | .15 / .02 / 1 | | 2, 9 |
| FI3 | Anomaly detection AI (errors, fraud) | Firm infrastructure L4 → .85 | P2, P5 | .15 / .02 / 1 | | 9 |
| FI4 ⇄ | Compliance, ESG and carbon reporting | Firm infrastructure L5 → .85 · Procurement L5 → .50 | P1, P2 | .15 / .02 / 1 | | 1 |
| HR1 | Learning management system | HR C2 → .90 | P3, P6 | .10 / .02 / 1 | also cuts training cost per user by 30% in every rollout | 2, 12 |
| HR2 | Recruiting with applicant tracking | HR C3 → .90 | P6 | .10 / .02 / 1 | | 3, 9 |
| HR3 | People analytics and workforce planning | HR L4 → .90 | P2, P5 | .10 / .02 / 1 | | 9 |
| HR4 ⇄ | Knowledge management: expert directory, documents, wiki | HR L5 → .85 · Technology L4 → .85 | P3, P6 | .15 / .02 / 1 | | 2 |
| TD1 | Monitoring, alerting and self-service IT desk | Technology C1 → .90 | P1, P6 | .15 / .03 / 1 | also adds support capacity for every unit (design/10 §8.6) | 5 |
| TD2 | Product lifecycle management with CAD, simulation and digital twin | Technology C2 → .85 | P2, P5 | .50 / .05 / 2 | | 1, 2, 12 |
| TD3 | AI design optimisation | Technology C2 → .95 | P5 | .20 / .02 / 1 | gate: TD2 live | 11 |
| TD4 | Secure partner data sharing (zero trust, data-loss prevention) | Technology L5 → .85 | P3 | .10 / .02 / 1 | part of the security baseline (**DEFAULT**) | 8★ |

---

## 4. What this adds up to

- **34 add-ons, 9 of them shared (⇄).** Every one of the 45 needs is served by the core
  application, at least one add-on, or the platform (checked 2026-12-09). Total add-on capex is about $9.3M, before the core
  applications and platform. Over 10 rounds a team cannot buy everything, so **strategy has
  to decide**. A low-cost leader goes for PR1, OP2/OP3, OB2 and SC2. A differentiator goes
  for OP1, OP4, OB3 and TD2. A niche player goes for SM2, SV1 and the add-ons its chosen
  customer group values. An intimacy player goes for SC1, SM4, OB1 and SV1.
- **The platform decides what pays off.** Almost every AI add-on relies on P5, and most on
  P2. Bought on the starting estate, they deliver about 55–60%. Some cannot be bought at
  all (gates).
- **Shared add-ons reward thinking across units**, as Laudon ch. 9's order-to-cash example
  does. Traceability (OB3) needs the MES (OP1) and serves Outbound, Service and Procurement.
- **Traps:**
  - invoice AI on dirty vendor data (PR2);
  - vision inspection before production data is clean (OP4 gate);
  - removing default add-ons (design/11 §3B);
  - over-customising a suite;
  - a custom build without the skills to deliver it.
