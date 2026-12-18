# Laudon Ch 1 IS Strategic Objectives — pack 0.8.0 (CURRIC-01 / CURRIC-02)

Date: 2026-12-19. Scope: design/16 slice **C16-0** (0.8.0 schema, versioning and neutrality
gate) and **C16-1** (Chapter 1 IS Strategic Objectives). The remaining design/16 slices stay
queued in `TODO.md` as `CURRIC-03`–`CURRIC-09`.

## What is implemented

### Versioning and neutral-state parity

- `quellis_transformation` **0.8.0** is built into a separate directory
  (`backend/packs/quellis_transformation_080`) so the live **0.7.0** pack
  (`backend/packs/quellis_transformation`) remains byte-identical and sections pinned to
  0.7.0 continue to resolve and advance unchanged.
- `build_quellis_pack.py` builds both versions; the content generator keeps the 0.7.0
  output unchanged and adds the objectives layer only for 0.8.0.
- No objectives selected/absent reproduces 0.7.0 revenue, margin, spend, rows and KPI
  values exactly (`test_neutral_objectives_reproduce_070_outputs_exactly`). The 0.8.0 pack
  can be registered alongside 0.7.0 in the same registry, keyed by `(pack_key, pack_version)`.
- A safe registration CLI (`backend/scripts/register_transformation_080.py --apply`) adds
  0.8.0 to the registry without rebinding any existing section.

### Chapter 1 objectives contract

- Four selectable objectives: Operational Excellence; New Products, Services & Business
  Models; Customer & Supplier Intimacy; Improved Decision Making. **Up to 3** may be
  selected (`model_objectives`, list length 1–3 when present; absent = neutral legacy
  state). Duplicate/unknown/too-many/invalid keys are refused with readable sentences.
- **Survival** is displayed as a baseline obligation card, not selectable.
- **Competitive Advantage** is derived, not selectable, and is not added to any Balanced
  Scorecard weight. It is computed at round close from mean peer percentile ranks for firm
  score, market share and operating margin, with a documented solo-section fallback. It is
  shown on Strategy, Dashboard and Debrief with component values and the question “What
  produced it?”.
- Timing: free selection/changes through round 2; one paid change in rounds 3–5
  (`$250,000`, pack-driven) with two rounds of alignment disruption; locked from round 6.
  An unchanged objective command is a harmless no-op.
- **Hard gates:** eight new specialized systems carry `objective_gate.any_of` and are
  refused server-side unless the team holds the objective — including the same round the
  objective is declared. No existing 0.7.0 core option was retroactively gated.
- **Alignment:** a bounded pack-driven multiplier on authored capability values
  (`bonus 0.10`, `cap 0.18`), exactly `1.0` with no objectives or during the disruption
  rounds; all capability use remains bounded 0–1.
- The eight specialized options use the first-pass costs/caps in design/16 §2.3:
  Process automation kit; Quality control tower; Innovation lab & digital twin;
  Product-service platform; Supplier collaboration exchange; Customer value & co-creation
  platform; Decision modelling suite (DSS); Executive strategy cockpit (ESS). Every new
  capability (`process_automation`, `digital_twin`, `innovation_pipeline`, `servitization`,
  `supplier_visibility`, `customer_analytics`, `dss_decision_support`, `ess_executive`) is
  wired into real KPI rules; nothing is display-only.

## Novice-friendly UX and navigation

No new top-level navigation was added. The work lives where a student already looks:

- **Strategy** keeps the positioning strategies first, then adds an **IS Strategic
  Objectives** section with a `selected of 3` counter, four plain-language cards showing
  the textbook wording, why it matters, focus and the specific systems each unlocks, a
  `Save IS objectives` action, and a clear timing rule. The derived **Competitive
  Advantage** card and the **Survival** baseline card sit beside each other with
  “Derived · not selected” / “Baseline obligation · not selected” labels. A direct link
  opens the Marketplace to see the unlocked systems.
