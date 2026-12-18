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

- Code release **`1e73147`** committed/pushed and deployed.
- The 2026-12-19 re-audit observed `HEAD=local=production=public=70ea3d1` (docs-only
  status commit over `1e73147`), public `/api/health` 200, and public `/version.json`
  `{"commit":"70ea3d1","built_at":"2026-12-19T06:50:07+08:00"}`. Later docs-only commits
  may advance the stamp; use `deploy/deploy.sh --check` / `/version.json` for current HEAD.
- Live Sections A/B/C remain on 0.7.0, round 1, results 0.

## Re-audit (2026-12-19)

Independent re-audit report:
`192.168.50.220:/home/ubuntu/projects/mis-sim-audit-20261219/findings/reaudit-2026-12-19/REPORT.md`
(candidate `70ea3d1`, code `1e73147`).

- **AUD-2026-12-16-001:** closed — 4 material labels at 1440/1024/720, no label/node
  intersections, nearest gap 3.4px at 720.
- **AUD-2026-12-16-002:** closed — no header/cell overlaps; Edit visible; Learning/growth
  intact with horizontal scrolling.
- **AUD-2026-12-16-003 / 004:** closed — 96-check docs; audited `503007d`/code `2759177`
  distinguished from audit-fix code `1e73147`.
- **AUD-2026-12-16-005:** closed — expected login 409s 3, console 409s 3, unmatched 0,
  all other diagnostics empty.
- `prove_enterprise_map.py`, `prove_responsive_visual.py`, `prove_b6.py`, lint and build
  all exited 0; rehearsal again 81.7% / 49.6% / 24.8%, grades 0.8173 / 0.4958 / 0.2483.
  Backend was not re-run because no `backend/` file changed since the 1018-test gate.
- **AUD-2026-12-19-001 (report-only, fixed):** `docs/release-gates-2026-12-16.md` said
  published `version.json` was still `1e73147`; corrected to point to
  `deploy/deploy.sh --check` / `/version.json` for current status stamp.

## Status after re-audit

- **QA-07:** closed — independent pass (2026-12-16).
- **REHEARSAL-01:** closed — independent pass; diagnostic filter corrected and re-audited.
- **UX-02:** independent re-test pass — AUD-001/002 closed (2026-12-19).
- **DOC-02:** prior findings AUD-003/004 closed; final report-only AUD-2026-12-19-001
  corrected in release-gate note. No product/spec behavior changed.
- **QA-05:** all audit/re-audit findings closed or the report-only note fixed; final
  acceptance remains with the independent reviewer/user and is not self-awarded.
- **Curriculum spec queued:** `design/16-laudon-alignment-expansion.md` with
  `CURRIC-01`–`CURRIC-09` in `TODO.md` (next pack 0.8.0; not implemented).

## Not verified / still open

QA-08 cohort load, OPS-05 production `M2-301` password rotation, AI-01–04, PACK-01/03/04,
the observed human pilot, independent acceptance of other packets, live production section
rows, and an authenticated production `/map`.
