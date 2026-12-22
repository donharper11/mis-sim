# Competitive causal model — wiring handoff (2026-12-20)

**Baseline commit:** `e6cb09c` (`Add competitive causal model prototype, spec and tests`).
**Dispatch date:** 2026-12-20.
**Status (2026-12-22):** executed in combined builder pass `c47f184`, audited, remediated in
`ca61bd4`, and refined through `994306e`; see [`STATUS.md`](STATUS.md) for the
module-to-evidence map and active re-audit boundary. This packet is not production
acceptance or an audit report.

This packet hands the approved prototype spec + tests to builder agents who will wire the
competitive causal model into the real transformation runtime. Read this file, then
[`CONTRACTS.md`](CONTRACTS.md), then your module's `spec.md` and `playthrough.md`.

## What is being handed over

| Artifact | Path at `e6cb09c` |
|---|---|
| Design spec (authoritative, includes as-built notes) | `design/17-competitive-causal-model-spec.md` |
| Runnable prototype package | `backend/prototype/competitive_model/` |
| Prototype authored tables | `backend/prototype/competitive_model/pack.yaml` |
| Prototype reference tests | `backend/prototype/competitive_model/tests/test_competitive_model.py` |
| Prototype demo | `backend/prototype/competitive_model/demo.py` |

Reference proof (reproduce before relying on the prototype):

```bash
python3 -m pytest backend/prototype/competitive_model/tests -q
# expected: 18 passed
PYTHONPATH=backend/prototype python3 backend/prototype/competitive_model/demo.py
# expected: 10 rounds, statements/bridges tie, final scores
#   ampfield 0.8159 | cellmark 0.7980 | northstar 0.6776 | helio 0.5451
```

The prototype is **not** wired into production. The live Sections A/B/C remain on
`quellis_transformation@0.8.0` and must not be modified, migrated, or written to by
wiring builds. The pilot sheet saved under `M2-301` is untouched.

## Hard boundaries (all modules)

- Follow `GOVERNANCE.md`, `QUALITY_PROTOCOL.md`, `CONTRACTS.md`, and `handoffs/README.md`.
- Work on `build/<MODULE-ID>` in an isolated worktree; never push to `main`; never deploy.
- **Never point tests or scripts at production** (`mis-sim-db-1` / `mis-sim.camdani.com`).
- **Do not edit** `quellis_transformation@0.7.0` or `quellis_transformation@0.8.0`, or their
  digests, or existing 0.7/0.8 behaviour/tests. Add a new pack version for the wiring.
- **No engine branches on casepack identity** (`if pack_key == ...` forbidden).
- **No cosmetic decisions:** every command/field accepted in a sheet must terminate in a
  formula term and move an outcome or be disabled/removed with explicit user approval.
- **No new model state without a scope:** any new runtime table/query must carry
  `instance_id`; round state/results JSON must remain deterministic and JSON-valid.
- **Student-facing strings use business language**, never engine keys.
- Anything the spec/contracts do not settle: **STOP and report** — do not decide silently.
- Fill `dod.md` in your module folder (create it from the checklist in `spec.md`); it is
  your report. Evidence or it did not happen.

## Module map and dispatch waves

| Module | Wave | Depends on | Deliverable | Verify |
|---|---|---|---|---|
| **WIRE-01-pack** | 1 | none | New pack version `quellis_transformation@0.9.0` with validated `competition` block for all 42 options and 9 units; 0.7/0.8 untouched | `PYTHONPATH=backend python3 -m pytest -q tests/test_competition_pack.py` |
| **WIRE-02-engine** | 1 | none (can start on prototype pack; final tests on 0.9) | Pure `app/transformation/competition.py` + `app/transformation/ledger.py` (no DB/API), 9-unit generalisation, full 0.8 feature input hooks | `PYTHONPATH=backend python3 -m pytest -q tests/test_competition_engine.py tests/test_transformation_ledger.py` |
| **WIRE-03-integration** | 2 | WIRE-01, WIRE-02 | Runtime round runner, state persistence, `model_strategy`/sheet validation, common-yardstick scoring, explanation payload, API/presenter wiring, existing 0.8 feature hooks | targeted service/API tests + 0.8 regression tests |
| **WIRE-04-calibration** | 3 | WIRE-03 | Calibrated 0.9 parameters/rival scripts, target bands, dominance + no-cosmetic gates, explanation reconstruction gate | `pytest -q tests/test_competition_calibration.py` + gate run |
| **WIRE-05-frontend** | 3 | WIRE-03 API contract | First-login Situation Brief, stakeholder strip, industry board, explanation drawers, statements views; responsive proofs | Playwright proofs + `npm run lint` / `npm run build` |

