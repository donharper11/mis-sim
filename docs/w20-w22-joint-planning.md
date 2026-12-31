# W20–W22 | Sales and production planning

## Scope and status

Research pilot following [W19](w19-commitments.md). Enable joint_planning_v1 only with the complete W19 profile. Instructor start clears the research settings. Both directions of an in-progress version change are rejected. The inherited operating year is unchanged. The comparison label distinguishes pilot runs.

This work changes decisions that produce operating records. It leaves the FCLI weights, normalization, ranking and arithmetic mean of closed student rounds unchanged. No competitive calibration or graded rollout is included.

## W20 · Application capabilities and dependencies

The inventory register must belong to the ERP or SCM product doing the work. A CRM must own the order register to contribute to account planning. Service products must be live and activated. The process checks the order and inventory route, inventory host, integration service and current availability. A native ERP can still dispatch locally during a connector incident. External joint planning needs the connection.

| Task | Application capability | Unit using it |
|---|---|---|
| Receive a production request | Kingdee, SAP, NetSuite or custom ERP material planning | Operations |
| Receive a request with SCM inventory ownership | Supply chain demand forecasting | Outbound logistics |
| Identify demand patterns | Power BI or Tableau visual analytics, OLAP reporting, decision modelling or ML demand forecasting | Sales and marketing |
| Publish revised product instructions | Knowledge management | Operations |
| Schedule work ahead of expected overtime | Siemens MES production execution | Operations |
| Prepare for potential repeat business | Salesforce or HubSpot sales pipeline | Sales and marketing |

The strongest usable analytical product is selected once. A warehouse must be activated for OLAP. ML forecasting needs an activated warehouse or lake. A stale reporting feed blocks the analytical adjustment. Existing product-level features, purchase gates, licensing, IT spending, migrations and recurring charges still apply. A feature that affects AP matching does not grant production planning authority.

## W21 · Objectives and actual work

| Selected objective | Relevant strategy | Decision and evidence |
|---|---|---|
| Improved Decision Making | Any | At close blend the ordinary next-quarter forecast with orders from the same quarter one year earlier. Only the approved share uses that seasonal signal. Pending receipts or disconnected sales defer it. |
| Innovation | Differentiation | Request regular production for the prior inspected volume, scaled by the remaining buyer quality gap, the segment's quality preference and approved coverage. No assurance evidence means no request. |
| Operational Excellence | Cost Leadership | Schedule a portion of prior overtime volume in regular production. Limit this to the capacity equivalent of setup minutes actually saved by MES. |
| Customer and Supplier Intimacy | Intimacy or Focus | Use resolved CRM cases or actionable late and damaged orders in the declared niche. The dispatch team can prepare stock without assuming buyers will renew. |

The Differentiation strategy command accepts an optional assurance_launch value of full or staged. Full is the default. A staged launch starts in the most quality-sensitive segment. Each quarter it can expand to the other segments only if the previous close shows demonstrated quality and all fresh trial orders shipped. Insufficient proof or missed shipments narrow the next offer. Changes use the existing strategy lock, charge and disruption rules. This choice and the W18B focus_segment are pilot engine inputs. Standard classroom screens do not yet offer those selections.

Opening requests use only closed records and the current configuration. Extra stock is a target. The simulation takes the largest overlapping request including the W18B niche buffer, and uses prior cash and unit material cost as a planning limit. Backlog, ordinary safety stock and opening finished goods remain in the existing calculation. Production is subject to plant and material constraints. The new target can lead to purchases, overtime changes, slower inventory turns, carrying expense or unsold stock. It never creates units directly.

The current forecast stays frozen. For instance, if the ordinary next forecast is 100 units, the same quarter last year had 200 and approved coverage is 25%, the next commitment is 125. A shift in demand can make that adjustment harmful. This seasonal rule is a teaching assumption. The simulation does not train a separate vendor forecasting model.

## W22 · Complementary assets

For each application, the participating staff share is the lower of unit adoption and licensed coverage, multiplied by effective training reach. Retraining uses the existing overlapping-audience rule. The task is limited by the smallest of that staff share, configured capability including tier and applicable add-ons, redesigned process share and delegated authority. The handoff is limited by the lower share across the source application and inventory owner.

Sponsorship, incentives, project teams and power users continue through the existing trust, change and adoption logic. Business-unit preferences affect adoption through existing capability fit. No additional score multiplier or duplicate training charge is applied. A missing objective or blocked handoff stops the associated joint task. The underlying firm can still take orders and ship stock.

## Student evidence and verification

The pilot dashboard exposes **View score evidence → Strategy and application fit → Sales and production planning**. It shows the selected objectives, source systems, coverage, constraints, stock target, planned and actual production, and next forecast where applicable. The forecast detail shows the seasonal reference and adjusted weight. Closed records retain order IDs, task limits and requested quantities. The closing audit recomputes the operating plan, production target and forecast. It rejects altered evidence.

The integration tests exercise six firms through ten rounds, including an unchanged legacy firm, both rollout choices, order-level cases, saved-state replay, a connector failure, delayed data, withdrawal of an objective after purchase, missing training, redesign or authority and a tampered reserve. The browser test opts in only inside its disposable database. From backend with PYTHONPATH set to the current directory, use the following commands.

```sh
pytest -q tests/test_joint_planning.py tests/test_measured_pilot.py tests/test_people_measures.py tests/test_training_audience.py tests/test_v7_training_review.py
WORKSPACE_DIST=/path/to/frontend/build WORKSPACE_PLANNING=1 pytest -q tests/test_workspace_journey.py
```

These are functional checks. The effects on strategic separation and competitive balance remain unmeasured. Keep the original six-firm, matched-schedule comparison and predeclared criteria for a subsequent calibration review.
