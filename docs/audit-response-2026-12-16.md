# Independent audit response — 2026-12-16

Audit report:
`192.168.50.220:/home/ubuntu/projects/mis-sim-audit-20261216/findings/audit-2026-12-16/REPORT.md`
Candidate audited: `503007d` (code `2759177`). Checkout clean; no product code/docs changed
during the audit.

## Independent verdicts

| Item | Verdict |
|---|---|
| QA-05 | Gate commands reproduced: 1018 passed, 0 skipped, 344 warnings, 13 guards green, exit 0; pytest 749.11s, wall 773.36s; frontend lint/build exit 0. Does not close QA-05 or award production acceptance. |
| QA-07 | **Pass** — pre-repair SQLite rejects archived; populated upgrade, real archive route and downgrade keep the row archived; PostgreSQL already had the five-value check at 0014; archive tests 7 passed. |
| REHEARSAL-01 | **Pass** — Section R archived at round 10 with 0.8173/0.4958/0.2483; Section S setup round 0 with no runtime rows; override NULL; only HTTP 409s were `POST /api/auth/login`. |
| UX-02 | **Partial** — 96-check script, zero document overflow, Inter/navy and no external font requests reproduced; two visual defects (`AUD-001`, `AUD-002`) falsified an unqualified zero-clipping claim. |
| DOC-02 | **Partial** — open-boundary language careful; three docs still said 92 checks and release notes said `--check` reported 2759177. |

Independent checks also noted: `deploy/deploy.sh --check` reported
HEAD=local=production=public=`503007d`; public `/api/health` 200; public `version.json`
`503007d` built 2026-12-17T22:25:15+08:00; Debrief, Enterprise map proof and auth/isolation
canary passed; not verified: QA-08 load, OPS-05 password rotation, AI, second vertical,
human pilot, other packet acceptance, live production section rows, authenticated
production `/map`.

## Findings and local fixes

| Finding | Severity | Fix and local verification |
|---|---|---|
| **AUD-2026-12-16-001** — Map edge label “Outbound → customers · 150 MWh / round” painted over Outbound logistics, Sales and marketing and Service at 1440/1024/720. | UX | Root cause: label collision used undersized node rectangles (actual unit cards grew with CSS/wrapping) and a coarse offset grid; a candidate that clipped card edges passed. Fixed in `frontend/src/pages/EnterpriseMap.jsx`: conservative node/label rectangles, finer perpendicular offsets (`-132..132` step 6), and **strict zero-overlap acceptance** (labels that cannot place cleanly are omitted rather than painted over a node). Local probe at 1440/1280/1024/720: **4 material labels visible, 0 label/node overlaps**. `prove_responsive_visual.py` now measures label-vs-node rectangles on `/map` and fails on any intersection. |
| **AUD-2026-12-16-002** — Sticky Action column covered Learning/growth header by 23px at 1024 and 55px at 720. | UX | Removed the sticky right Action column. `InstructorGrading.jsx` now puts the Edit button in the Team cell, and `theme.css` makes the **Team column sticky-left** (`.sticky-team`), so Edit stays horizontally visible without overlaying right-hand headers/cells at initial scroll. Local probe at 1440/1024/720: **0 header/sticky overlaps**, no clipped Learning/growth header, Edit visible. `prove_responsive_visual.py` now detects header/header and row cell/cell overlaps and checks Edit stays inside the viewport at grading. |
| **AUD-2026-12-16-003** — BATTLECARD, CLAUDE and readiness-runbook said 92 checks. | Report | Updated all three to **96** route/viewport checks. Current docs now agree with `prove_responsive_visual.py` output and the dated responsive report. |
| **AUD-2026-12-16-004** — TODO and release-gate note said `--check` reported 2759177. | Report | Updated release records to distinguish the **audited status/docs commit `503007d`** from **code release `2759177`**. `docs/release-gates-2026-12-16.md` and `TODO.md` now record the audited candidate as `503007d`/code `2759177`. Deployment after these fixes is recorded with the new release hash in TODO. |
| **AUD-2026-12-16-005** — `prove_b6.py` dropped any console 409 on any URL. | Report | Reworked `watch()` in `frontend/scripts/prove_b6.py`: expected `/api/auth/login` HTTP 409s are counted; console 409 messages are counted separately and reconciled at the end; only as many console 409s as observed expected login 409s are tolerated, and any extra console 409 or any non-login HTTP 409 remains fatal. Re-run outcome: `expected_auth_409=3`, `matching_console_409=3`, `unmatched_console_409=0`, 0 other diagnostics. |

## Verification rerun after fixes

- `frontend/scripts/prove_responsive_visual.py`: **96 checks passed** with new map-label,
  table-header, table-cell and Edit-visibility assertions; zero overflow/clipping/overlap,
  Inter/navy, no external fonts, zero page errors.
- `frontend/scripts/prove_enterprise_map.py`: passed (selection, drawer, flow lenses,
  pause/resume, action navigation).
- `frontend/scripts/prove_b6.py`: passed on fresh disposable SQLite — 81.7% / 49.6% /
  24.8%, grades 0.8173 / 0.4958 / 0.2483; strict diagnostics above.
- `npm run lint` and `npm run build`: pass.
- Backend source is unchanged since the independent audit reproduced the full 1018-test
  gate, so that gate remains the applicable backend evidence for this follow-up.
- Updated evidence: `screenshots/rehearsal-2026-12-16/`,
  `screenshots/responsive-2026-12-16/`, `findings/release-gates-2026-12-16/`.

## Audit-fix deployment

- Code release **`1e73147`** committed/pushed and deployed; `deploy/deploy.sh --check`
  reported `HEAD=1e73147 local=1e73147 production=1e73147` **in sync**; public
  `/api/health` returned 200; public `/version.json` reported commit `1e73147`, built
  `2026-12-19T06:49:40+08:00`. The final docs/status commit follows this code commit; use
  `deploy/deploy.sh --check` for the exact current HEAD.
- Live Sections A/B/C remain on 0.7.0, round 1, results 0.

## Status after fixes

- **QA-07:** closed — independent pass.
- **REHEARSAL-01:** closed — independent pass; script diagnostic filter corrected per
  AUD-005.
- **UX-02 / DOC-02:** fixes applied locally; **independent re-test pending** before
  reclassification from partial.
- **QA-05:** remains open; independent audit reproduced gates but did not award acceptance,
  and the two visual/report findings need re-test.
- **Curriculum spec queued:** `design/16-laudon-alignment-expansion.md` with
  `CURRIC-01`–`CURRIC-09` in `TODO.md` (next pack 0.8.0; not implemented).

## Not verified / still open

QA-08 cohort load, OPS-05 production `M2-301` password rotation, AI-01–04, PACK-01/03/04,
the observed human pilot, independent acceptance of other packets, live production section
rows, and an authenticated production `/map`.
