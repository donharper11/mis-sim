# Frontend Debrief

## Current state (2026-12-27)

The standalone student **Debrief** navigation item has been removed. Causal explanations,
score/share/profit bridges, statements, adoption, supplier allocation and grounded
narration now live in **Dashboard → Reports** (`CompetitionReports` inside
`CompetitionCockpit.jsx`), populated from the opening snapshot before the first close and
from closed-round records afterwards. `/debrief` redirects to `/?tab=reports`.

The student navigation (design shell and live design screens) no longer renders a Debrief
link. The legacy React Debrief page and the read-only debrief APIs/download/narration
endpoints remain in the backend for instructor, end-of-game or older-pack compatibility;
they are not part of the student menu. The one-time first-login **Orientation** modal
replaces the old Situation Brief checklist.

---

## Historical runtime notes

M3.8 adds the Debrief route at `/debrief` and the read-only endpoint
`GET /api/instances/{instance_id}/debrief`. It projects immutable `RoundResult` payloads;
the browser never recomputes scores, costs, events, or causal factors. The latest round
shows the balanced scorecard, firm score, capability throttle, state changes, events,
financial result, and technical debt. Earlier persisted rounds remain available in the
same report.

`GET /api/instances/{instance_id}/debrief/download` returns a plain-text business status
report with an attachment disposition. A team with no advanced result receives an honest
empty state instead of invented initial results.
