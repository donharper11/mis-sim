# 12 — Plan: moving the prototype pages into the live app

**Status:** DRAFT for user agreement (2026-12-09). Planning only; nothing here is built.
Fits the build phases P1–P8 of `design/09-transformation-sim-spec.md` §7 and adds the
hands-on layer (S56–S63c), which spec 09 did not yet cover.

## 1. Where things stand

| | Live app (mis-sim.camdani.com) | Prototype (design canvas) |
|---|---|---|
| What it is | React + FastAPI + Postgres; logins, teams, rounds, scoring, instructor control | Clickable `.dc.html` pages, sample data, no backend |
| Case | Riverside Grocery (`backend/packs/riverside_grocery`), P0 engine | Quellis Energy Systems (P1 case, `design/10-battery-case.md`) |
| Pages | Strategy, Infrastructure/Platform, Applications, Rollout, Review, Debrief, Dashboard, instructor pages | Strategy, Market(place), Data hub, Applications + vendor demos, IT infrastructure + live map, Rollout + go-live room, Training + calendar + lesson, IT Powerhouse + events, Research + interviews + process walks |
| Status | Verified baseline (TODO.md); 21 open items | Design of record for P6 screens; reviewed page by page by the user |

Three facts shape the plan:

1. **The case differs.** Every prototype page is Quellis content. The live engine is
   Riverside-specific in places (`simulation/estate.py`, `simulation/content.py`; PACK-02).
   Quellis has to exist as a case pack before its pages can be live.
2. **P1 is not accepted.** `design/10-battery-case.md` v2 failed independent review 2
   (2026-12-08), and spec 09 S31 paused calibration until P1 is restructured around the
   five-layer decision flow. Pages that make decisions depend on P1 → P2 → P3.
3. **Not every prototype page makes decisions.** Many hands-on views only teach (process
   walks, unit briefs, vendor demos, the sample lesson). Those need content and a page, not
   the engine, so they can move early.

## 2. Rules for the move

- **No sample data shown as real.** Prototype numbers are sample content. A live page shows
  only pack content or engine results; anything not yet modelled is hidden or labelled
  (as CLAUDE.md already requires for adoption share).
- **Content lives in the case pack, not in pages.** Processes (`design/11-layered-flow/processes/*.json`),
  unit briefs, systems inventory, vendor demos, lessons and inbox messages move into the
  Quellis pack and reach the UI through the API. The 2D scene generator stays a build step.
- **Same look as the live app.** Prototype inline styles become `theme.css` classes
  (Atlassian look, Inter, no zebra, wide pop-ups with buttons visible).
- **Motion is optional.** Every animation respects `prefers-reduced-motion` and has a
  step-by-step control (P6 verify).
- **Verification per page:** backend unit tests for new endpoints, browser walkthrough at
  four widths, zero console errors, student/instructor isolation checks.

## 3. The pages, by kind

| Kind | Pages | Needs | Phase |
|---|---|---|---|
| **A. Learning views** (no score effect) | Research: process walks + unit briefs; Applications: vendor demos D1–D3 (read-only replay); Training: sample lesson; Data hub: entity and governance explanations | Quellis content in the pack; read API; React page; small table for per-student progress (walk flags, lesson answers) | Can start once the pack skeleton exists; independent of P2/P3 |
| **B. Decisions** (change the simulation) | Strategy; Infrastructure (estate, swaps, purchase orders); Applications wizard + marketplace + fit-gap; Rollout (sliders, runbook owners); Training calendar (sessions, seats, cover cost); IT Powerhouse programs and events; Data hub (audits, cleaning, governance); interviews (manager questions) | Accepted P1 content; engine rules (P2 segments/KPIs, P3 marketplace, P4 data); decision types and persistence; then the page | P2–P5; the live Strategy/Infrastructure/Applications/Rollout pages are rebuilt, not patched |
| **C. Living layers** (replay real results) | IT live map + month-end replay; go-live room + hypercare queue; quarter report; dashboard charts (UX-01); process walks replaying the team's own systems | Engine outputs per round (loads, incidents, KPI history, causal "why") | P6, after B |

The payoff of C: once a team replaces Excel matching with Oracle Fusion's three-way match,
its procure-to-pay walk replays with that problem gone and the $13,800 overpayment absent,
drawn from its own decisions.

## 4. Order of work

