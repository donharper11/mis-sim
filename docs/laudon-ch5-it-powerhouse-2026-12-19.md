# Laudon Ch 5 IT Powerhouse programs — pack 0.8.0 (CURRIC-07)

Date: 2026-12-19. Scope: design/16 slice **C16-6**: restored IT Powerhouse program boosters,
pack-authored program catalogue, structured `model_program` decisions, lifecycle and
diminishing repeat effects, budget/validation, derived non-scoring calendar and Debrief
visibility. The live **0.7.0** pack stays byte-identical and has no program block.

## Pack program catalogue

Pack 0.8.0 adds a `programs` block with eight authored programs from the design/16 table:

| ID | Program | Complement (Table 1.3) | Target | Duration | Cost | Deterministic effect while active |
|---|---|---|---|---|---:|---|
| PB-01 | Process redesign sprint | Organizational | One go-live | 1 round | $0.12M | `capture_bonus` +0.25 for the targeted go-live |
| PB-02 | Decision-rights workshop | Organizational | One unit | 1 round | $0.03M | `capture_bonus` +0.12 for live systems serving the target unit |
| PB-03 | Executive roadshow | Managerial | Firm-wide | 2 rounds | $0.06M | `adoption_bonus` +0.08 firm-wide |
| PB-04 | Power-user bootcamp | Managerial | One unit | 2 rounds | $0.08M | `adoption_bonus` +0.12 for live systems serving the target unit |
| PB-05 | Innovation challenge | Managerial | Firm-wide | 1 round | $0.04M | `alignment_bonus` +0.08 for innovation-aligned systems (fit ≥ 0.5) |
| PB-06 | Technical college partnership | Social | Firm-wide | 2 rounds | $0.10M | Delivery lead −1 round (floor 1) for systems bought while active; staff turnover −0.0015 per active round |
| PB-07 | Vendor implementation partner | Social | One go-live | 1 round | $0.15M | Prevents delivery-risk slip and adds `capture_bonus` +0.20 for the targeted go-live |
| PB-08 | Industry standards group | Social | Firm-wide | 2 rounds | $0.05M | Supplier visibility +0.012 per active round and halves ungoverned data drift |

All effects are pack-driven and bounded (`capture_cap` 1.5, `alignment_cap` 1.35, KPI deltas
≤ 0.5), repeated purchases scale effect by `max(repeat_floor, repeat_multiplier ^ prior_count)`
with provisional values `0.6` / `0.25`, and a program with no live target/condition produces
no effect and records the reason in the round `why`/program rows.

## Decision, timing, budget and validation

- New sheet command `model_program` with required `program` and optional `target` (unit key
  or go-live option key). Commands live in the existing transformation sheet category; no
  new relational tables are required.
- Save replaces/plans the current round's program list. Up to **2 programs committed per
  round**, one purchase per same program per round, repeated across rounds allowed.
- Target validation: firm-wide programs take no target; unit programs require a real unit;
  go-live programs require an option that is live or planned/owned this round.
- Program cost is a one-off operating expense charged from the round's IT budget at close
  and recorded under `program PB-xx`; it is not amortized capex.
- A program committed in round `t` starts at `t+1` for its duration and is derived as
  **Planned → Active → Expired**. Removing a current-round program from the sheet before
  close cancels it at no charge; active programs cannot be cancelled mid-duration.
- Program validation is atomic for over-budget program batches, and `_command_payload`
  preserves the optional `target` field across persisted sheets.

## Model integration

Programs feed existing engine channels rather than a flat score bonus:

- **Capture/alignment/adoption** are applied inside `effective_use` (capture boosts targeted
  go-live/unit systems, adoption boosts target live systems, innovation alignment boosts
  innovation-fit systems).
- **Delivery lead** reductions and PB-07 slip mitigation are applied when a system is bought
  while the program is active (with promised and actual lead kept consistent).
- **KPI effects** (PB-06 turnover, PB-08 visibility) are applied after the KPI rules and
  attributed in `why` as `program_delta`.
- **Governance drift** is reduced by PB-08 during `update_data_quality`.
- Team state adds `programs` (bought round, target, cost, effect multiplier); round records
  and history add program rows (`status`, `effect_note`, `applied`, `effect_multiplier`,
  `works_in`, `target_text`).
