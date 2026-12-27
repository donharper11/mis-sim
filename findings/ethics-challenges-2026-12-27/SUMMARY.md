# 0.9 Inbox cleanup — Ethics & challenges (2026-12-27)

## Decision

- Hide all 10 authored Inbox request messages from the 0.9.0 student view at the application
  layer. Do not edit `quellis_transformation@0.9.0`; its content digest is unchanged.
- Keep the 13 ethics/social challenges as the separate curriculum layer and rename the student
  navigation item/page to **Ethics & challenges** for 0.9.0.
- 0.8.0 sections keep their original Inbox request flow and label.
- Remove the Stakeholder signals mention from the one-time Orientation copy.
- Firm-specific report-derived signals remain future work for a later feature/pack version with
  an instructor briefing.

## Changes

- `backend/app/transformation/inbox.py`: `build_view(..., include_requests=False)` returns an
  empty request list with `requests_hidden: true`, while the challenge builder is untouched.
- `backend/app/transformation/present.py`: passes `include_requests=not competition_mode`, so
  only competition (0.9.0) sections hide requests; 0.8.0 retains them.
- `backend/tests/test_competition_runtime.py`: asserts hidden requests and retained challenges
  for the 0.9 API payload.
- `Inbox.dc.html`: challenges-only layout with an **Ethics & challenges** header, challenge
  counters, cards and notes; request header, management-level cards, filters and request panel
  are hidden when `requests_hidden` is true. Request UI remains for 0.8.0.
- Navigation labels: `DesignShell`, `AppShell`, `dcRuntime` and `DesignScreen` use
  **Ethics & challenges** when `inbox.requests_hidden` is true and **Inbox** otherwise.
- `CompetitionCockpit.jsx`: Orientation copy no longer mentions Stakeholder signals.
- `frontend/scripts/prove_cockpit_090.py`: verifies the new label, absence of Tom Becker and
  request filters, and presence of a challenge card.

## Verification

- Backend targeted tests: 26 passed across competition runtime, inbox, inbox API and challenges.
- Frontend `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py`: passed 14 functional checks + 30 responsive/tab checks at
  1440/1280/1024/720; Section K and the 0.9.0 digest remained unchanged.
- Production release **`dd4cf9e`** deployed via `deploy/deploy.sh` (DB backup, API rebuild);
  `/version.json` = `dd4cf9e`, `/api/health` 200, `/login` 200.

Logs: `deploy-dd4cf9e.log`, `smoke-dd4cf9e.log`, `cockpit-proof.log`, `responsive-results.json`.
