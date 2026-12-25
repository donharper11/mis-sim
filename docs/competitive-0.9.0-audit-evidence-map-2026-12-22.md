# Competitive 0.9.0 remediation — audit evidence map

Date: 2026-12-22 (included in the launch-readiness documentation 2026-12-25). Purpose:
answer re-audit questions on candidate `e0a191a1d1d950e36e7994029d56db052df7914a` and its
audited docs successor `010e95788e55e3d3f863edd0f89301daacf141f4`. The audit candidate
remains frozen; this map did not alter either commit. The audited successor `010e957` was
deployed on 2026-12-25 — see
[the release record](competitive-0.9.0-release-record-2026-12-25.md).

**Audit outcome:** `010e957` is **Pass** (confirmation note
`mis-sim-audit-cw-e0a191a/findings/competitive-wiring-2026-12-22-010e957.md`). It closes
`AUD-CW-2026-12-22-005` (stale calibration figures in `design/17`); all findings
`AUD-CW-2026-12-20-001..007` and `AUD-CW-2026-12-22-001..004` remain closed. The product
tree is unchanged from `e0a191a`, so the full PostgreSQL gate (1172 passed, 366 warnings,
866.79s, guards green) and browser proof carry forward. QA-05 and human acceptance remain
open.

Candidate lineage:

- `994306e` — previously re-audited Partial baseline
- `0862c20` — remediation for `AUD-CW-2026-12-22-001..004`
- `a610997` — docs/status reconciliation (merged)
- `5e8da8f` — merge commit; **exact product/proof tree gated** (1172 tests, 13 guards)
- `e0a191a` — evidence-only commit on top of `5e8da8f`; re-audit Partial only for doc finding 005
- `010e957` — docs-only fix for finding 005; **independent audit PASS**; product tree identical to `e0a191a`

## Finding-to-evidence map

| Finding | Code fixed | Automated coverage | Browser / runtime evidence |
|---|---|---|---|
| `AUD-CW-2026-12-22-001` — profiles only on six exact names; Create team minted `Team N`; no setup rename | `backend/app/transformation/competition.py` (`OPENING_COMPANY_NAMES`, profiles attached by exact name); `backend/app/services/instructor_start.py` (`opening_company_names` in readiness); `frontend/src/pages/InstructorSetup.jsx` (next-unused company naming, setup name editor/rename); `backend/app/services/platform.py` (names trimmed; duplicate refusal); `backend/app/transformation/competition_present.py` and `frontend/src/components/CompetitionCockpit.jsx` (conditional caption) | `backend/tests/test_competition_engine.py::test_company_opening_portfolios_genuine_baseline_and_profile_rules`; `backend/tests/test_instructor_setup_api.py::test_team_names_are_trimmed_unique_and_renameable_in_setup`; `backend/tests/test_competition_runtime.py::test_six_team_section_and_api_competition_payload` (readiness names) | `frontend/scripts/prove_cockpit_090.py`: two auto-named teams Ampfield Energy/Cellmark Power; setup rename to Northstar Cell Works; board profiles; `prove_bind_080.py`: 0.8 still mints `Team 1` |
| `AUD-CW-2026-12-22-002` — baseline-only 44.1% shift, empty-close index jump, double affinity, two-team incumbent 67% | `backend/app/transformation/competition.py` (`strategy_affinity` applied once in clearing; no affinity in presence; baseline scored by `_baseline_score` on deterministic opening snapshot; `incumbent_opening_scale` bisection to `INCUMBENT_OPENING_TARGET_SHARE = 0.40`; recalibrated profile/neutral costs; pack constants untouched); `backend/app/transformation/competition_calibrate.py` (parity probe uses identical cost_leadership teams); `frontend/src/components/CompetitionCockpit.jsx` (opening baseline copy); `design/17-competitive-causal-model-spec.md` (§11b) | `backend/tests/test_competition_engine.py::test_company_opening_portfolios_genuine_baseline_and_profile_rules` (six names, distinct positions, 40% target for one/two-team behavior, empty close equality/positive margins, single affinity, identical generic parity, distinct-strategy difference); `backend/tests/test_competition_calibration.py` (raw scorecard equality per team; 41-check calibration gate); `backend/tests/test_competition_runtime.py` (`opening_index`/`common_index`, stakeholder shares) | `calibrate_transformation_090.py` 41/41; `prove_cockpit_090.py` opening baseline brief/board and post-close results; `findings/competitive-remediation-2026-12-22/calibration.log` |
| `AUD-CW-2026-12-22-003` — double-click Create team duplicate; stale notice before roster refresh | `frontend/src/pages/InstructorSetup.jsx` (`teamBusy`, synchronous `teamActionRef`, disabled Create team while pending, await reload before notice); `backend/app/services/platform.py` (case-insensitive duplicate refusal on create/rename) | `backend/tests/test_instructor_setup_api.py::test_team_names_are_trimmed_unique_and_renameable_in_setup` (trim, duplicate 409 create/rename, rename, same-name allowed); full gate includes it on PostgreSQL | `prove_cockpit_090.py` creates two teams then renames second in setup and waits for notices/updated inputs |
| `AUD-CW-2026-12-22-004` — incumbent segment chips stayed on opening mix after close | `backend/app/transformation/competition_present.py` (incumbent board rows receive latest per-segment `share_history` shares into `_segment_rows`) | `backend/tests/test_competition_runtime.py::test_six_team_section_and_api_competition_payload` asserts incumbent segments change after round 1 | `prove_cockpit_090.py` close/round-2 board and stakeholder checks on disposable stack |

