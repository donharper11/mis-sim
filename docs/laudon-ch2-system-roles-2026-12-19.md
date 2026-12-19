# Laudon Ch 2 system roles, derived DSS/ESS and Power BI/Tableau — pack 0.8.0 (CURRIC-05)

Date: 2026-12-19. Scope: design/16 slice **C16-4** (Chapter 2): authored TPS/MIS/DSS/ESS/KMS
system roles, deterministic DSS/ESS derivation from real configuration, the named
Microsoft Power BI and Tableau products, role chips/tooltips, Enterprise-map data-to-BI
flows, and Debrief explanations. The live **0.7.0** pack stays byte-identical.

## What is implemented

### Authored system roles on every option

Every option in 0.8.0 now declares `system_roles` from `{tps, mis, dss, ess, kms}`:

- **TPS:** ERP operational systems, MES, SCM suite/extranet/EDI, Salesforce/HubSpot,
  Workday, process automation, quality control, invoice-matching AI and other daily
  transaction systems.
- **MIS:** BI/OLAP, department data mart, forecasting, AI churn, Power BI, Tableau,
  customer-value platform, decision modeler and authored reporting modules; ERP/MES/SCM
  also carry MIS reporting roles.
- **DSS:** authored decision modules (`decision_modeler`, `data_mining_workbench`) plus
  derived status (below).
- **ESS:** authored executive module (`executive_cockpit`) plus derived status (below).
- **KMS:** collaboration/knowledge options, supplier exchange and extranet collaboration.

Role labels and effects are pack-authored and validated by `_check_ch2`; every option must
carry a valid role list.

### Power BI and Tableau named products

| Key | Name | Need | Asset class | Capex / opex / lead | Caps |
|---|---|---|---|---|---|
| `power_bi` | Microsoft Power BI | 7 (Data/BI) | application | $0.14M / $0.018M / 1 round | `visual_analytics` 0.85, `reporting_olap` 0.45 |
| `tableau` | Tableau | 7 (Data/BI) | application | $0.24M / $0.032M / 1 round | `visual_analytics` 0.90, `reporting_olap` 0.40 |

- Both serve finance, sales/marketing and technology, are available without an objective
  gate or prerequisite, and appear as real Marketplace/plan options with cost, lead and
  role chips.
- `visual_analytics` has an `ALL` data dependency and is wired into KPI rules
  (`forecast_q` 0.08, `K12_inv_acc` 0.05). Existing `bi_olap` remains; no duplicate or
  cosmetic catalog entry.
- Buying Power BI/Tableau alone does **not** grant DSS/ESS; derivation needs the complete
  data, integration, analytics and AI/portal/security configuration below.

### Derived DSS (deterministic, each round)

DSS is enabled only when all four prerequisites pass from live state:

1. a live data foundation: warehouse, lake or department data mart;
2. a live integration platform **or** master data management;
3. a live analytics capability: BI/OLAP, Power BI, Tableau, forecasting, decision
   modelling or data-mining workbench;
4. an AI decision feature: Analytics & AI add-on ≥ 50 on a live system, **or** a live
   authored decision feature (`decision_modeler`, `data_mining_workbench`).

When enabled, the engine adds a bounded derived `dss_decision_support` capability (level
0.35, never lowering a stronger authored capability such as `decision_modeler`). That
capability feeds existing KPI weights (`forecast_q` 0.15, `K12_inv_acc` 0.10), so DSS
improves forecast and inventory accuracy without a flat score bonus.

### Derived ESS (deterministic, each round)

ESS is enabled only when all five prerequisites pass:

1. a DSS **or** MIS foundation;
2. a live executive presentation option: Power BI, Tableau or the executive strategy
   cockpit;
3. portal access: Mobile & portal add-on ≥ 50 on a live system, **or** the executive
   strategy cockpit live;
4. security/SSO: Security & monitoring add-on ≥ 50 on a live system;
5. executive use/support: the executive strategy cockpit live **or** senior sponsorship
   ≥ 50.

When enabled, the engine adds a bounded derived `ess_executive` capability (level 0.30,
never lowering an authored executive cockpit capability). It feeds `forecast_q` (0.05)
and `K16_close_days` (0.08), giving bounded executive decision support with no flat bonus.

### Neutral parity and calibration

Baseline B6 scripts have no Analytics & AI add-on, no decision-modeling/data-mining
option, and no Power BI/Tableau/executive cockpit, so DSS and ESS both derive as false and
no derived capability is added. Pack 0.7.0 has no `system_types` or `system_roles` at all.
The ten-round rehearsal therefore remains exact: **81.7% / 49.6% / 24.8%**, grades
**0.8173 / 0.4958 / 0.2483**. TPS/MIS operational KPI weights (`K15`, `K16`, `K12`,
`K11`, `K18`) are unchanged from 0.7.0.

