# 13 — Quellis swap plan: Quellis replaces Riverside as the live case

**Status:** PLAN, 2026-12-09. User decision D1 (design/12): Quellis **replaces** Riverside.
User decision D2: individual hands-on work is **not scored** for now (team-based play).
Evidence: inventory of the pack contract by an independent agent, 2026-12-09 (summarised below,
with file:line references checked against the tree at commit dc70893).

## 1. Approach

Author Quellis as a case pack in the **same pack format** the live engine reads
(`backend/packs/<key>/`: casepack YAML files plus `runtime.yaml`), so Quellis is playable on
today's engine. The battery case's own market model (design/10: segments, 4P ideals, KPIs
K1–K23) is a later engine phase (P2) and is not a precondition for the swap.

Riverside stays in the repo **only as a frozen test fixture**: about 33 test and check files
point at `packs/riverside_grocery` and pinned figures; deleting it would break them for no
gain. Live instances and the demo cohort move to Quellis.

How Quellis maps onto the engine's concepts:

| Engine concept | Riverside | Quellis |
|---|---|---|
| Capabilities (7, demand per round) | order fulfilment, inventory, … | the end-to-end processes and their support: procure-to-pay, plan-to-produce, order-to-cash, issue-to-resolve, financial close, product data, customer and supplier collaboration (final list in Q1) |
| Catalog items (applications) | order app, POS, … | named products with IDs: Oracle Fusion SW-111, Salesforce SW-126, WMS SW-120/121, TMS SW-124/125, MES, QMS, … |
| Platform services | compute, network, backup, … | Quellis infrastructure: data centre, SQL Server 2016, network, identity, backup, cloud tenancy |
| Initial estate | 2011 POS, order DB, … | Sage 300 SW-100, Excel SW-040, Outlook SW-035, SQL Server 2016 stock DB, paper |
| Org units (people affected) | stores, warehouse, … | the nine Quellis units (SM, OP, OL, FI, PR, IL, SV, TC, HR/IT as needed) |
| Stakeholders / personas | Tom, Dana, … | unit managers: Leila Haddad, Priya Nair, Tom Becker, Grace Liu, … |
| Events | grocery incidents | the process problems already authored in the walks (double quote, credit check, short shipment, DG hold, overpayment) and plant incidents |

## 2. Phases

| Phase | Work | Size | Live change |
|---|---|---|---|
| **Q0** | PACK-02 code generalisation while Riverside stays green: drop the fixed 131-leaf count; pack-driven demand units; hiring/communication options, tier sets and the stakeholder list read from the pack; remove the `CAPABILITIES` fallback; TCO lookups (`compute_pool`, `backup_recovery`, `basic`) by role or named in the pack; delete or generalise the dead runtime generator (`content.py:82-329`); `games.py` plan profiles from a fixture. Full test suite green | 2–3 days | none |
| **Q1** | Quellis content files: capabilities, entities, catalog, platform, strategies, stakeholders, personas, labels, questions, preferences, `pack.yaml` (initial state passing E14). Iterate against the casepack validator to zero errors | 4–6 days | none |
| **Q2** | `runtime.yaml` via a pack-agnostic generator (capacities, drivers, units, initial estate, preference rules and dispositions, provenance and units for every number) until the runtime loader passes | 3–4 days | none |
| **Q3** | Events, watch rules, obligations, policies until zero validator warnings (W08: enough events for every strategy) | 2–3 days | none |
| **Q4** | Seeds and tests: demo cohort, readiness script and isolation twin on Quellis; Quellis decision fixture; portability and six-round replay tests. Register the pack, rebind the demo instances, deploy | 2–3 days | **yes: the demo moves to Quellis** |
| **Q5** | Calibration (PACK-04): seeded six-round rehearsals (competent, median, negligent), causal explanations checked, numbers moved only on evidence | 3–5 days | content updates |
| **Q6** | Move the Quellis learning content (process walks) from the frontend into the pack, served by the API | 1 day | none visible |

