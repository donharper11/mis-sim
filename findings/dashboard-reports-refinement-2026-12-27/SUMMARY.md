# Dashboard, Reports, Research, Signals and Data Hub refinement — 2026-12-27

> Follow-up `dd4cf9e` (see `findings/ethics-challenges-2026-12-27/SUMMARY.md`) superseded the Stakeholder signals presentation: all 10 authored Inbox requests are hidden for 0.9.0 and the student view is **Ethics & challenges**, retaining the 13 ethics/social challenges.

## Decisions locked with the user

- Remove the standalone student **Debrief** menu item and fold causal explanations,
  bridges, statements, adoption, suppliers and grounded narration into **Dashboard → Reports**.
  Keep `/debrief` as a redirect to `/?tab=reports`; keep debrief APIs for instructor/end-of-game use.
- Dashboard becomes four tabs: **Overview | Industry | Stakeholders | Reports**.
  - Overview keeps Firm index, Trend, **Balanced Scorecard** (renamed from Metric meters) and
    **Industry Overview** (renamed from Bar chart).
  - Industry tab cleans the Industry Board: column **Firm** only, firm names only, no opening
    role labels or segment/price-position chips, single-line rows.
  - Stakeholders tab shows six per-group trends for the active firm from round-0 opening data
    through every closed round.
  - Reports holds unit KPIs current vs target, score/share/profit/statements/adoption/suppliers
    and narration after results exist.
- Remove Situation brief, Opening baseline, Your Strategy, What to review before round 1 and
  Round 1 is open from the dashboard page. Replace with a one-time first-login **Orientation**
  modal; no round-status explanatory prose was added.
- Reframe Inbox as optional **Stakeholder signals**; remove nav badge prominence and state that
  opportunities come from reports, strategy, KPIs and Data quality. Authored requests are kept.
- Research > Unit profiles becomes **Case briefs** (what each unit does, uses today, judged on,
  where it acts; no static KPI table or staffing columns). Dynamic unit KPIs moved to Reports.
- Data Hub becomes **Data quality & governance** under **Decisions**: Data quality and Governance
  tabs, live entity audits/cleansing and enterprise governance policy; Query console, Clean
  supplier data and the legacy read-only DataHubPage removed. Each entity shows a concise
  `Data-dependent apps (N)` line. SQL/transactional data lab is deferred until real row-level
  data exists; no superficial SQL UI was shipped. Security and monitoring remains a per-system
  add-on, not a data-governance proxy.

## Backend

- `competition.py`: store the no-decision opening record as `baseline_snapshot` on each firm
  during `_initialize_baseline`.
- `competition_present.py`:
  - expose opening statements/balance sheet/cash flow/units/suppliers/rank/standing in
    `competition.baseline`;
  - add `competition.stakeholder_history` (round 0 plus closed rounds, six groups);
  - add `competition.unit_kpis` (nine units, current value, target, scale position, on-target
    flag) from the active model KPI specs and opening/closed records;
  - opening Industry Board rows now use opening rank/standing.
- `present.py`: add `linked_systems` to each live data entity by walking option capabilities and
  `data.cap_entity`.
- `backend/tests/test_competition_runtime.py`: assert opening baseline snapshot, opening rank,
  stakeholder history, unit KPIs and data dependency links, plus post-close updates.

## Frontend

- Competition dashboard restructured with tab state in the URL (`?tab=`), balanced scorecard
  rename, overview cleanup, cleaned Industry Board, new stakeholder trend SVGs, Reports panel
  with seven sub-tabs, unit brief modal and one-time Orientation modal.
- Debrief nav entry removed from DesignShell, live design-screen chrome and legacy AppShell;
  `/debrief` redirects to Reports.
- Research live unit list reframed as Case briefs; unit dialog no longer shows static KPI or
  staffing tables.
- Inbox heading/intro reframed as Stakeholder signals; nav badge removed; Data nav moved under
  Decisions and relabelled Data quality & governance.
- Data screen live tabs are Data quality | Governance; governance policy, recurring audit report
  and file-silo diagnostics moved to Governance; Query console and Clean supplier data tabs are
  absent live; hidden prototype markup remains only for non-live screen preview.
- Legacy `DataHubPage.jsx` removed.

## Verification

- `frontend`: `npm run lint` and `npm run build` passed.
- Production release `5c1811f` deployed via `deploy/deploy.sh` with DB backup + API rebuild; `/version.json` = `5c1811f`, `/api/health` 200, `/login` 200 (`deploy-5c1811f.log`, `smoke-5c1811f.log`).
- `frontend/scripts/prove_cockpit_090.py`: passed 14 functional checks and 30 responsive/tab
  checks at 1440/1280/1024/720, including one-time Orientation, removed dashboard sections,
  cleaned Industry Board, six stakeholder charts, unit KPIs current vs target, opening and
  post-close Reports, Debrief redirect, Data quality & governance, Case briefs and Stakeholder
  signals.
- `backend`: targeted pytest suite (competition runtime/engine/pack, transformation screens/play/
  round control/governance, learning unit briefs/data hub) passed 79 tests.
- Full backend `make check` passed: 1154 passed, 49 skipped, 12m41s; all guards green (`full-gate.log`).
- Responsive measurements were also run against all new Dashboard/Reports tabs and shadow-DOM
  Data/Research/Inbox screens; no overflow or clipping remained after wrapping the Share tables
  and allowing Research Case brief cells to wrap.

## Notes

- Older 0.8.0 proof scripts that assert the removed Debrief nav entry, `Data hub` label or
  Query/Clean supplier tabs were not rewritten in this change; refresh them with the new
  navigation when next running the 0.8 regression suite.
- Production 0.9.0 pack digest is unchanged (`ae8ba6c4...`); no pack content was edited.
