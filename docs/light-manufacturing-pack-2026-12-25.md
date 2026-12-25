# Second vertical: Northgate Home Appliances (light manufacturing)

Date: 2026-12-25. Scope: **PACK-01/03/04**. The user selected **light manufacturing** as the
second substantive industry. The authored pack is `northgate_appliances@0.9.0`, generated
from the audited 0.9.0 competitive structure by
`backend/scripts/build_light_manufacturing_pack.py`; no engine code was changed.

## PACK-01 — selected vertical and case identity

- **Pack key / version:** `northgate_appliances` / `0.9.0`
- **Display name:** `Northgate Home Appliances (10-round competitive model)`
- **Vertical:** `light_manufacturing`
- **Digest:** `8975b604f2f41549deccc88ea989117b832ff2e91b389f04768b23037e621553`
  (distinct from Quellis 0.7/0.8/0.9 and all other packs)
- **Company:** Northgate Home Appliances makes built-in ovens, induction cooktops and range
  hoods for retail kitchen studios, builders and property managers from two appliance
  assembly plants, a component fabrication plant and a head office (614 people, 4 sites,
  $60M revenue, founded 2009).
- **Rivals:** Alder Appliance Co., Brightline Kitchens, Calderon Home Systems, Dovetail
  Appliances, Everwell Home, Foundry & Hearth, Granite Peak Appliances, Hearthline
  Manufacturing, Ironwood Home Products, Juniper Appliances.
- **Incumbents:** Meridian Home Group, Atlas Appliance Works.
- **Segments:** Volume Retail, Premium Kitchen, Builder & Property, Connected Home.
- **Suppliers:** Northfield Steel, Baylin Coatings, Corrow Components.
- **Personas:** Marcus Webb (Outbound Logistics Manager), Priya Deshmukh (Finance Director),
  Coilworks Systems (assembly line vendor), Sofia Marín (IT Lead), Hannah Osei (HR Manager),
  Daniel Cho (CEO), Elaine Voss (External IT Auditor), Owen Price (Purchasing Manager,
  Harbor Kitchen Retail).
- **Learning artefacts:** process walks, vendor demos, lesson, data hub, unit briefs and
  movers were re-authored in the same structure for appliance manufacturing.

The pack keeps the documented casepack schema, 42-option catalogue, nine value-chain
units, five add-ons, four strategies, four objectives, four segments, three suppliers, two
incumbents, 21 KPIs, nine programmes, four hires and ten-round contract. Display wording,
KPI labels/units (`Cost per good appliance`, `$/unit`, `thousand units`), events, Inbox
requests, challenges, programmes, IT Lab modules and baseline estate were re-authored for
light manufacturing.

## PACK-03 — authoring, six-round replay, causal, digest and isolation checks

Generator: `backend/scripts/build_light_manufacturing_pack.py` (validates clean on build and
loads through the normal runtime pack loader).

- Casepack validator: **0 errors, 0 warnings, exit 0**.
- Six-round `mixed_6` scenario:
  - 6 teams × 6 rounds, **deterministic** across two independent runs;
  - **identical numeric records** to the audited Quellis 0.9.0 calibration (the vertical
    changes identity/teaching content, not calibrated formulas or numeric constants);
  - all conservation, statement, budget, share, demand and P&L bridge invariants hold;
  - causal diagnostics are non-empty for every team and use the new authored labels.
- Full calibration gate (`check_competition_calibration`): **41/41 checks passed**.
- Persisted runtime path: `SimulationService` advanced a Northgate team through six closed
  rounds in two independent SQLite databases; both produced identical records (team
  identity removed from the comparison) and every `TransformationRoundV1` row carried the
  Northgate pack digest.
- Digest/isolation: Northgate digest is distinct from Quellis 0.7/0.8/0.9; loading/running
  Northgate does not alter Quellis pack digests or content; no case-specific engine branch
  was added.
- Registration script: `backend/scripts/register_northgate.py` is dry-run by default,
  applies/refreshes only while unbound, and refuses digest changes once a section is bound.
  The script was exercised on disposable SQLite (dry run → apply → already registered →
  refresh unbound → bound refusal).
- Tests: `backend/tests/test_light_manufacturing_pack.py` (**7 passed**), together with the
  competitive pack/engine/calibration suites: **49 passed**
  (`findings/ai-pack-launch-2026-12-25/pack-tests.log`).

## PACK-04 — content, causal explanation and calibration review

Builder review (recorded in `findings/ai-pack-launch-2026-12-25/northgate-pack-summary.json`):

- Student-facing labels, transformation content and learning JSON scanned for battery/
  energy carryover terms (`battery`, `lithium`, `cobalt`, `cathode`, `anode`,
  `electrolyte`, `Voltway`, `Quellis`, `Ampfield`, `Cellmark`, `Northstar`, `Kestrel`,
  `Helio`, `Brimstone`, `kWh`, `MWh`, `QP-48`, `light-EV`, `energy storage`): **0 hits**.
  Structural identifiers such as the KPI key `K3_cost_kwh`, `team_base_mwh` and the
  `work_cells` unit/pointer vocabulary remain unchanged so engine contracts stay intact.
- Causal explanations were exercised through the six-round scenario and 41-check
  calibration gate; the same bridge reconstruction and ordering/viability checks pass.
- Content narrative, stakeholder voices, rival/segment/supplier names and Inbox/program/
  challenge wording were manually reviewed for a coherent light-manufacturing case.
- **Independent content review/sign-off is not self-awarded.** The pack is deliberately not
  registered or bound in production by this wave; `register_northgate.py` is available for
  the authorized later registration step, and independent review remains in the final
  human acceptance gates.

## How to use it

```bash
cd backend
SECRET_KEY=... DATABASE_URL=... PYTHONPATH=. python3 scripts/build_light_manufacturing_pack.py
python3 scripts/register_northgate.py            # dry run
python3 scripts/register_northgate.py --apply    # only when authorized; unbound only
```

The pack directory is `backend/packs/northgate_appliances/`. Do not apply the registration
to production without explicit authorization and the final content review.
