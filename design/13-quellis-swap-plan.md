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
- headless games (`games.py`) read a per-pack fixture (`GAME_FIXTURES`); Quellis gets one in Q5.

Kept, with Quellis expected to reuse them: the engine's fixed role keys `identity_access`,
`client_access`, `failover`, `compute_capacity`, `backup_recovery`; sponsor archetypes
`c_suite`/`finance`; the casepack validator's closed lists (14 archetypes, 7 review areas,
10 action types, 11 precondition types, 5 watch metrics). Seeds and the demo cohort still name
Riverside: that is Q4.

## 4. Risks

- **Calibration debt.** Riverside's numbers were tuned over many rounds of review; Quellis
  starts uncalibrated. Q5 is where it becomes fair to play; until then the demo is playable but
  not tuned.
- **Fixed engine role keys** (`identity_access`, `client_access`, `failover`): Quellis must
  reuse them or Q0 must make them pack-named.
- **Legacy `TeamState` path** (`app/engine`, `app/round`, seeds, the "1.4 pin") stays
  Riverside-only; scoring and events still flow through it, so Q4 tests must cover a Quellis
  round end to end.
