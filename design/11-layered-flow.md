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

Each unit has three needs (from its manager). **The weighting rule is one line:** the
strategy names one *lead need* per unit (table in §7.1). The lead need weighs 0.50 and the
other two 0.25 each. Before a strategy is chosen, each need weighs one third. So the same
system scores differently under different strategies.

### 2.1 Timing and changing course (S33)

- **Choose by the end of round 2.** Until then, need weights are equal and the BSC is not
  tilted.
- **One change allowed, no later than round 5, and it must hurt** (first guess at the pain,
  to calibrate):
  - a one-off repositioning charge of **$5M** (user, 2026-12-09). It is a single parameter,
    not tied to profit, so a team running a loss cannot change for little or nothing. Once
    calibration shows what profits look like, it can become dynamic, e.g. a share of
    last round's revenue (one third of revenue is $5M at the start);
  - lead needs switch at once, so apps bought for the old strategy now fit worse;
  - every internal unit's attractiveness × 0.85 for two rounds (confusion), which stalls adoption;
  - customer attractiveness × 0.85 for two rounds (mixed messages in the market);
  - staff turnover + 1.5 points for two rounds;
  - the BSC tilt switches to the new strategy, so earlier progress on the old signature KPIs
    counts for less.

### 2.2 Strategy tilts the Balanced Scorecard (S33)

Inside each perspective, the strategy's **signature KPIs** gain 0.10 of weight in total,
taken evenly from the other KPIs in that perspective. Perspective totals do not change.

| Strategy | Signature KPIs |
|---|---|
| Low-cost leadership | K3 cost per kWh, K11 yield, K15 AP match |
| Product differentiation | K11 yield, K7 NPS, K10 warranty cycle |
| Focus on a market niche | K5 adoption share **in the chosen customer group**, K6 churn, K7 NPS |
| Customer & supplier intimacy | K6 churn, K8 on-time delivery, K14 supply fill rate |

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

| Need | Low-cost leadership | Customer & supplier intimacy |
|---|---|---|
| N1 Invoices match automatically | **0.50** (lead) | 0.25 |
| N2 See supplier shipments | 0.25 | **0.50** (lead) |
| N3 Know where the money goes | 0.25 | 0.25 |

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
| **Product** = weighted by strategy (.50 / .25 / .25) | .50×.88 + .25×.15 + .25×.60 = **0.63** | .50×.52 + .25×.12 + .25×.46 = **0.40** |
| Price (phased cut-over) | 0.90 | 0.90 |
| Place (cloud / server room) | 1.00 | 0.50 |
| Promotion (role-based training) | 0.95 | 0.95 |
| **Attractiveness** = .40 P + .20 Price + .15 Place + .25 Promo | **0.82** | **0.65** |

**Same strategy and same software, but a different platform gives 0.82 versus 0.65.**

If Team X had chosen **customer & supplier intimacy** instead, Product would be .25×.88 +
.50×.15 + .25×.60 = 0.44, and attractiveness 0.75. The manager would say: *"Our strategy
is supplier intimacy, and you didn't give us the supplier portal."* Strategy and purchase
must fit.

### 4.4 Response: the rules engine takes over (unchanged logic from design/10)

| Step | Rule | Team X | Team Y |
|---|---|---|---|
| Adoption at go-live | 0.5 × share trained × attractiveness | 41% | 33% |
| Adoption two rounds later | Bass: + attractiveness × (p + q × adoption) × (1 − adoption), p .15, q .55 | **75%** | **61%** |
| Effective use of matching | feature score × adoption × capacity (capacity 1.0 here) | .88 × .75 = 0.66 | .52 × .61 = 0.32 |
| K15 AP match rate | 70% + 27 points × (.6 × matching + .2 × supplier visibility) | **81%** | **76%** |
| Rework hours freed (OEU) | ~3,000 invoices; each mismatch costs 1.5 hours | 506 h → **5.1 OEU** | 249 h → **2.5 OEU** |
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

## 6. Decisions on the first three questions (S33, user 2026-12-09)

1. **Strategy is chosen by round 2. It can be changed once, no later than round 5, at a
   significant cost** (§2.1).
2. **Three customer groups** (§7.3).
3. **Strategy tilts the BSC** (§2.2).

---

## 7. All stakeholder groups (draft to check)

### 7.1 Internal units: needs, lead need per strategy, application and add-ons

LC = low-cost leadership, PD = product differentiation, NF = niche focus, CI = customer &
supplier intimacy. Platform features each add-on relies on are in brackets.

