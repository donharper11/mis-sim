# AI-01–04 launch acceptance refresh (2026-12-25)

Updated 2026-12-25. Scope: finish the governed teaching-support surfaces required for launch
using the user's local **LiteLLM fleet** for model traffic and the approved `mis_textbook`
Qdrant collection for textbook RAG. The engine remains the sole judge: AI explains,
role-plays and teaches, never recommends a plan or changes simulation state.

## What was implemented

### Provider wiring (local LiteLLM fleet)

- Added `backend/app/ai/litellm_provider.py`: an OpenAI-compatible synchronous adapter for
  the local LiteLLM gateway (`/v1/chat/completions`). Purpose aliases from the fleet config
  are used directly (`tutor` primary, `fast` fallback, `embed` for retrieval).
- Added `backend/app/ai/wiring.py`: builds the fixed primary → fallback → local chain from
  `AI_*` settings. Every tier remains **disabled by default**; an operator opts in through
  environment settings. No credentials are committed.
- `docker-compose.yml` and `.env.example` now carry the non-secret routing settings and
  optional key placeholders. The default URL points at the local LiteLLM gateway
  (`http://192.168.50.220:4100/v1`); the textbook source defaults to
  `http://192.168.50.186:6333` collection `mis_textbook`.
- The orchestrator now accepts per-tier adapter keys (`primary`/`fallback`/`local`) in
  addition to provider-name keys, allowing one gateway to serve distinct tier models
  without changing `ProviderRequestV1`.

### AI-01 — scoped persona roster and grounded interview UI

- Existing deterministic persona endpoint and Inbox conversation were retained:
  `GET /instances/{id}/transformation/persona/{persona_key}` returns either the generated
  role-play or the authored fallback with `deterministic_fallback` and a grounding digest.
- Added the student **`/coach` → Stakeholder interviews** surface, driven by the scoped
  transformation persona roster (`transformation.inbox.personas`). Students can select a
  stakeholder and receive a grounded, non-scoring reply; the Inbox conversation remains
  available on request cards.
- Provider outage, disabled default and policy rejection degrade to the authored reply; the
  live probe on Section F returned `status=generated, provider=litellm, tier=primary`.

### AI-02 — chapter-filtered textbook coach

- Added `backend/app/ai/textbook.py`: embeds the student question through the LiteLLM
  `embed` alias and searches Qdrant `mis_textbook` with a mandatory `chapter` filter built
  from the section course's `Course.active_chapters`.
- Added `POST /api/instances/{id}/coach` (`backend/app/api/runtime_coach.py`):
  - authorized through the existing instance/team path (`get_current_instance` +
    `_team_for_user`); denied instances return 403;
  - refuses advisor prompts at the input boundary, then again at the output policy guard;
  - grounds chapter citations and rejects invented figures through the shared grounding
    guard;
  - returns `active_chapters`, typed status/provider/tier, grounding digest and the
    retrieved passages with chapter/section/chunk identifiers;
  - is read-only: it writes no sheet, checkpoint, result, revision or lock state.
- Added student `/coach` → Textbook coach UI with question input, answer/fallback badge,
  active chapter list, retrieved-source cards and a chapter-focus chip when arriving from a
  debrief link.

### AI-03 — grounded debrief narration

- Added `backend/app/ai/debrief_narration.py` and
  `GET /api/instances/{id}/debrief/narration` (`backend/app/api/runtime_debrief.py`):
  - reads only the latest immutable `TransformationRoundV1` persisted record; never
    recomputes the result;
  - extracts a compact fact set (round, firm score, rank, perspectives, share, revenue,
    operating profit, scores/evidence names), a qualitative causal trace, and relevant
    textbook chapter links;
  - uses purpose `debrief`, where the policy guard still rejects recommendations, plan
    evaluations, purchase instructions and architecture advice while permitting descriptive
    reporting of the already-computed result;
  - degrades to a deterministic authored summary when providers are disabled/unavailable;
  - returns chapter links (`/coach?chapter=N`) and `deterministic_fallback`.
- Added `frontend/src/components/DebriefNarration.jsx`, shown on both the 0.8 transformation
  debrief and the 0.9 `CompetitionDebrief`.

### Wiring `AI-04` acceptance refresh and a grounding fix found live

