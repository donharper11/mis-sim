# AI coach navigation and stakeholder interview roster — 2026-12-27

> Follow-up `5d67f2f` removed Stakeholder interviews from the 0.9 student view per instructor decision; 0.8 keeps it. See `findings/ai-coach-09-only-2026-12-27/SUMMARY.md`.

## Root causes

- **AI coach menu unstable:** React pages (`DesignShell`) rendered the **AI coach & interviews**
  link, while the embedded `.dc.html` design screens rendered their own sidebar without a
  Coach item. Moving between React and embedded pages therefore made the item appear and
  disappear.
- **Stakeholder interviews empty in 0.9:** when authored Inbox requests were hidden for 0.9
  (`inbox.build_view(..., include_requests=False)`), the payload returned `personas: []`.
  `Coach.jsx` builds its Stakeholder interviews roster from `transformation.inbox.personas`,
  so the tab showed the empty-roster message.

## Fixes

- `backend/app/transformation/inbox.py`
  - The hidden-requests 0.9 branch now keeps the authored persona roster (8 personas),
    with `active_request: ""` and `open_count: 0`, so interviews remain available without
    re-enabling the authored Inbox requests.
  - Deterministic persona replies no longer mention open Inbox requests when requests are
    hidden; they point to Dashboard reports, strategy and KPI gaps for improvement and keep
    the persona available for non-scoring context.
- `frontend/src/design/dcRuntime.js`
  - Adds `Coach.dc.html -> /coach` routing and injects the **AI coach & interviews** link
    into embedded sidebars in the same position as `DesignShell`, so the menu is stable on
    every page.
- Tests/proof:
  - Backend asserts 8 personas remain available while requests/challenges stay as designed.
  - `prove_cockpit_090.py` verifies the Coach link exists on an embedded screen, navigates
    to `/coach`, shows the 8-person Stakeholder interviews roster, and loads a grounded
    non-scoring reply.

## Behavior clarified for students/instructors

- **Ethics & challenges scheduling:** 13 authored challenges arrive across rounds 1-10
  (1, 1, 2, 1, 1, 1, 2, 1, 2, 1). They remain visible once arrived; unanswered ones stay
  open. Effects apply when the round closes.
- **Team-level:** challenge responses are stored on the team state, not per student user.
  Any team member's saved response applies to the shared firm budget, data/KPI/trust state
  and final team score; optional notes are non-scoring narration. There is no individual
  challenge grade separate from the team result.
- **Stakeholder interviews:** the tab shows the 8 authored case personas (Tom Becker,
  Ana Petrova, Ines Moreau, Grace Liu, and others), not Inbox requests. Replies are grounded
  in current team state and are non-scoring.

## Verification

- Backend targeted tests: 43 passed (competition runtime, inbox, inbox API, challenges,
  persona API).
- Frontend `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py`: 16 functional checks + 34 responsive/tab checks at
  1440/1280/1024/720 passed.
- Production release `956de03` deployed (database backup + API rebuild); `/version.json` =
  `956de03`, `/api/health` 200, `/login` 200.

Logs: `deploy-956de03.log`, `smoke-956de03.log`, `cockpit-proof.log`, `responsive-results.json`.