- Neutral scripts commit no programs: 0.7.0 and 0.8.0 outputs remain exact, B6 remains
  **81.7% / 49.6% / 24.8%** with grades **0.8173 / 0.4958 / 0.2483**, and **0.7.0 keeps its
  exact digest** `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.

## Restored novice-friendly UI

- **Navigation:** `Powerhouse.dc.html` → `/powerhouse` is restored after Rollout in the
  design-screen sidebar and added to the React AppShell for 0.8.0 sections. 0.7.0 sections
  keep it hidden and show the old fallback if opened directly.
- **Landing:** View programs, Programs on the calendar and Buy a program cards with live
  counts and the round limit.
- **Shop:** all eight programs with Organizational / Managerial / Social filters, cost,
  duration and target kind; program modal shows what it involves, its effect while active,
  real target choices from the team's estate/plan, works-in rounds, budget left after,
  repeat-count note and clear block reasons.
- **Programs table:** Planned / Active / Expired status, target, bought round, works-in
  rounds, cost, effect multiplier, effect note and **Cancel** only for current-round planned
  programs.
- **Calendar:** derived events from real programs and unit state (host, place, invited
  units, phase), no sample records; invitations/attendance are explicitly narrative and
  non-scoring.
- **Rollout and plan screens:** active Powerhouse modifiers are shown as a compact line.
- **Debrief:** new **IT Powerhouse programs** section shows statuses, targets, costs, effect
  multipliers and effect notes.

## Verification

- New backend suite: `tests/test_transformation_programs.py` — **11 passed**: catalogue
  schema/validation, 0.7.0 isolation/neutral parity, command/validation/atomic budget,
  lifecycle + repeat diminishing returns, capture/adoption/alignment targeting, PB-06 lead
  and turnover, PB-07 slip mitigation/capture, PB-08 visibility/drift, view/budget/calendar/
  history and sheet persistence/cancel.
- All transformation suites including the new programs tests: **111 passed**.
- Browser proof `frontend/scripts/prove_powerhouse.py` on a fresh Section O — **11 checks,
  6 responsive measurements, clean diagnostics**: restored nav/landing, eight programs and
  filters, targeted PB-01 plan, 2-per-round limit, cancel and unit target, derived calendar,
  active/no-cancel/repeat 0.60×, active→expired lifecycle and Debrief.
- Regression proofs passed: Ch 2, Inbox, Ch 9, objectives and governance browser proofs;
  0.7.0 company/decision-screen/enterprise-map proofs, 96-check responsive proof, B4 and B6
  rehearsal exact calibration.
- `npm run lint` and `npm run build` passed; pack build validates all four packs.
- Full local backend gate (`make check`): **exit 0 — 1029 passed, 49 skipped, 302 warnings,
  all guards green**. The skipped tests are the Postgres-targeted fixtures that need the
  disposable Postgres URLs; no schema migration is introduced by this work. Evidence logs
  are in [`findings/laudon-ch5-powerhouse-2026-12-19/`](../findings/laudon-ch5-powerhouse-2026-12-19/).

## Deployment record (2026-12-19)

- Code release **`350e5dc`** was deployed with `deploy/deploy.sh`; `deploy/deploy.sh
  --check` confirmed local/production/public in sync and public `/api/health` returned
  `{"status":"ok"}`. Live stamps are verified with `deploy/deploy.sh --check` and
  `/version.json`.
- No section is bound to `quellis_transformation@0.8.0`, so the unbound registry row was
  refreshed from the Ch 1 + 2 + 5 + 6 + 9 digest `7fedd074ad49…` to the combined
  Ch 1 + 2 + 5 Powerhouse + 6 + 9 digest `49cce1f6bc5b…` (full digest
  `49cce1f6bc5b5995e6b76c2a0b5fe44b67abcb7d0037f8d39a7c62233389df2c`).
  `quellis_transformation@0.7.0` stayed at
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.
- Production Sections A/B/C remain on 0.7.0, round 1, active, transformation results 0.
  Evidence: [`findings/laudon-ch5-powerhouse-2026-12-19/production-verify.log`](../findings/laudon-ch5-powerhouse-2026-12-19/production-verify.log).

## Boundaries and next slices

- Next queued: **CURRIC-08 / C16-7** — Ch 5 IT Lab revival (LB-01–LB-04, pending → tested
  → deployed lifecycle, restored `/lab` UI, map integration).
- Remaining: Ch 4 ethics challenges (C16-8), final calibration/proof/deploy/review (C16-9).
- No independent audit/re-audit claim is made for 0.8.0.
