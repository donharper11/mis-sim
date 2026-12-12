# 15 — Where we are, and the order from here

**Written 2026-12-11. This file is the order.**

`design/08`, `design/12`, `design/14`, and `TODO.md` stay as the record of how the engine and the older pages were built. When one of them names a different next step for the 10-round screens or for launch, this file wins. Do not pick the next task from memory or from a nearby file.

## Where we are

The 10-round case runs. A student on the preview can open all twelve designed screens. Marketplace, Data hub, and Hiring save real decisions. Research, Applications, and Training show this case. Dashboard shows the round result from the same rules the round runs, or says the result appears when the round closes. Rollout lists the systems saved on the Marketplace, with their rollout, cut-over, training, and licences. Strategy shows the strategy this section was given. Inbox, IT infrastructure, IT Lab, and IT Powerhouse say this case does not include that exercise. IT infrastructure also shows the platform name the case already has. The public site still shows the old shell.

- Branch `build/readiness-2026-10-06` is deployed at `67afd44`. A1 through B6 are in that release. B6 is `13150b7`. `67afd44` clears the two warnings that blocked the release.
- Public site https://mis-sim.camdani.com is `df992ff`.
- Sections A and B are the 6-round case, round 1, demo accounts, no live students.
- Section C is the 10-round preview. Student M2-301 sees the designed screens.
- Engine slices S1 through S4 are a local pass. The firm score exists. A 10-round section's grade reads that firm score. A 6-round section still uses the scorecard.
- A disposable rehearsal has played all 10 rounds on the designed screens. Competent finished at 81.7%, Middle at 49.6%, and Negligent at 24.8%.
- The script that points a named live section at the 10-round case is `backend/scripts/switch_section_to_ten_round_case.py`. It was run on 2026-12-12 for Sections A and B. Both are on quellis_transformation 0.3.1 at round 1 of 10. Section C was already on that case and was not changed.
- There is no People page. Hiring is a tab on the Marketplace.

| Step | What a student can do | Where it stands |
|---|---|---|
| D0 | Open the twelve designed screens, with the real team, budget, round, and lock in the top bar | Done, `659597f` |
| D1 | Save a system, with rollout, cut-over, training percent, and licences | Done, `90cfcff` |
| D2 | Save an audit, cleansing, or governance for a real data set | Done, `d1d2edf` |
| D3 | Save a hire for one of the four real roles | Done, `9bfbd98` |

A1 through B4 passed on a disposable stack on 2026-12-12. B5 passed on 2026-12-12. B6 passed on a disposable stack on 2026-12-12. Finish line B is met on this branch. Recruiting is not a step in this file.

## Two finish lines

**Finish line A — the new screens are in place.** A student on Section C opens each of the twelve designed screens and sees this case. The decisions the case runs can be saved, and they are still there after reload. The page does not present a sample firm, sample money, or an invented score as the student's result. A1 through A7 are this line. The line is met on the branch when A7's proof passes. The student sees it on the public site only after a deploy, and a deploy waits until you ask.

**Finish line B — launch-ready.** After A. We run the course ourselves with demo accounts: set a section up, play all 10 rounds as a competent team, a middle team, and a negligent team, read the firm score, grade, and export. Instructor setup, lock, and advance work for 10 rounds. The switch script exists. It is not run until you say to switch Sections A and B. Recruiting a real class is after this line. B1 through B6 are this line.

## Rules for every step

- Do the steps in order. One step at a time.
- A step is done when its proof passes on a disposable stack. Then stop, and name the next step from this file.
- Use real case content or real engine results. Where the case has nothing to show, keep the designed frame and say so in one sentence. Remove the fictional records.
- Do not add work to the old 6-round decision pages.
- Do not invent a People page.
- Do not deploy, and do not switch Sections A or B, unless the step says so.
- Do not merge to `main`. That review is still open, and it is not one of these steps.
- A screen that needs new rules is listed under "Not in either finish line." It does not get a turn until this file is revised to give it one.

## Finish line A

### A1 — Research

Show the nine unit briefs and the four process walks that already play on the old Research page. Spotting a problem stays on that student and does not change the firm score. Interviews are not this step.

Done when a disposable browser, signed in as M2-301, opens Research, sees the real unit names, opens a walk, and does not see Team Volt. Passed 2026-12-12.

### A2 — Applications

Show the three vendor demos that already play on the old Applications page. They do not change the firm score. No scored fit-gap. No wizard that saves a system the Marketplace does not sell.

Done when the same browser opens Applications, plays one demo, and does not see an invented fit score. Passed 2026-12-12.

### A3 — Training

Show the sample lesson that already plays at `/lesson`. The score is the student's and does not change the firm score. No training calendar.

