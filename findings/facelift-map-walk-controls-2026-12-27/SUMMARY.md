# Facelift: Enterprise map, Process Walk and existing controls (2026-12-28)

## Scope kept

Frontend-only facelift of already-designed screens and controls. **No new routes, pages,
features, controls, fields, backend/API changes, decision rules or scoring changes.** All
existing labels, inputs, buttons, lenses, tabs, sliders, playback controls, saves and data
flows are unchanged.

## Changes

- **Enterprise Map**
  - Added animated flow traces and soft halo packets along existing edges, using the
    existing **Pause/Resume pulse** control (paused removes traces; resumed restores them).
  - Added canvas depth gradient/masked grid, layered node shadows, tactile hover lift and
    selected-node glow; edge/label transitions kept restrained.
  - Existing node selection, inspector drawer, lenses and `DeviceStage3D` remain unchanged.
- **Business Units > Process Walk**
  - Added a framed floor stage with depth/vignette, route dash-flow animation, active-step
    pin glow, handoff pulse and depth cues for the existing truck, lifts, token, flying
    document and output labels.
  - Added `aria-current` and styling hooks to existing step pins only; all existing tabs,
    speed, play/pause, step navigation, stop chips, checkboxes and artefact panel kept.
- **Existing controls across shadow design screens**
  - Range sliders: hover/active thumb scale and focus ring.
  - Selects, text/number inputs and textareas: hover/focus border and ring transitions.
  - Existing buttons, chips, option cards and landing cards: subtle hover lift/active press
    and shadow transitions.
  - All motion respects `prefers-reduced-motion`.

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py`: 17 functional + 34 responsive/tab checks passed at
  1440/1280/1024/720, including map pulse/trace behavior and Process Walk floor controls.
- Production release `e8abebb` deployed; `/version.json` = `e8abebb`, `/api/health` 200,
  `/login` 200.
- `quellis_transformation@0.9.0` unchanged.

Logs: `deploy-e8abebb.log`, `smoke-e8abebb.log`, `cockpit-proof.log`, `responsive-results.json`.