**Decided 2026-12-09 (user):** D1, Quellis **replaces** Riverside ("we have been working with
Quellis … it can replace it"). D2 (user, 2026-12-09): **individual work is excluded from scoring
for now.** The playthrough is team-based; scoring individual hands-on work needs careful
planning (how individual work rolls up to a team, free-riding, absent members) before anything
counts. Walks keep saving per-student progress with no score effect. A scoring design is a
separate, later piece of work; the recommendation on file (score checkable judgments, reading
view-only, about 15–20% of the grade) is input to it, not a decision. The user also asked to wire things up and make them live now (no students active):
the Research process walks went live first (S65), ahead of the pack swap. Next (user,
2026-12-09): the Quellis swap.

**Step 0 — two decisions from the user (blocking):**
- D1: Quellis **replaces** Riverside as the live case, or is **added** as a second pack
  (PACK-01, "second industry", is still pending). The prototype assumes Quellis is the case.
- D2: which hands-on activities count toward a team's score (spotting problems in a walk,
  interview choices, training timing), and which stay learning-only.

**Step 1 — P1 rework and pack skeleton.** Rework design/10 for S31 and pass independent
review. In parallel, a Quellis pack skeleton holding the content-only parts: units, people,
systems inventory with product IDs, processes, vendor demos, lessons, inbox messages.
PACK-02 removes Riverside assumptions from the loader so a second pack can load.

**Step 2 — Wave 1, learning views (kind A).** Shared React components first:
`ProcessScene` (SVG scene + moving parts from process JSON), `SystemsStrip`,
`DataCycle`, `WalkStop`, `DocViewer`. Then Research process walks (all four processes), unit
briefs, vendor demos, the sample lesson. Migration: `learning_progress` (user, instance,
item, state JSON). Students get real value before the engine work lands.

Status 2026-12-10: those three demos and their fit-gap checklists now ship in the Quellis
pack at `learning/vendor-demos.json`, served by `GET /api/instances/{id}/learning/demos`,
and drawn on the Applications page above the existing decision form. Progress items are
`demo.d1`, `demo.d2`, and `demo.d3`. They do not score. A pack with no demo file leaves
Applications as the decision form only.

Status 2026-12-10, sample lesson: TR-01 New system basics (three receiving screens and
three questions) is in the Quellis pack at `learning/lesson.json`, served by
`GET /api/instances/{id}/learning/lessons`, and drawn at `/lesson`. Progress is
`lesson.tr-01`. The score is the student's and does not change the team result. The
training calendar stays out of this slice.

Status 2026-12-10, data hub: the explanations (records, where the data lives, and
governance rules as text) are in the Quellis pack at `learning/data-hub.json`, served
by `GET /api/instances/{id}/learning/data-hub`, and drawn at `/data`. Progress is
`data.hub` and stores only which tab the student last opened. It does not score.
The query console, the supplier clean-up, paid audits, and rule switches stay out.

Status 2026-12-10, process walks: plan-to-produce (batch B-2054) and issue-to-resolve
(claim CL-118) now ship beside procure-to-pay and order-to-cash. Same API, same page.
Progress items are `walk.ptp` and `walk.i2r`. The spot count on the page is that
student's. It does not change the team result.

Status 2026-12-10, unit briefs: the nine Quellis units are the first section of Research
(order: unit brief → process map → walk). Built by `design/11-layered-flow/units/build_briefs.py`
from the four walks (head, role, inputs, outputs, systems, steps) and design/10 §3.1–3.2
(headcount, system users, KPIs with start and best values); shipped at
`learning/unit-briefs.json`, served by `GET /api/instances/{id}/learning/unit-briefs`. The
walks' staff figures now match design/10 (they had drifted: e.g. inbound logistics 60 → 36).
HR has no walk and no named head in the case; its brief says so. Wave 1 is complete except the
data-hub query console and supplier clean-up and the training calendar (kind B).

**Step 3 — Wave 2, decisions (kind B)** following P2 → P3 → P4 → P5. Each decision page
moves when its rules exist: Strategy and Infrastructure first (P2), Applications and
marketplace (P3), Data hub (P4), Training calendar, Powerhouse, Rollout and interviews
(with AI-01).

**Step 4 — Wave 3, living layers (kind C)** in P6, then calibration and the full rehearsal
(P8, REHEARSAL-01).

## 5. Rough size

| Item | Size |
|---|---|
| Step 0 decisions | user, short |
| P1 rework + review | L (content), already a planned phase |
| Pack skeleton + PACK-02 loader work | M |
| Wave 1 shared components + four process walks + briefs + demos + lesson | L |
| Wave 2 | XL: the engine phases P2–P5 dominate |
| Wave 3 | L |

S < 1 day · M 1–3 days · L about a week · XL several weeks.

## 6. What changes in the prototype meanwhile

The prototype stays the place to design and review pages. Content written for it (the
process JSON files) is written once and reused by the live app, so the order-to-cash walk
now being built is not throwaway work.
