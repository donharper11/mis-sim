# Pack 0.8.0 goes live — clean Sections A/B/C and mid-game Showcase (2026-12-19)

After the independent audit closed, the user authorized making 0.8.0 the live production
experience. Existing Sections A/B/C were moved from the frozen 0.7.0 baseline to clean
0.8.0 round 1, and a separate pre-played **Showcase 0.8.0 (mid-game)** section was added so
the complete Laudon shape can be clicked through immediately.

QA-05 final acceptance remains open. The independent audit at `f042709` covered 0.8.0 for
new sections; this post-audit production migration and showcase are verified by the
scripts and proofs below, not by a new independent audit.

## Backups

- Automatic deploy backup before the scripts release:
  `~/backups/mis-sim/mis_sim-20261220-010615-pre-504187e.dump`
- Explicit pre-migration backup:
  `~/backups/mis-sim/mis_sim-20261220-010642-pre-live080.dump` (108,660 bytes)

0.7.0 pack files and registry row remain unchanged (digest
`76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`). 0.8.0 digest is
`2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`.

## Scripts added

- `backend/scripts/migrate_sections_to_080.py` — dry-run by default. Refuses any section
  with played rounds/transformation results; clears only unsubmitted round-1 sheets,
  round-0 checkpoints, runs, schedules and instance-scoped runtime rows; rebinds the
  instance to `quellis_transformation@0.8.0`; sets 10 rounds; reinitializes every team at
  round 1 with `cost_leadership`. Preserves sections, teams, users and enrollments.
- `backend/scripts/seed_showcase_080.py` — dry-run by default. Creates the new
  `Showcase 0.8.0 (mid-game)` section (`code S`) on 0.8.0 with two teams, enrolls existing
  student `M2-301` on Team 1, plays 5 deterministic rounds and leaves round 6 open.
  Team 1 follows the active-feature scenario (objectives, governance/audits, collaborative
  supply chain, Inbox response, ethics/social challenges, Powerhouse programs and deployed
  IT Lab LB-01–LB-04); Team 2 follows the calibrated median baseline.
- `frontend/scripts/prove_live_080.py` — public/local browser proof for the showcase at
  round 6 plus clean Section C at round 1.
- `frontend/scripts/prove_navigation_loading.py` and `prove_enterprise_map.py` updated to
  handle the multi-section login chooser and 0.8.0 map node count.

Both scripts were rehearsed first on fresh SQLite and on a disposable PostgreSQL 16 copy
restored from the production dump; the browser proof passed on both copies before production
was touched. The API was deployed with the scripts (`504187e`); dry runs were inspected;
then the migration and showcase were applied.

## Production result

| Section | Instance | Pack | State | Enrollments |
|---|---|---|---|---|
| A | 1 | 0.8.0 | Active, round 1 of 10, clean sheets | 4 + 4 (preserved) |
| B | 2 | 0.8.0 | Active, round 1 of 10, clean sheets | 4 + 4 (preserved) |
| C (`Section C (10-round model)`) | 3 | 0.8.0 | Active, round 1 of 10, clean sheets | 1 + 0 (preserved) |
| S (`Showcase 0.8.0 (mid-game)`) | 4 | 0.8.0 | Active, **round 6 of 10** (rounds 1–5 closed) | 1 (M2-301 on Team 1) + 0 |

- Section C's old saved-but-unsubmitted Collaboration command was cleared as part of the
  clean reset; A/B/C have 0 transformation rows, 2 draft runs each, empty round-1 sheets and
  only round-0 checkpoints.
- Showcase S has 5 `transformation_round_v1` rows, 12 sheets across rounds 1–6, 12
  checkpoints, 2 runs at round 6/advanced 5, and 10 legacy round results (2 teams × 5).
  Round-5 Team 1 record: firm score `0.3804`, revenue `$12.8M`; all four IT Lab modules
  deployed, two programs, governance policy with round-5 sample audit, two objectives
  (`innovation`, `operational_excellence`), collaborative supply chain with Bullwhip
  diagnostic, six answered ethics/social challenges and one answered Inbox request.
- Public proofs after apply:
  - `prove_live_080.py` (production): **11 checks, clean diagnostics**;
  - `prove_navigation_loading.py` (M2-301, production): **6 checks, clean diagnostics**;
  - `prove_enterprise_map.py` (production): passed.
- Production read-only proofs do not post decisions or switch anything; only
  `M2-301.last_active_at` advanced from authentication.

## How to inspect

1. Open <https://mis-sim.camdani.com>, sign in as student `M2-301` with the documented
   development password (see `docs/demo-accounts.md`; OPS-05 rotation remains open).
2. The login chooser now lists **Section C (10-round model)** and **Showcase 0.8.0
   (mid-game)**. Choose **Showcase 0.8.0 (mid-game)**.
3. Explore the full round-5 state: Dashboard (score/Bullwhip/CRM/challenges), Strategy
   objectives, Inbox requests + challenges, IT Lab (LB-01–LB-04 deployed), IT Powerhouse
   programs, Data hub governance/audit, Enterprise map diagnostics and Debrief outcomes.
   The section is open at round 6 of 10.
4. Choose **Section C (10-round model)** for a clean 0.8.0 round-1 start (0 objectives, no
   lab modules, empty sheets). Sections A and B are likewise clean round 1 on 0.8.0.
5. Instructors can open the course in instructor setup/monitoring and see Sections A, B, C
   and S. Existing team names/enrollments in A/B/C are preserved; Team 2 of Showcase has no
   student.

## Evidence

- [`findings/live-080-migration-2026-12-19/`](../findings/live-080-migration-2026-12-19/)
  contains dry-run/apply logs, local SQLite and disposable PostgreSQL proof logs, production
  verification and the public proof logs.
- `deploy/deploy.sh --check` reports the current docs stamp in sync; code release for these
  scripts is `504187e`.
- The 0.7.0 sections state recorded in the audit report/release-readiness doc described the
  audit-time state before this user-authorized migration; QA-05 remains a human decision and
  is not self-awarded.


## Postscript (2026-12-20)

The Showcase section S was archived after the demo, and Section C was rebuilt as a clean
six-company pilot (`M2-301` on Ampfield Energy; five calibrated AI rivals). See
[`pilot-2026-12-19.md`](pilot-2026-12-19.md) for the cleanup, bug sweep, QA-08 and
calibration evidence. The Showcase state is preserved in the archived instance.
