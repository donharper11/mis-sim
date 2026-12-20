# WIRE-05 — Frontend: Situation Brief, stakeholder strip, industry board, explanations

**Wave:** 3 · **Depends on:** WIRE-03 frozen `competition` view payload (and WIRE-04
settled copy/bands where displayed)
**Baseline:** baseline commit + merged WIRE-03
**Author:** wiring dispatch · **Date:** 2026-12-20

## Read first (in full)

- `design/17-competitive-causal-model-spec.md` §1, §7, §8, §10, §11a
- `handoffs/competitive-wiring-2026-12-20/CONTRACTS.md` §4, §6, §7
- WIRE-03 `dod.md`: frozen student `competition` payload shape and record/view keys
- Existing frontend shell/components: `frontend/src/design/DesignScreen.jsx`,
  `frontend/src/components/DesignShell.jsx` + CSS, `dcRuntime.js`,
  `frontend/src/pages/Shell.jsx`, `Debrief.jsx`, Dashboard/Strategy/Applications/Data
  screens and current Playwright proof scripts
- Existing design system/tokens and student-copy rules (GOVERNANCE §2.1)

## Purpose

Give students an intuitive competitive cockpit around the wired causal model: a first-login
Situation Brief, a stakeholder strip, a differentiated industry board, clear
strategy → objectives → portfolio fit feedback, explanation drawers that answer "why did my
decision move (or not move) the score/KPI/share?", and financial statements/debrief views.
All numbers must come from WIRE-03's real payload; no fabricated projections or decorative
decisions.

## In scope

1. **First-login Round-1 Situation Brief**
   - New/updated first-session panel (Dashboard or modal/section within DesignShell):
     company and market context, declared strategy + objectives status (prompt to confirm
     if unset), baseline common BSC index, industry board with firm vs rivals vs incumbents
     and starting shares/postures, budget envelope available, stakeholder strip summary,
     and a short "what to review before Round 1" checklist deep-linking to Strategy, Data,
     Applications, Suppliers/Supply chain, Inbox/challenges, and the plan.
   - Persist dismissal/acknowledgement per user/section only if a stateful flag is needed;
     any table/query must carry `instance_id`. If no persistence needed, keep session/
     derived state and document.