Total about 3–4 weeks of focused work. Order is strict through Q4; Q5 and Q6 can overlap.

## 3. What stays out

- Scoring of individual hands-on work (D2). A separate scoring design comes first.
- The design/10 market model (segments, 4P ideals, Bass adoption share): engine phase P2.
- The decision pages from the prototype (marketplace, training calendar, IT Powerhouse): after
  Q4, on top of the Quellis pack (design/12 wave 2).

## 3a. Q0 result (2026-12-09)

Done, full backend suite green (839 + 2 new portability tests):
- runtime loader: no fixed 131-leaf preference count (one disposition per authored leaf, any
  number); demand units come from the pack's capabilities plus generic units; support and
  integration tier ideals come from the pack's tiers; hiring and communication options are any
  snake_case keys (at least one each).
- no Riverside capability fallback in checkpoint validation (key shape only without a pack;
  live callers always bind through `RuntimePackV1`).
- TCO estimates find services by role (`compute_capacity`, `backup_recovery`) and use the
  pack's first integration tier, not Riverside keys.
- the dead Riverside runtime generator (250 lines) is deleted.
- headless games (`games.py`) read a per-pack fixture (`GAME_FIXTURES`); Quellis has a renamed copy (Q1), and Q5 replaces it.

Kept, with Quellis expected to reuse them: the engine's fixed role keys `identity_access`,
`client_access`, `failover`, `compute_capacity`, `backup_recovery`; sponsor archetypes
`c_suite`/`finance`; the casepack validator's closed lists (14 archetypes, 7 review areas,
10 action types, 11 precondition types, 5 watch metrics). Seeds and the demo cohort still name
Riverside: that is Q4.

## 3b. Q1–Q2 result (2026-12-09)

Q1 and Q2 were done together: `backend/scripts/build_quellis_pack.py` generates
`backend/packs/quellis_energy/` (content files and `runtime.yaml`) from Riverside's validated
numeric skeleton. Casepack validator: 0 errors, 0 warnings. Runtime loader: passes. Full backend
suite: 853 passed, 48 skipped. Edit the script, not the generated YAML.

What the generator does:
1. Renames every case key with a context-aware walk. Org units are handled apart from
   capabilities because Riverside reuses `store_operations`, `marketing_sales` and `service` for
   both. JSON-pointer segments in the runtime registry and `initial_<product>` asset ids are
   renamed too.
2. Rewrites the wording students see: labels, event messages, personas (voice, stance,
   fallback), the narrative, needs-attention items and review warnings.
3. Overrides Quellis facts (`facts=True`): company (614 people, 4 sites, $60M revenue),
   system users per application (design/10 §3.1), a new `supplier` entity (procure to pay
   needs supplier data; the supplier portal and Oracle Fusion own it), and procure to pay
   placed in inbound logistics.
4. Writes the headless-game fixture `tests/fixtures/quellis_v1_decisions.json`.

| Riverside | Quellis |
|---|---|
| order_fulfilment | order_to_cash |
| store_operations (capability) | plan_to_produce |
| financial_reporting | record_to_report |
| marketing_sales (capability) | procure_to_pay |
| customer_insight, service, firm_infrastructure | same keys; service is labelled "Issue to Resolve (Service)" |
| org units store_operations, warehouse, finance, firm, marketing_sales, service, it | operations, inbound_logistics, finance, all_staff, sales_marketing, service, technology |
| pos_system_2011, order_mgmt_v42, centraline_im7, accounting_package | line_terminals_2014, sage_300_orders (SW-100), blue_yonder_wms (SW-121), sage_300_ledger (SW-100) |
| store_spreadsheets, customer_database, service_desk, erp_suite | plant_spreadsheets (SW-040), salesforce_crm (SW-126), service_cloud (SW-129), oracle_fusion (SW-111) |
| ecommerce_site, order_db_cluster, nosql_database, store_back_office_pc | supplier_portal (SW-073), sql_server_2016 (SW-042), cloud_database (SW-043), plant_floor_pcs (SW-010) |
| next_gen_firewall, analytics_workspace | perimeter_firewall, bi_workspace |
| entities order, inventory, product, sale, service_ticket | sales_order, stock, part, production_record, warranty_claim (+ new supplier) |
| personas Tom Beckett, Dana Ruiz, Centraline, Maya Oduya, Lena Hart, Rob Alderman, Priya Shah, Sam Okoro | Tom Becker, Grace Liu, Linecraft Systems, Dana Okafor, Ana Petrova, Victor Hale (CEO), Helen Brandt (auditor), Ines Moreau (Voltway) |

