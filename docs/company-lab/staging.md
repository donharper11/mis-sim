# PostgreSQL classroom rehearsal

The [deployment configuration](../../docker-compose.yml) specifies PostgreSQL 16. The [competitive release record](../competitive-0.9.0-release-record-2026-12-25.md) also documents PostgreSQL 16. This rehearsal used PostgreSQL 16.16 on the development VM.

## Repeat the check

From `backend`, run `python3 scripts/review_staging.py` as a non-root user with backend test dependencies and the PostgreSQL 16 binaries installed under `/usr/lib/postgresql/16/bin`. Leave Python assertions enabled.

The script initializes its own database cluster inside a private temporary directory. It disables TCP, uses a Unix socket in that directory, verifies the server version and data directory, applies all Alembic migrations, and creates synthetic student enrollments. It accepts no target URL. It stops the database and removes its temporary directory when finished. No production dump, account or deployment is involved.

## Test sequence

1. Start two v7 Quellis sections through the instructor start service. Each class has ten one-student teams. Each uses the ten quarters of the [replay scenario](replay.md).
2. Save each firm's sheet. Schedule a deadline already elapsed by one second, with one minute of grace. Before a scheduler tick, attempt another save in each section and require a locked response. Tick at the deadline and confirm both sections lock.
3. Release two instructor advances from the same thread barrier using independent database sessions. Pass the end of the grace period as the scheduler clock. Require both advances to succeed, their runtime intervals to overlap, and the database to contain one section result and ten team closes per class for that quarter.
4. Check checkpoint and result counts, team IDs and balanced statements. Rebuild each firm's schema 5 snapshot from the committed team records.
5. Stop PostgreSQL after Q1, start it again against the same temporary directory, and repeat the checks. Retry one Q1 team advance per class and compare its full payload with the saved result. Repeat the concurrent close through Q10.

## Results

All migrations through `20261210_0016` applied. The full rehearsal passed with 20 section results, 200 team results and 220 checkpoints. Two preliminary runs covered Q1 and Q2. Each preliminary run produced four section results, 40 team results and 60 checkpoints including the 20 opening checkpoints.

| Run and quarter | Class 1 | Class 2 | Elapsed for both |
| --- | ---: | ---: | ---: |
| First Q1 | 2.260 s | 2.112 s | 2.260 s |
| First Q2 after database restart | 3.728 s | 3.729 s | 3.729 s |
| Second Q1 | 2.337 s | 2.337 s | 2.338 s |
| Second Q2 after database restart | 3.547 s | 3.547 s | 3.548 s |

Timings cover concurrent instructor advances after locking. Setup, student edits, scheduler locking, restart and report verification are excluded. This exercises two distinct sections on one development VM. It does not establish production throughput, behavior under a network outage, or simultaneous advances of the same section. The ten-quarter SQLite replay separately covers deferred commit failures and automatic scheduler advancement.

## Full ten-quarter rehearsal

| Quarter | Both classes, elapsed seconds |
|---|---:|
| Q1 | 2.367 |
| Q2 | 3.710 |
| Q3 | 4.569 |
| Q4 | 5.109 |
| Q5 | 5.403 |
| Q6 | 6.154 |
| Q7 | 6.591 |
| Q8 | 6.835 |
| Q9 | 7.598 |
| Q10 | 7.126 |

The longest concurrent advance took 7.598 seconds. All 200 firm closes passed, including checks after the database restart. The timing excludes decision validation before lock and rebuilding the reports after close.
