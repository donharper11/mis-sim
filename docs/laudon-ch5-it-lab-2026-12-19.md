# Laudon Ch 5 IT Lab modules — pack 0.8.0 (CURRIC-08)

Date: 2026-12-19. Scope: design/16 slice **C16-7**: revive the Chapter 5 IT Lab
(LB-01–LB-04) with a pack-authored `lab` catalogue, structured `model_lab` decisions,
Pending → In lab → Tested → Deployed lifecycle, deterministic last-quarter replays, real
engine effects, prerequisites wired to the estate and objective gates, restored `/lab` live
UI, map diagnostics and Debrief visibility. The live **0.7.0** pack stays byte-identical and
has no `lab` block or `edge_kit` option. No independent audit or re-audit is claimed for
0.8.0.

## Pack catalogue

Pack 0.8.0 adds an `edge_kit` infrastructure option and a `lab` block. `edge_kit` ("Edge box
and sensor kit") is a real purchase prerequisite for LB-02: capex `$0.08M`, opex `$0.006M`,
1-round lead, low risk, asset class infrastructure, capabilities `it_monitoring +0.25` and
`quality_spc +0.12`, system roles TPS/MIS. It is additive to 0.8.0 only; 0.7.0 is unchanged.

| ID | Module | Unit | Prerequisites | One-off cost | Configured add-ons | Deterministic effect while deployed |
|---|---|---|---|---|---:|---|
| LB-01 | Server virtualization | Technology | Live **On-premises refresh** or **Hybrid platform** (hosts) | `$0.04M` | Windows Server `$0.02M`, RHEL `$0.015M`, HA cluster `$0.03M`; Ubuntu free | Old-server energy/support saving lowers `K3_cost_kwh` (Linux multiplier higher); uptime `K18_uptime` improves; close `K16_close_days` falls with workloads; HA gives replay failover about 5 minutes vs 6.5 hours down |
| LB-02 | Edge box on Line 2 | Operations | Live **Edge box and sensor kit** (`edge_kit`) | `$0.02M` | Extra sensor `$0.01M` each; cloud processing `$0.02M` | Replays 3 authored Line 2 incidents + normal week; caught share drives `K18_uptime`, `K11_yield`, `K10_warranty`; false alarms reduce uptime |
| LB-03 | Defect detection at the edge | Operations | **LB-02 deployed** | `$0.02M` | NPU `$0.006M`, GPU `$0.02M`, retrain `$0.005M` (needs ≥500 labelled images) | Replays 10,000-cell hand audit at 3% defects with a deterministic confusion/speed model; effective quality drives `K11_yield`, `K10_warranty`; scrapped good cells add small `K3_cost_kwh` cost |
| LB-04 | Quantum chemistry pilot | Technology | **Innovation objective selected**; at least **1 cloud job** to deploy | `$0.01M` | Per-job cloud charge: Braket `$0.004M`, IBM `$0.007M`, Azure `$0.012M` | Test submits a real deterministic Grover state-vector search and charges the cloud job; deploying runs a **two-round pilot** with a seeded deterministic **12%** breakthrough chance and no guaranteed return |

RB-01/RB-02/RB-03/RB-04 replay definitions are authored in the pack: tests replay last
quarter's real events and **never forecast**. All pack costs are bounded non-negative values
validated by `check_content`; all 0.8.0 KPI effect names must exist in `kpis.rules`.

### Deterministic replay models

- **LB-01:** host failure recovers in ~5 minutes with HA, otherwise ~6.5 hours down; month-end
  close passes when `workloads <= hosts * 2`, otherwise peak queueing is shown.
- **LB-02:** heater fault caught when threshold ≤ 92 C; drive bearing wear needs ≥2 sensors
  and local/raw data; storm coolant-pump failure requires edge processing (cloud misses it
  when the plant link is down); threshold < 82 C triggers one normal-week false alarm.
- **LB-03:** speed table by model size (small/medium/large) × hardware (CPU/NPU/GPU) against
  the 12 cells/s line rate; coverage = `min(1, speed/12)`; retraining adds
  `0.08 × (1 − e^(−labelled/1000))` quality. Fixed 300 defects / 9,700 good cells produce
  deterministic caught/missed/scrapped/unchecked counts. Example medium NPU retrained
  (2,000 images, 50% threshold): caught 268, missed 32, scrapped 598, unchecked 0.
- **LB-04:** Grover amplitude `sin²((2k+1)·asin(1/√N))` with `N = 2^qubits`; the test shows
  candidate count, optimal steps, probability and expected answer hits. The two-round pilot
  outcome is a deterministic SHA-256 seed of team, module, deployment round and configuration
  against the pack `breakthrough_chance`, so it is reproducible and never guaranteed.

## Decision model, lifecycle and costs

- New sheet command `model_lab` with required `module` and `action` (`buy`, `configure`,
  `test`, `deploy`) plus optional `lab_config` object. Commands live in the existing
  transformation sheet category; no new relational tables are added. `lab_config` is
  preserved by `_command_payload` and validated strictly against pack field definitions
  (choice/int/bool, min/max, unknown keys rejected).
- **Pending:** `buy` checks prerequisites, charges the module purchase cost and creates the
  module with pack defaults. Paid, no effect.
- **In lab:** `configure` saves the typed configuration, charges only incremental add-on cost
  (no refunds when switching back), and moves Pending → In lab. Any configuration change
  after Tested or Deployed clears `tested_config`, `tested_round`, `deployed_round` and
  last replay, returning the module to In lab. Saving the same pending configuration moves
  it to In lab.
- **Tested:** `test` requires In lab/Tested and prerequisites (excluding the LB-04 cloud-job
  count). It stores a deterministic replay of the current configuration. LB-04 `test`
  submits and charges a cloud job and increments `jobs_run`. Deploy is refused until a test
  exists for the exact current configuration.
- **Deployed:** `deploy` requires Tested, matching tested configuration and all prerequisites
  (including at least one LB-04 cloud job). It records `deployed_round`. **Effects start on
  the round after deployment**: the deployment round record shows Deployed with `applied`
  false and an "effects start from round t+1 close" note; round `t+1` applies the effects.
  LB-04 runs only for `deployed_round + 1` and `+ 2`, then expires.
- Costs are one-off from the round's IT budget (`lab LB-xx`, cloud job line
  `lab LB-04 cloud job`), checked against the round budget at close. Actions in the sheet
  are ordered with sortable keys (`..._1_buy`, `..._2_configure`, `..._3_test`,
  `..._4_deploy`) so a multi-step sequence in one round applies in lifecycle order.