- Live LiteLLM testing exposed a grounding-guard defect: the numeric regex captured a
  trailing comma (`"1,"`) and truncated unit suffixes (`"$12.5M"` → `$12`), causing valid
  generated debrief prose to be rejected. Fixed `backend/app/ai/grounding.py` to use
  thousands-group parsing plus an exact optional suffix, and added regression coverage for
  sentence punctuation (`Round 1,` / `Chapter 6,`) and exact suffix matching (`$12.5M` vs
  `$12.5`/`$12M`).
- Strengthened the debrief prompt to instruct exact copying of figures (including decimal
  places and symbols) and chapter citations.

## Verification evidence

### Automated tests (no network in unit tests)

Command run from `backend/`:

```text
SECRET_KEY=mis-sim-test-only-secret DATABASE_URL=sqlite+aiosqlite:////tmp/mis_sim_ai_evidence.db \
PYTHONPATH=. python3 -m pytest -q \
  tests/test_ai_provider.py tests/test_persona_api.py \
  tests/test_transformation_inbox_api.py tests/test_ai_launch.py
```

Result: **59 passed** (`findings/ai-pack-launch-2026-12-25/ai-tests.log`).

`tests/test_ai_launch.py` covers:

- LiteLLM adapter request shape/headers/model/max-tokens/timeout with `httpx.MockTransport`,
  bounded errors and no key leakage;
- disabled-by-default settings and per-tier adapter wiring;
- Qdrant retrieval chapter filter (`chapter` match-any filter) and transport error bounds;
- coach disabled fallback (zero retrieval and zero provider calls), grounded generation,
  active-chapter source filtering, advisor refusal, policy/grounding degradation;
- coach read-only proof and cross-instance 403;
- debrief disabled deterministic summary + chapter links, grounded generation, rejection of
  recommendations and invented numbers, closed-round requirement and read-only proof;
- 15-prompt adversarial coach matrix (zero recommendation leaks);
- grounding punctuation/suffix regression and debrief policy purpose scoping.

Existing September audit gaps remain covered by:

- `tests/test_persona_api.py::test_grounding_audit_20_responses` — the 20-response
  figure-by-figure grounding audit (zero mismatches);
- `tests/test_persona_api.py::test_adversarial_prompts_rejected` — the 15 adversarial
  prompts named by the implementation plan;
- read-only persona proof, cross-team/cross-instance denial, blocked/textbook-citation
  absence in persona prompts, and event-persona resolution.

### Live local-fleet probe (disposable database, no state changes)

A disposable SQLite copy of the seeded 0.9 demo was run with the local LiteLLM gateway
enabled through environment variables (key supplied only in the process environment):

```text
POST /api/instances/3/coach                 -> 200 status=generated provider=litellm tier=primary
GET  /api/instances/3/debrief/narration     -> 200 status=generated provider=litellm tier=primary (round 6)
GET  /api/instances/3/transformation/persona/tom_becker
                                             -> 200 status=generated provider=litellm tier=primary
```

Response payloads are stored (without tokens/credentials) at
`findings/ai-pack-launch-2026-12-25/live_*_response.json`. The live coach used the real
Qdrant `mis_textbook` retrieval path and the `embed` alias; the live debrief used the
immutable round-6 record; the live persona used the authored 0.9 roster.

### Browser proof

`frontend/tests/ai-coach-proof.mjs` passed **7/7 checks** against a disposable seeded
Section F (`findings/ai-pack-launch-2026-12-25/ai-browser/results.json`):

1. seeded 0.9 student signs in;
2. `/coach` route and tabs render;
3. textbook coach returns a typed answer/fallback;
4. advisor prompt is refused in the UI;
5. scoped stakeholder roster and grounded interview turn render;
6. debrief narration renders with causal summary and textbook chapter links;
7. zero unexpected console/network diagnostics (the expected multi-section login 409 is
   filtered and followed by the Section F selection).

Frontend lint and production build pass (`frontend-lint-build.log`).

## Governance boundary and remaining human gate

- All tiers are **disabled by default**; tests use injected fakes/MockTransport and make
  no network calls. Live deployment enables the local fleet only through operator settings.
- AI calls are read-only; no persona, coach or narrator path writes simulation state or
  scores.
- This refresh closes the September missing-route/audit gaps and records builder execution
  evidence. **Independent acceptance is not self-awarded**; the formal QA-05 / independent
  sign-off remains in the final human acceptance gates, consistent with the agreed order.
