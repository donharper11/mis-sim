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
**Round 1 of 10**). Before the instructor advances the first round there are no results.

Decisions are shared by your team. Coordinate saves: another member may change the plan
while you are editing. If a save reports that the round changed, reload before continuing.

## Navigation

- **Dashboard** — company situation, results from completed rounds, scorecard and trends.
- **Enterprise map** — live picture of systems, units, costs, flows, dependencies and
  blockers. Click any node to open its details; click another node to switch.
- **Research** — unit briefs and process walks for Quellis.
- **Strategy** — the competitive strategy your team intends to follow.
- **IT infrastructure** — shared enterprise infrastructure: platforms, data foundations,
  Integration, MDM, collaboration/email and knowledge/content.
- **Applications** — department applications such as ERP, MES, SCM, CRM, HR, BI/OLAP,
  Department data mart and AI use cases.
- **Training** — training plans for both new systems and existing systems you inherited or
  already own.
- **Rollout** — rollout and cut-over plans for **new systems only**.
- **Marketplace** — the shared catalogue for options and hiring actions.
- **Data hub** — data-quality actions and the business capabilities they unlock.
- **Debrief** — results and explanations after rounds are advanced.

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

1. **Read the situation:** open Dashboard and Research, then use **Enterprise map** to see
   what you inherited and what is missing.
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
5. **Use Marketplace and Data hub:** Marketplace exposes the shared catalogue and hiring
   options. Data hub records data-quality actions on business entities; use it when data
   quality blocks a capability or the Enterprise map shows a data dependency.
6. **Review before the round locks:** check the budget and whole-round estimate in the
   headers and save each screen. You can return and edit while the round is open. A warning
   is teaching information; read it and adjust the plan if needed.

## Lock and review the outcome

Your instructor (or the round deadline) locks the round. When the round is locked, editing
is closed until the instructor advances or reopens it. If you save while another member
changed the plan, reload to see the current sheet before continuing.

After the instructor advances the round, open **Debrief** from the navigation. Read the
firm score, the four perspectives, market results and measures together. Then use the
Dashboard and Enterprise map to see what changed and what still blocks progress next round.

## Discuss with your team

- What business outcome were we trying to improve, and who was affected?
- Did we provide the training, rollout and process support needed to use the technology?
- What recurring commitments and delayed effects did we create?
- Which blocker or warning did we act on or ignore? What evidence connects it to the outcome?
- What did the result teach us about the strategy we chose?

## Current availability

The deterministic ten-round decision, progression, grading and debrief workflow is
available for rehearsal and class use, including the 0.9 competitive cockpit (situation
brief, industry board, stakeholder strip, strategy/objective fit and pre-close explanation
drawers). The **Coach & interviews** page (`/coach`) adds a textbook coach filtered to your
course's active chapters and a stakeholder interview roster; the Inbox conversation still
lets you ask a request's persona for context. The **Debrief** page shows a narration card
that explains the stored causal result and links relevant textbook chapters.

AI is optional and may be switched off by your instructor or be temporarily unavailable.
When it is off, the page shows an authored fallback and marks it clearly; narration never
changes a score and never tells you what to buy or which strategy to pick. The coach and
interviews explain concepts and authored stakeholder positions at any time.
