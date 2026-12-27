# Frontend dashboard

## Current state (2026-12-27)

For competitive 0.9.0 sections the Dashboard is the `CompetitionCockpit` React surface
(`frontend/src/components/CompetitionCockpit.jsx` with
`CompetitionDashboardCharts.jsx`). It has four tabs:

- **Overview** — Firm index gauge, all-firm Trend, **Balanced Scorecard** (the four
  perspective meters with quick revenue/profit/share/rank stats) and **Industry Overview**
  (firm index bars). The old Situation brief, Opening baseline, Your Strategy, What to
  review before round 1 and Round 1 is open blocks were removed from the page.
- **Industry** — the Industry Board table. The first column is **Firm** only (firm name,
  plus a `you` chip for the active team); opening-role labels and segment/price-position
  chips were removed and rows are kept on one line with horizontal scrolling when needed.
  Opening rows carry their opening rank and standing from the engine's no-decision opening
  snapshot.
- **Stakeholders** — six per-group trend charts for the active firm only (Customers,
  Suppliers, Employees, Internal units, Owners and board, Regulators and community), plotted
  from round 0 opening data through each closed round. Series come from
  `competition.stakeholder_history`.
- **Reports** — sub-tabs **Unit KPIs | Score | Share | Profit | Statements | Adoption |
  Suppliers**. Unit KPIs show current value against each unit's stored target for all nine
  units; case brief dialogs provide unit overviews. Score/share/profit/statements/adoption/
  suppliers render opening data before the first close (from the persisted opening
  snapshot) and closed-round results after a close. When a result exists the grounded
  debrief narration (if available) is folded into Reports.

The one-time first-login **Orientation** modal explains the task, where opportunities come
from (reports, strategy, KPIs, Data quality, Marketplace) and how decisions reach results.
It is dismissed into `localStorage` (`mis-sim:orientation:{instanceId}:{teamKey}`).

Backend payload additions in `competition_present.py`: `baseline` now includes the compact
opening snapshot (statements, balance sheet, cash flow, units, suppliers, rank and
standing), `stakeholder_history` provides round-0 plus closed-round group metrics, and
`unit_kpis` provides per-unit current/target measures with scale position. Opening no-decision
records are stored on each firm as `baseline_snapshot`.

The non-competitive 0.8.0/legacy dashboard screen (`Dashboard.dc.html`) remains for older
sections. Legacy `/dashboard` compatibility notes below are retained for context.

---

## Historical runtime notes

M3.3 replaces the M3.2 shell placeholder with the first live student read surface. The root
route still loads the authenticated identity, instance and schedule through the shell, then
reads `GET /api/instances/{instance_id}/dashboard` for the team view.

The dashboard response is a projection of persisted runtime records:

- `RoundResult.payload.scorecard` is the source for the four Balanced Scorecard tiles.
- `RoundResult.payload.signals.open`, or the persisted `signal` rows when the payload has no
  open bucket, is the source for open signals.
- `team_state`, `deployment_org_state`, `arch_node`, and `org_unit` provide the unit-response
  chain, including running assets, training, process, adoption, people, and capabilities served.
- The versioned `simulation_run_v1` and `simulation_checkpoint_v1` records are supported as a
  read fallback while the platform carries both runtime persistence paths.

The route is scoped by `get_current_instance`. Students receive only their active enrollment's
team; staff may receive the teams visible in the authorized instance. The route never calls the
scoring engine and never writes a decision, checkpoint, or result. Missing runtime records remain
nullable or render as an honest empty state.

The page follows the approved hierarchy: attention first, unit-response chain as the centrepiece,
then the scorecard and open-signal context. It does not copy static mockup values into runtime.
