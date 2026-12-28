# Platform cards & dynamic module costs — 2026-12-28

**Production:** code release `85e66e9`; `/version.json` = `85e66e9`, health/login 200, `deploy/deploy.sh --check` in sync. Deploy/smoke logs: `deploy-85e66e9.log`, `smoke-85e66e9.log`.

## (1) Add/Upgrade platform cards

- Removed the category / risk descriptor line under every platform card (`.studio-part__meta` no longer rendered). Cards now show only the platform name and status badge.
- Short display labels for platform cards and workbench titles (UI-only mapping; pack/API names unchanged):
  - On-premises refresh → **On-premises**
  - Cloud warehouse → **Cloud warehouse**
  - NoSQL document and sensor store → **NoSQL**
  - Big-data processing platform (Hadoop) → **Big data (Hadoop)**
  - Collaboration and email suite → **Collaboration/Email**
  - Knowledge and content management → **Knowledge management**
  - Supplier collaboration exchange → **Extranet**
  - Edge box and sensor kit → **Edge server**
- Card names are forced to one line (`white-space: nowrap`) with ellipsis as a safety net; the left rail was widened from 208px to 244px (at desktop and 1024 closed/open layouts) so every one of the 13 labels fits unclipped. Proof checks each `.studio-part__name` produces exactly one text line and has no horizontal clipping at 1440/1366/1280/1024/720.
- **Integration platform** and **Master data management** were kept in the rail:
  - *Integration platform* is the middleware/data-movement layer that connects warehouse, lake, ERP and other systems; the case pack makes it a real infrastructure option and a prerequisite/source for roles and data options.
  - *Master data management* is the shared master-record registry (governed customer/product/supplier records) that works with warehouse and integration; it is also a real pack option and capability source.
  - Removing them from the UI would orphan pack prerequisites/gates (e.g. DSS sources list Integration platform and Cloud warehouse), so that would need an explicit pack/governance decision rather than a display change.

## (2) Add-on slider costs now scale with level

- Module descriptions no longer carry fixed cost text; headers now show only the module hardware type (e.g. “Accelerator card”).
- Each module shows a dynamic cost line that recalculates as the slider moves, using the existing pack `capex`/`opex` values and the same linear scaling used by the simulation (`capex × level/100`, `opex × level/100`):
  - 0% → `Cost at 0%: $0 capital · $0 per round`
  - Analytics at 50% → `Cost at 50%: $40,000 capital · $4,000 per round`
  - Analytics at 75% → `Cost at 75%: $60,000 capital · $6,000 per round`
  - Integration at 50% → `Cost at 50%: $30,000 capital · $3,000 per round`
- No new backend fields: saved `model_buy.addons` levels are already recorded and the server already calculates fractional add-on capex/opex from those levels; the studio now matches that behaviour in the UI.

## Proof
- `scripts/prove_infrastructure_studio.py`: 8/8 pass — no card meta lines; all short labels match; every card name renders one unclipped line; module header descriptions contain no `$`/`capital`; costs start at `$0/$0`, update to `$30k/$3k` (Integration 50%), `$40k/$4k` (Analytics 50%), `$60k/$6k` (Analytics 75%); saved addons remain `{integration:50, analytics:75}`; responsive and fallback pass.
- `scripts/prove_cockpit_090.py`: 17 functional + 34 responsive checks pass.
- `npm run lint`, `npm run build` pass.

## Screenshots
- `cards-cost-zero.png` — Add/upgrade with single-line cards and 0% modules showing $0 cost
- `cards-cost-adjusted.png` — module sliders at 50% / 75% with scaled capex/opex