- Student view applies pending sheet lab actions through the normal trial state, so clicking
  Buy/Configure/Test/Deploy immediately shows the resulting Pending/In lab/Tested/Deployed
  state and replay before close.

## Model integration

- Team state gains `lab` keyed by module (`status`, `config`, `config_cost_paid`,
  `purchase_paid`, rounds, `jobs_run`, replay/job results); JSON round-trip is covered by
  service persistence tests.
- **KPI effects** are applied after KPI rules with attribution `lab_delta` in `why`; LB-01's
  `K3_cost_kwh` saving is applied after physical cost-per-kWh computation in the same round
  so it reaches score and explanation. No flat score bonuses.
- **History and records** include a `lab` row per started module with status, config text,
  replay summary/results, `applied`, `effect_note` and `kpi_effects`; `why.lab` lists inputs.
- **Enterprise map** diagnostics include an IT Lab summary line (statuses per module);
  **Debrief** shows an **IT Lab modules** section with status, configuration, replay summary
  and effect note.
- **Neutral parity:** no-lab scripts produce no lab rows or deltas. 0.8.0 neutral scripts
  still reproduce 0.7.0 exactly, including B6 **81.7% / 49.6% / 24.8%** and grades
  **0.8173 / 0.4958 / 0.2483**; `quellis_transformation@0.7.0` keeps digest
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.

## Restored novice-friendly UI

- **Navigation:** `/lab` is restored in the design-canvas sidebar and the React AppShell only
  when the transformation view carries `lab` (pack 0.8.0). 0.7.0 sections keep it hidden and
  show the old fallback if opened directly.
- **Library:** four module cards with code, plain-language tagline, unit, cost estimate,
  live status (Not started/Pending/In lab/Tested/Deployed) and prerequisite line; lifecycle
  strip Pending → In lab → Tested → Deployed; authored intro/note; no sample lab records.
