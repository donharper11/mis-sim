# Documentation reconciliation — 2026-12-16 (DOC-02)

Updated current-facing documents to the live ten-round Quellis transformation platform,
the current deployment/verification boundary and the new evidence reports. Historical
audit records and original handoffs were preserved as history rather than rewritten.

## Reconciled documents

| Document | Change |
|---|---|
| `README.md` | Rewritten for the live platform: `quellis_transformation` 0.7.0, ten rounds, design-canvas student screens, Enterprise map, asset classes, add-ons, existing-system training, current production and verification boundary, current docs/evidence links, open gates, current delivery status. Removed stale 2026-10-07/885-test/Barlow headlines. |
| `BATTLECARD.md` | Rewritten current battlecard: live case, student/instructor capabilities, Enterprise map, verification boundary, independent-review limits, ordered next work. |
| `docs/student-guide.md` | Rewritten for the ten-round transformation workflow and current navigation (Dashboard, Enterprise map, Debrief, Research, Strategy, IT infrastructure, Applications, Training, Rollout, Marketplace, Data hub), cost semantics, blockers, shared team saves and instructor/deadline locking. |
| `docs/pilot-rehearsal.md` | Updated to ten rounds and current screens; explicitly separates the recorded seeded technical rehearsal from the still-pending observed human acceptance record. |
| `docs/readiness-runbook.md` | Updated reproduction commands for the current pack/migrations and browser proofs (`prove_b6.py`, `prove_responsive_visual.py`, `prove_enterprise_map.py`), five dedicated PostgreSQL target variables, live deployment/operations controls, OPS-05 password note and historical review boundary. |
| `docs/demo-accounts.md` | Clarified the disposable Section C `M2-301` account and the production exception: original 19 accounts rotated 2026-12-10; production `M2-301` still needs rotation under OPS-05 before class recruitment. |
| `docs/frontend-enterprise-map.md` | New current documentation for the `/map` backend graph, canvas interactions, responsive fixes, proofs and remaining replay/zoom limits. |
| `docs/frontend-shell.md`, `frontend-dashboard.md`, `frontend-platform.md`, `frontend-components.md`, `frontend-rollout.md`, `frontend-review.md`, `frontend-debrief.md` | Added dated “Current state (2026-12-16)” sections mapping the live transformation design screens/React routes; left earlier M3 runtime descriptions below as historical context. |
| `docs/mockup-review.md` | Added a dated historical-record banner pointing to the current Atlassian-style system and responsive evidence. |
| `design/08-implementation-north-star.md` | Updated the top current-status banner to 2026-12-16 and the ten-round live case; retained the historical delivery narrative, packet scope and contracts. |
| `design/06-plan-index.md` | Replaced the stale 2026-09-18 delivery-status line with a 2026-12-16 pointer to README/BATTLECARD/TODO, noting that the 47-packet inventory is historical scope. |
| `CLAUDE.md` | Added a current build-state block (live 10-round pack 0.7.0, design screens, Enterprise map, responsive/proofs, open gates) above the historical UI-refinement notes. |

## New current evidence documents

- `docs/rehearsal-2026-12-16.md`
- `docs/responsive-visual-2026-12-16.md`
- `docs/release-gates-2026-12-16.md`
- `docs/frontend-enterprise-map.md`

## Historical records intentionally preserved

`docs/readiness-2026-10-06.md`, `docs/instructor-start-2026-10-07.md`,
`docs/host-scope-2026-10-06.md`, `docs/host-lifecycle-2026-10-06.md`,
`docs/phase7-operational-audit.md`, old `handoffs/*` and `findings/*` reports remain
historical records. They describe the earlier candidate and audits and are not current
status claims. `design/13-quellis-swap-plan.md`, `design/14-p2-transformation-contract.md`
and `design/15-screen-and-launch-sequence.md` retain their contract/sequence detail; current
status lives in README/BATTLECARD/TODO.

## Independent audit follow-up (2026-12-16)

`AUD-2026-12-16-003` said three docs still said 92 checks; `BATTLECARD.md`, `CLAUDE.md`
and `docs/readiness-runbook.md` now say 96. `AUD-2026-12-16-004` said release notes used
code release `2759177` where `--check` reported status commit `503007d`; TODO and
`docs/release-gates-2026-12-16.md` now distinguish audited status `503007d` from code
release `2759177`, with later deployment recorded in TODO. Detailed verdicts/fixes:
[`audit-response-2026-12-16.md`](audit-response-2026-12-16.md). The queued curriculum spec
was added as `design/16-laudon-alignment-expansion.md` with CURRIC entries in TODO.
