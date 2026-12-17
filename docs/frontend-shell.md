# Frontend shell

## Current state (2026-12-16)

The React `AppShell` remains the shell for legacy packs, login, instructor workspaces,
the dedicated Enterprise map (`/map`) and the transformation Debrief page (`/debrief`).
For the live ten-round `quellis_transformation` pack, student views in `DESIGN_VIEWS` mount
the design-canvas screens in `frontend/src/design/screens/` through `DesignScreen` and
`dcRuntime` in a shadow root. The current student navigation is Dashboard, Enterprise map,
Debrief, Research, Strategy, IT infrastructure, Applications, Training, Rollout,
Marketplace and Data hub. The shell fetches `/api/instances/{id}/transformation` in
parallel with identity, schedule and dashboard; `DesignScreen` maps live view/plan state and
save handlers into the screens. The historical M3 shell description below still applies to
the legacy React routes and remains as design history.

---

## Historical runtime notes

The authenticated root route loads identity from `/api/auth/me`, then reads the selected
instance, current schedule, and dashboard projection through the M2-scoped API boundary. It
renders the approved sidebar groups, top bar, round context, and capital/status strip. Capital
and run-rate values come from persisted team runtime state when available; missing values remain
visibly unavailable and no fixture value is substituted.

The body is the M3.3 dashboard read surface. Route protection clears the session token and
returns to `/login` on 401/403 responses. The schedule response is nullable, so setup instances
without a published round remain usable and show an open/unavailable state. Dashboard runtime
records are likewise nullable and render explicit empty states.