- **Applications / IT infrastructure Add wizard** shows gated specialized systems as
  `Needs objective` cards with the exact requirement; trying to select one explains
  “Choose it in Strategy first” instead of hiding the system. A short banner links to
  Strategy whenever the case includes objective-gated systems.
- **Marketplace** marks gated products `Needs objective`, shows the requirement in the
  detail panel and offers an `Open Strategy to choose an objective` button.
- **Enterprise map** includes gated systems as blocked nodes with the requirement in the
  blocker text and sends the drawer action to `Choose IS objective in Strategy`.
- **Dashboard** and **Debrief** display the derived Competitive Advantage label, score,
  round and component values; Debrief also lists the selected objectives.
- Saving any plan screen preserves the current objectives command, so adding an
  application or editing rollout does not silently clear the objective selection.

## Verification

- Backend: `backend/tests/test_transformation_objectives.py` — 11 passed, covering schema,
  neutral parity, command validation, hard gates and same-round declaration, change
  window/cost/disruption/lock, bounded alignment, derived advantage (peers, ties, solo),
  student view/map gates, service sheet save/advance and dual-version registry.
- Existing backend transformation tests: 51 passed (golden reference, calibration, fields,
  screens, company, asset classes, play, enterprise map).
- Full local backend gate (`make check`): **exit 0 — 980 passed, 49 skipped, 297 warnings,
  all guards green**. The skipped tests are the Postgres-targeted fixtures that need the
  disposable Postgres URLs; no schema/migration changed in this work (the release gate with
  Postgres targets previously reported 1018 passed / 0 skipped, and this change adds 11
  objectives tests). The Postgres-targeted subset was not rerun because the disposable
  Postgres instance was unavailable.
- Frontend: `frontend/scripts/prove_objectives.py` on a fresh disposable 0.8.0 section —
  9 checks, 9 responsive measurements, clean diagnostics: Strategy max 3/save/reload;
  Applications same-round unlock/gate guidance and saving a specialized system preserves
  objectives; Marketplace gate badge/detail link; Enterprise map blocker → Strategy;
  instructor round close; derived advantage on Strategy, Dashboard and Debrief.
- Existing 0.7.0 regression proofs passed on the same build: `prove_company.py`,
  `prove_decision_screens.py`, `prove_enterprise_map.py`, 96-check
  `prove_responsive_visual.py`, `prove_b4.py`, and `prove_b6.py` ten-round rehearsal
  (81.7% / 49.6% / 24.8%, grades 0.8173 / 0.4958 / 0.2483), including with both 0.7.0 and
  0.8.0 registered.
- `npm run lint` and `npm run build` passed; pack build validates all four packs with
  exit 0. Evidence logs are in [`findings/laudon-ch1-2026-12-19/`](../findings/laudon-ch1-2026-12-19/).

## Deployment

- Code release **`5206c3f`** committed, pushed and deployed; `deploy/deploy.sh --check`
  reported local = production = public = `5206c3f`, API 200.
- The container registration CLI registered **`quellis_transformation@0.8.0`** in the
  production registry (digest `3ecc007032333686cf9ff3a33fb90dac9cc59c9bf987002049b9ac91cb8bbb80`)
  without rebinding any section. Live Sections A/B/C remain `0.7.0`, round 1, results 0.
- The final docs/status commit follows the code commit; use `deploy/deploy.sh --check`
  for the exact current HEAD.

## Boundaries and next slices

- Existing live sections A/B/C remain pinned to `0.7.0`; 0.8.0 is for new sections only
  until the remaining curriculum slices and calibration review are complete.
- Not yet implemented: Chapter 2 system roles/DSS/ESS derivation, Power BI/Tableau,
  personas/Inbox, Chapter 4 ethics challenges, Chapter 5 IT Powerhouse and IT Lab,
  Chapter 6 governance/audit, Chapter 9 Bullwhip/CRM/SCM. They remain in `TODO.md`.
- No independent audit/re-audit claim is made for 0.8.0.
