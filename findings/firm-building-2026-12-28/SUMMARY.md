# Firm building & IT Infrastructure View estate — 2026-12-28

**Production:** code release `31c6d9a`; `/version.json` = `31c6d9a`, health/login 200, `deploy/deploy.sh --check` in sync. Deploy/smoke logs: `deploy-31c6d9a.log`, `smoke-31c6d9a.log`.

## What changed

### IT Infrastructure: View estate (new default) + Add or upgrade
- `/infrastructure` now opens on **View estate** — a full-width **rack-room building** with no left catalogue rail.
- The scene is the firm building cutaway: large back wall, roof frame, floor grid and **5 zoning bays**:
  - Hosting core
  - Data vault
  - Integration spine
  - Collaboration floor
  - Edge & supplier dock
- Only platforms the firm owns or has provisioning appear (from `owned` + option status); Available/Locked catalogue items stay in **Add or upgrade**.
- Each platform uses its custom chassis model (exported `buildChassis` from `PlatformWorkbench3D`), rendered inside its bay; provisioning items carry an amber pulse ring.
- **Click a component** → camera zooms to it, the selected model enlarges (1.55×) and lifts, other objects dim, and the right panel shows lifecycle, as-built tier, installed add-on levels, integrations, hosted apps and platform facts. No module sliders/toggles in View estate.
- **Click again** or **Inspect close-up** → the same centre canvas swaps to the read-only `PlatformWorkbench3D` as-built workbench (backed by saved `owned` tier/addons, no add-on interaction).
- **Legacy server room**: when no hosting platform is owned, the Hosting core bay shows legacy racks and the panel lists inherited baseline infrastructure.
- **Provisioning**: a saved purchase (e.g. Public cloud) appears in the rack room and panel as `Provisioning / installing · ready round N`, with the as-built tier/levels, and applications remain locked.
- **Add or upgrade** keeps the existing close-up configuration workbench (13 platforms in 5 groups, click-to-install modules, levels, tier, purchase fields, plan tray, save, WebGL fallback).
- WebGL fallback in View estate renders a usable estate list + panel; Add/upgrade keeps its existing fallback.

### Enterprise Map: one firm building, two lenses
- Enterprise Map now renders the same firm building instead of the retired 3-storey cutaway (`EnterpriseMap3D.jsx` removed).
- Top lens switch:
  - **Operations** — large front floor with units, external gates and material flow lanes (MWh labels kept in panel/flow bar), rear rows of live/inherited/planned systems and applications, and a raised control room with TPS/MIS/DSS/ESS/KMS roles.
  - **Infrastructure** — the same rack-room estate view, read-only with close-up inspection and `Open IT Infrastructure`.
- Clicking any unit, system, external party or role zooms into it, enlarges it, dims the rest and shows a right detail panel:
  - Roles keep description, effect, sources and prerequisite requirements (e.g. DSS → Data foundation).
  - Systems keep status, vendor/category/rating/training facts and links (e.g. Sage 300 inherited + Microsoft Excel and Access manual flow).
  - Units show their facts and material flows.
- Building-zone labels are few, large DOM sprites; no per-node tiny 3D labels; overview camera auto-fits the canvas aspect.

### Data & contracts
- No backend/schema/pack/scoring/rule changes.
- As-built configuration comes from the existing `owned` list in the transformation payload (`live.owned`), mapped through `mapLive`.
- No new routes or navigation entries; Enterprise Map and IT Infrastructure remain `/map` and `/infrastructure`.
- Applications screen left unchanged in this iteration (host-platform strip / mode wrapper still a future decision).

## Proof
- `scripts/prove_infrastructure_studio.py`: 8/8 pass — View estate rack-room (4 owned platforms in 5 zones, Hybrid Online · Ready + Sage 300 hosted apps, read-only close-up, unowned hidden), Add/upgrade 13-platform workbench and save persistence, provisioning as-built in View estate, remove + reload persistence, responsive at 1440/1280/1024/720 in both modes, WebGL fallback.
- `scripts/prove_cockpit_090.py`: 17 functional + 34 responsive checks pass — Enterprise Map Operations lens (DSS requirements, Sage 300 inherited/Excel links), Infrastructure lens legacy estate and 5 bays, plus all existing 0.9 checks.
- `npm run lint`, `npm run build` pass.

## Screenshots
- `firm-view-estate.png` — View estate rack-room (5 zones, owned platforms)
- `firm-view-selected.png` — selected component zoomed/enlarged
- `firm-view-closeup.png` — read-only as-built workbench close-up
- `firm-add-mode.png` — Add or upgrade workbench
- `firm-ops-overview.png` — Enterprise Map Operations lens
- `firm-ops-role.png` — DSS role detail requirements
- `firm-infra-lens.png` — Enterprise Map Infrastructure lens
