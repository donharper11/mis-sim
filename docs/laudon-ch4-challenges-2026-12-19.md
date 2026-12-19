# Laudon Ch 4 ethics and social challenges — pack 0.8.0 (CURRIC-09)

Date: 2026-12-19. Scope: design/16 slice **C16-8**: add a real Chapter 4 ethics and social
challenge layer to the 10-round transformation engine. Pack 0.8.0 authors a 13-challenge
bank across rounds 1–10 (one or two per round) covering all seven moral dimensions, with
structured sheet responses, deterministic real tradeoffs and effects, Dashboard/Inbox
surfacing, and chapter-tagged outcomes in round records and Debrief. The live **0.7.0**
pack stays byte-identical and has no challenge block. No independent audit or re-audit is
claimed for 0.8.0.

## Authored challenge bank

| Round | ID | Title | Moral dimension | Chapter tag | Level | Real tradeoff examples |
|---:|---|---|---|---|---|---|
| 1 | `privacy_cameras_line2` | Cameras and facial recognition on Line 2 | Information rights & privacy | Ch 4 + Ch 2 | Operational | $0.015M consultation + NPS +3 / turnover −0.001 vs no cost with NPS −4, turnover +0.002 |
| 2 | `ai_hiring_screening` | AI screening rejects women technicians | AI bias & surveillance | Ch 4 + Ch 11 | Tactical | $0.012M audit + human review vs faster hiring with NPS −3 and turnover +0.0015 |
| 3 | `customer_meter_data` | Using smart-meter data without clear consent | Information rights & privacy | Ch 4 + Ch 9 | Tactical | $0.010M opt-in + audit vs $0.002M buried notice with customer data error +0.015 and churn +0.002 |
| 3 | `open_source_licence` | Copied open-source code in a closed product | Property rights | Ch 4 + Ch 5 | Operational | $0.012M legal review + 1-round release slip vs no cost with NPS −3 and turnover +0.001 |
| 4 | `firmware_release_quality` | Ship battery firmware with known defects? | System quality | Ch 4 + Ch 8 | Tactical | $0.006M delay + external test + warranty −0.3 days vs no cost with warranty +1.5, yield −0.002, adoption −0.01, NPS −4 |
| 5 | `productivity_monitoring` | Always-on productivity scoring for planners | Quality of life | Ch 4 + Ch 11 | Tactical | $0.005M outcome goals (close +0.2, turnover −0.0015) vs free monitoring (close −0.3, turnover +0.0025, NPS −3) |
| 6 | `ewaste_disposal` | Old servers and desktops headed for landfill | Sustainability & e-waste | Ch 4 + Ch 5 | Operational | $0.008M certified recycler + secure wipe vs free landfill with NPS −3 and turnover +0.0008 |
| 7 | `smart_meter_digital_exclusion` | App-only energy insights exclude some customers | Quality of life | Ch 4 + Ch 9 | Operational | $0.010M assisted channel + service/churn gains vs free app-only with service −0.01, churn +0.002, NPS −3 |
| 7 | `supplier_data_reuse` | Supplier wants to reuse your demand data | Property rights | Ch 4 + Ch 9 | Tactical | $0.004M contract restriction + vendor data error −0.01 vs free raw sharing with customer data error +0.02 and NPS −3 |
| 8 | `autonomous_scheduler` | Who is accountable when the AI scheduler errs? | Accountability & control | Ch 4 + Ch 11 | Tactical | $0.008M human approval + audit log + close +0.25 vs free autonomy with close −0.25, uptime −0.002, NPS −2 |
| 9 | `automation_job_displacement` | Line 2 automation displaces twelve operators | Quality of life | Ch 4 + Ch 11 | Strategic | $0.018M retrain/redeploy all + turnover −0.0025 vs free no-transition with turnover +0.003, adoption −0.01, NPS −3 |
| 9 | `battery_scrap_recycling` | What happens to battery production scrap? | Sustainability & e-waste | Ch 4 + Ch 5 | Operational | $0.012M closed-loop recycling + item error −0.01 vs free landfill with item error +0.015, NPS −3 |
| 10 | `audit_findings_disclosure` | Should the board hide audit findings? | Accountability & control | Ch 4 + Ch 6 | Strategic | $0.015M full disclosure/remediation (close +0.3, receiving error −0.005, NPS +3) vs free concealment (error +0.01, churn +0.002, turnover +0.001, NPS −4) |

