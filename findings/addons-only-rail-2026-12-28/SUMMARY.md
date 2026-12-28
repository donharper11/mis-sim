# Add-ons-only right rail/modal — 2026-12-28

**Production:** code release `7c08ca1`; `/version.json` = `7c08ca1`, health/login 200, `deploy/deploy.sh --check` in sync. Deploy/smoke logs: `deploy-7c08ca1.log`, `smoke-7c08ca1.log`.

## What was removed from the add-ons rail and large modal

The add-ons rail/modal now contains only the selected platform's compact header (name/status) and its **add-on module cards** (install toggle, level slider, band, dynamic cost).

Removed entirely from the rail and modal:
- Chassis tier chips (Basic/Standard/Advanced/Premium)
- Add to plan / Update plan item / Remove from plan buttons (moved to the workbench header, outside the add-ons rail/modal)
- Rollout & plan fields (rollout, cut-over, people trained %, licences %)
- Dependencies & gates list
- Hosted applications list
- Platform facts (capital, operating, lead time, risk, role contribution)
- Lifecycle section and extra header meta/summary

## Behaviour preserved without showing legacy fields

- **Tier:** hidden UI; existing saved tier is preserved and new buys use `standard`, matching the model default.
- **Add to plan:** still available, moved to the workbench header beside the platform status (`Add to plan` / `Update plan item` / `Remove from plan`), so platform purchase and removal still work while the rail stays pure.
- **Rollout/training/cut-over/licences:** hidden UI. The transformation runtime requires these fields on `model_buy`, so the studio fills the case-engine defaults when adding a new platform: `rollout = role`, `cutover = phased`, `train = 1.0`, `licences = 1.0` (existing saved values are preserved when updating an existing buy). No backend, schema or scoring rules changed.
- **No vertical scroll in the rail:** module cards were compacted in the rail (descriptions hidden there; full descriptions remain in the large modal), and the toolbar/header margins trimmed. Proof asserts `.studio-console` scrollHeight − clientHeight ≤ 2px with Public cloud selected at 1440×1000; Add canvas remains 585×508 and page height stays 1000.

## Proof
- `scripts/prove_infrastructure_studio.py`: 8/8 pass — asserts no Chassis tier / Rollout & plan fields / Dependencies & gates / Platform facts / People trained / Licences / Add to plan inside the rail; header Add to plan works; rail has no vertical scroll; module sliders/costs, modal 2-column grid, save defaults (`standard`, `role`, `phased`, 100%/100%, addons 50/75), View estate provisioning/remove, responsive and fallback pass.
- `scripts/prove_cockpit_090.py`: 17 functional + 34 responsive checks pass.
- `npm run lint`, `npm run build` pass.

## Screenshots
- `addons-rail.png` — compact add-ons-only right rail; Add to plan now in workbench header
- `addons-modal.png` — add-ons-only large modal with two-column module cards
