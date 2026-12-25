# QA-08 — cohort load profile (2026-12-19)

Status: **profile completed**. This measures the repair-inclusive read and all-team
advance paths on pack 0.8.0 under representative class sizes; it does not claim a service
level agreement or large-scale capacity beyond the numbers below.

## Method

- Script: `backend/scripts/profile_cohort_load.py`.
- Environment: disposable PostgreSQL 16 container restored from the production dump
  (registry 0.8.0 path pointed at the local pack only for the rehearsal), build host with
  16 logical CPUs and 99 GiB RAM, Python 3.12, local SQLAlchemy sync engine using default
  pool settings.
- The script creates a fresh `0.8.0` section with N teams following the calibrated
  archetype mix, plays five full rounds through `SimulationService` and the shared
  transformation market round, then runs concurrent repair-inclusive `read` calls
  (students per team x teams) and concurrent lightweight `read_budget` calls.
- Calibration was checked at round 5 on the persisted result records against the pure
  engine `run_scripts` output for the same team scripts: **0 mismatches** in both runs.

## Results

### Ten-team section (60 concurrent students)

Scripts: 3 competent, 4 median, 3 negligent. Five rounds closed.

| Measure | Result |
|---|---|
| Single read, round 1 | 53 ms |
| 60 concurrent repair-inclusive reads, round 1 | p50 1.03 s, p95 1.51 s, max 2.44 s, wall 4.21 s |
| 60 concurrent budget reads, round 1 | p50 0.13 s, p95 0.20 s, max 0.27 s, wall 0.86 s |
| 60 concurrent repair-inclusive reads, round 5 | p50 3.71 s, p95 7.89 s, max 9.57 s, wall 13.21 s |
| 60 concurrent budget reads, round 5 | p50 0.56 s, p95 0.92 s, max 1.10 s, wall 2.74 s |
| All-team round transition (save + lock + advance) | 2.14 s (R1), 3.34 s (R2), 4.64 s (R3), 5.20 s (R4), 5.68 s (R5); avg 4.20 s |
| First advance (shared market round) | 0.12 s (R1) → 0.34 s (R5) |
| Round-5 calibration vs pure engine | **exact, 0 mismatches** |

### Six-team section (36 concurrent students — pilot shape)

Scripts: 2 competent, 2 median, 2 negligent. Five rounds closed.

| Measure | Result |
|---|---|
| Single read, round 1 | 79 ms |
| 36 concurrent repair-inclusive reads, round 1 | p50 0.85 s, p95 1.19 s, max 1.29 s, wall 2.50 s |
| 36 concurrent budget reads, round 1 | p50 0.12 s, p95 0.20 s, max 0.21 s, wall 0.49 s |
| 36 concurrent repair-inclusive reads, round 5 | p50 3.39 s, p95 4.79 s, max 4.91 s, wall 7.65 s |
| 36 concurrent budget reads, round 5 | p50 0.45 s, p95 0.77 s, max 1.08 s, wall 1.62 s |
| All-team round transition (save + lock + advance) | 1.30 s (R1), 1.98 s (R2), 2.97 s (R3), 3.00 s (R4), 3.45 s (R5); avg 2.54 s |
| Round-5 calibration vs pure engine | **exact, 0 mismatches** |

## Interpretation / readiness boundary

- All-team **advance** is comfortably bounded: 3.45 s max for six teams at round 5 and
  5.68 s for ten teams; the shared market round is 0.12–0.34 s.
- Lightweight `read_budget` stays sub-second at both sizes.
- **Repair-inclusive full reads are CPU-heavy when many students read simultaneously**:
  at six teams / 36 concurrent reads, round-5 p95 is 4.79 s; at ten teams / 60 concurrent
  reads, round-5 p95 is 7.89 s (13.2 s wall). At round 1 the same calls are 1.19–1.51 s p95.
  The single-process Python API serializes CPU work; typical sequential reads are ~0.1–0.2 s.
- This is sufficient technical evidence for a normal small-class pilot (5–6 teams) with
  paced traffic. If a large class all refreshes a round-5 dashboard at the same instant,
  full-read tail latency can be several seconds. Follow-up optimization (if needed) would
  target repeated repair-assessment work in full reads / response size or adding API
  workers; no functional or calibration defect was found.

## Evidence

- [`findings/bug-sweep-pilot-readiness-2026-12-19/qa08-profile-10teams.log`](../findings/bug-sweep-pilot-readiness-2026-12-19/qa08-profile-10teams.log)
  and `qa08-profile-10teams.json`
- [`findings/bug-sweep-pilot-readiness-2026-12-19/qa08-profile-6teams.log`](../findings/bug-sweep-pilot-readiness-2026-12-19/qa08-profile-6teams.log)
  and `qa08-profile-6teams.json`

Reproduce on a disposable database only:

```bash
cd backend
DATABASE_URL='postgresql+asyncpg://.../disposable' PYTHONPATH=. \
  python3 scripts/profile_cohort_load.py --teams 10 --rounds 5 --students-per-team 6 \
  --output /tmp/cohort-load-profile.json
```

## Launch cohort cap (2026-12-25)

`MAX_TEAMS_PER_SECTION = 10` is now enforced when creating a section (API and service) so a
launch section cannot exceed the 10-team / 60-student profile measured here. Paced student
traffic is comfortable; a simultaneous classroom demo at round 5 can see multi-second
full-read delays (p95 4.79 s at 6 teams / 36 students, 7.89 s at 10 teams / 60 students; no
crashes). Use a 6-team / 36-student section for simultaneous in-class demos unless full-read
optimization or additional API workers are added first.
