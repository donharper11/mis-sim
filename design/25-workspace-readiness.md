# W9 · Enterprise Workspace rehearsal

See [W10](26-operating-value.md) for the subsequent calibration and rollout recommendation.

## Release decision

Use the enterprise catalogue for instructor rehearsal and ungraded group exercises. Hold graded competition pending the balance review below. Keep earlier sessions on their original rules. Changing the grading mode alone does not resolve the advantage. W9 changes tests, rehearsal tools and documentation. It leaves the score weights and operating rules unchanged.

## Student walkthrough

The test uses a new two-team section with four quarters of history. Chromium loads the built frontend. Playwright forwards requests to the real application through its in-process HTTP transport with an isolated SQLite database. The test starts with student login. The fixture controls locks and advances for both teams. The instructor grade checks use the API.

| Step | Student action | Expect |
|---|---|---|
| Opening | Sign in, dismiss orientation and open Workspace → Registers | The running company has registers before the first close |
| Round 1 | Return to the dashboard. Open Applications, view Salesforce details, select it, review the settings and save | The purchase survives a fresh API read |
| Round 2 | Switch to the phone layout. In Operations, map the order reference to the customer ID and run a parallel test | The comparison fails and Deploy is unavailable |
| Round 3 | Correct the mapping and run another test | The new comparison reconciles |
| Round 4 | Plan deployment. After close, inspect standby Excel and the active register. Download the ZIP | Excel stays in charge until the decision commits. The second team still uses Excel. The ZIP contains the Salesforce order layout and its manifest only |
| Rounds 5–6 | Return to desktop, roll back to Excel and retire Salesforce for orders | The current product and archive scopes close. The historical round 4 register still identifies Salesforce |
| Rounds 7–10 | Finish the simulation. Compare round 4 with the final results | Ten student closes appear. Instructor final and average grades match stored scores. The grade export preserves the final score and selected grade separately |

Additional tests transfer orders, inventory and receivables from Kingdee to NetSuite and back after more operations. They check opening totals at each switch, the archive boundary, reload, the unchanged supplier invoice owner and company history reconciliation. Existing tests cover interrupted feeds, recovery, delayed reporting, cancelled comparisons, repeated deployment, staffing, single firms and multi-team isolation.

## Competitive design

Each competition has six firms. Each firm buys Kingdee, transfers supplier invoices and deploys a connector. A specialist purchase normally occurs in round 2. Teams test their assigned register in round 5 and deploy in round 6. The paths are Salesforce orders, HubSpot orders, Kingdee orders, Oracle SCM inventory, Workday employees and Kingdee receivables. The shared-orders variants also move the latter three teams’ orders to Kingdee. This makes dispatch available to those teams. It does not equalize product costs, capabilities or departmental scope.

Each variant rotates the six paths through all six team positions under both standard and limited support. Strategies cycle through cost leadership, differentiation, customer and supplier intimacy, and focus. The alternate assignment starts two positions later. Late specialist purchases move to round 5 and those specialist transfers to round 8. Existing ERP transfers retain their dates. Connectivity follows the simulator’s common disruption schedule. These deterministic cases test sensitivity. They do not predict market performance or exhaust the available strategies.

See the [comparison data](25-workspace-competition.csv). Each row averages twelve firms using the same path, one in each competition of a variant. Final and mean scores are out of 100. The points columns decompose the final score. Connected counts integrated dispatch quarters in rounds 6–10, fill is a fraction for that window and net income sums all ten rounds in millions of USD.

## Results

Across 60 ten-round competitions, Salesforce won 44 and HubSpot won 16 under the default final-round grading rule. Across all ten rounds the same two paths won 52 of 60. That is strong evidence of an advantage in these scenarios. Five variants share the same case assumptions and disruption schedule. Treat this as a sensitivity test, not 60 independent random samples.

| Variant | Final wins for Salesforce / HubSpot | Ten-round mean wins for Salesforce / HubSpot | Other mean winners |
|---|---|---|---|
| Assigned register only | 8 / 4 | 8 / 4 | None |
| Shared orders | 8 / 4 | 8 / 4 | None |
| Shared orders, alternate strategies | 10 / 2 | 10 / 2 | None |
| Alternate strategies, late specialists | 10 / 2 | 2 / 2 | Each remaining path won twice |
| Shared orders, maximum connector add-on | 8 / 4 | 8 / 4 | None |

