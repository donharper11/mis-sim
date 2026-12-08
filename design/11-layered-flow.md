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

Each unit has **five needs** (from its manager, grounded in Laudon; §7.1): three core and
two lighter. **The weighting rule is one line:** the strategy names one core need per unit
as its *lead need*, which counts double. So the weights are **lead 0.40, other core 0.20
each, lighter 0.10 each**. Before a strategy is chosen, the core needs weigh 0.80 ÷ 3 each
and the lighter 0.10 each. So the same system scores differently under different
strategies. (The Procurement example in §4 uses an earlier three-need version; the
arithmetic is the same.)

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

## 3C. The platform as students build it: Laudon ch. 5's seven components (agreed, S35)

**One infrastructure, built from modules.** Laudon ch. 5 describes IT infrastructure as
seven components "that must be coordinated" into one coherent infrastructure. It also says
infrastructure is increasingly "an amalgam" of parts that are owned, rented, on site and in
the cloud. So each firm has **one active infrastructure**, assembled component by component:
composable, in the sense that each component can be swapped or upgraded on its own.
- *View existing* shows the current infrastructure (at the start, the legacy estate),
  component by component.
- *+ Create new* starts the wizard. The result is a named plan, e.g. "Volt Hybrid 1.0".
  A team may keep a draft to compare, but only one plan is active. Activating it starts the
  move over the following rounds. **Two active infrastructures are not allowed.**
- **Any module can be modified in any round:** open its card, swap items in or out, save,
  and the system updates. Networking stays a light step. (User, 2026-12-09.)

**Wizard steps** (one screen each; at most about five options a screen; a running budget):

| Step | Laudon ch. 5 component | What students choose (tiers: basic, standard, advanced, premium) |
|---|---|---|
| 0 | — | Name the plan; where it mainly runs: on-premises, cloud or hybrid (sets sensible defaults for later steps) |
| 1 | Computer hardware platforms | servers (keep, virtualise, rent in the cloud); staff devices (desktops, laptops, tablets and phones); plant devices (sensors, edge computers) |
| 2 | Operating system platforms | server and device operating systems (Windows Server, Linux/open source); mostly pre-filled |
| 3 | Enterprise software applications | middleware and web services for firm-wide integration; legacy front ends. (The applications themselves are chosen on the Applications screen.) |
| 4 | Data management and storage (ch. 6): where data lives | relational database (required), NoSQL, data warehouse, data mart, data lake |
| 4b | Data management and storage (ch. 6): tools and quality | Hadoop, in-memory computing, OLAP, data mining; data governance, data quality audit, cleansing (none required) |
| 5 | Networking / telecommunications | office network, plant Wi-Fi or private 5G, VPN; mostly defaults (ch. 7) |
| 6 | Internet platforms | website and web hosting, intranet and extranet portals |
| 7 | Consulting and system integration services | who does the work: own IT team, a system integrator, or outsourcing; integrating legacy systems |
| 8 | Review | spend, when each part goes live, included security defaults (ch. 8), Save / Activate |

**The engine keeps the six platform features (P1–P6) behind the scenes**, computed from the
components chosen, so the boost rules in §3 still hold:
- P1 integration ← step 3 (and step 7);
- P2 shared data ← step 4 (core plus governance and quality);
- P3 security ← the defaults and the review step;
- P4 plant connectivity ← steps 1 and 5;
- P5 analytics and AI ← step 4 add-ons (and cloud AI services in step 1);
- P6 mobile and portal ← steps 1 and 6.

Students see Laudon's components. The engine sees the readiness of the six features.

### 3D. Later UI polish (user, 2026-12-09; not now)

- Reskin and add icons to lift the look and feel.
- Show a model number or serial number on items in the tables, for a more enterprise feel.
- A performance rating column in the module tables (nice-to-have).

## 3A. Layer 3a: application architecture (how the applications are sourced)

Laudon ch. 9 (§9.5, "Composable ERP") and ch. 13 (§13.4, packages, SaaS, outsourcing,
custom development) frame the choice. **Needs are always met by features.** The
architecture only decides where each feature comes from, how good it is, what it costs,
how long it takes, and what it depends on.