## Frozen-pack and guard evidence

- `git diff --name-only 994306e..e0a191a -- backend/packs` -> empty.
- `sha256sum backend/packs/quellis_transformation_090/transformation.yaml` ->
  `eaa262e7f5c3766c5f076c6ca9313fd9046952cad71086ba6fc1b2e33f3cd46f`.
- 0.9.0 content digest remains
  `ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f`.
- 0.7.0 (`76422d01…`/`b487377d…`) and 0.8.0 (`2949fd8e…`/`99e157f8…`) untouched.
- No migrations or schema changes in the remediation delta.

## Gate and proof logs (committed on the candidate branch)

- `findings/competitive-remediation-2026-12-22/full-postgresql-gate.log` — full disposable
  PostgreSQL `make check` on `5e8da8f`: **1172 passed, 366 warnings, 862.40s**, 13 guards
  green, exit 0 (`MAKE_CHECK_EXIT=0`).
- `findings/competitive-remediation-2026-12-22/focused-tests.log` — 140 passed, 1 skipped
  (earlier focused competitive + 0.8 regression set).
- `findings/competitive-remediation-2026-12-22/calibration.log` — 41/41.
- `findings/competitive-remediation-2026-12-22/prove-cockpit-090.log` and
  `prove-cockpit-090-merged.log` — 10 functional + 12 route/viewport checks.
- `findings/competitive-remediation-2026-12-22/prove-bind-080.log` — 0.8 bind proof PASS.
- `findings/competitive-remediation-2026-12-22/prove-responsive-080.log` and
  `responsive-080-results.json` — 56 route/viewport checks PASS.
- `findings/competitive-remediation-2026-12-22/frontend-lint-build.log` — lint/build PASS.

## Likely auditor focus points and pointers

1. **Baseline scoring consistency:** `competition.py` `_initialize_baseline` pre-runs the
   no-decision opening round then stores `baseline_kpis`/`baseline_score` from that record;
   `_baseline_score` delegates to `scoring.score_record` (same scorecard as rounds).
2. **Affinity once:** `strategy_affinity` called only in clearing paths; presence no longer
   multiplies affinity.
3. **Incumbent 40% calibration:** `INCUMBENT_OPENING_TARGET_SHARE = 0.40` bisection in
   `_initialize_baseline` for profiled sections; `incumbent_opening_scale` persisted in
   `section_to_state`; legacy fallback `0.78` only for pre-remediation persisted states
   (relevant to live Section D—see [Section D options](competitive-0.9.0-section-d-disposition-2026-12-22.md)).
4. **Team naming/race:** frontend ref guard + busy disable; backend trimmed/case-insensitive
   uniqueness; readiness list only for competitive packs.
5. **Incumbent chips:** `competition_present.py` passes latest `share_history` to segments;
   runtime test covers before/after difference.