| Unit | Needs (from the manager) | Lead need LC / PD / NF / CI | Core application | Add-ons [platform] |
|---|---|---|---|---|
| Inbound logistics | N1 know exact stock · N2 receive fast without errors · N3 see what is arriving | N1 / N2 / N1 / N3 | warehouse / inventory module | barcode-RFID scanning [P4, P6] · advance shipping notices [P1, P3] · slotting optimisation [P5] |
| Operations | N1 fewer line stoppages · N2 catch defects early · N3 materials planned to the line | N1 / N2 / N3 / N3 | MES (production execution) | machine data capture [P4] · vision inspection [P4, P5; both ≥ 0.6] · predictive maintenance [P4, P5] |
| Outbound logistics | N1 ship on time · N2 track every shipment · N3 lower freight cost | N3 / N1 / N1 / N2 | transport management | customer track and trace [P1, P6] · route and load optimisation [P5] · EDI shipping notices [P1] |
| Sales & marketing | N1 one view of each customer · N2 reliable pipeline and forecast · N3 target the right customer group | N2 / N1 / N3 / N1 | CRM | ordering portal [P3, P6] · sales forecasting AI [P2, P5] · segment analytics and campaigns [P2, P5] |
| Service | N1 resolve claims fast · N2 trace a failed cell to its batch · N3 customers serve themselves | N3 / N2 / N1 / N1 | service case management | batch traceability [P2, P4] · self-service portal [P3, P6] · field-service mobile app [P6] |
| Firm infrastructure | N1 close the books fast · N2 reliable budget and forecast · N3 dashboards for decisions and ROI | N1 / N3 / N3 / N2 | ERP finance | consolidation automation [P1, P2] · planning and forecasting [P2, P5] · BI dashboards [P2, P5] |
| Human resources | N1 hire faster · N2 train people and record it · N3 keep good people | N1 / N2 / N2 / N3 | HR suite | recruiting [P6] · learning management [P3, P6] · people analytics [P2, P5] |
| Technology | N1 systems stay up · N2 fewer support tickets · N3 secure data shared with partners | N2 / N1 / N1 / N3 | IT service management and monitoring | monitoring and alerting [P1] · self-service help desk [P6] · backup and disaster recovery [hosting] |
| Procurement | N1 invoices match automatically · N2 see supplier shipments · N3 know where the money goes | N1 / N2 / N3 / N2 | ERP purchase-to-pay | automatic matching [P1, P2] · supplier portal [P1, P3, P6] · spend analytics [P2, P5] |

Technology is special: its support capacity feeds every other unit's capacity (design/10
§8.6), so neglecting it is felt everywhere.

### 7.2 Suppliers (one group, three named suppliers as in design/10)

| Need | Weight | What meets it |
|---|---|---|
| Shared forecasts they can plan on | 0.35 | supplier portal, EDI, forecast accuracy (K17) |
| Paid correctly and on time | 0.25 | AP match rate (K15) |
| Stable, predictable orders | 0.20 | materials planning (Operations N3), forecast accuracy |
| Easy ordering | 0.20 | EDI, supplier portal |

Supplier weights do not change with our strategy; suppliers care about what they get. The
intimacy strategy helps because it makes our units lead on the needs suppliers value.

### 7.3 Customers: three groups (first guess, to calibrate)

Each group has its own adoption pool (Bass), its own split between teams, and its own
growth. Revenue is the sum of the three.

| Need | Weight: C1 Energy-storage integrators | C2 Light-EV makers | C3 Home-storage installers | What drives it inside the firm |
|---|---|---|---|---|
| Price | **0.35** | 0.15 | 0.20 | K3 cost per kWh |
| Quality and consistency | 0.15 | **0.35** | 0.15 | K11 yield, K10 warranty cycle |
| On-time delivery | 0.25 | 0.20 | 0.10 | K8 on-time delivery |
| Easy ordering and tracking | 0.15 | 0.10 | **0.30** | ordering portal, EDI, track and trace |
| Service and warranty | 0.10 | 0.20 | 0.25 | service index (NPS) |
| **Share of the market at start** | 50% | 30% | 20% | |
| **Growth per round** | +4% | +3% | +8% (fastest) | |

- C1 buys in large lots and wants EDI and a sharp price. C2 builds our cells into its own
  vehicles and cannot accept variation. C3 places many small orders and wants a portal and
  quick warranty service.
- **Niche focus:** the team names one group. Its attractiveness to that group gets +0.08 and
  to the other two −0.03. Its K5 signature KPI is share in that group.
- Each group values different internal results, so each strategy leads naturally to one or
  two groups. Low-cost suits C1; differentiation suits C2; intimacy suits C3 and also helps C1.

---

## 8. Next questions for the user

Answered 2026-12-09: the three customer groups are right; the change charge is $5M for now.

1. **The unit table** (§7.1): is there any need or add-on you would swap?
