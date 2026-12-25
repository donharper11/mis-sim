# AI-01–04 and PACK-01/03/04 evidence — 2026-12-25

Disposable/local evidence only. Production remains at the audited `010e957` release; this
wave did not register, bind or deploy the new vertical or change live production settings.

## AI-01–04

| Check | Result | Evidence |
|---|---|---|
| Deterministic AI suite (provider orchestration, persona route/audit, Inbox persona, new launch acceptance) | **59 passed** | `ai-tests.log` |
| Provider wiring to local LiteLLM | PASS; OpenAI-compatible request shape/model/timeout/key handling tested with `MockTransport`; all tiers disabled by default | `../../backend/tests/test_ai_launch.py`, `../../backend/app/ai/litellm_provider.py` |
| AI-02 chapter-filtered coach | PASS; Qdrant `mis_textbook` filtered by `Course.active_chapters`; advisor prompt refusal; grounding/policy fallbacks; read-only | `ai-tests.log`, live response JSON |
| AI-03 debrief narration | PASS; immutable latest `TransformationRoundV1` facts + causal evidence + chapter links; grounding/policy/fallback | `ai-tests.log`, `live_debrief_response.json` |
| Grounding regression | PASS; punctuation/suffix parsing fixed (`Round 1,`, `$12.5M` exact suffix) | `ai-tests.log` |
| Live local fleet probe | `coach` generated, `debrief narration` generated (round 6), `persona` generated; provider `litellm`, tier `primary` | `live_coach_response.json`, `live_debrief_response.json`, `live_persona_response.json` |
| Browser proof | **7/7 checks passed**, zero unexpected diagnostics; screenshots and `results.json` | `ai-browser/` |
| Frontend lint/build | PASS | `frontend-lint-build.log` |

## PACK-01/03/04

| Check | Result | Evidence |
|---|---|---|
| Pack build/validate/load | `northgate_appliances@0.9.0`, vertical `light_manufacturing`, digest `8975b604f2f41549deccc88ea989117b832ff2e91b389f04768b23037e621553`; 0 errors/0 warnings | `northgate-pack-summary.json` |
| Content scan | 0 forbidden battery/energy carryover terms in student-facing labels, transformation and learning values | `northgate-pack-summary.json` |
| Six-round deterministic replay | `mixed_6`, 6 teams × 6 rounds; deterministic across runs; numeric records exactly match audited Quellis 0.9.0 calibration | `northgate-pack-summary.json` |
| Causal + calibration | 41/41 calibration checks pass; bridge/statement/conservation invariants pass; diagnostics non-empty | `northgate-pack-summary.json` |
| Runtime six-round persisted check | PASS; `SimulationService` through 6 rounds in two disposable SQLite databases, identical comparable records, all rows carry Northgate digest | `../../backend/tests/test_light_manufacturing_pack.py` |
| Digest isolation | Distinct from Quellis 0.7/0.8/0.9; running/loading Northgate leaves Quellis digests/content intact | `northgate-pack-summary.json`, `pack-tests.log` |
| Registration script | Dry-run default; apply/refresh/bound-refusal exercised on disposable SQLite | `pack-tests.log` |
| Pack + competitive test suites | **49 passed** | `pack-tests.log` |

## Seeded 0.9 rerun after AI/PACK changes (disposable SQLite)

- `rerun-01-alembic.log` — fresh SQLite schema.
- `rerun-02-seed-base.log` — base cohort/accounts/packs.
- `rerun-03-register-090.log` — Quellis 0.9.0 registered on the disposable DB.
- `rerun-04-seed-F-6rounds.log` — Section F: six teams, rounds 1–6 closed, round 7 open;
  scores match the previous deterministic run exactly.
- `rerun-05-seed-G-10rounds.log` — Section G: full 10 rounds completed.
- `rerun-06-seed-H-base.log` and `rerun-07-advance-H-round1..5.log` — Section H driven
  through 5 rounds by `advance_pilot_round.py` with calibrated AI rivals; human sheet left
  untouched.
- `demo090`/`rerun` scores remain deterministic: e.g. Section F round 6 Ampfield 0.7209,
  Cellmark 0.7318, Northstar 0.7065, Kestrel 0.6570, Helio 0.3629, Brimstone 0.2633.

## Full backend gate

`make check` on a fresh disposable SQLite database: **1151 passed, 49 skipped**
(the skipped tests are the Postgres-targeted fixtures), all 13 `check_*.py` guards green,
exit 0 (`full-gate.log`). The gate was run after the AI/PACK code, copy and docs changes
and before the final commit.

## Boundaries

- No production deploy, pack registration, section binding or live AI opt-in was performed
  in this wave. LiteLLM keys were supplied only via process environment for the disposable
  live probe and are not present in evidence files.
- Independent human acceptance (AI-04 independent sign-off, PACK-04 independent content
  review, PILOT-03 walkthrough, QA-05, observed human pilot and formal post-audit sign-off)
  remains in the final human acceptance gates.