Kept unchanged: platform service keys, strategies, policies, stakeholder archetypes, engine role
keys. `provenance.note` text keeps Riverside's history on purpose; students do not see it.

How the port is proven (`backend/tests/test_quellis_pack.py`, 12 tests):
- A skeleton build (names and wording only, `facts=False`) plays all four test teams for six
  rounds, and every number matches Riverside. Renames in that build keep Riverside's sort order
  because the engine breaks ties by key name (`graph.serving_path` takes the shortest, then
  alphabetically first, path). With the real Quellis names a different node can win a tie, for
  example recovery time 8 h instead of 12 h in one event. That is correct engine behaviour, and
  Q5 calibration covers it.
- The shipped pack validates clean, plays six rounds under every strategy, has no grocery
  wording in its labels, and carries the Quellis facts.

Still Riverside-shaped until Q3–Q5: event and watch-rule thresholds, all costs, capacities and
demand curves (Riverside numbers under Quellis names), and the decision fixture plans.

## 3c. Q3 result (2026-12-09)

Events, watch rules, obligations and policies: validator 0 errors, 0 warnings (W08 included).
- **Messages fit their sender.** Riverside bound each event to a persona, and the Quellis
  personas now hold different jobs. So each message was rewritten for whoever sends it, tied to
  a walk where possible. Examples: Tom Becker on the pick list that said 400 when Luis found
  388; Grace Liu on stock she cannot value; auditor Helen Brandt on Line 2 dates promised from
  an editable sheet. The senders are unchanged, so no numbers move.
- **Three Quellis events from the order-to-cash walk** (facts build only). Costs and losses
  are authored in Riverside's ranges; Q5 calibrates them.

  | Event | Sender | Opened by | Loss | Fund |
  |---|---|---|---|---|
  | `dangerous_goods_hold`, truck held 2 days over the UN3480 form (step 7) | Tom Becker | order-to-cash capacity warning | $15,000 | $8,000 |
  | `cash_in_suspense`, $12,767 gap from Voltway's payment (step 9) | Grace Liu | close availability warning | $12,767 | $7,000 |
  | `two_quotes_one_order`, two quotes for the same 400 packs (steps 1–3) | Ines Moreau (Voltway) | customer data warning | $8,000 | $9,000 |

  In the 16 scripted games the truck hold fires 16 times and suspense 12 times. Two quotes
  never fires because no scripted plan opens the customer-data warning; the regulator letter on
  the same signal does not fire either.
- **Scripted plans respond.** Unanswered, the two new losses ($27,767) took the competent
  plan's operating reserve to -$15,567 in round 3 under cost leadership, so the engine
  refused it. The Quellis fixture now funds suspense in round 1 and the truck hold in rounds 2
  and 3, for the two teams that already fund events (`QUELLIS_RESPONSES` in the generator).
  Competent final scores: 0.118 / 0.109 / 0.129 / 0.095 (cost leadership, differentiation,
  intimacy, focus) against Riverside's 0.120 / 0.111 / 0.132 / 0.097. The three control teams
  score 0 under every strategy, as in Riverside.
- Watch-rule thresholds, obligations and policies are unchanged. Thresholds are calibration
  (Q5). The obligation `sale_detail_open_to_all_staff` is renamed
  `production_detail_open_to_all_staff`.