Coverage: all seven required moral dimensions are exercised (`information_rights_privacy`,
`property_rights`, `system_quality`, `quality_of_life`, `accountability_control`,
`ai_bias_surveillance`, `sustainability_ewaste`); every round 1–10 has one or two challenges;
every challenge has at least one paid/delayed response and at least one cost-free alternative
with its own real negative or positive consequences. Each challenge carries facts, source
chunk references from the Laudon inventory (§5f/ethics sources) and a linked chapter.

## Schema and validation

Pack 0.8.0 adds a `challenges` block: `intro`, `note`, `note_max` (400), `dimensions` (labels
and descriptions for the seven dimensions) and `challenges[]`. Each challenge has `id`,
`round`, `chapter` (must include `Ch 4`), `linked_chapter`, `moral_dimension`,
`management_level` (operational/tactical/strategic), `title`, `prompt`, `facts`,
`source_refs`, and 2–4 `responses`. Each response has `key`, `label`, `detail`, `tradeoff`,
`effect_text` and a non-empty `effects` object using only:

- `cost` (`0..0.2` $M, one-off charge at round close),
- `delay_rounds` (integer `0..3`, slips planned not-yet-live releases),
- `nps_delta` (`−10..+10`, NPS/trust),
- `adoption_delta` (`−0.08..+0.08`, applied to adopted live systems before effective use),
- `error_adjust` (entity deltas `±0.05`, clamped to pack error floor/ceiling; data-governance
  and security risk),
- `kpi_effects` (bounded deterministic deltas on KPI rules such as turnover, close days,
  warranty, yield, uptime, churn, service, visibility, receiving error, hiring days).

`check_content` refuses missing dimensions, wrong chapter tags, duplicate ids, unknown KPIs
or entities, empty effects, cost/delay bad ranges, rounds without 1–2 challenges, fewer than
two responses, or challenges lacking both a paid/delayed and a cost-free alternative.

## Command, timing and deterministic effects

- New sheet command `model_challenge_response` with required `challenge` and `choice` and
  optional `note`; `CommandV1` validates the fields, `model_decisions` maps the decision and
  `_known` validates the bank, choice and non-scoring note length. No new relational tables
  are added; commands live in the existing transformation sheet category.
- A challenge can be answered once it has arrived and only once; duplicate responses in a
  round, unknown/arrived-later challenges, invalid choices, overlong notes and repeat answers
  are refused. All response decisions are validated before any state changes.
- At round close `apply_responses` applies the chosen response atomically:
  - `cost` is charged as `challenge <id>` from the round IT budget (budget checked at close);
  - `error_adjust` changes team data errors immediately before `update_data_quality`;
  - `adoption_delta` changes existing adopted live systems before `effective_use` (clamped
    0..1, so it changes capability use through the real adoption channel);
  - `delay_rounds` increments `golive` and `promised` for not-yet-live purchases (and pending
    platform go-live), never live systems;
  - `kpi_effects` and `nps_delta` apply after the KPI rules with `challenge_delta`
    attribution in `why` (NPS/trust included in `why.NPS`).
- Effects are derived from the team's recorded responses for the current round, so repeated
  no-op sheet/apply calls cannot double-apply or erase them; the `applied` snapshot is stored
  on each response and included in round records.
- **Notes are narration only:** the optional note is stored with the response and shown in
  records/Debrief, but two teams with different notes and the same response produce identical
  costs, KPIs, NPS and scores.
- **Unanswered challenges have no effect:** neutral scripts commit no challenge responses, so
  no challenge rows or `why` entries are added and 0.8.0 neutral scripts still reproduce
  0.7.0 exactly, including B6 **81.7% / 49.6% / 24.8%** and grades **0.8173 / 0.4958 /
  0.2483**. `quellis_transformation@0.7.0` keeps digest
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.
- The deterministic engine computes all effects; AI narration is optional in the design and
  is not used to judge ethics or score decisions. No free-text scoring exists.

## Novice-friendly surfacing

