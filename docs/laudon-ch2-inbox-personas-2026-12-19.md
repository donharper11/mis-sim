# Laudon Ch 2 management levels, Inbox and grounded personas — pack 0.8.0 (CURRIC-06)

Date: 2026-12-19. Scope: design/16 slice **C16-5** (Chapter 2): restored `/inbox` as the
unified request/conversation surface, level-tagged persona roster, authored round requests,
structured response commands that drive real state and KPIs, deterministic grounded persona
replies with optional AI narration, and Debrief visibility. The live **0.7.0** pack stays
byte-identical and keeps its existing hidden-Inbox behaviour.

## What is implemented

### Level-aware persona roster

Pack 0.8.0's `personas.yaml` now carries Chapter 2 roster metadata for all eight Quellis
personas:

- `management_level`: `operational`, `tactical` or `strategic`;
- `unit`, `function`, `role`, `communication_style` and authored `ground_facts`.

Mapping: Tom Becker, Ana Petrova and Ines Moreau are **operational**; Grace Liu, Linecraft
Systems and Dana Okafor are **tactical**; Victor Hale and Helen Brandt are **strategic**.
`PersonaContentV1` gained optional fields with conditional serialization (`exclude_if`
when absent), so **0.7.0 keeps its exact digest**
`76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`, while 0.8.0 includes the
metadata in its pack digest. The authored roster and the transformation Inbox block are
checked against each other in tests.

### Management-level Inbox and authored round requests

The 0.8.0 transformation content carries an `inbox` block with three levels:

| Level | System role | Request focus |
|---|---|---|
| Operational | TPS | shift, stock, quality and data-entry incidents |
| Tactical | MIS / DSS | variance reports, forecasts, vendor and process choices |
| Strategic | ESS | portfolio, strategy, risk, ethics and board-level choices |

Ten authored requests arrive one per round (rounds 1–10), so every 10-round game includes
at least one operational, tactical and strategic request. Each request has a persona, title,
prompt, authored facts and three choices with plain descriptions, cost text and effect text.
Examples: round 1 stock count mismatch (Tom Becker, operational); round 2 margin variance
report (Grace Liu, tactical); round 3 portfolio risk review (Victor Hale, strategic); and
rounds 4–10 covering training records, vendor support, audit evidence, customer delivery
dates, seasonal forecast, growth/resilience and a quality incident.

### Structured response commands and real effects

New command `model_request_response` has `request`, `choice` and optional `note` (max 400
characters for 0.8.0). It is saved in the existing transformation sheet category; no new
relational tables are required. Team state adds `request_responses` (permanent answers) and
`response_effects` (effects for the current round).

When a round closes:

1. All response decisions are validated atomically before any state changes (unknown
   request/choice, future round, duplicate answer, long note or over-budget cost is refused
   with nothing applied).
2. A one-time cost is charged to the transformation budget and spend lines.
3. A bounded data-error correction is applied to the named entity (clamped to the pack's
   data-quality floor/ceiling).
4. Bounded KPI adjustments are applied after the KPI rules run and before market share,
   cost and production effects, so they change real outcomes; the round `why` payload
   records the response delta.
5. The response is stored permanently, cannot be answered again, and is attached to the
   round record/history for the Debrief.

Free-text notes are stored with the response as non-scoring narration; tests prove that
different notes produce identical numeric outcomes. Neutral scripts send no responses, so
0.7.0 and 0.8.0 outputs remain exact (B6 still **81.7% / 49.6% / 24.8%**, grades
**0.8173 / 0.4958 / 0.2483**).

### Restored Inbox and grounded persona conversation

- **Inbox nav is restored for 0.8.0 sections** in the design-screen sidebar and the React
  AppShell (including Debrief). The badge shows live open requests. Pack 0.7.0 sections
  still hide Inbox and show the existing fallback note if opened directly.
- `/inbox` shows management-level cards and counts, filters, arrived requests, request
  detail with authored facts and choice cards, a non-scoring optional note, save status,
  and a grounded **Ask &lt;persona&gt; for context** conversation panel.
