# MIS Simulation — student guide

Updated 2026-12-25 for the current **ten-round transformation case** (`quellis_transformation`
0.9.0; the 0.9 competitive cockpit applies to the 0.9.0 section). Your instructor supplies
the site address, student ID, password and round deadlines. Demo credentials for local
rehearsals are listed separately in `demo-accounts.md`. If you forget your password, ask
your instructor to reset it to your student ID; self-service password change is not
available.

## Your task

Manage the inherited IT estate of **Quellis Energy Systems** over **ten rounds**. Quellis
makes lithium-ion cells and battery packs and runs on inherited systems such as Sage 300,
Microsoft Excel/Access, Microsoft Exchange and SQL Server. You will decide where to invest
in shared enterprise infrastructure and department applications, what training and rollout
support to provide, and how to respond to operational and data problems.

Technology creates business value only when people can use it and management makes
coherent decisions. Buying more software alone does not guarantee a better result.

## Start a round

Sign in with **Student ID** and **Password**. If you belong to more than one section,
choose your class section. Confirm the team, budget and round in the header (for example,
**Round 1 of 10**). The first login opens a one-time **Orientation** modal with the task and
where to find opportunities; dismiss it to start work.

Decisions are shared by your team. Coordinate saves: another member may change the plan
while you are editing. If a save reports that the round changed, reload before continuing.

## Navigation

Sidebar order in 0.9: Dashboard, Enterprise map, AI coach, Decisions (Strategy, IT infrastructure, Applications, Data quality & governance, Training, Rollout, IT Powerhouse, IT Lab), Ethics & challenges, Marketplace, Business Units.

- **Dashboard** — four tabs: **Overview** (Firm index, Trend, Balanced Scorecard, Industry
  Overview), **Industry** (clean firm-only Industry Board), **Stakeholders** (trend charts
  for the active firm) and **Reports** (unit KPIs current vs target, score, share, profit,
  statements, adoption and suppliers, plus grounded narration after a close).
- **Enterprise map** — live picture of systems, units, costs, flows, dependencies and
  blockers. Click any node to open its details; click another node to switch.
- **Ethics & challenges** — the Chapter 4 ethics and social challenges that arrive with
  each round: 13 in total across rounds 1–10 (1, 1, 2, 1, 1, 1, 2, 1, 2, 1). They accumulate
  as rounds advance, and unanswered challenges stay open. Responses are saved for your
  **team**, not for an individual student: any team member's saved response applies the
  tradeoff to the shared firm when the round closes, and optional notes are non-scoring
  narration. Challenge responses are not separately graded per student; the instructor's
  grade comes from the team result (with instructor overrides). The old authored manager
  request messages are hidden in 0.9.0, and there is no navigation badge.
- **Business Units** — **Business Unit Profiles** and **Department briefs** (what each unit
  does, what it uses today and what it is judged on) and process walks for Quellis.
- **Strategy** — the competitive strategy your team intends to follow.
- **IT infrastructure** — shared enterprise infrastructure: platforms, data foundations,
  Integration, MDM, collaboration/email and knowledge/content.
- **Applications** — department applications such as ERP, MES, SCM, CRM, HR, BI/OLAP,
  Department data mart and AI use cases.
- **Training** — training plans for both new systems and existing systems you inherited or
  already own.
- **Rollout** — rollout and cut-over plans for **new systems only**.
- **Marketplace** — the shared catalogue for options and hiring actions.
- **Data quality & governance** (under **Decisions**) — audit and cleanse data entities,
  see which applications depend on each entity, and set enterprise data governance policy.
- The former standalone **Debrief** page has been removed; its explanations are in
  **Dashboard → Reports** (the old `/debrief` link opens Reports).

## Costs and availability

- **Capital cost** is paid in equal parts over the system's lead time, starting in the
  round you commit.
- **Operating cost** is recurring every round from go-live.
- Sliders for shared add-ons position the level of cost and effect; they are not arbitrary
  budget fields.