## 3d. Q4 result (2026-12-09): the live demo runs Quellis

- **Seeds.** `seed_cohort` binds section A to `quellis_energy@0.1.0` and section B to
  `quellis_isolation_fixture@0.1.0` (`DEMO_PACKS` in `app/seed/demo.py`). The twin is the same
  case under another key, generated with the main pack, so the two-section isolation checks
  still compare two different registered packs. Only instructors see its display name,
  "Quellis Energy Systems (isolation twin)".
- **Live switch.** `scripts/switch_demo_to_quellis.py` (dry run by default) refuses any
  instance with play on it: a team past round 1, a non-empty sheet, a checkpoint after round
  0, a schedule, hosting platforms or legacy rows. It deletes the initial run rows, binds
  through `InstanceService.bind_pack` and reinitializes the teams. Rehearsed in
  `tests/test_switch_demo_to_quellis.py`.
- **Production, 2026-12-09.** Release 1131f98 (database backed up first:
  `~/backups/mis-sim/mis_sim-20261209-155438-pre-1131f98.dump`). Production was untouched
  (four teams at round 1, empty sheets, no results). The switch registered both packs and
  moved instance 1 (riverside_grocery) and instance 2 (m2_isolation_fixture) to Quellis; all
  four teams are open in round 1.
- **Verified live.** As one student per section, all 10 student endpoints return 200 with no
  grocery wording. The seven student pages render with no console errors. The Applications
  page lists Line data terminals (2014), Sage 300 order entry and accounting (SW-100), Excel
  planning and stock sheets (SW-040), SQL Server 2016 (SW-042) and Plant floor PCs (SW-010).
  The research walk proof passes.
- **Fixed on the way.** The dashboard unit cards gave every unit the whole firm's rollout list
  and the average adoption (this pre-dated Quellis). Each unit now shows only the
  applications it uses, e.g. Finance: "Sage 300 accounting (SW-100): 21 of 35 trained,
  process partial".
- **For the next pack version (0.1.1, with Q5):** runtime unit labels are the keys with
  spaces ("sales marketing"); give them proper names. The org units are still Riverside's
  seven (Quellis has nine value-chain units; outbound logistics, procurement and HR have no
  unit of their own). A content change needs a version bump and a rebind of the live
  instances, so generalise the switch script to "untouched instance → new pack version".

## 3e. Q5 result (2026-12-09): pack 0.1.1, rehearsals, explanations

**Evidence used.** design/10 §3.1 (units, headcount, system users) and the two process walks
(which unit does each step in which system). design/10 §7 prices and §10 budget belong to the
P2 market engine (ten quarterly rounds; "buy" capex is implementation cost, while here SaaS is
subscription only). They do not map one to one onto this engine; see "Money" below.

**Pack 0.1.1 (both Quellis packs).**
- Nine units: Inbound logistics, Operations, Outbound logistics, Sales and marketing, Service,
  Firm infrastructure (finance), Procurement, Technology, plus All staff for the firewall.
  Products sit with the unit the walks show using them, with design/10 system users: Sage 300
  order entry → Sales and marketing 30 (o2c step 3); SQL Server stock database → Inbound
  logistics 30 (p2p step 6); Blue Yonder WMS → Outbound logistics 22 (o2c steps 6–7);
  supplier portal → Procurement 14 (p2p step 2); cloud database → Technology 16. Human
  resources has no product in this catalog, so no unit yet (an HR system is a catalog
  addition). Unit labels are proper names.
- The warehouse-system event now speaks of pickers, not receivers.

**Rehearsals** (`test_quellis_rehearsal_orders_competent_median_negligent`; the median plan is
the competent plan with basic training and no process redesign or communication). Final firm
scores:

| Strategy | Competent | Median | Negligent (all tech, no org) | Do nothing |
|---|---|---|---|---|
| Cost leadership | 0.115 | 0.071 | 0 | 0 |
| Differentiation | 0.108 | 0.063 | 0 | 0 |
| Customer and supplier intimacy | 0.127 | 0.077 | 0 | 0 |
| Focus | 0.094 | 0.056 | 0 | 0 |