| Architecture | What it is | Feature level | Integration | Cost and time | Built-in challenge |
|---|---|---|---|---|---|
| **Enterprise suite** (one ERP for the whole firm) | one vendor's modules for finance, procurement, inventory, production, HR, sales and service | standard: ~0.6–0.7 per core feature | **native between its own modules**: they count as if P1 were at least 0.8 | cheapest per unit; one large project of 2–3 rounds, big bang or phased by module | **switching costs and lock-in**; the firm adapts its processes to the software; weaker fit on battery-specific needs (cell chemistry, traceability) |
| **Composable ERP** (best of breed) | a core plus the best module for each unit from different vendors, installed one by one | higher: ~0.8–0.9 | **every link between modules relies on P1 and P2**: weak integration means weak features | modules priced and installed one at a time, so it can start small | more vendors, so more support load on Technology; data definitions must be aligned through P2 |
| **Custom build** (own team or outsourced) | built for exactly what the unit asks | up to ~0.95, and **unique features** no package offers (supports differentiation) | relies on P1 and P2 like composable | long lead (3–4 rounds), high delivery risk without skills; low licence cost, high maintenance | slips; key-person risk; no vendor upgrades |
| **Mixes** | e.g. suite core + composable CRM + custom MES | per feature | per feature | per feature | integration between the pieces |

**Customising a package** (suite or composable): each customisation raises one feature by
+0.1 (at most two per module), but adds running cost and a chance that the next vendor
upgrade slips. Laudon's Kennametal case (thousands of customisations, $10M over 13 years
to maintain) is the warning; it can appear as an in-game news item.

**Switching later** (e.g. suite → composable) costs a migration charge plus a round of
lower adoption. This is the textbook's "switching costs", felt directly.

## 3B. Default add-ons (Laudon ch. 7 and 8, pre-selected)

Networking (ch. 7) and security (ch. 8) are in the syllabus but often not taught. They come
**pre-selected** with the items they protect or connect. A student who leaves them in pays
a little more and is protected. A student who removes them to save money meets the reason
they exist. The game explains each in one line, so no chapter knowledge is assumed.

| Default add-on | Comes with | What it does (one line in game) | If removed |
|---|---|---|---|
| Security baseline: multi-factor sign-in, encryption, anti-malware, firewall | every platform feature and application (≈5% of its cost) | stops most common attacks | saves money; raises the team's **exposure score** |
| Backup and disaster recovery | the hosting choice | restores systems within hours after a failure | an outage costs a full round of uptime instead of hours |
| Plant network: Wi-Fi (upgrade: private 5G) | P4 plant connectivity | connects machines and sensors | cannot be removed; 5G raises P4's ceiling for vision and robotics |
| Barcode / RFID tags and readers | inventory and warehouse modules | tracks each lot from dock to line | lot-level tracking need (Inbound L4) stays unmet |
| EDI / extranet document link | supplier portal and B2B ordering | exchanges orders, invoices and shipping notices automatically | suppliers and C1 customers fall back to email and PDF |
| Device management (MDM) | P6 mobile and portal access | lets IT secure or wipe lost phones and tablets | raises exposure |
| IoT device security | P4 plant connectivity | patches and watches sensors | raises exposure |

**Threat events are scheduled, not random** (S6: deterministic rules). For example, a
phishing wave in round 4 and ransomware in round 7. Each event hits only teams whose
exposure is above a threshold. Its cost uses the textbook's expected-loss logic (ch. 8:
probability × average loss), so students can see what removing a default add-on cost them.

**The platform gaps the inventory found are folded into the six features**, keeping six:
data warehouse / data lake → P5; edge computing and the plant network → P4; data governance
and IT standards → P2; security monitoring (a SOC, or one bought as a managed service) → a
P3 option; backup and disaster recovery → hosting (default add-on above).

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

### 7.1 Internal units: five needs each, grounded in Laudon

C1–C3 are core needs, L4–L5 lighter ones. The **lead need** for each strategy (LC low-cost
leadership, PD product differentiation, NF niche focus, CI customer & supplier intimacy)
is always a core need. "Ch." gives the textbook chapters; ★ marks material from outside
the usual eight (1, 2, 4, 5, 6, 9, 11, 12). Sources with chunk ids are in
[11-layered-flow/laudon-inventory.md](11-layered-flow/laudon-inventory.md) §1.