- Pending responses can be revised before the round closes, persist across reload, and are
  marked **Saved for round**; after close they show **Answered** and are applied.
- New endpoint `GET /instances/{id}/transformation/persona/{persona_key}` is read-only and
  returns a deterministic authored reply built from the persona's authored ground facts and
  real engine state (round, available budget, open request count, last firm score and
  highest open data error). It never recommends a plan and never changes the score.
- AI providers remain optional and disabled by default. When disabled/unavailable, or when
  a provider violates the no-recommendation policy, the endpoint returns the authored
  fallback with `deterministic_fallback=true`. When a provider is enabled it receives only
  grounding facts and a no-recommendation prompt; its narration is non-scoring.
- **Debrief** adds an **Inbox responses** section showing each answered request by round,
  level/system role, persona, choice, authored effect text and note (marked non-scoring).
- No new top-level navigation beyond restoring Inbox.

## Verification

- New backend tests: `tests/test_transformation_inbox.py` **8 passed** and
  `tests/test_transformation_inbox_api.py` **2 passed** — schema/roster/level coverage and
  0.7.0 digest guard, neutral parity and no-response state, arrived/pending/answered student
  view, cost/data/KPI effects and non-scoring notes, atomic validation refusals, full
  ten-round level coverage and history, deterministic grounded replies, service persistence,
  disabled-provider fallback and optional-provider narration/policy fallback.
- All transformation suites including the new tests: **100 passed**.
- Browser proof `frontend/scripts/prove_inbox.py` on a fresh Section O — **10 checks, 9
  responsive measurements, clean diagnostics**: restored nav/badge/levels, saved response
  with note, pending persistence and persona fallback, round 2 tactical and round 3
  strategic answers, Debrief with all three levels, and Inbox navigation from Debrief.
- Regression proofs passed: Ch 2 system roles/roles proof, objectives, governance, Ch 9,
  0.7.0 company/decision-screen/enterprise-map proofs, 96-check responsive proof, B4 and B6
  rehearsal exact calibration.
- `npm run lint` and `npm run build` passed; pack build validates all four packs.
- Full local backend gate (`make check`): **exit 0 — 1018 passed, 49 skipped, 302 warnings,
  all guards green**. The skipped tests are the Postgres-targeted fixtures that need the
  disposable Postgres URLs; no schema migration is introduced by this work. Evidence logs
  are in [`findings/laudon-ch2-inbox-2026-12-19/`](../findings/laudon-ch2-inbox-2026-12-19/).

## Deployment record (2026-12-19)

- Code release **`e24048d`** was deployed with `deploy/deploy.sh`; `deploy/deploy.sh
  --check` confirmed local/production/public in sync and public `/api/health` returned
  `{"status":"ok"}`. Live stamps are verified with `deploy/deploy.sh --check` and
  `/version.json`.
- No section is bound to `quellis_transformation@0.8.0`, so the unbound registry row was
  refreshed from the Ch 1 + 2 roles + 6 + 9 digest `b7b78f9db42a…` to the combined
  Ch 1 + 2 roles + 2 Inbox/personas + 6 + 9 digest `7fedd074ad49…` (full digest
  `7fedd074ad49cbe2b669029a85389e9a9400bf91fc74579e86b7b328fa45d261`).
  `quellis_transformation@0.7.0` stayed at
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.
- Production Sections A/B/C remain on 0.7.0, round 1, active, transformation results 0.
  Evidence: [`findings/laudon-ch2-inbox-2026-12-19/production-verify.log`](../findings/laudon-ch2-inbox-2026-12-19/production-verify.log).

## Boundaries and next slices

- Next queued: **CURRIC-07 / C16-6** — IT Powerhouse revival (8 programs, `model_program`,
  budget/effects/diminishing returns, restored `/powerhouse` UI).
- Remaining: IT Lab (C16-7), Ch 4 ethics challenges (C16-8), final calibration/proof/deploy
  and review (C16-9).
- No independent audit/re-audit claim is made for 0.8.0.
