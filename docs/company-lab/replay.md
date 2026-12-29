# Ten-firm quarterly replay

Run `python3 scripts/e6_replay.py` from `backend` with the backend test dependencies installed. The script creates a fresh SQLite database in a temporary directory. It sets its own in-memory default database URL and signing key, creates a local test roster, and deletes the directory on exit. No database argument or server is needed. A failed assertion exits with an error.

The exercise covers the current quarterly v7 model. The three internal monthly periods proposed in [P5](../../design/21-operating-company.md) are still outside the engine. These results describe ten class closes and 100 team results. They cannot establish capacity for monthly processing, concurrent classes or PostgreSQL.

## Scenario

Ten cost-leadership firms start in one competitive Quellis section through the instructor start service. Five buy knowledge and collaboration applications in Q1 and use collections follow-up from Q2. Two of these firms change guide permissions in Q3, Q6 and Q8. Two other firms buy Kingdee in Q1, run parallel checks in Q3, transfer posting authority in Q4 and purchase integration in Q5. Three firms count stock in Q4 and Q7.

## Checks

* The scheduler receives explicit clock values. Q1 stays pending one second before the deadline, locks at the deadline and rejects a sheet change. The one-minute grace period delays automatic advancement. A tick at 59 seconds still reports locked. At 60 seconds the scheduler advances, and a second tick returns the completed state. This checks the scheduler path when ticks arrive. It does not measure polling delay or test a request arriving after wall-clock expiry before a tick.
* In Q2, team 1 cannot close while team 10 remains unlocked. In Q2–Q10 a locked sheet rejects a change. All ten teams repeat each advance at its original revision. Each replay must equal the stored result. The wrong revision fails. The cumulative result count rises by exactly ten per quarter.
* In Q5, a separate copy of the locked database uses a deferred SQLite foreign key violation to force real commit failures. A failed market commit leaves no Q5 market row. A failed team commit leaves the one shared market row in place. Neither failure leaves a Q5 team result or checkpoint. All ten teams remain locked at Q4. After removing the injected failure, team 1's recovered Q5 payload must equal its clean close in the original database.
* After Q5 the worker process exits. Another process loads the pack and opens the database to complete Q6–Q10. The script verifies ten completed runs and requests each team's schema 5 company history through the in-process HTTP API under the test instructor identity.

## Measurements

One run on the development VM with Python 3.12 and local SQLite produced these results. Values describe one run, with no service-level guarantee.

| Measurement | Result |
| --- | ---: |
| Median ten-team close across Q1–Q10 | 2.832 s |
| Median full-history HTTP request after Q10 | 52 ms |
| Shortest to longest request | 46–113 ms |
| Uncompressed JSON per team | 812,155–915,136 bytes |
| 100 persisted team result payloads | 16,762,206 bytes |
| 10 section result objects | 7,600,186 bytes |
| 10 section state objects | 5,088,561 bytes |
| Complete SQLite file, including checkpoints and indexes | 80,453,632 bytes |

The close timer starts after all sheets lock. Q1 includes scheduler publication. Q2–Q10 use sequential service advances. Decision saves, locking, failed-commit experiments, restarts, retry checks and reports are timed separately or excluded. The script prints the first close and full retry time for each quarter. The report timer covers a sequential, authenticated API request through response serialization, without a network or browser. The stored byte counts measure SQLite JSON values, which overlap in content. The full file size already includes them.

All 100 replays matched. Both failed commits recovered as expected. All ten reports reconciled. For capacity planning, measure peak class concurrency and database read volume on a disposable deployment matching production before setting storage limits or a deadline buffer.