**Each need is met by a feature.** The feature comes from the suite, a composable module,
a custom build or an add-on (§3A). Needs agreed by the user 2026-12-09. Which add-on serves
which need, with platform dependencies, cost and gates: [11-layered-flow/add-ons.md](11-layered-flow/add-ons.md).

| Unit | Core needs | Lighter needs | Lead LC / PD / NF / CI | Ch. |
|---|---|---|---|---|
| **Inbound logistics** | C1 know exact stock on hand · C2 know when supplier shipments will arrive · C3 materials planned to the production schedule (MRP) | L4 track each lot from dock to line (barcode/RFID) · L5 real-time counts by camera (computer vision) | C3 / C1 / C3 / C2 | 2, 9, 11; RFID 7★ |
| **Operations** | C1 plan and schedule production to orders · C2 catch defects on the line (vision inspection) · C3 keep equipment running (predictive maintenance) | L4 live plant dashboard with alerts (operational intelligence) · L5 true cost per cell and pack (bills of materials, costing) | C3 / C2 / C1 / C1 | 9, 11, 12 |
| **Outbound logistics** | C1 pick, pack and ship on time · C2 tell customers where their order is · C3 optimise routes and loads | L4 handle returns · L5 prove where shipped packs came from (traceability) | C3 / C1 / C2 / C2 | 2, 6, 9, 11 |
| **Sales & marketing** | C1 one view of each customer · C2 forecast demand and the pipeline · C3 know customer value and segments (lifetime value, churn) | L4 quotes, configuration and pricing · L5 customers order online (B2B storefront/portal) | C2 / C1 / C3 / C1 | 9, 11, 12; B2B 10★ |
| **Service** | C1 resolve claims and requests fast · C2 trace a failed cell to its batch · C3 customers serve themselves (portal, chatbot) | L4 schedule and route field service · L5 monitor packs in use and service them before they fail | C3 / C2 / C1 / C1 | 6, 9, 12 |
| **Firm infrastructure** | C1 close the books fast on one ledger · C2 budget and financial forecasts with what-if · C3 performance dashboards and the scorecard | L4 spot unusual transactions (fraud, errors) · L5 legal, compliance, ESG and carbon reporting | C1 / C3 / C3 / C2 | 1, 2, 9, 12 |
| **Human resources** | C1 payroll and one employee record · C2 train and reskill staff for new systems · C3 recruit faster | L4 workforce planning · L5 find experts and keep their know-how | C1 / C2 / C2 / C3 | 2, 9, 12 |
| **Technology development** (R&D, product and process engineering, data/analytics, IT) | C1 systems stay up and supported · C2 design and test cells faster (CAD, simulation, digital twin, AI design optimisation) · C3 trusted data and analytics for every unit | L4 share engineering knowledge · L5 share data securely with partners | C1 / C2 / C3 / C3 | 1, 2, 5, 6, 11, 12; security 8★ |
| **Procurement** | C1 purchase orders and invoices match automatically · C2 share forecasts and schedules with suppliers · C3 select and rate suppliers | L4 see tier-2 and tier-3 supply risk · L5 evidence of ethical sourcing of raw materials | C1 / C3 / C3 / C2 | 6, 9; supplier AI 3 |

Technology's support capacity limits every other unit (design/10 §8.6), so neglecting it is
felt everywhere.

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

Answered 2026-12-09: the three customer groups are right; the change charge is $5M for now;
ch. 3 is fine to use; ch. 7 and 8 items come in as default add-ons (§3B).

1. ~~What is "Technology"?~~ Settled 2026-12-09 from the user's source (Umbrex, Porter's
   value chain): **Technology development = R&D, product and process engineering,
   data/analytics and IT**, one unit. Firm infrastructure includes legal and compliance.
2. **The five needs** (§7.1): is there any need or lead-need choice you would swap?
3. **The architecture layer** (§3A) and **default add-ons** (§3B): does this match how you
   want suite, composable and custom to compete?
