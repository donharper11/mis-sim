# Laudon Ch 6 governance, recurring audit and data foundations — pack 0.8.0 (CURRIC-03)

Date: 2026-12-19. Scope: design/16 slice **C16-2** (Chapter 6): compact data-governance
policy, recurring deterministic data-quality audit, derived file-silo diagnostics and the
NoSQL/Hadoop/data-mining options. This builds on C16-0/C16-1 on the same
`quellis_transformation` **0.8.0** pack; the live **0.7.0** pack stays byte-identical.

## What is implemented

### Compact firm-wide governance policy (`model_governance`)

A single sheet command replaces per-data-area governance toggles in the 0.8.0 UI (legacy
per-entity `model_data` govern commands stay accepted for 0.7.0 compatibility and tests):

| Field | Options (cost per round) | Real round-close effect |
|---|---|---|
| Data ownership | No named owner ($0); Named data owners ($25,000) | Named owners cut ungoverned drift (×0.75) and strengthen cleansing (error ×0.55 instead of ×0.60). |
| Access to data | Open ($0); Role-based ($20,000); Least privilege ($40,000) | Reduces unauthorised-change drift (×0.90 / ×0.80) and drives the poor-security file-silo diagnostic toward resolved. |
| Quality gate for new records | None ($0); Validation at entry ($35,000, drift ×0.50); Master-data matching ($55,000, drift ×0.25) | Reduces new error growth; `master_match` requires **MDM live** (not merely ordered) and is refused with a readable sentence otherwise. |
| Record retention | None ($0); Statutory ($15,000) | Adds retention controls (drift ×0.95) and the compliance dimension of the file-silo view. |
| Recurring data-quality audit | None ($0); Sample audit ($25,000); Full audit ($50,000) | Runs a deterministic audit at each round close (see below); costs are charged every round while the policy is active. |

- All policy options/costs/effects are pack content; absent or neutral selection leaves
  data-quality drift, cleansing and scores exactly as 0.7.0.
- The policy persists in `Team.governance`, is validated on sheet save and at round close,
  and is included in the projected student budget.

### Recurring deterministic data-quality audit

- At each round close the engine reads the true model error rate for each of the six data
  areas and computes Complete / Accurate / Unique scores from pack-authored dimension
  multipliers, an issue threshold, authored remediation suggestions and a comparison with
  the prior audit.
- **Sample audit** checks the three pack-authored areas (`vendor`, `customer`,
  `production`) and explicitly states `3 of 6 data areas checked at 80% confidence`; the
  other areas are shown as not checked in this sample.
- **Full audit** checks all six areas at 100% confidence.
- Reports persist in `Team.audit_history` and each round record (`audit_report`), and
  appear in the Data hub, Dashboard and Debrief on the next round. Nothing is invented
  and no AI is required; the deterministic summary is always available.

### File-environment diagnostics

The Data hub derives and shows five textbook file-environment problems from real estate
and policy state, each with status, evidence and a fix:

- Data redundancy and inconsistency (MDM live/planned, real average error rate);
- Program-data dependence (live/planned modern data services vs inherited files/databases);
- Inflexibility (modern data stores live/planned);
- Poor security and privacy control (selected access policy and strongest security add-on);
- No sharing across units (live/planned shared data services).

### New data-foundation options

| Key | Name | Type / need | Cost | Capabilities | Prerequisite |
|---|---|---|---|---|---|
| `nosql_store` | NoSQL document and sensor store | infrastructure / Data | $160k capex, $20k/round, 1 round | `nosql_store` 0.85 | Available |
| `hadoop_platform` | Big-data processing platform (Hadoop) | infrastructure / Data | $220k capex, $30k/round, 2 rounds | `big_data_processing` 0.80 | Needs a data lake or NoSQL store live |
| `data_mining_workbench` | Data-mining workbench | application / Data | $150k capex, $18k/round, 1 round | `data_mining` 0.75, `demand_forecasting` 0.30 | Needs a data store, integration, and item/customer error ≤ 5% |

Every new capability is wired into KPI rules (`forecast_q`, `K12_inv_acc`, `K6_churn`);
the options appear in Marketplace and the appropriate Applications/IT infrastructure
wizards, and on the enterprise map data spine.

## Novice-friendly UX and navigation

No new navigation was added. For 0.8.0 sections, the Data hub's default **Overview** is the
single place for data quality and governance:

- **Data governance policy** card: five plain-language selects with short help text, the
  selected option description, prerequisite note where relevant, a live cost estimate
  (`Estimated policy cost: $165,000 per round`), one `Save governance policy` action and a
  Marketplace link for data stores/tools. The old per-data-area governance toggles and
  separate Governance tab are hidden in 0.8.0, so students do not face two governance
  mechanisms.
