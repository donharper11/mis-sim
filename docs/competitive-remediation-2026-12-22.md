# Competitive 0.9.0 — remediation for re-audit findings 001–004

Date: 2026-12-22. Scope: builder remediation on branch `build/competitive-remediation-20261222`
from candidate `994306e`, addressing the four open findings in the 2026-12-22 independent
re-audit of `ca61bd4` through `994306e`. **This is not an audit pass, does not close QA-05,
does not authorize production deployment, and did not touch the live 0.9.0 Section D.**
`quellis_transformation@0.9.0` pack bytes/digest remain frozen (`ae8ba6c4…`); 0.7.0 and 0.8.0
remain untouched.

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
| Focused competitive + 0.8 regression tests (`test_competition_*`, `test_transformation_080_calibration`, objectives, governance, Ch 9, Ch 2, inbox, programmes, lab, challenges, instructor setup, registry) | **140 passed, 1 skipped** | [focused-tests.log](../findings/competitive-remediation-2026-12-22/focused-tests.log) |
| Instructor start suite | **18 passed, 33 skipped** (PostgreSQL-gated skips) | run 2026-12-22 |
| Prototype reference suite | **18 passed** | run 2026-12-22 |
| Calibration CLI | **41/41 checks** | [calibration.log](../findings/competitive-remediation-2026-12-22/calibration.log) |
| Frontend lint + production build | **PASS** | [frontend-lint-build.log](../findings/competitive-remediation-2026-12-22/frontend-lint-build.log) |
| `frontend/scripts/prove_cockpit_090.py` on disposable SQLite | **PASS — 10 functional + 12 route/viewport checks**; auto-named Ampfield Energy/Cellmark Power, setup rename to Northstar Cell Works, opening profile board, drawers, close, debrief, 1440/1280/1024/720 | [prove-cockpit-090.log](../findings/competitive-remediation-2026-12-22/prove-cockpit-090.log), [responsive-results.json](../findings/competitive-remediation-2026-12-22/responsive-results.json) |

A full PostgreSQL `make check` and independent re-audit on the remediation commit remain
open. The live production 994306e build and 0.9.0 Section D were not modified; this branch
was not merged or deployed.
