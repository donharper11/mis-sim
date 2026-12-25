# Competitive 0.9.0 — remediation for re-audit findings 001–004

Date: 2026-12-22 (status updated 2026-12-25). Scope: builder remediation on branch
`build/competitive-remediation-20261222` from candidate `994306e`, addressing the four open
findings in the 2026-12-22 independent re-audit of `ca61bd4` through `994306e`. The docs
branch (`build/competitive-docs-20261222`, `a610997`) is merged into this branch (`5e8da8f`);
the full disposable PostgreSQL gate and browser proofs below were run on `5e8da8f`.
**Status 2026-12-25:** the audit finding was fixed on docs-only successor `010e957`, which
passed independent audit (no findings open) and was deployed with user acceptance; Section D
was archived and fresh Section E created. See
[the release record](competitive-0.9.0-release-record-2026-12-25.md). QA-05 and the human
pilot remain last gates. `quellis_transformation@0.9.0` pack bytes/digest remain frozen
(`ae8ba6c4…`); 0.7.0 and 0.8.0 remain untouched.

## Finding dispositions

- **AUD-CW-2026-12-22-001 (opening portfolios only on six exact names; default Create team
  was Team N):** competitive start-readiness now publishes the ordered company names.
  Instructor Setup's **Create team** assigns the next unused company name
  (`Ampfield Energy` → `Cellmark Power` → `Northstar Cell Works` → `Kestrel Batteries` →
  `Helio Storage` → `Brimstone Cells`, then a unique `Team N` fallback). Setup shows an
  editable team name/company field backed by the existing setup-only rename route; the
  industry-board caption is conditional on profiled vs. generic teams.
- **AUD-CW-2026-12-22-002 (baseline-only shift, double affinity, fixed incumbent scale):**
  the baseline index is now scored by the same scorecard used in every round, with no
  baseline-only index shift. Opening baseline KPIs are aligned with the deterministic
  no-decision opening round so an empty first close leaves the opening index unchanged.
  Strategy affinity is applied exactly once in customer clearing (not folded into segment
  presence). In profiled sections the incumbent opening scale is calibrated to a 40%
  combined opening share independent of team count. Opening profile cost multipliers and
  the neutral opening cost multiplier are recalibrated so all six profiled openings and
  neutral six-team openings stay viable; pack plant constants remain
  `conversion_fixed = 1.4`, `unit_run_base = 2.9`.
- **AUD-CW-2026-12-22-003 (double-click Create team created duplicate Team 1):** Create
  team has a synchronous ref guard plus disabled busy state, refreshes the roster before
  showing its notice, and the team service trims names and refuses case-insensitive
  duplicate names on create and rename.
- **AUD-CW-2026-12-22-004 (incumbent segment chips stayed on the opening mix):** the
  presenter now builds incumbent segment chips from the latest per-segment share history;
  `Share now` and segment chips update together after a close. Incumbent revenue/operating
  margin stay null (non-player leaders).

## Verification (builder, disposable data)

| Check | Result | Evidence |
|---|---|---|
| **Full disposable PostgreSQL `make check` on merged candidate `5e8da8f`** | **1172 passed, 366 warnings, 862.40s (14m22s); 13 guard scripts green; exit 0** | [full-postgresql-gate.log](../findings/competitive-remediation-2026-12-22/full-postgresql-gate.log) |
| Focused competitive + 0.8 regression tests (`test_competition_*`, `test_transformation_080_calibration`, objectives, governance, Ch 9, Ch 2, inbox, programmes, lab, challenges, instructor setup, registry) | **140 passed, 1 skipped** (earlier pre-gate focused run) | [focused-tests.log](../findings/competitive-remediation-2026-12-22/focused-tests.log) |
| Instructor start suite (SQLite-only pre-gate run; PostgreSQL parameters ran in the full gate) | **18 passed, 33 skipped** | run 2026-12-22 |
| Prototype reference suite | **18 passed** | run 2026-12-22 |
| Calibration CLI | **41/41 checks** | [calibration.log](../findings/competitive-remediation-2026-12-22/calibration.log) |
| Frontend lint + production build | **PASS** | [frontend-lint-build.log](../findings/competitive-remediation-2026-12-22/frontend-lint-build.log) |
| `frontend/scripts/prove_responsive_080.py` on disposable SQLite | **PASS — 56 route/viewport checks**, zero overflow/clipping, design sidebar present | [prove-responsive-080.log](../findings/competitive-remediation-2026-12-22/prove-responsive-080.log), [responsive-080-results.json](../findings/competitive-remediation-2026-12-22/responsive-080-results.json) |
| `frontend/scripts/prove_bind_080.py` on disposable SQLite | **PASS** — Section H bound to 0.8.0, Create team still mints `Team 1`, 10 rounds started, student saw Inbox/challenges, IT Lab, IT Powerhouse, map, debrief and Decisions | [prove-bind-080.log](../findings/competitive-remediation-2026-12-22/prove-bind-080.log) |
| `frontend/scripts/prove_cockpit_090.py` re-run on merged candidate stack | **PASS — 10 functional + 12 route/viewport checks**; auto-named Ampfield Energy/Cellmark Power, setup rename to Northstar Cell Works, opening profile board, drawers, close, debrief, 1440/1280/1024/720 | [prove-cockpit-090-merged.log](../findings/competitive-remediation-2026-12-22/prove-cockpit-090-merged.log), [responsive-090-merged-results.json](../findings/competitive-remediation-2026-12-22/responsive-090-merged-results.json) |

A fresh independent re-audit of the consolidated candidate remains open. The live production
`994306e` build and 0.9.0 Section D were not modified; this branch was not deployed. A
subsequent docs/evidence commit records these proofs without changing product code from
gated commit `5e8da8f`.