Upgrading integration raised connected dispatch from two to four of the five quarters after the first deployment. SCM had the strongest mean fill rate in the upgraded variant at 98.64%, yet still lost on the overall score. The enterprise scoring rules passed all 3,600 firm-round checks. Correct arithmetic and a balanced competitive exercise are separate release questions.

## What drives the lead

In the shared-orders case with the original strategies and standard connector configuration, average final scores were 57.26 for Salesforce, 55.09 for HubSpot and 49.87 for Kingdee orders. Inventory, employees and receivables averaged 50.97, 50.69 and 51.00 respectively. All six paths achieved integrated dispatch in two of the last five quarters. CRM’s advantage therefore extends beyond access to the automated dispatch route.

The Salesforce path averaged 7.39 more points than the Kingdee order path. Operating margin contributed +1.89, revenue growth +1.81, estimated customer satisfaction (NPS) +1.76, training reach +0.99, market share +0.74 and estimated retention through churn +0.47. Forecast accuracy and supplier fill offset part of that lead. These are differences in the score components. They do not establish independent causal effects. Workday’s largest gain was +0.74 through turnover. The SCM path gained +0.41 through revenue growth and +0.40 through training reach.

Before a graded release, review how customer service capabilities affect demand, modeled satisfaction and churn together. In particular, customer data contributes directly to churn and through the service calculation. Test how HR and supply chain investments change actual throughput, staffing, shortages and service before considering any changes to weights. Repeat these same comparisons after any change. A successful review should show plausible winning alternatives for teams that make well-matched investments. Equal scores across products are not the objective.

## Reproduce

Run from backend with Chromium installed for Python Playwright. Set WORKSPACE_DIST to an absolute path to a fresh frontend production build. The browser test is opt-in.

```sh
export PYTHONPATH=.
python3 -m pytest -q tests/test_workspace_journey.py tests/test_module_implementation.py
python3 scripts/w9_upgrade.py 5fa3935
python3 scripts/w9_competition.py > /tmp/w9.csv
python3 scripts/w9_competition.py --summary < /tmp/w9.csv > /tmp/w9-summary.csv
diff -u ../design/25-workspace-competition.csv /tmp/w9-summary.csv
```

The upgrade check creates disposable legacy checkpoint files from the release commit after five rounds and compares every subsequent round record against the candidate under both support settings. It reads no production data. The competition replay checks the score bridge each close, register ownership and identical results after restoring the pre-deployment checkpoint.

## Technical release record · 2026-12-30

The candidate passed the technical rehearsal for an ungraded pilot. The public site remained on 5fa3935. No deployment or live database migration was performed.

| Check | Result |
|---|---|
| Backend regression suite | Initial run had 1,550 passes, 16 skips and four failures. The four observation fixtures omitted the round on prior records. Corrected the shared helper to include each report’s period. All six observation tests passed on rerun. Production measurement code was unchanged. |
| Separate database checks | 43 tests passed with dedicated disposable PostgreSQL databases for archive, host lifecycle, host scope and setup, covering the skipped database cases. Instructor start also used a disposable PostgreSQL database in the broad run. |
| Additional journeys | Eleven register tests passed including the three second-ERP scenarios. The opt-in browser test passed through login, desktop and phone layouts, ZIP contents and grade export. The broad run started before the additional tests were collected. Results combine separate runs. |
| Release checks | All 13 repository guards including the fixture matrix passed. Five frontend catalogue checks passed. Frontend lint, production build and deployment dry run passed. Vite still warns about large chunks. |
| API and compatibility | The candidate API image started against a fresh isolated PostgreSQL 16 database. Alembic reached 20261230_0017 and the health endpoint returned 200. Both legacy V9 checkpoint continuations matched the previous release. No database model, migration or pack file changed from the public release. |

The browser used Chromium at 1,280 and 390 CSS pixels. This rehearsal did not simulate a full class using the public network concurrently or test physical phones. The group exercises ran in the engine. Neither case validates classroom load capacity.

For a pilot, deploy the same reviewed revision through the normal release job, verify the frontend version and API health, then start a new disposable enterprise section and check the opening registers. Retain the pre-release database and frontend backups. If rollback becomes necessary, pause any new enterprise sections first. The old server lacks the new module commands. The successful forward replay of older sections does not establish backward compatibility for newly created sections.
