# E1 independent consistency review

30 December 2026 · Reviewer `/root/verification` · [Design 21](../../design/21-operating-company.md), [spec protocol §11](../../SPEC_PROTOCOL.md). Baseline `3c4499a` and the E1 feature-branch working tree. I reviewed the design and wrote the API checks. I did not author the design, projection, routes or interface. This is a concurrent implementation review. It cannot establish a pre-dispatch sign-off.

## Findings and disposition

The draft's E1 row at line 91 and the boundary at line 98 establish the business acceptance cases and leave the production contract open. The initial review identified missing API, vocabulary and generation details. Use the following bounded interpretation for v3. Expanded event persistence and external BI publication remain separate decisions.

| Protocol check | Evidence and outcome |
|---|---|
| 1. Acceptance criteria | [V] `backend/tests/test_company_history_api.py` checks separate student accounts, an instructor selecting a team, the interval between two team advances, retry, prior prefixes, exports and a real ERP transfer. `backend/tests/test_company_history.py` ties event sums, staff time, recovery counts and document links back to the round. |
| 2. Falsification | [V] The API exercise changes one disposable close's firm key. The latest read returns 409 and an earlier snapshot remains unchanged. Changing only the run start time invalidates a prior snapshot even with identical table content. Deactivating enrollment prevents download. The projection tests supply a future receipt period, duplicate transfer and recovery evidence, wrong firm references and unapproved source fields. Invalid references are rejected and extra hidden fields are omitted. |
| 3. Contract and scope | [V] `backend/app/round/models.py` defines `RoundResult` by instance, team and round. `backend/app/simulation/service.py` lines 477–489 and 518–534 show why section results can exist before a team advances. The selected run's `advanced_round` bounds both reads and exports in `backend/app/api/company_history.py`. `backend/app/transformation/company_snapshot.py` binds schema, run generation, pack, team, scope and visible data. The response version is distinct from the simulation profile. Keep this distinction and the removal of raw section state explicit in [CONTRACTS](../../CONTRACTS.md). |
| 4. Compliant route | [V] Resolve active section membership, reject mismatched requested teams, select the committed team prefix, reject missing rounds, project allowed evidence, bind content and scope, then serve JSON or revalidate the same prefix before exporting. No second transactional store or score writer is needed. |
| 5. Downstream checks and labels | [V] The column list in `backend/app/transformation/company_history.py` drives the JSON and download tests. Table names come from `company_snapshot.LABELS`. `frontend/src/design/CompanyHistory.jsx` renders friendly names and units and labels downloads as whole tables. The offline exercise retains its four source tables. Browser acceptance and deployment remain separate from this review. |

## Repeatable evidence

From `backend`, run `PYTHONPATH=. python3 -m pytest -q tests/test_company_history_api.py tests/test_company_history.py tests/test_company_lab.py`. Reviewed runs passed one disposable API test and 21 projection and lab cases. Calling `project(simulate(), "1")` with the seven-round exercise produced 569 invoices, 868 payment allocations, 130 receipt history rows, seven round summaries and 3,248 events. Transfer events totaled 873,353,075 cents. Those transfers reassign recorded obligations and cannot be added to purchasing spend.

The checks cover the team's closed evidence as reconstructed from the current v3 source. They establish neither business activity before a close nor independently timed physical movements. E1 has no external workspace write or production release in this review.
