# 11 — The layered decision flow: one page and one worked unit

Status: **draft for the user's check**, 2026-12-08. Implements spec 09 S31 and S32.
All costs and scores here are **first guesses for illustration**, not calibration. Once
the user agrees the structure, design/10 (P1) is rewritten around it and recalibrated.

---

## 1. The flow on one page

```
 1 STRATEGY            one of Laudon's four (ch. 3): low-cost leadership, product
   (round 1)           differentiation, focus on a market niche, customer & supplier intimacy
        │              → sets WHICH NEEDS MATTER MOST to each stakeholder group
        ▼
 2 HOST PLATFORM       start from the estate; build, buy or hybrid; rounds 1–4
   (6 features)        → each feature has a readiness from 0 to 1
        │              → readiness BOOSTS every application feature that relies on it
        ▼
 3 APPLICATIONS        per unit, after talking to the unit manager (AI persona)
   (+ add-ons)         build, buy or hybrid, plus add-ons
        │              → each feature covers one of the unit's needs at some level
        ▼
 4 ROLLOUT             training, process change, communication
        │              → how the system is introduced
        ▼
 5 ATTRACTIVENESS      one score per stakeholder group (9 units, customers, suppliers),
   and RESPONSE        using the 4P frame; then the rules engine:
                       adoption → effective use → KPIs → OEU/DMU, revenue, supply → BSC
```

Each layer feeds the attractiveness score through one part of the 4P frame:

| Layer | Feeds | How |
|---|---|---|
| 1 Strategy | **Product** (the weights) | decides how much each need counts |
| 2 Platform | **Product** (the boost) and **Place** | a feature on a weak platform delivers less; hosting sets Place |
| 3 Applications + add-ons | **Product** (the coverage) | which needs are met, and how well |
| Cut-over plan | **Price** | effort and disruption for users (big bang or phased) |
| 4 Rollout | **Promotion** | none, basic training, role-based training + champions |

---

## 2. Layer 1: strategy (Laudon ch. 3, four boxes)

| Strategy | What it means at the battery maker | Needs it pushes up (examples) |
|---|---|---|
| Low-cost leadership | lowest cost per kWh | automation, fewer errors, less rework, cheaper buying |
| Product differentiation | best cells: energy density, safety, consistency | yield, quality tracing, engineering data, vision inspection |
| Focus on a market niche | win one customer group deeply | customer analytics, targeted sales, tailored service |
| Customer & supplier intimacy | closest ties with buyers and suppliers | portals, shared forecasts, EDI, service response |

Each unit has 3–4 needs (from its manager). The strategy sets the **weight of each need**,
so the same system scores differently under different strategies.

---

## 3. Layer 2: the host platform

**Starting estate:** servers in one server room, desktops, plant equipment with some
automation and limited robotics, email, Excel and Access, no computer vision.

| # | Platform feature | Readiness at start | Build / buy / hybrid (first guess) |
|---|---|---|---|
| P1 | Integration layer and APIs | 0.1 (files passed by email) | buy $0.35M, 1 round; build $0.30M, 2 rounds |
| P2 | Shared data and master data | 0.2 (Excel and Access copies) | buy $0.45M, 2 rounds; build $0.40M, 3 rounds |
| P3 | Security and identity (single sign-on, access rights) | 0.3 (separate passwords) | buy $0.20M, 1 round |
| P4 | Plant connectivity (sensors, machine data) | 0.2 (some automation) | hybrid $0.55M, 2 rounds; build $0.60M, 2 rounds |
| P5 | Analytics and AI services | 0.1 (spreadsheets) | buy $0.40M, 1 round |
| P6 | Mobile and portal access | 0.1 (email only) | buy $0.25M, 1 round |

Plus the **hosting** choice (stay in the server room, cloud, new on-premises, or hybrid),
which sets Place as in design/10 §8.1.

**The boost.** Every application feature lists the platform features it relies on:

`platform boost = 0.5 + 0.5 × average readiness of the platform features it relies on`

So a feature on the starting estate runs at about 55–60% of its value, and at 100% on a
complete platform. One platform feature boosts **every** application that relies on it. That
is why the platform is worth building first.

**Prerequisites** replace most of the old unlock gates. For example, computer-vision
inspection needs P4 and P5 at 0.6 or more.

**Data quality lives in P2.** Its readiness includes how clean the master data is (the
hidden error rates in design/10 §9 stay). Data quality is counted there once, instead of as
a separate factor.

---

## 4. Worked example: Procurement

### 4.1 What the unit manager says (AI persona)

> "Three things. Invoices that match purchase orders and receipts by themselves — we spend
> days chasing mismatches. Seeing what suppliers will ship and when. And knowing where the
> money goes."

| Need | Weight under low-cost leadership | Weight under customer & supplier intimacy |
|---|---|---|
| N1 Invoices match automatically | 0.50 | 0.30 |
| N2 See supplier shipments | 0.20 | 0.50 |
| N3 Know where the money goes | 0.30 | 0.20 |

### 4.2 The application and its add-ons

**Buy:** an ERP purchase-to-pay module. On its own it covers N1 at 0.6, N2 at 0.2 and N3 at
0.3.

| Add-on | Raises | Relies on platform features |
|---|---|---|
| A1 Automatic three-way matching rules | N1 to 0.9 | P1, P2 |
| A2 Supplier portal | N2 to 0.8 | P1, P3, P6 |
| A3 Spend analytics | N3 to 0.8 | P2, P5 |