2. **Strategy and objectives causality UI**
   - Strategy selector saves via `model_strategy` (existing sheet flow), shows change
     rules (free R2, one paid change R3–R5, locked R6) and disruption warning.
   - Objectives selector remains ≤3; show **fit/coherence feedback** from real content:
     how well the selected objectives fit the declared strategy, and a business-language
     warning when spread/mismatched ("Your selected objectives pull in different
     directions; this will slow capability adoption and weaken the effect of your
     portfolio"). No raw multiplier keys; show direction/reason, not engine formulas.
   - Strategy/objective changes show consequences in the same way other real decisions do
     (cost/disruption); no decorative controls.
3. **Industry board and common-yardstick BSC**
   - Board shows all teams + two incumbents with differentiated starting shares/postures
     and current round standing; common BSC firm index and perspective scores; peer rank
     and derived competitive advantage label.
   - Each KPI view shows absolute value + peer rank/standing + change vs own baseline;
     drill-down lists drivers. No strategy-specific weights.
   - Segment breakdown of share (Volume OEM, Premium ESS, Service & Industrial,
     Innovation & EV) with incumbent presence.
4. **Stakeholder strip**
   - Customers (4 segments), suppliers (3), employees, internal units, owners/board,
     regulators/community — each tile shows a real status derived from the latest record
     (e.g. customer fill/on-time/share vs baseline; supplier fill/standing/terms;
     employee turnover/trust/training; internal unit adoption vs workaround; owners'
     margin/cash/viability; compliance/audit status) with a link/drawer to detail.
   - Group internal units visually if needed, but data covers all 9; no invented metrics.
5. **Explanation drawers — "Why did this move / not move?"**
   - Attach explain affordances to score, each KPI, share, supplier allocation, and internal
     unit adoption. Use WIRE-03 bridge/diagnostics payload:
     - Share: own move vs rivals vs incumbents vs inertia (+ pool/mix) per segment/total.
     - Demand: pool growth vs share effect.
     - P&L: revenue and cost line bridges, transformation vs recurring operating profit.
     - Score: perspective and KPI contributions; rank movement drivers.
     - Diagnostics rendered in business language: in-flight lag, low strategy/objective
       fit, change overload/fatigue, support shortfall, stalled adoption, unused capacity,
       stockout, excess inventory, supplier tightness/constraint, rival outpace, KPI scale
       floor/ceiling.
   - Order by what the student can act on; use concrete numbers from the payload.
   - No engine keys on screen (no `E`, `A`, `K15`, raw dict keys); map keys to authored
     business labels.
6. **Statements and Debrief**
   - Dashboard/Debrief show round income statement (recurring operating profit, one-time
     transformation/change expense below it, interest, tax, net income), balance sheet,
     and cash flow with a round selector and reconciliation markers.
   - Survival warning/emergency debt callout when present; no game-over screen.
   - Debrief round summary uses real bridges/diagnostics and decision trace: what was
     saved, what went live, what lagged, what moved, what offset it.
   - Pre-advance previews, if displayed, must come from real backend validation/rules
     (budget/gates/coherence) — never fabricated outcome projections.
7. **Copy, responsiveness and proofs**
   - Verbatim student-facing strings documented in `dod.md`; business language only.
   - Existing 0.7/0.8 screens and flows unchanged for those pack sections.
   - Responsive at 1440 / 1280 / 1024 / 720 with no horizontal overflow, readable tables/
     drawers, keyboard-accessible controls; zero console errors.
   - Playwright proof scripts + screenshots for: first-login Situation Brief; strategy
     coherence warning; industry board + stakeholder strip; KPI explanation drawer
     (including a "didn't move because…" diagnostic); statements in Debrief; 0.8 regression
     smoke proving old sections still render old behaviour.

## Out of scope

- Any backend engine/pack/scoring changes (raise findings to WIRE-03/04; do not patch
  around missing data with fake numbers).
- Production binding/switch/deploy.
- New decision semantics not in the frozen WIRE-03 payload/commands.

## Settled decisions

1. All new data comes from WIRE-03's `competition` payload and existing sheet APIs; no
   client-side scoring or synthetic previews.
2. Uses the existing design shell/tokens; new visual patterns need approval.
3. Situation Brief is the first-login experience for 0.9 sections; 0.7/0.8 sections keep
   existing first screens.
4. Internal units stay 9 in data; UI may group them visually only if labels/links stay
   truthful to units.
5. No engine vocabulary in student-facing strings.

## Pre-flight verification register

| # | Claim | Check | Expected |
|---|---|---|---|
| 1 | WIRE-03 merged; payload sample present | inspect WIRE-03 `dod.md` frozen payload; run local API or fixture | baseline/industry_board/stakeholder_strip/latest/history present |
| 2 | Frontend baseline builds/lints | `cd frontend && npm run lint && npm run build` | exit 0 |
| 3 | Existing proof harness conventions | locate current Playwright proof scripts/screenshots paths | command + output recorded |
| 4 | 0.8 regression baseline | run one existing 0.8 design/debrief proof locally | passes before changes |

## Build phases and verify

### Phase 1 — Data plumbing + Strategy/situation surfaces
- Typed/selector mapping from `competition` payload; first-login Situation Brief; Strategy
  `model_strategy` save + coherence feedback.
- **Verify:** local Playwright proof first-login and strategy warn; API/sheet save persists.

### Phase 2 — Industry board, stakeholder strip, explanation drawers
- Common-yardstick board, segments, stakeholder tiles, explanation drawer content from
  bridges/diagnostics (all KPI/share/supplier/unit cases).
- **Verify:** Playwright proofs + assertion that displayed numbers match payload; engine-key
  string scan clean.

### Phase 3 — Statements, Debrief, responsive proofs
- Income/BS/CF views, survival callout, debrief narrative/trace; responsive sweep; 0.8
  regression smoke.
- **Verify:** lint/build; Playwright proofs at 4 widths, zero console errors; screenshots
  attached under `screenshots/WIRE-05-frontend/`; 0.8 regression proof passes.

## Definition of Done (create dod.md)

| Item | Evidence required |
|---|---|
| First-login Situation Brief live on 0.9 sections only | screenshot + proof output |
| Strategy `model_strategy` save + coherence/change-rule UI | proof + network/save evidence |
| Industry board differentiated starts + common BSC + segments | proof + payload match |
| Stakeholder strip all 6 groups with real statuses | proof + payload mapping |
| Explanation drawers for score/KPI/share/supplier/unit incl. "didn't move" diagnostics | screenshots + payload match |
| Statements (IS/BS/CF) + survival callout in Dashboard/Debrief | proof + payload match |
| No engine vocabulary on student strings | scan result |
| Responsive 1440/1280/1024/720 + zero console errors | proof logs/screenshots |
| 0.7/0.8 regression smoke unchanged | proof output |
| Verbatim copy list in dod.md | copy table |

## Handoff / audit

Independent auditor re-runs all proofs on a clean worktree and verifies displayed numbers
against API payload. Final acceptance remains a human/user decision.
