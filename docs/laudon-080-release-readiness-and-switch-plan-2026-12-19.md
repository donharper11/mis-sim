# Pack 0.8.0 — release readiness, proof summary and pack-version switch plan (C16-9)

Date: 2026-12-19. Scope: design/16 slice **C16-9** builder side: calibration review,
full-gate and proof re-run, deployment readiness and pack-version switch plan. **Independent
review and QA-05 remain external/open; this document does not self-award them and does not
authorize moving existing sections.**

## Candidate and invariants

- `quellis_transformation@0.7.0` digest:
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3` (unchanged; frozen
  calibration baseline. At audit time Sections A/B/C were on 0.7.0, round 1, active,
  results 0; post-audit the user authorized moving them to 0.8.0 — see below).
- `quellis_transformation@0.8.0` digest:
  `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1` (now live on Sections
  A/B/C round 1 and Showcase S round 6).
- All six Laudon layers are implemented on 0.8.0: Ch 1 objectives/derived advantage,
  Ch 2 system roles + Power BI/Tableau + restored Inbox/personas, Ch 4 ethics/social
  challenges, Ch 5 IT Powerhouse + IT Lab, Ch 6 governance/audit/file-silo diagnostics,
  Ch 9 Bullwhip/CRM/supply-chain signals. Neutral scripts still reproduce 0.7.0 exactly.

## Post-audit execution (2026-12-19)

After the independent audit closed, the user authorized making 0.8.0 live. Using the
backup/dry-run path below, `backend/scripts/migrate_sections_to_080.py` moved Sections
A/B/C to clean 0.8.0 round 1 (preserving teams/enrollments and clearing the unsubmitted
Section C Collaboration command), and `backend/scripts/seed_showcase_080.py` created
**Showcase 0.8.0 (mid-game)** Section S at round 6 with five closed rounds. The pre-apply
backup is `~/backups/mis-sim/mis_sim-20261220-010642-pre-live080.dump`; public
`prove_live_080.py` passed 11 checks. Audit-time 0.7.0 state below remains the historical
audit basis. Evidence:
[`docs/live-080-migration-and-showcase-2026-12-19.md`](live-080-migration-and-showcase-2026-12-19.md).
QA-05 final acceptance remains open; no new independent audit of this data migration is
claimed.

## Automated gate and proof summary

| Check | Result | Evidence |
|---|---|---|
| Full backend gate with dedicated disposable PostgreSQL targets | **PASS — 1095 passed, 0 skipped, 349 warnings, 793.58s; all guards green** | [`make-check-with-postgres.log`](../findings/laudon-080-release-2026-12-19/make-check-with-postgres.log) |
| 0.7.0 vs 0.8.0 neutral calibration harness | **21/21 checks both packs; identical results** | [`calibration-harness-070-080.log`](../findings/laudon-080-release-2026-12-19/calibration-harness-070-080.log), [calibration review](laudon-080-calibration-review-2026-12-19.md) |
| Active 0.8.0 10-round scenario (all layers) | **PASS** — deterministic score/revenue/profit/spend locked in test | [`backend-080-calibration-tests.log`](../findings/laudon-080-release-2026-12-19/backend-080-calibration-tests.log) |
| Frontend lint + production build | **PASS** | [`frontend-lint.log`](../findings/laudon-080-release-2026-12-19/frontend-lint.log), [`frontend-build.log`](../findings/laudon-080-release-2026-12-19/frontend-build.log) |
| 0.8.0 browser proofs | **PASS** — objectives, governance, Ch 9, Ch 2 roles, Inbox (10/9), IT Powerhouse (11/6), IT Lab (10/6), challenges (10/6), navigation loading (6 checks) | `regression-080-*.log`, [`navigation-loading-proof-local.log`](../findings/laudon-080-release-2026-12-19/navigation-loading-proof-local.log) |
| 0.8.0 responsive sweep | **PASS — 56 route/viewport checks** at 1440/1280/1024/720; design sidebar present everywhere, zero overflow/clipping | [`responsive-080-proof.log`](../findings/laudon-080-release-2026-12-19/responsive-080-proof.log), [`responsive-080-results.json`](../findings/laudon-080-release-2026-12-19/responsive-080-results.json) |
| 0.8.0 instructor bind/start switch path | **PASS** — instructor setup creates Section H, binds `@0.8.0`, starts 10 rounds; student sees Inbox/challenges, IT Lab, IT Powerhouse, map, debrief and Decisions sidebar | [`bind-080-proof.log`](../findings/laudon-080-release-2026-12-19/bind-080-proof.log) |
| 0.7.0 regressions, B4 instructor setup and 96-check responsive proof | **PASS** | `regression-070-*.log`, [`rehearsal-b4-instructor.log`](../findings/laudon-080-release-2026-12-19/rehearsal-b4-instructor.log) |
| Ten-round B6 rehearsal | **PASS — 81.7% / 49.6% / 24.8%; grades 0.8173 / 0.4958 / 0.2483** | [`rehearsal-b6-exact.log`](../findings/laudon-080-release-2026-12-19/rehearsal-b6-exact.log) |
| Public production proofs | **PASS** — health/version, 0.7 design canvas, Enterprise map, navigation/sidebar proof; Sections unchanged | [`production-verify.log`](../findings/laudon-080-release-2026-12-19/production-verify.log) |

PostgreSQL targets were supplied via five disposable databases in a temporary local
`postgres:16` container (removed after the run): host scope, host lifecycle, instructor
start, archive migration and M5. No production database was used for tests.

## Independent review result and remaining boundary

- **Independent audit result (2026-12-19): pack 0.8.0 at code `f042709` passes the
  independent audit for new sections.** The report is
  `findings/audit-080-2026-12-19/REPORT.md` in the detached worktree
  `/home/ubuntu/projects/mis-sim-audit-080-20261219`. Every required area passed except
  Documentation accuracy, which was Partial for `AUD-2026-12-19-002`; that index-line
  correction is recorded in
  [`docs/audit-response-080-2026-12-19.md`](audit-response-080-2026-12-19.md).
- **QA-05 final acceptance remains external/open** (a human/user decision); this audit does
  not close it or authorize moving existing sections. Production Sections A/B/C remain on
  0.7.0.
- Audit handoff packet:
  [`handoffs/laudon-080-2026-12-19/README.md`](../handoffs/laudon-080-2026-12-19/README.md)
  (candidate/scope, reproduction commands, evidence manifest and required report format).
- Suggested review entry points:
  - commits for CURRIC-01..CURRIC-09 and the two production fixes;
  - pack digests above and `build_transformation_content.py` / `build_quellis_pack.py`;
  - `docs/laudon-ch1-objectives-2026-12-19.md`, `ch2-system-roles`, `ch2-inbox-personas`,
    `ch4-challenges`, `ch5-it-powerhouse`, `ch5-it-lab`, `ch6-governance`, `ch9-bullwhip-crm`;
  - `docs/laudon-080-calibration-review-2026-12-19.md` and findings directories;
  - active-feature calibration scenario in `tests/test_transformation_080_calibration.py`
    (review provisional coefficients and whether the active-play scores are acceptable);
  - browser proofs updated for Inbox, Powerhouse, Lab, challenges, navigation and 0.8
    responsive sweep.
- Open review questions: active-feature provisional coefficients, whether 0.7.0 sections
  should ever be rebound versus keeping them frozen and starting 0.8.0 sections fresh, and
  whether AI narration remains optional/off for 0.8.0 classroom use.
- The prior independent audit worktree (`/home/ubuntu/projects/mis-sim-audit-20261219`) did
  not review 0.8.0; the 0.8.0 report is in `/home/ubuntu/projects/mis-sim-audit-080-20261219`.

## Pack-version switch plan

### State at audit time (before post-audit execution)

- At audit time production Sections A/B/C were on `quellis_transformation@0.7.0`
  (round 1, active, results 0) and no section was bound to 0.8.0. After the audit closed
  the user authorized the migration described in **Post-audit execution** above; Sections
  A/B/C are now 0.8.0 round 1 and Showcase S is 0.8.0 round 6.
- `quellis_transformation@0.8.0` is registered and available for new sections.

### Recommended path — new sections on 0.8.0 (verified)

1. Instructor → **Instructor setup** → create the new section.
2. Select `quellis_transformation@0.8.0` in **Registered pack** and click **Bind pack**.
3. Create teams/roster, choose starting strategies, click **Start simulation**; confirm the
   dialog shows **10 rounds**.
4. Verify student navigation shows Inbox, IT Lab, IT Powerhouse, Decisions group, map and
   debrief, and `/api/instances/{id}/transformation` returns `enabled: true` with the 0.8.0
   digest.
5. This path is exercised end-to-end by `frontend/scripts/prove_bind_080.py`.

### Switching existing sections (not performed; explicit authorization required)

- **Do not switch mid-game sections.** Sections that have any decisions, checkpoints,
  transformation results, host-platform rows, schedules or legacy round rows must not be
  rebound; create a fresh 0.8.0 section instead.
- The existing `backend/scripts/switch_section_to_ten_round_case.py` is intentionally
  hardcoded to **0.7.0** and must not be used to rebind to 0.8.0.
- If the user explicitly authorizes moving an untouched round-1 section to 0.8.0:
  1. take and verify a database backup first;
  2. run a dry-run inspection proving the section has no played state (round 1, revision 0,
     empty sheets, only round-0 checkpoint, no schedule/results/host/legacy rows);
  3. implement/test a version-aware switch for 0.8.0 or perform the equivalent
     `InstanceService.bind_pack` + `SimulationService.initialize` flow on a disposable copy
     first;
  4. rebind and reinitialize with the 0.8.0 pack (digest
     `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`), keeping 0.7.0
     registry intact;
  5. verify `/transformation` enabled, 0.8.0 digest, 10 rounds, student screens and challenge
     arrivals before opening to a class.
- **No such switch was performed during C16-9**; the later post-audit user-authorized
  migration used the dedicated `migrate_sections_to_080.py` script and backup above.

### Rollback and backup

- `deploy/deploy.sh` takes a PostgreSQL dump under `~/backups/mis-sim/` whenever the backend
  is rebuilt and keeps the latest 20 dumps; the C16-9 release follows that path.
- 0.7.0 pack files and registry row are unchanged, so existing 0.7.0 sections can continue
  without rollback. If a newly created 0.8.0 section encounters a content issue, pause or
  archive it rather than changing 0.7.0 sections; the DB backup is the recovery point for
  backend data changes.
- Rollback of a deliberate future rebind to 0.8.0 requires restoring the pre-switch backup
  or rebinding before any play; never attempt in-place rollback after play has started.

## Deployment record (2026-12-19)

- C16-9 release commit **`f042709`** was deployed with `deploy/deploy.sh`. Because the
  commit contained backend test changes, the deploy script took a database backup before
  rebuilding the API:
  `~/backups/mis-sim/mis_sim-20261219-212355-pre-f042709.dump` (108,661 bytes; verified
  in the production verification log).
- Release result: `live: local=f042709 production=f042709 public=f042709 api=200`;
  `deploy --check` reports `in sync`.
- Public `/api/health` returned `{"status":"ok"}` and `/version.json` matched `f042709`.
- Public `prove_navigation_loading.py` (M2-301) passed **6 checks with clean diagnostics**
  and public `prove_enterprise_map.py` passed after the C16-9 deploy.
- Production registry still has exactly:
  - `0.7.0` → `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`
  - `0.8.0` → `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`
- Production Sections A/B/C remain on `quellis_transformation 0.7.0`, round 1, active;
  `transformation_round_v1` has 0 rows. **No section was moved to 0.8.0.**
- Evidence:
  [`findings/laudon-080-release-2026-12-19/production-verify.log`](../findings/laudon-080-release-2026-12-19/production-verify.log)
  and [`deploy.log`](../findings/laudon-080-release-2026-12-19/deploy.log).
- The subsequent documentation/evidence commit is republished with
  `deploy/deploy.sh --if-changed` so repository HEAD and production stamps stay in sync.

## Open items after C16-9 builder completion

1. **QA-05 final acceptance** remains external/open; the independent audit of 0.8.0 at code
   `f042709` passed for new sections (docs finding `AUD-2026-12-19-002` corrected).
2. **Pack-version switch of existing sections** was explicitly authorized after the audit
   and executed on 2026-12-19 (A/B/C now 0.8.0 round 1; Showcase S at round 6). The
   `switch_section_to_ten_round_case.py` script remains hardcoded to 0.7.0; the live move
   used `migrate_sections_to_080.py`.
3. Classroom adoption of 0.8.0 uses new sections bound via instructor setup (verified by
   `prove_bind_080.py`).
