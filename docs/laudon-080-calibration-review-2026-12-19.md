# Pack 0.8.0 — calibration review and active-feature 10-round scenario (C16-9)

Date: 2026-12-19. Scope: design/16 slice **C16-9** calibration review. This is a
builder/automated calibration record, not an independent audit and not a self-award of
QA-05.

## Pack versions and invariants

| Pack | Digest | Live sections |
|---|---|---|
| `quellis_transformation@0.7.0` | `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3` | Production Sections A/B/C (round 1, active, results 0) |
| `quellis_transformation@0.8.0` | `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1` | Registered for new sections; no production section bound |

0.7.0 remains byte-identical to its previous release. 0.8.0 adds the six Laudon layers
(Ch 1 objectives, Ch 2 system roles/Inbox/personas, Ch 4 challenges, Ch 5 Powerhouse + IT
Lab, Ch 6 governance/audit, Ch 9 Bullwhip/CRM) behind explicit pack content and commands.

## Neutral calibration (unchanged)

`app.transformation.calibrate.check_calibration` was run against both packs:

- **0.7.0:** 21/21 target checks pass.
- **0.8.0:** 21/21 target checks pass.
- All five harness mixes (`N=2 demo`, `N=6 mixed`, `N=10 mixed`, `N=10 all competent`,
  `N=10 all median`) produce identical revenue, operating profit, firm score and row values
  across 0.7.0 and 0.8.0. The `N=6 mixed` final firm scores are identical:
  competent `0.8131`, median `0.4937`, negligent `0.2468`.
- The 3-team rehearsal script (`competent`, `median`, `negligent`) is exact:
  **81.7% / 49.6% / 24.8%**, grades **0.8173 / 0.4958 / 0.2483**.
- **Decision:** no calibration constant was silently changed and no 0.8.0 re-baseline was
  needed for neutral scripts. The 0.8.0 features remain neutral when their commands are
  absent, preserving the reviewed 0.7.0 baseline and B6 rehearsal exactness. The new
  coefficients are provisional and opt-in; any future re-baseline must be explicit,
  reviewer-approved and recorded (it would intentionally move the B6 numbers).

## Active 0.8.0 10-round scenario (review artifact)

A deterministic active-feature script exercises all new layers in one team over 10 rounds
(`tests/test_transformation_080_calibration.py`):

- Ch 1: selects `innovation` + `operational_excellence` (2 of max 3).
- Ch 6: sets ownership, role-based access, validation gate, statutory retention and
  `sample` audit cadence; 10 recurring audit reports are produced.
- Ch 9: buys `edi` + `integration` and activates `collaborative` signal sharing; Bullwhip
  Index is recorded every round.
- Ch 2 Inbox: responds to the round-1 stock-count request; Chapter 4 challenges: answers all
  13 authored challenges across rounds 1–10.
- Ch 5: buys a targeted Powerhouse program (PB-02) and PB-08; deploys all four IT Lab
  modules (LB-04 quantum round 2, LB-01/LB-02 round 3, LB-03 round 4) after buying the
  platform/edge prerequisites.
- Results at round 10 (deterministic, asserted exactly in the test):
  - final firm score **0.3955799301**;
  - cumulative revenue **$134.2388M**, operating profit **$1.4974M**, total spend
    **$4.1098M**;
  - budget never negative; all KPIs finite and bounded; governance, supply-chain, program,
    lab, Inbox and challenge effects appear in their round records and `why`.
- **Review note:** the active score reflects a deliberately expensive, broad curriculum
  playthrough (governance/audit, all challenges, all lab modules, two programs, platform +
  edge hardware), not the neutral archetype calibration. It is documented as a reproducible
  review case, not used to replace the neutral golden baseline.

## Verification

- New `tests/test_transformation_080_calibration.py`: **2 passed** — 0.8.0 neutral
  calibration/parity and the exact active-feature scenario.
- Full transformation suite including calibration: see final gate log in
  [`findings/laudon-080-release-2026-12-19/`](../findings/laudon-080-release-2026-12-19/).
- Independent review of the 0.8.0 calibration and active-feature coefficients remains
  **external/open**; see the release readiness and switch plan.