### 4.3 Two teams, same strategy (low-cost leadership), same purchase

Both buy the module with **A1 and A3, but not the supplier portal**. Both use a phased
cut-over and role-based training. The only difference:

- **Team X** built P1 (readiness 1.0) and P2 (0.9) in rounds 1–3 and moved to the cloud.
- **Team Y** skipped the platform and runs on the starting estate.

| Step | Team X (platform built) | Team Y (starting estate) |
|---|---|---|
| N1 matching: 0.9 × boost | 0.9 × (0.5 + 0.5 × avg(1.0, 0.9)) = **0.88** | 0.9 × (0.5 + 0.5 × avg(0.1, 0.2)) = **0.52** |
| N2 shipments: 0.2 × boost | 0.2 × (0.5 + 0.5 × avg(1.0, 0.3, 0.1)) = **0.15** | 0.2 × (0.5 + 0.5 × avg(0.1, 0.3, 0.1)) = **0.12** |
| N3 spend: 0.8 × boost | 0.8 × (0.5 + 0.5 × avg(0.9, 0.1)) = **0.60** | 0.8 × (0.5 + 0.5 × avg(0.2, 0.1)) = **0.46** |
| **Product** = weighted by strategy (.50 / .20 / .30) | .50×.88 + .20×.15 + .30×.60 = **0.65** | .50×.52 + .20×.12 + .30×.46 = **0.42** |
| Price (phased cut-over) | 0.90 | 0.90 |
| Place (cloud / server room) | 1.00 | 0.50 |
| Promotion (role-based training) | 0.95 | 0.95 |
| **Attractiveness** = .40 P + .20 Price + .15 Place + .25 Promo | **0.83** | **0.66** |

**Same strategy and same software, but a different platform gives 0.83 versus 0.66.**

If Team X had chosen **customer & supplier intimacy** instead, Product would be .30×.88 +
.50×.15 + .20×.60 = 0.46, and attractiveness 0.75. The manager would say: *"Our strategy
is supplier intimacy, and you didn't give us the supplier portal."* Strategy and purchase
must fit.

### 4.4 Response: the rules engine takes over (unchanged logic from design/10)

| Step | Rule | Team X | Team Y |
|---|---|---|---|
| Adoption at go-live | 0.5 × share trained × attractiveness | 41% | 33% |
| Adoption two rounds later | Bass: + attractiveness × (p + q × adoption) × (1 − adoption), p .15, q .55 | **76%** | **62%** |
| Effective use of matching | feature score × adoption × capacity (capacity 1.0 here) | .88 × .76 = 0.67 | .52 × .62 = 0.32 |
| K15 AP match rate | 70% + 27 points × (.6 × matching + .2 × supplier visibility) | **81%** | **76%** |
| Rework hours freed (OEU) | ~3,000 invoices; each mismatch costs 1.5 hours | 510 h → **5.1 OEU** | 252 h → **2.5 OEU** |
| Money each round | hours × $45, plus 1% early-payment discount on newly matched spend ($8.5M) | **≈ $0.03M** | **≈ $0.02M** |
| Suppliers | a better match rate means suppliers are paid correctly and on time, which raises our attractiveness to suppliers | stronger | weaker |
| BSC | K15 is in the Internal perspective (counted once, shown on Procurement's page and the BSC) | ↑ | smaller ↑ |

**The direct saving is small** (about $0.03M a round). That is realistic for a 14-person
unit, and it shows where Procurement's real value has to come from: suppliers favouring us
when material is short, and the platform it shares. The platform spend ($0.80M for P1 + P2)
is not paid back by Procurement alone. The same
P1 and P2 boost finance, production planning, inventory, CRM and every other unit's
features. The model must show that payback across units.

---

## 5. What carries over from design/10 and what changes

| design/10 v2 piece | In the layered flow |
|---|---|
| 4P unit fit (§8.1) | becomes **attractiveness**; Product is now needs × coverage × platform boost |
| Capabilities and catalog (§6–7) | become **application features and add-ons** per unit; vendor names stay as text |
| Platform row in the catalog | becomes **layer 2**: hosting plus six features |
| Data quality and cleansing (§9.1–9.2) | sits **inside P2's readiness**, counted once |
| Unlock gates (§9.3) | become **platform prerequisites**; the invoice-AI-on-dirty-data trap stays |
| Bass adoption, capacity, effect rules, drift, market chain, suppliers, BSC | **unchanged** |
| Nothing | **new: strategy (layer 1)** sets need weights |

This also targets the second review's main finding: a cheap "buy a few apps" plan could
score as well as a careful one. Now an app on a weak platform delivers about 55–60% of its
value, and data work counts through P2.

---

## 6. Questions for the user

1. **When is strategy chosen, and can it change?** Proposal: chosen in round 1; a change
   later is allowed once, at a cost (one round of lower attractiveness while units adjust).
2. **Customer groups.** "Focus on a market niche" needs more than one customer group to
   focus on. Proposal: two groups, **energy-storage integrators** (larger and
   price-sensitive) and **light-EV makers** (smaller, value consistency and service).
3. **Does strategy tilt the BSC?** Proposal: yes, a little. The perspective weights shift
   toward what the team said it would do (for example, a low-cost leader's cost-per-kWh
   KPI counts more). That rewards alignment, which is the point of Laudon ch. 3.