**Parallel dispatch:** launch WIRE-01 and WIRE-02 together. When both have passed their DoD
and are merged into the integration branch, launch WIRE-03. When WIRE-03 is merged,
launch WIRE-04 and WIRE-05 together. Each module's branch must be built from the commit that
contains this packet plus any merged dependencies listed above.

## Builder opening instruction (paste verbatim, fill module)

```
You are the BUILDER for module <MODULE-ID> of the MIS Simulation.

REPO: /home/ubuntu/projects/mis-sim
Branch: build/<MODULE-ID> (create from the integration baseline; never push to main).

READ FIRST, IN FULL, BEFORE ANY OTHER ACTION:
  1. ~/projects/mis-sim/GOVERNANCE.md
  2. ~/projects/mis-sim/QUALITY_PROTOCOL.md
  3. ~/projects/mis-sim/CONTRACTS.md
  4. ~/projects/mis-sim/design/17-competitive-causal-model-spec.md
  5. ~/projects/mis-sim/handoffs/competitive-wiring-2026-12-20/README.md
  6. ~/projects/mis-sim/handoffs/competitive-wiring-2026-12-20/CONTRACTS.md
  7. ~/projects/mis-sim/handoffs/competitive-wiring-2026-12-20/<MODULE-ID>/spec.md
  8. ~/projects/mis-sim/handoffs/competitive-wiring-2026-12-20/<MODULE-ID>/playthrough.md
  9. All prototype files in ~/projects/mis-sim/backend/prototype/competitive_model/
     (including tests and demo) — the prototype is the reference behaviour.

THEN, BEFORE WRITING ANY CODE:
  Run the spec's Pre-Flight Verification Register and report PASS/FAIL/DEVIATION with output.
  If any row FAILS: STOP and report. Do not adapt silently.

WHILE BUILDING:
  - No invented identifiers. Names are quoted from verified code or marked NEW.
  - Anything not settled by the spec/contracts: STOP and report.
  - Any spec/code conflict: STOP and report with evidence. Do not reconcile.
  - Preserve 0.7.0/0.8.0 packs, digests and tests; never write production.
  - Every accepted decision/field must be non-cosmetic.
  - Every runtime row/query carries instance_id; no engine branch on pack identity.
  - Student-facing strings use business language, never engine vocabulary.

BEFORE CLAIMING DONE:
  - Run the verification ladder in QUALITY_PROTOCOL.md §2 for the scope you touched.
  - Run your module's verify commands and the prototype reference suite.
  - Fill dod.md (all items from spec.md, with commands/output as evidence).
  - Report open issues/findings instead of hiding them.
```

## Settled defaults for dispatch (user-overridable before start)

These resolve the prototype "left for review" items for the wiring build unless the user
changes them. If a builder finds a conflict with this list: STOP and report.

1. **New pack:** same pack key, new version `quellis_transformation@0.9.0`, built from
   0.8.0 content plus a generated `competition:` block. Do not mutate 0.8.0. If the registry
   blocks same-key new versions, STOP and report.
2. **Internal units:** use the 9 existing production unit keys (`inbound_logistics`,
   `operations`, `outbound_logistics`, `sales_marketing`, `service`, `finance`,
   `human_resources`, `technology`, `procurement`), not the prototype's 4 groups. Pools,
   change capacities, workaround baselines and unit–capability preferences are authored for
   all 9 in the competition block. UI may group visually later.
3. **Retain all 42 production options and 0.8 features.** The 0.9 engine must accept all
   existing transformation commands and map them to real effects (see CONTRACTS §5). Any
   field or 0.8 feature that cannot be mapped must be explicitly disabled in 0.9 and listed
   for user approval — no silent cosmetic carry-over.
4. **Incumbents** participate in customer clearing only in v1 (as in prototype); supplier
   clearing is among the section teams.
5. **Accounting v1:** cash-basis operations plus capex payable and inventory; no AR/AP/DPO/
   DSO lines yet; negative cash funded by 10%/round emergency debt. Statements must balance
   and reconcile.
6. **Strategy command:** add `model_strategy` to the `transformation` sheet category so the
   saved strategy is a real persisted decision in the same atomic sheet as objectives and
   buys. Legacy `declare_strategy` behaviour for 0.7/0.8 remains unchanged.
7. **Shadow values:** keep analytic per-KPI constants for direct KPI contributions in v1;
   market/supply value is explained through bridges. Finite-difference shadow values are a
   later calibration option.
8. **Scoring:** common BSC yardstick across firms (same weights/scales/normalization);
   strategy/objectives act causally through fit/coherence and the deterministic agents, not
   through different scorecard weights. Baseline normalized index must be identical for all
   teams with identical starting profiles.

## What each builder must leave behind

- Code + tests merged on its branch; `dod.md` in the module folder.
- A short `notes.md` only if decisions/blockers need recording.
- No production writes, no deployment, no edits to 0.7/0.8 packs or live sections.
- Independent audit follows builder DoD (auditor does not inherit builder context).