The median team lands at about 60% of competent, so organisational effort is graded, not a
cliff. The competent curve dips in rounds 2–3 (disruption) and recovers. Negligent and
do-nothing both score 0 on the firm score; they differ only on the customer perspective
(0.70 against 0.50 under cost leadership).

**Explanations, checked in the browser.** The readiness proof plays six rounds on the Quellis
cohort and passes (routes at four widths, saves, lock, six advances, report, zero errors). The
debrief showed raw keys and code words ("order to cash … Throttled by mgmt", "Revenue basis:
10000000", "Operating margin: 99%"). Now it shows the pack's labels ("Order to Cash", "Issue to
Resolve (Service)"), "Limited most by management", dollar amounts, and "Revenue kept after IT
costs and losses" (it was never an operating margin; Quellis's is 5.2%).

**Open, needing a decision (engine or economics, not pack content):**
1. *Money.* Riverside's IT wage ($31k per FTE per round) already matches design/10's developer
   ($30k), but its budget is a sixth of design/10's ($250k against $1.5M per round) and its
   product prices are a twelfth to a twenty-fourth. Scaling all money uniformly changes no
   firm score (tested ×5). Adopting design/10's ratios would make staff cheap relative to
   software: a rebalancing, not a calibration.
2. *Financial perspective.* It compares IT cost with whole-firm revenue ($10M per round), so it
   sits at 0.99 for every team and cannot separate good play from bad.
3. *Firm score scale.* The best rehearsal reaches 0.127 of 1; the controls all show 0%.
4. Revenue per round is $60M ÷ 6 rounds = $10M; design/10 has $15M per quarter.

## 3f. Q5 calibration (2026-12-09): pack 0.2.0

The four open calibration items from §3e are fixed, by trial and error on the rehearsal
(user, 2026-12-09: "whatever it takes to fix the calibration issues").

**Why scores were tiny and controls were exactly 0.** Management is gated on governance:
a process with no owner and no sponsor realised 0. The competent script named owners for
only two of seven processes, and the controls named none, so their firm score was 0.

**What changed** (all opt-in pack blocks in `pack.yaml`; Riverside has neither block and
replays unchanged):

| Item | Fix |
|---|---|
| Flat zero bottom | `scoring.ungoverned_management_factor: 0.3`: an unowned process runs at 30% of its management quality instead of 0. `scoring.realised_exponent: 0.5`: realised = (tech x org x mgmt)^0.5, so one weak term no longer crushes the product; any zero still zeroes the process. |
| Competent plan | Names an owner and a sponsor for the other five processes in round 1 (`COMPETENT_GOVERNANCE`). |
| Revenue per round | `economics.rounds_per_year: 4`: $60M a year is $15M a round. |
| Financial perspective | Business P&L: margin = 5.2% (design/10) − IT run-rate growth − event losses + Σ capability benefit x realised (design/10 §5 savings, $1.28M a round at full). The perspective is margin / 10% target, clamped 0..1. Debrief shows "Operating margin x% (target 10%)" and "Value from processes". |
| Money ratios | Every amount x6 (budget $1.5M a round on average, design/10 §10) except wages ($31k) and the walk's $12,767 suspense gap. |

Four processes (customer insight, procure to pay, service, firm infrastructure) still have
no serving path at the start: Quellis really has no CRM, supplier portal, claims system or
identity platform, so they stay at 0 until a team buys one.

**Rehearsal, round 6** (firm score / operating margin):

| Strategy | Competent | Median | Negligent | Do nothing |
|---|---|---|---|---|
| Cost leadership | 0.40 / 6.5% | 0.35 / 6.1% | 0.08 / 4.0% | 0.09 / 4.8% |
| Differentiation | 0.25 / 6.4% | 0.20 / 6.1% | 0.04 / 4.0% | 0.03 / 4.8% |
| Customer and supplier intimacy | 0.37 / 6.5% | 0.32 / 6.2% | 0.07 / 4.0% | 0.06 / 4.8% |
| Focus | 0.23 / 6.4% | 0.18 / 6.1% | 0.04 / 4.0% | 0.03 / 4.8% |

All plans are affordable. Negligent (technology without organisational work) earns less
margin than doing nothing: it pays the run-rate and gets little of the value. Tests:
`test_quellis_rehearsal_orders_competent_median_negligent`, `test_quellis_starting_margin_is_the_case_margin`,
`test_quellis_money_is_on_the_case_scale`.

## 3g. Q6 result (2026-12-10): process walks come from the pack

- The authoring source stays `design/11-layered-flow/processes/` (procure-to-pay, order-to-cash, the two floor plans, and the shared moving parts). `scene.py` stays the build step for the drawings.
- `build_quellis_pack.py` copies those files into `learning/` on both Quellis packs when it writes a facts pack. The casepack loader does not read that directory, so the pack digest does not change and the live instances do not need a new version or a rebind.
- `GET /api/instances/{id}/learning/walks` returns the walks for the pack the instance is bound to. A pack with no `learning` directory, including Riverside, returns an empty list. A registered path outside the pack root is refused.
- The Research page reads that response. Progress is still saved per student as `walk.p2p` and `walk.o2c`, with no score effect (D2).

## 3h. HR unit and systems (2026-12-10): pack 0.3.0

User decision 2026-12-10: HR sits inside firm infrastructure (HR is a support activity), not a
new eighth process.

| Item | Value |
|---|---|
| Unit | `human_resources`, "Human resources", 12 people (design/10 §2) |
| Products | Workday HCM (SW-132): $350k to buy, $40k a round. SAP SuccessFactors (SW-133): $300k, $40k a round. SaaS, 2-round lead (design/10 §6 option 6; case-scale amounts, added after the x6 money scaling) |
| Role | Both fill a new `employee_records` role; firm infrastructure now requires it. Quellis starts with HR in spreadsheets, so nothing fills it at the start |
| Value | Firm infrastructure benefit $50k -> $170k a round: + design/10 K20 turnover saving (15 fewer leavers a round x $8k) |
| Left out | "LMS subscription only": it holds training records, not employee records |

Rehearsal: the scripted plans never make firm infrastructure work, so §3f's numbers are
unchanged. The competent plan plus an HR system bought in round 1, then made primary, trained
and redesigned on arrival in round 3: firm infrastructure 0 -> 0.56, round-6 firm score
0.40 -> 0.44, margin 6.5% -> 6.9%. Buying without the rollout leaves it at 0 (no primary
deployment). Tests: `test_quellis_hr_unit_and_systems`, `test_quellis_hr_system_rollout_lifts_firm_infrastructure`.

## 3i. Two more process walks (2026-12-10)

Plan-to-produce and issue-to-resolve join the Q6 path. Authoring source is still
`design/11-layered-flow/processes/` (`ptp.json`, `i2r.json`, and their floor plans).
The loader order is procure-to-pay, plan-to-produce, order-to-cash, issue-to-resolve.
Progress items are `walk.ptp` and `walk.i2r`, per student, with no effect on firm score.
The page's "Problems spotted" count is that student's own check.

## 4. Risks

- **Calibration debt.** Riverside's numbers were tuned over many rounds of review; Quellis
  starts uncalibrated. Q5 is where it becomes fair to play; until then the demo is playable but
  not tuned.
- **Fixed engine role keys** (`identity_access`, `client_access`, `failover`): Quellis must
  reuse them or Q0 must make them pack-named.
- **Legacy `TeamState` path** (`app/engine`, `app/round`, seeds, the "1.4 pin") stays
  Riverside-only; scoring and events still flow through it, so Q4 tests must cover a Quellis
  round end to end.