- **Latest data-quality audit** card: shows the round/cadence, summary, sample/full note,
  each data area with error rate, Complete/Accurate/Unique scores, issue text, suggested
  fix and change since the prior audit (or a clear “no report yet” message before the
  first round closes).
- **File-environment problems** card: five status chips with real evidence and a fix line.
- **Marketplace / IT infrastructure** show the new options with their real prerequisites.
- **Dashboard** shows a compact latest-data-audit line; **Debrief** shows coverage, issues
  and the top remediation suggestions.
- Saving any plan screen preserves the governance command (and objectives) so editing an
  application or rollout does not silently discard the policy.

## Verification

- New backend suite: `backend/tests/test_transformation_governance.py` — **9 passed**:
  schema and 0.7.0 isolation, neutral parity, command validation and 0.7.0 refusal, policy
  cost/drift/cleanse and MDM prerequisite, deterministic sample/full audits and prior
  comparison, file-silo diagnostics, student view/pending/refusal/audit history, new data
  option unlocks/caps/cost, and service sheet save → round advance → persisted audit report.
- Existing transformation suites (objectives, golden reference, calibration, fields,
  screens, company, asset classes, play, enterprise map) + governance: **71 passed**.
- Frontend: `frontend/scripts/prove_governance.py` on a fresh 0.8.0 section — **10 checks,
  6 responsive measurements, clean diagnostics** (Data hub neutral defaults/file-silo,
  MDM prerequisite guidance, policy save/reload, Marketplace options, NoSQL purchase in
  IT infrastructure preserving governance, round close, audit report/file-silo update,
  Dashboard and Debrief audit findings).
- Regression: `prove_objectives.py` passed (9 checks, 9 responsive measurements); 0.7.0
  `prove_company.py`, `prove_decision_screens.py`, `prove_enterprise_map.py`,
  96-check `prove_responsive_visual.py`, `prove_b4.py`, and `prove_b6.py` ten-round
  rehearsal passed (81.7% / 49.6% / 24.8%; grades 0.8173 / 0.4958 / 0.2483), including
  with both 0.7.0 and 0.8.0 registered.
- `npm run lint` and `npm run build` passed; pack build validates all four packs exit 0.
- Full local backend gate (`make check`): **exit 0 — 989 passed, 49 skipped, 297 warnings,
  all guards green**. The skipped tests are the Postgres-targeted fixtures that need the
  disposable Postgres URLs; no schema/migration changed in this work (the release gate with
  Postgres targets previously reported 1018 passed / 0 skipped, and this work adds 9
  governance tests). Evidence logs are in
  [`findings/laudon-ch6-2026-12-19/`](../findings/laudon-ch6-2026-12-19/).

## Deployment record (2026-12-19)

- Code release **`4713375`** was deployed with `deploy/deploy.sh` (the registry-refresh
  script fix followed the feature commit `90cf7d3`). `deploy/deploy.sh --check` reported
  local/production/public in sync at deployment; public `/api/health` returned
  `{"status":"ok"}`. Live stamps are verified by `deploy/deploy.sh --check` and
  `/version.json` rather than hard-coded here.
- Because no section was bound to `quellis_transformation@0.8.0`, the unbound registry row
  was refreshed from the Ch 1-only digest `3ecc00703233…` to the combined Ch 1 + Ch 6
  digest `6a73370a6b89924151673acf537aae8fb936338dff10699612ee154c176098f7`.
  `quellis_transformation@0.7.0` stayed at `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.
  The refresh path was exercised on a disposable SQLite database (stale unbound digest →
  refreshed; bound version refused) before production.
- Production Sections A/B/C remain on 0.7.0, round 1, active, transformation results 0.
  Evidence: [`findings/laudon-ch6-2026-12-19/production-verify.log`](../findings/laudon-ch6-2026-12-19/production-verify.log).

## Boundaries and next slices

- Existing live Sections A/B/C remain pinned to 0.7.0; 0.8.0 is for new sections. The
  registry row for 0.8.0 is refreshed only while no section is bound to it (the
  registration script refuses to change a bound version).
- Not yet implemented: Chapter 2 system roles/DSS/ESS derivation + Power BI/Tableau +
  personas/Inbox; Chapter 4 ethics challenges; Chapter 5 IT Powerhouse and IT Lab;
  Chapter 9 Bullwhip/CRM/SCM. Next queued slice is `CURRIC-04` (Ch 9).
- No independent audit/re-audit claim is made for 0.8.0.