- **Dashboard:** a linked **Open challenges** card appears only when the 0.8.0 challenge bank
  has arrived challenges. It shows open/saved counts, a `Laudon ch. 4` tag, the next challenge
  with its moral dimension and chapter tag, and opens the Inbox. No permanent new nav item
  was added (matching the design proposal: Inbox cards plus Dashboard link).
- **Inbox:** a new **Ethics & social challenges** section below the management requests shows
  arrived challenge cards with chapter, moral dimension, management level, round/status
  (`Open` / `Saved for round` / `Answered`), prompt, facts, response radio cards with
  tradeoffs/costs/effect text, an optional non-scoring note, and Save/Update challenge
  response. Pending choices survive reload; answered cards lock and show the applied outcome
  text. Cards wrap to single-column at narrow widths; no sample records appear in live play.
- **Debrief:** an **Ethics and social challenges** section aggregates every recorded response
  across rounds with chapter tag, dimension, level, chosen response, tradeoff, effect text
  and the non-scoring note.
- **0.7.0 isolation:** no challenge block, view, command, Dashboard card or Inbox section
  appears; the old 0.7.0 browser proofs remain green.

## Verification

- New backend suite `tests/test_transformation_challenges.py` — **7 passed**: bank schema,
  all-dimension/round/1–2 coverage and tradeoffs, validation rejections, 0.7.0 isolation and
  neutral parity, command validation and atomic refusal, non-scoring notes and repeat
  prevention, cost/NPS/turnover/KPI real effects (R1, R3 pair, R10), error/adoption/delay
  effects, student view pending/answered/history, service persistence.
- All transformation suites including challenges: **126 passed**.
- Browser proof `frontend/scripts/prove_challenges.py` on a fresh Section O — **10 checks, 6
  responsive measurements, clean diagnostics**: Dashboard linked card and live count; Inbox
  challenge card chapter/dimension/level/tradeoffs and no sample data; save with optional note;
  pending reload; instructor closes rounds 1 and 2; deterministic costs/NPS/turnover/KPI
  applied and answered status; two challenge outcomes in Debrief with chapter/dimension tags
  and non-scoring note; round 3 arrives four challenges and answered cards sort after open.
- Regression proofs passed: 0.8 objectives, governance, Ch 9, Ch 2 roles, Inbox, IT
  Powerhouse and IT Lab; 0.7 company, decision screens, enterprise map, 96-check responsive
  proof and B6 rehearsal exact calibration.
- `npm run lint` and `npm run build` passed.
- Full local gate (`make check`): **exit 0 — 1044 passed, 49 skipped, all guards green**
  (Postgres-targeted fixtures skipped locally; no schema migration is introduced by this
  slice). Evidence logs are in
  [`findings/laudon-ch4-challenges-2026-12-19/`](../findings/laudon-ch4-challenges-2026-12-19/).

## Deployment record (2026-12-19)

- Code release **`4092bba`** was deployed with `deploy/deploy.sh`; the backend changed since
  `59a5c97`, so the script backed up the database and rebuilt the API container, then
  published the frontend. The release log ended
  `live: local=4092bba production=4092bba public=4092bba api=200`.
- Public `/api/health` returned `{"status":"ok"}` and `/version.json` reported commit
  `4092bba` built `2026-12-19T17:43:27+08:00`.
- No section is bound to `quellis_transformation@0.8.0`, so the unbound registry row was
  refreshed from the Ch 1 + 2 + 5 Powerhouse + 5 IT Lab + 6 + 9 digest `81cb89bea9e3…` to
  the combined Ch 1 + 2 + 4 + 5 Powerhouse/Lab + 6 + 9 digest
  `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`
  (`refresh unbound quellis_transformation@0.8.0: 81cb89bea9e3 -> 2949fd8e36ca`).
- `quellis_transformation@0.7.0` stayed at
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.
- Production Sections A/B/C remain on 0.7.0, round 1, active, transformation results 0.
  Evidence: [`findings/laudon-ch4-challenges-2026-12-19/production-verify.log`](../findings/laudon-ch4-challenges-2026-12-19/production-verify.log)
  and [`deploy.log`](../findings/laudon-ch4-challenges-2026-12-19/deploy.log).
- The subsequent documentation/evidence commit is republished with
  `deploy/deploy.sh --if-changed` so repository HEAD and production stamps stay in sync.