- **Module detail:** prerequisites with pass/fail actuals, typed configuration form (selects,
  number inputs, on/off switch), cost estimate, Buy when not purchased, Save configuration
  with unsaved-change indicator, Clear disabled states and reasons, Run last-quarter test
  (or Submit cloud job and test for LB-04), Deploy, deterministic replay results, current
  effect/next-effect note, and jobs submitted.
- **Save flow:** each action PATCHes only transformation lab commands while preserving all
  other sheet commands; the response view updates the displayed lifecycle and replay
  immediately. The config-change-clears-Tested rule is visible in the UI and verified by the
  browser proof.

## Verification

- New backend suite `tests/test_transformation_lab.py` — **8 passed**: pack schema/edge_kit/
  0.7 isolation and validation, neutral 0.8/0.7 parity, command validation and LB-01
  lifecycle/costs/config-change/effects, LB-02 hardware prerequisite/replay/effects, LB-03
  LB-02-deployed prerequisite/confusion/effects, LB-04 innovation gate/cloud job/Grover/
  two-round pilot, student view trial/lifecycle/map/history, service persistence.
- All transformation suites including Lab: **119 passed**.
- Browser proof `frontend/scripts/prove_lab.py` on a fresh Section O — **10 checks, 6
  responsive measurements, clean diagnostics**: instructor rounds 1-2 set up live hybrid
  platform + edge kit + Innovation objective; restored nav and four modules with no sample
  data; LB-01 Pending → In lab → Tested → config change clears Tested → retest → Deployed;
  LB-02 prerequisite/costs/3-of-3 replay/deploy; LB-03 unlocked by deployed LB-02; LB-04
  innovation gate/cloud job Grover replay/deploy; round-close applied flags (LB-01/02 applied
  in round 4, LB-03/04 deployed awaiting round 5), Enterprise map IT Lab strip and Debrief
  IT Lab modules.
- Regression proofs passed: 0.8 objectives, governance, Ch 9, Ch 2 roles, Inbox, IT
  Powerhouse; 0.7 company, decision screens, enterprise map, 96-check responsive proof and
  B6 rehearsal exact calibration.
- `npm run lint` and `npm run build` passed.
- Full local gate (`make check`): **exit 0 — 1037 passed, 49 skipped, all guards green**
  (Postgres-targeted fixtures skipped locally because no disposable Postgres was running; no
  schema migration is introduced by this slice). Evidence logs are in
  [`findings/laudon-ch5-lab-2026-12-19/`](../findings/laudon-ch5-lab-2026-12-19/).

## Deployment record (2026-12-19)

- Code release **`3b17169`** was deployed with `deploy/deploy.sh`; the backend changed since
  `4e0cc38`, so the script backed up the database and rebuilt the API container, then
  published the frontend. The release log ended
  `live: local=3b17169 production=3b17169 public=3b17169 api=200`.
- Public `/api/health` returned `{"status":"ok"}` and `/version.json` reported commit
  `3b17169` built `2026-12-19T16:34:14+08:00`.
- No section is bound to `quellis_transformation@0.8.0`, so the unbound registry row was
  refreshed from the Ch 1 + 2 + 5 Powerhouse + 6 + 9 digest `49cce1f6bc5b…` to the combined
  Ch 1 + 2 + 5 Powerhouse + 5 IT Lab + 6 + 9 digest
  `81cb89bea9e3dc614cadf5da1cd1a3e76812dc207478a1cb9f497faa16bbe638`
  (`refresh unbound quellis_transformation@0.8.0: 49cce1f6bc5b -> 81cb89bea9e3`).
- `quellis_transformation@0.7.0` stayed at
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.
- Production Sections A/B/C remain on 0.7.0, round 1, active, transformation results 0.
  Evidence: [`findings/laudon-ch5-lab-2026-12-19/production-verify.log`](../findings/laudon-ch5-lab-2026-12-19/production-verify.log)
  and [`deploy.log`](../findings/laudon-ch5-lab-2026-12-19/deploy.log).
- The subsequent documentation/evidence commit is republished with
  `deploy/deploy.sh --if-changed` so repository HEAD and production stamps stay in sync.
