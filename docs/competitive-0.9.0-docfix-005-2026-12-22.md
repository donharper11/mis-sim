# Competitive 0.9.0 — documentation fix for AUD-CW-2026-12-22-005

Date: 2026-12-22. Scope: docs-only fix on branch `build/competitive-docfix-005-20261222`
from audited candidate `e0a191a1d1d950e36e7994029d56db052df7914a`. **No product code,
pack bytes, frontend code, tests, or production state were changed.** This branch does not
self-close the finding; the independent auditor should confirm the documentation correction.

## Finding

The 2026-12-22 independent re-audit of `e0a191a` returned **Partial**: findings
`AUD-CW-2026-12-20-001..007` and `AUD-CW-2026-12-22-001..004` were closed by execution;
only `AUD-CW-2026-12-22-005` remained open. `design/17-competitive-causal-model-spec.md`
still quoted calibration point estimates from before `inventory_turns` moved to 30 and the
generic `cost_multiplier` default moved to 0.98, and attributed them to
`scripts/calibrate_transformation_090.py` (which passed 41/41 checks but printed different
figures).

Report path (auditor worktree, not copied):  
`/home/ubuntu/projects/mis-sim-audit-cw-e0a191a/findings/competitive-wiring-2026-12-22-e0a191a.md`

## Corrected figures (re-measured on `e0a191a`)

Command: `cd backend && PYTHONPATH=. python3 scripts/calibrate_transformation_090.py`  
Result: **41/41 checks passed** — log committed at
[`findings/competitive-docfix-005-20261222/calibration.log`](../findings/competitive-docfix-005-20261222/calibration.log).

| Location | Old quoted value | Corrected value |
|---|---|---|
| `design/17` benchmark_4 alignment margin | `+0.1594` | **`+0.1719`** |
| `design/17` benchmark_4 scores | intimacy `0.7381`, cost `0.7332`, diff `0.7254`, misaligned `0.5660` | intimacy `0.7459`, cost `0.7384`, diff `0.7247`, misaligned `0.5527` |
| `design/17` Focus Strategy last-4 operating margin | `16.4%` | **`17.8%`** |
| `design/17` 6-team competent last-4 margins | cost leaders `1.0%`, intimacy `9.5%`, differentiation `11.3%` | cost leaders `1.8%`, intimacy `11.0%`, differentiation `12.9%` |
| `docs/competitive-causal-model-0.9.0-2026-12-22.md` calibration summary | same old figures, plus Focus score `0.7400` and baseline `0.441` attributed to current run | `0.1719`, `0.7459`/`0.7384`/`0.7247`/`0.5527`, `17.8%`, cost `+1.8%`, diff `+12.9%`, intimacy `+11.0%`, Focus score `0.7411`, identical-profile baseline `0.506` on `e0a191a` |

`design/17` also had an old sentence saying the browser proof and PostgreSQL gate "must be
re-run by the auditor"; it now records that the independent `e0a191a` audit executed them
(1172 passed, 366 warnings, all guards green).

## Other changes in this branch

- `docs/competitive-causal-model-0.9.0-2026-12-22.md` calibration section now points at
  the fresh `e0a191a` calibration log and records the `e0a191a` Partial re-audit outcome
  (only finding 005 open, docs-only).
- `findings/competitive-docfix-005-20261222/calibration.log` — fresh 41-check output on
  `e0a191a`.

## Invariants

- `git diff e0a191a..HEAD -- backend frontend tests deploy design` should show only
  `design/17-competitive-causal-model-spec.md` (documentation); no product code changes.
- Pack 0.9.0 digest `ae8ba6c4…` and frozen 0.7.0/0.8.0 hashes unchanged.
- No production writes; QA-05 and human acceptance remain open.
