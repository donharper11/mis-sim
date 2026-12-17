# Frontend Review & Lock

## Current state (2026-12-16)

The transformation pack does not expose a separate `/review` page: decision screens show
whole-round capital/operating estimates in their headers and saving runs the authoritative
budget check. Round locking is performed by the instructor round control or deadline; when
locked, screens are read-only. The legacy React Review route and `/review` lock API below
remain for the compatibility packs and their proofs.

---

## Historical runtime notes

M3.7 adds the Review route at `/review` and the scoped runtime endpoint
`GET /api/instances/{instance_id}/review`. The decision sheet groups the current typed
commands by category and reads capital spend, remaining capital, operating run-rate, and
warnings from the engine preview. It does not recalculate those values in the browser.

`POST /api/instances/{instance_id}/review/lock` calls `SimulationService.lock` with the
current sheet revision. The response becomes locked only after the service transaction
accepts the revision; schedule participant state is then updated when a schedule exists.
Stale revisions, unavailable packs, uninitialized runs, and already-locked rounds remain
explicit errors.