- A system with a lead time is not available immediately. Watch its status in the plan and
  on the Enterprise map.
- Some options are blocked until their prerequisites are live (for example, a warehouse or
  lake for analytics, a clean data store for forecasting, or an MES/ERP/CRM for certain AI
  use cases). The Enterprise map shows these dependencies and blockers.

## Work through your decisions

1. **Read the situation:** open Dashboard (Overview, Industry, Stakeholders and Reports),
   Business Units > Department briefs and walks, then use **Enterprise map** to see what you inherited
   and what is missing. Use the reports to identify firm-wide gaps rather than relying on
   a single message.
2. **Choose a strategy:** open **Strategy**, choose the approach your team intends to
   follow, and save it. Use the strategy to guide your infrastructure, application,
   training and rollout choices.
3. **Plan infrastructure and applications:** open **IT infrastructure** and
   **Applications**. Inspect existing systems, available options, blockers, capital cost,
   operating cost and lead time. Choose the system and configure add-on sliders. The
   whole-round estimate updates as you change sliders; saving runs the authoritative budget
   check. Rollout is only needed for new systems; inherited systems already exist.
4. **Plan training and rollout:** open **Training** to train users on new systems or to
   strengthen skills on existing systems. Open **Rollout** to set rollout, training and
   cut-over choices for newly planned systems. Check the costs shown; they come from the
   selected options.
5. **Use Marketplace and Data quality & governance:** Marketplace exposes the shared
   catalogue and hiring options. Under Decisions, **Data quality & governance** records
   audits and cleansing on data entities, shows the applications that depend on each entity,
   and sets enterprise-wide governance policy. Use it when data quality blocks a capability
   or the Enterprise map shows a data dependency.
6. **Review before the round locks:** check the budget and whole-round estimate in the
   headers and save each screen. You can return and edit while the round is open. A warning
   is teaching information; read it and adjust the plan if needed.

## Lock and review the outcome

Your instructor (or the round deadline) locks the round. When the round is locked, editing
is closed until the instructor advances or reopens it. If you save while another member
changed the plan, reload to see the current sheet before continuing.

After the instructor advances the round, open **Dashboard → Reports** and read the
score, share, profit, statements, adoption, suppliers and unit KPIs together (with
narration when available). Use Overview, Industry and Stakeholders for the quick trend,
then use the Enterprise map to see what still blocks progress next round.

## Discuss with your team

- What business outcome were we trying to improve, and who was affected?
- Did we provide the training, rollout and process support needed to use the technology?
- What recurring commitments and delayed effects did we create?
- Which blocker or warning did we act on or ignore? What evidence connects it to the outcome?
- What did the result teach us about the strategy we chose?

## Current availability

The deterministic ten-round decision, progression and grading workflow is available for
rehearsal and class use, including the 0.9 competitive cockpit: one-time Orientation,
Dashboard tabs (Overview, Industry, Stakeholders, Reports), unit KPIs current vs target,
strategy/objective fit and opening-snapshot reports before the first close. The **AI coach**
page (`/coach`) adds a textbook coach filtered to your course's active chapters. In 0.9.0
the navigation item is **AI coach** and the page shows **Textbook coach** only;
Stakeholder interviews is not part of the 0.9 student view. 0.8 sections keep their
Inbox-era **AI coach & interviews** tab with the 8 authored case stakeholders. AI replies
are non-scoring and never recommend a decision. The 0.9 student Inbox is now **Ethics &
challenges** and contains only the 13 ethics/social challenges; the authored management-level
request messages are hidden. Grounded narration appears inside **Dashboard → Reports**
after a close and links relevant textbook chapters.

AI is optional and may be switched off by your instructor or be temporarily unavailable.
When it is off, the page shows an authored fallback and marks it clearly; narration never
changes a score and never tells you what to buy or which strategy to pick. The coach and
interviews explain concepts and authored stakeholder positions at any time.