## Novice-friendly UX and navigation

No new top-level navigation.

- **Applications** adds a compact **System roles** card showing TPS, MIS, DSS, ESS and KMS
  with plain descriptions, effects, live sources, status chips and prerequisite lines with
  actual values (`✓ Data foundation live — Cloud warehouse`, `○ Security and SSO — Security
  add-on 0% (needs 50%)`). Before configuration the card explains exactly what is missing;
  after configuration DSS and ESS show **Enabled**.
- Option cards in **Applications** plans/wizards and **Marketplace** show role chips
  (`TPS`, `MIS`, `KMS`, and once enabled and owned `DSS-enabled`/`ESS-enabled`) with
  prerequisite tooltips. CRM role chips from Chapter 9 remain alongside them.
- **Enterprise map** adds a system-role diagnostics line (with missing prerequisite
  names while a role is locked) and data → BI flows: cleansed feeds from
  warehouse/lake/NoSQL to Power BI/Tableau, analytics into the decision hub, and
  Power BI/Tableau/decision modeler/executive cockpit in the analytics cluster.
- **Debrief** adds a **System roles** section explaining enabled/missing DSS and ESS
  prerequisites and TPS/MIS/KMS status.
- Power BI and Tableau show their real capital, operating and lead-time costs in
  Marketplace and the plan wizards.

## Verification

- New backend suite: `backend/tests/test_transformation_ch2.py` — **8 passed**: pack/schema
  and 0.7.0 isolation, exact neutral parity and B6 calibration, Power BI/Tableau costs/caps
  and visual-analytics effects, DSS derivation with add-on/threshold/authored features,
  ESS stepwise prerequisites and executive-cockpit path, KPI effects and attribution with
  no flat bonus, student view/role chips/tooltips/map edges/history, and service
  save/advance persistence.
- All transformation suites (objectives, golden, calibration, fields, screens, company,
  asset classes, play, enterprise map, governance, Ch 9, Ch 2): **90 passed**.
- Frontend browser proof `frontend/scripts/prove_ch2.py` on a fresh Section O — **9
  checks, 6 responsive measurements, clean diagnostics**: initial role card and locked
  prerequisites, Marketplace Power BI/Tableau products with MIS chips, real configuration
  across rounds, derived DSS/ESS card, plan-card role chips and tooltip, marketplace
  derived chips, enterprise-map diagnostics and Power BI node, and Debrief.
- Regression proofs passed: Ch 9 proof (13 checks, clean), objectives proof (9 checks),
  governance proof (10 checks), 0.7.0 company/decision-screen/enterprise-map proofs,
  96-check responsive proof, B4, and B6 rehearsal exact calibration.
- `npm run lint` and `npm run build` passed; pack build validates all four packs exit 0.
- Full local backend gate (`make check`): **exit 0 — 1008 passed, 49 skipped, 297 warnings,
  all guards green**. The skipped tests are the Postgres-targeted fixtures that need the
  disposable Postgres URLs; no schema/migration changed in this work. Evidence logs are in
  [`findings/laudon-ch2-2026-12-19/`](../findings/laudon-ch2-2026-12-19/).

## Deployment record (2026-12-19)

- Code release **`a416b85`** was deployed with `deploy/deploy.sh`; `deploy/deploy.sh
  --check` reported local/production/public in sync and public `/api/health` returned
  `{"status":"ok"}`. Live stamps are verified with `deploy/deploy.sh --check` and
  `/version.json` rather than hard-coded here.
- Because no section is bound to `quellis_transformation@0.8.0`, the unbound registry row
  was refreshed from the Ch 1 + 2 + 6 + 9 digest `85bda8f38686…` to the Ch 1 + 2 + 6 + 9
  digest `b7b78f9db42a…` (full digest
  `b7b78f9db42afbdfbf3c926ab1906418201435613f0633d0eec2ca16439dc7a3`).
  `quellis_transformation@0.7.0` stayed at
  `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.
- Production Sections A/B/C remain on 0.7.0, round 1, active, transformation results 0.
  Evidence: [`findings/laudon-ch2-2026-12-19/production-verify.log`](../findings/laudon-ch2-2026-12-19/production-verify.log).

## Boundaries and next slices

- Next queued: **CURRIC-06 / C16-5** — Ch 2 management-level AI personas and restored
  Inbox requests.
- Remaining: IT Powerhouse (C16-6), IT Lab (C16-7), Ch 4 ethics challenges (C16-8), final
  calibration/proof/deploy/review (C16-9).
- No independent audit/re-audit claim is made for 0.8.0.
