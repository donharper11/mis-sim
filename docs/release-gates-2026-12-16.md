# Release-gate evidence — 2026-12-16 (QA-05)

**Boundary:** this is a builder/automated release-gate record for the candidate on branch
`build/readiness-2026-10-06`, deployed as release **`2759177`**.
It is **not** an independent audit and does not self-award QA-05. Independent sign-off for
the current candidate remains external; historical independent reviews and their limits
are listed at the end.

## Gate results

| Gate | Result | Evidence |
|---|---|---|
| Full backend gate with dedicated disposable PostgreSQL targets | **PASS — 1018 passed, 0 skipped, 344 warnings, 749.53s; all guards green** | [`findings/release-gates-2026-12-16/make-check-with-postgres.log`](../findings/release-gates-2026-12-16/make-check-with-postgres.log) |
| Frontend lint | **PASS** (`eslint src --max-warnings=0`) | [`frontend-lint.log`](../findings/release-gates-2026-12-16/frontend-lint.log) |
| Frontend production build | **PASS** (Vite build; initial JS ~205 kB, vendor ~295 kB, lazy chunks) | [`frontend-build.log`](../findings/release-gates-2026-12-16/frontend-build.log) |
| Seeded ten-round instructor/student rehearsal (REHEARSAL-01) | **PASS** — 81.7% / 49.6% / 24.8%; grades 0.8173 / 0.4958 / 0.2483; 10 lifecycle/op checks; 14 responsive checks; 0 unexpected diagnostics | [rehearsal report](rehearsal-2026-12-16.md), [`rehearsal.log`](../findings/release-gates-2026-12-16/rehearsal.log), [`rehearsal-results.json`](../screenshots/rehearsal-2026-12-16/rehearsal-results.json) |
| Responsive/visual comparison (UX-02) | **PASS — 96 route/viewport checks**; zero overflow, zero clipping, zero offscreen controls outside scroll wraps, Inter/navy system, no external fonts | [responsive report](responsive-visual-2026-12-16.md), [`responsive-visual.log`](../findings/release-gates-2026-12-16/responsive-visual.log), [`responsive-results.json`](../screenshots/responsive-2026-12-16/responsive-results.json) |
| Enterprise map proof | **PASS** — local disposable run before deploy and public read-only proof rerun after `2759177` deploy | [`enterprise-map.log`](../findings/release-gates-2026-12-16/enterprise-map.log), [frontend map doc](frontend-enterprise-map.md) |
| Auth and instance-isolation canary | **PASS** — own scopes return 200; foreign instance transformation/dashboard return 403; student instructor routes return 403; student archive attempt 403; own instructor course setup 200; `/api/health` 200 | [`auth-isolation-canary.log`](../findings/release-gates-2026-12-16/auth-isolation-canary.log) |
| Deployment and live sync | **PASS — `2759177`**, `deploy/deploy.sh --check` reports local = production = public and API 200; public read-only Enterprise map proof passed after deploy; live Sections A/B/C remain 0.7.0 round 1 results 0 | `deploy/deploy.sh --check`; TODO release record |

### PostgreSQL targets included in the full gate

The full `make check` was run with five separate disposable databases in a fresh local
PostgreSQL 16 cluster (loopback-only, removed after the run). Fixtures ran without skips:

- `HOST_SCOPE_POSTGRES_URL` → `mis_sim_verify_host_scope_gate`
- `HOST_LIFECYCLE_POSTGRES_URL` → `mis_sim_verify_host_lifecycle_gate`
- `INSTRUCTOR_START_POSTGRES_URL` → `mis_sim_verify_instructor_start_gate`
- `ARCHIVE_POSTGRES_URL` → `mis_sim_verify_archive_gate`
- `M5_POSTGRES_URL` → `mis_sim_verify_m5_gate`

The run executed pytest plus every guard picked up by `Makefile`:
`check_auth_invariants.py`, `check_calibration_harness.py`,
`check_casepack_registry_schema.py`, `check_engine_purity.py`,
`check_event_preconditions.py`, `check_fixture_matrix.py`,
`check_host_scope_schema.py`, `check_instance_isolation.py`,
`check_instance_scope_schema.py`, `check_policy_options.py`,
`check_round_invariants.py`, `check_scheduling_invariants.py`, and
`check_w08_rounds.py`. Final line: `make check: all guards green` (exit 0).

### Rehearsal and responsive evidence cross-check

- Rehearsal persisted state: Section R archived at round 10 with three completed runs and
  10 `transformation_round_v1` rows; clone Section S reset to setup/round 0 with 0 runtime
  rows; cleared override row has NULL override/reason; Sections A/B/C were not modified by
  the rehearsal.
- Responsive proof covered the transformation design screens (including Enterprise map
  and Debrief), legacy React student routes and instructor workspaces at 1440/1280/1024/720.
  Fixes made in this pass: map narrow-width overflow, compact node labels/statuses,
  collision-aware edge labels, sticky grading action column, and the Debrief navigation
  link.
- The full release gate ran on the same source tree as the rehearsal and responsive
  proofs, with only documentation updates afterwards.

## Pre-merge / release checklist mapping

| Quality Protocol item | Status in this candidate |
|---|---|
| Seed command reproduces demo state from a clean database | `seed_readiness_demo.py` + `setup_s5_section.py`, exercised before every browser proof |
| Auth canary and instance-isolation canary | Auth/isolation canary above; `check_auth_invariants.py`, `check_instance_isolation.py`, `check_instance_scope_schema.py` in full gate |
| Casepack registry/schema and validator | `check_casepack_registry_schema.py`, `check_fixture_matrix.py`, fixture matrix in full gate |
| `make check` green, all guards | Yes — 1018 passed, 0 skipped, all guards green |
| Runtime/browser workflow, diagnostics | Ten-round rehearsal, responsive proof, map proof; expected section-choice 409 excluded only in login helper and documented |
| Screenshots attached with commands | `screenshots/rehearsal-2026-12-16/`, `screenshots/responsive-2026-12-16/`; commands in reports |
| Design-system canary / no external fonts | Responsive proof asserts Inter/navy and zero external font requests |
| Behaviour ripple / docs updated | DOC-02 reconciliation report; README/BATTLECARD/guides/runbook/frontend docs/design pointers updated |
| Independent review | **External/open** — see below; builder checks do not close this item |

## Independent-review boundary

- **Historical independent reviews:** fresh backend and frontend reviewers accepted the
  bounded October corrections after rework (six reproduced defects closed); host-scope,
  host-lifecycle and instructor-start packets received separate independent backend/browser
  audits; see `findings/readiness-2026-10-06/`, `docs/host-scope-2026-10-06.md`,
  `docs/host-lifecycle-2026-10-06.md` and `docs/instructor-start-2026-10-07.md`.
- **Still external/open:** independent review of the current candidate (QA-05) and
  independent review of the SQLite archive migration (QA-07). A fresh reviewer should
  inspect the current diff, rerun the gates/rehearsal against a disposable database and
  record findings with stable IDs. No independent acceptance is claimed here.
- **Not covered by this gate:** representative simulated cohort load (QA-08), production
  `M2-301` password rotation before recruiting a class (OPS-05), AI teaching surfaces
  (AI-01–04), substantive second vertical (PACK-01/03/04), and the observed human teaching
  pilot (PILOT-03).
