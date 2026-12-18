# Seeded ten-round instructor/student rehearsal — 2026-12-16

**Scope:** builder/local REHEARSAL-01 evidence on a disposable SQLite database, using the
normal instructor and student UI flows and the live ten-round pack
`quellis_transformation` 0.7.0. This is a seeded technical rehearsal, **not** an
independent audit and **not** the observed human pilot in `pilot-rehearsal.md`.

## Reproduction

```bash
# fresh disposable database
rm -f /tmp/mis_sim_browser_070.db
cd backend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_070.db' \
SECRET_KEY='local-070-test' \
python3 scripts/seed_readiness_demo.py \
  --database-url 'sqlite+aiosqlite:////tmp/mis_sim_browser_070.db'
cd ../frontend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_070.db' \
SECRET_KEY='local-070-test' \
python3 scripts/setup_s5_section.py

# API and Vite (separate terminals)
cd ../backend
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_070.db' \
SECRET_KEY='local-070-test' PYTHONPATH=. \
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8212

cd ../frontend
API_TARGET='http://127.0.0.1:8212' npm run dev -- --host 127.0.0.1 --port 3004

# rehearsal (from frontend)
DESIGN_BASE='http://127.0.0.1:3004' \
DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_070.db' \
REHEARSAL_OUT='/tmp/mis-sim-rehearsal' \
python3 scripts/prove_b6.py
```

The script is `frontend/scripts/prove_b6.py`. Evidence written by the run is preserved in
[`../screenshots/rehearsal-2026-12-16/`](../screenshots/rehearsal-2026-12-16/)
(`rehearsal-results.json` plus screenshots).

## Result

**PASS** — all ten rounds advanced and the persisted outcomes match the authored
calibration exactly:

| Team | Script | Firm score | Grade | Round-10 perspectives (financial / customer / internal / learning) |
|---|---|---:|---:|---|
| Team 1 | competent | **81.7%** | **0.8173** | 100.0% / 65.3% / 81.3% / 80.4% |
| Team 2 | median | **49.6%** | **0.4958** | 76.8% / 32.6% / 48.5% / 40.5% |
| Team 3 | negligent | **24.8%** | **0.2483** | 49.4% / 20.1% / 23.5% / 6.4% |

Round-10 debrief text was read through normal navigation from each student's dashboard;
for example the competent team's debrief shows firm score 81.7%, financial 100.0%,
customer 65.3%, internal 81.3%, learning and growth 80.4%, revenue $24,697,483, operating
profit $6,594,727 and operating margin 26.7%. The negligent team's low score is visible
against the same measures, with learning and growth at 6.4% reflecting the unsupported
path.

## What the rehearsal exercised

1. **Instructor setup and start (normal UI):** create Section R, bind registered pack
   `quellis_transformation 0.7.0`, create three teams, enroll six seeded students, assign
   each student to a team, explicitly choose each team's starting strategy
   (Cost Leadership), resolve readiness, review the start dialog (10 rounds, three teams)
   and confirm start.
2. **Round control lifecycle (normal UI):** pause instance → observe paused status → resume
   → observe active status; lock all → reopen Team 1 → observe Team 1 draft while others
   remain locked → re-lock all → advance.
3. **Ten student rounds (normal decision screens):** each team played its scripted
   decisions through Marketplace buys, hiring, and Data hub actions; after each save the
   stored commands were read back and compared with the intended decisions; all ten rounds
   locked and advanced through Instructor Round Control.
4. **Debrief:** each student opened Debrief from the design-screen navigation after round
   10; `Round 10 results` contained the expected firm score for competent, median and
   negligent teams; screenshots saved for competent and negligent debriefs.
5. **Monitoring:** instructor opened Monitoring, selected Section R and saw `10 of 10`
   with all three team rows.
6. **Grading and export:** derived grades matched `0.8173 / 0.4958 / 0.2483`; baseline CSV
   export matched all three teams. A documented override (`0.5`, reason “Rehearsal
   controlled override”) was saved, verified in the grades table and in a second CSV export,
   then cleared; the derived grade returned. The persisted `grade_override` row has NULL
   override/reason, confirming the clear.
7. **Lifecycle:** Section R was cloned to Section S (setup copy, no runtime copied), the
   cloned setup instance was reset through the UI modal with confirmation, and the completed
   Section R instance was archived through the UI modal. After archive, R was removed from
   the active setup section selector; notice “Instance archived.” appeared.
8. **Persisted state read directly from SQLite:**
   - Section R: instance 4, pack 0.7.0, `current_round=10`, `total_rounds=10`, `archived`;
     three runs (Team 1/2/3) all `current_round=10`, `advanced_round=10`, `completed`.
   - `transformation_round_v1` has 10 rows for instance 4 with rounds 1..10.
   - Section S (clone): instance 5, pack 0.7.0, round 0, `setup`, zero
     `transformation_round_v1` rows and zero `simulation_run_v1` rows after reset.
   - Sections A/B/C were not modified by the rehearsal.
9. **Responsive checks during the rehearsal (14 measurements):** student Dashboard and
   Applications at 1440, 1280, 1024 and 720; instructor Round control at 1024/720;
   Monitoring at 1024/720; Grading at 1024/720. All had **0** horizontal overflow.
10. **Diagnostics:** **0 page errors, 0 unexpected console errors, 0 unexpected HTTP
    errors.** The intentional `409 /api/auth/login` section-choice responses are counted
    explicitly (`expected_auth_409=3`, `matching_console_409=3`, `unmatched_console_409=0`
    after the audit follow-up); any extra console 409 or any non-login HTTP 409 fails.

## Evidence files

- [`rehearsal-results.json`](../screenshots/rehearsal-2026-12-16/rehearsal-results.json) —
  machine-readable results, checks, responsive measurements and diagnostics.
- `competent-debrief.png`, `negligent-debrief.png` — round-10 debrief screens.
- `student-dashboard-720.png`, `student-applications-720.png` — narrow-width student screens.
- `instructor-grading.png`, `instructor-setup-archived.png` — instructor operations evidence.

## Limits

- Disposable SQLite on localhost with seeded demo accounts; no production data was read or
  written by this rehearsal.
- The API helper in the script is used only to read section/instance IDs for lifecycle
  confirmation dialogs; every start, pause/resume, reopen, lock, advance, save, debrief
  navigation, monitoring, grading, override, export, clone, reset and archive action is
  performed through the UI.
- Independent candidate sign-off (QA-05), representative simulated cohort load (QA-08) and
  the observed human pilot remain separate; this report does not claim them.

## Independent audit follow-up (2026-12-16)

The independent audit passed REHEARSAL-01 (Section R archived round 10 with
0.8173/0.4958/0.2483; Section S setup round 0; override NULL; only login HTTP 409s) and
raised `AUD-2026-12-16-005` against the script's console diagnostic filter. `prove_b6.py`
now counts expected login 409 responses and reconciles console 409 messages strictly
against that count; the re-run passed with expected=3, matching=3, unmatched=0. See
[`audit-response-2026-12-16.md`](audit-response-2026-12-16.md).