Done when the same browser opens Training, reaches the lesson, and does not see a calendar of sample sessions. Passed 2026-12-12.

### A4 — Dashboard

Show the firm score, revenue, and the four perspectives from the same rules the round runs. Before a round has closed, the page says the result appears when the round closes. No sample plant figures.

Done when the same browser opens Dashboard on round 1 and sees that sentence, with no sample revenue. Passed 2026-12-12.

### A5 — Rollout

List the systems this team has ordered, with the rollout, cut-over, training percent, and licences already saved on the Marketplace. No go-live clock, no ticket queue, and no go-live email.

Done when the same browser opens Rollout after a saved system and sees that system's real rollout, and does not see a sample plan name. Passed 2026-12-12.

### A6 — Strategy

Show the strategy the section was given, in the case's words. The other prototype strategies are not choices, because choosing one does not change the 10-round result. No peer-team names.

Done when the same browser opens Strategy, sees the section's strategy, and does not see Team Volt. Passed 2026-12-12.

### A7 — Screens the case does not run

Inbox, IT infrastructure, IT Lab, and IT Powerhouse. Keep each designed frame. Remove the fictional records. One sentence on each page: this case does not include that exercise. The infrastructure page may show the platform name the case already has.

Done when the same browser opens all four, sees that sentence on each, and does not see Team Volt or a sample lab or program title. Passed 2026-12-12.

A7 passing is finish line A on the branch.

## Finish line B

These start after A7. Do not start them early.

### B1 — Proof still owed from the decision screens

On the designed screens, a plan that costs more than the budget is refused, the shortfall is shown in dollars, and the plan is not stored. After one round advances, the debrief shows the firm score, revenue, and learning and growth, with no raw keys. Passed 2026-12-12.

### B2 — Ten-round rehearsal

Play all 10 rounds on the designed screens as a competent team, a middle team, and a negligent team. Record the firm score for each. The engine already has scripted games. This step is the play on the screens. Passed 2026-12-12. Firm scores: Competent 81.7%, Middle 49.6%, Negligent 24.8%.

### B3 — Grading

A 10-round section's grade reads the firm score from B2, not the old scorecard. Passed 2026-12-12. Competent 81.7%, Middle 49.6%, Negligent 24.8%.

### B4 — Instructor tools

Prove setup, lock, and advance on a 10-round section through the instructor screens. These screens already read the section's round count. This step is the proof, and a fix if the proof fails. Passed 2026-12-12. A new section bound the 10-round case, started at round 1 of 10, locked, and advanced to round 2 of 10. A 6-round section still showed round 1 of 6.

### B5 — Switch script

Write the script that points a live section at the 10-round case. Do not run it. Sections A and B stay on the 6-round case until you say to switch. Passed 2026-12-12. The script is `backend/scripts/switch_section_to_ten_round_case.py`. It was run on 2026-12-12 for Sections A and B, after `67afd44` was deployed. Both sections are on the 10-round case at round 1 of 10.

### B6 — Full course rehearsal

Demo instructor and demo student, through the normal screens: setup, decisions, all 10 rounds, debrief, grade, and export. Record the results. This is `REHEARSAL-01`. Passed 2026-12-12. An instructor set up section R on the setup screen. Team 1, Team 2, and Team 3 played the competent, middle, and negligent decisions for all 10 rounds. The debrief read 81.7%, 49.6%, and 24.8%. Grading and the CSV export read 0.8173, 0.4958, and 0.2483. Sections A and B stayed at round 1 of 6.

B6 passing is finish line B. The site is ready for a class to be recruited. Recruiting is not a step in this file.

A deploy of the branch happens when you ask to look, at whatever step is then done. A deploy is not a step that unlocks the next one, and it does not switch Sections A and B. The branch was deployed on 2026-12-12 at `67afd44`. The switch was run after that deploy.

## Not in either finish line

These are real ideas in the older documents. They are not the current work, and they do not block A or B. Each one needs a new written rule in this file before any screen is built for it.

- Training calendar, seats, and hours away from the line
- Go-live runbook, hypercare tickets, and the go-live email
- IT Powerhouse programs, invitations, and attendance
- IT Lab exercises
- Infrastructure map, swaps, purchase orders, and month-end replay
- Inbox messages
- Interviews
- Scored fit-gap and an applications wizard
- Query console and the supplier-pair exercise
- Textbook coach, debrief narration, and the other AI items
- A second industry pack
- A People page

## What changed for the older "next step" lines

`design/14` used to say S6 was next after the decision screens. The decision screens in that sentence are D1 through D3 here. The launch work that document called S6 is B2 through B5 here, and it waits until A7.
