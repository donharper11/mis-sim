# Frontend Debrief

## Current state (2026-12-16)

The live transformation **Debrief** is reachable from the design-screen navigation and
renders the transformation history through `ModelResults` (firm score, four perspectives,
market and measures) rather than the legacy runtime payload. The legacy React Debrief
projection/download contract below still serves older packs. The seeded ten-round rehearsal
verifies normal-navigation Debrief for competent, median and negligent teams.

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