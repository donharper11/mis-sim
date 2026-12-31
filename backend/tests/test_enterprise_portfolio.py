import asyncio
import os

import pytest

from app.transformation import portfolio as pf, operations as ops
from app.transformation.competition import new_section, DecisionError
from test_ap_migration import step, reload
from app.simulation.content import load_runtime_pack
from pathlib import Path

from test_workforce_pilot import _section, ap
from test_operations_pilot import buy


@pytest.fixture(scope="module")
def content():
    return load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation


@pytest.fixture(scope="module")
def expanded(content):
    return ops.configure(content, ops.CONTROL_PROFILE, enterprise=True)


def test_scope(content, expanded):
    assert len(content["options"]) == 42
    assert len(ops.configure(content, ops.CONTROL_PROFILE)["options"]) == 8
    assert len(expanded["options"]) == 32
    assert expanded["options"].keys() == pf.MODULES.keys() == pf.PRODUCTS.keys()
    assert (
        sum(x["asset_class"] == "application" for x in expanded["options"].values())
        == 17
    )
    for rule in expanded["unlocks"].values():
        assert all(
            group and set(group) <= pf.MODULES.keys() for group in rule["requires"]
        )
    with pytest.raises(DecisionError):
        ops.check_purchase(expanded["competition"], "hybrid_mes", {})


@pytest.mark.parametrize("product", pf.MODULES)
def test_each_product(expanded, product):
    block = expanded["competition"]
    rule = block["options"][product]
    objectives = (rule.get("objective_gate") or {}).get("any_of", [])
    s = new_section(
        block,
        [dict(key="A", name="A", strategy="cost_leadership", objectives=objectives)],
    )
    needs = {
        "bi_olap": ["kingdee", "warehouse", "integration"],
        "ml_forecast": ["kingdee", "warehouse", "integration"],
        "ai_vision": ["siemens_mes"],
        "ai_invoice": ["kingdee"],
        "integration": ["kingdee"],
        "custom_erp": ["cloud"],
        **dict.fromkeys(pf.DATABASES, ["cloud"]),
    }
    if rule["requires_live"]:
        with pytest.raises(DecisionError):
            step(s, [dict(buy=product)])
    for key in needs.get(product, []):
        step(s, [dict(buy=key)])
    if product in ("integration", "ai_invoice"):
        step(s)
        step(s, [dict(ap_parallel="kingdee")])
        step(s, [dict(ap_transfer="kingdee")])
    if rule["max_error"]:
        step(s, [dict(cleanse=entity) for entity in rule["max_error"]])
        while (
            any(s.teams[0].err[k] > v for k, v in rule["max_error"].items())
            and s.round_no < 8
        ):
            step(s)
    record = step(s, [dict(buy=product)])
    assert product not in {m["key"] for m in pf.project(record, s.teams[0], block)}
    s = reload(s)
    while s.round_no < s.teams[0].options[product].go_live:
        record = step(s)
    if product in pf.ERP:
        record = step(s, [dict(ap_parallel=product)])
        record = step(s, [dict(ap_transfer=product)])
        s = reload(s)
        assert s.teams[0].register["owner"] == product
    modules = {m["key"]: m for m in pf.project(record, s.teams[0], block)}
    assert modules[product]["tables"]
    assert any(v > 0 for v in modules[product]["effective"].values())
    assert s.round_no <= 10


def rollout(key, target, action="activate"):
    from app.transformation.implementation import BOOKS

    return dict(
        key="implement_" + key + "_" + target,
        op="model_implementation",
        module=key,
        choice=action,
        target=target,
        mapping={k: k for k in BOOKS[key].mapped} if action == "test" else {},
    )


def test_enterprise_api(tmp_path, monkeypatch):
    async def exercise():
        async with _section(
            tmp_path, monkeypatch, control=True, historical=True, enterprise=True
        ) as (
            client,
            svc,
            iid,
            headers,
            owner,
        ):
            a, b = headers
            url = f"/api/instances/{iid}/transformation"

            async def get(team, path=""):
                response = await client.get(url + path, headers=headers[team])
                assert response.status_code == 200
                return response.json()

            view = await get(a)
            assert len(view["options"]) == 32
            sql = next(row for row in view["options"] if row["key"] == "mysql")
            assert (
                sql["vendor"] == "Oracle"
                and sql["status"] == "locked"
                and sql["requires_live"]
            )
            assert view["competition"]["payables"]["portfolio"] == []
            decisions = {
                1: [buy("sap", addons={"automation": 100})],
                2: [buy("cloud")],
                3: [ap("staff", "support"), ap("parallel", "sap"), buy("integration")],
                4: [
                    ap("staff", "support"),
                    ap("transfer", "sap"),
                    rollout("service", "integration"),
                ],
                5: [buy("mysql"), buy("salesforce")],
                6: [
                    buy("workday"),
                    dict(rollout("service", "mysql"), host="cloud"),
                    rollout("orders", "salesforce", "test"),
                ],
                7: [rollout("orders", "salesforce", "deploy")],
                8: [rollout("employees", "workday", "test")],
                9: [rollout("employees", "workday", "deploy")],
            }
            for t in range(1, 10):
                for team, auth in headers.items():
                    response = await client.patch(
                        url,
                        headers=auth,
                        json=dict(
                            expected_revision=0,
                            commands=decisions.get(t, []) if team == a else [],
                        ),
                    )
                    assert response.status_code == 200, response.text[:350]
                    svc.lock(iid, team, t, response.json()["revision"])
                for team in headers:
                    svc.advance(iid, team, t, 1)
                if os.getenv("WORKSPACE_FIXTURES") and t in (5, 6, 9):
                    import json

                    data = dict(
                        view=await get(a),
                        opening=await get(a, "/company-history"),
                        scopes={},
                    )
                    if t == 9:
                        for k in (
                            "product:salesforce",
                            "product:mysql",
                            "product:integration",
                            "product:cloud",
                            "product:workday",
                            "book:orders",
                            "archive:orders",
                            "book:employees",
                            "book:receivables",
                            "book:inventory",
                        ):
                            data["scopes"][k] = await get(
                                a, "/company-history?scope=" + k
                            )
                    (
                        Path(os.environ["WORKSPACE_FIXTURES"]) / f"imp{t}.json"
                    ).write_text(json.dumps(data))
            assert not (await get(a))["competition"]["score_evidence"].get(
                "unavailable"
            )
            student = (await get(a))["competition"]["payables"]
            assert student["register"]["owner"] == "sap"
            assert student["implementations"]["hosting"]["workloads"] == {"mysql": "cloud"}
            assert {m["key"] for m in student["portfolio"]} == {
                "cloud",
                "integration",
                "mysql",
                "workday",
                "salesforce",
                "sap",
            }
            assert (await get(b))["competition"]["payables"]["portfolio"] == []
            assert (
                student["implementations"]["books"]["orders"]["owner"] == "salesforce"
            )
            assert (
                student["implementations"]["books"]["employees"]["owner"] == "workday"
            )
            scoped = url + "/company-history"
            for team, end in ((b, 9), (a, 6)):
                assert (
                    await client.get(
                        scoped,
                        headers=headers[team],
                        params=dict(scope="product:salesforce", through_round=end),
                    )
                ).status_code == 403
            crm = await get(a, "/company-history?scope=product:salesforce")
            assert {t["key"] for t in crm["tables"]} == {*pf.CRM.tables, "customer_value"}
            activity = next(t for t in crm["tables"] if t["key"] == "customer_value")
            assert activity["row_count"] > 0 and "clv_cents" in activity["columns"]
            assert all(1 <= r["period"] <= crm["through_round"] for r in activity["rows"])
            params = dict(scope="product:salesforce", snapshot_id=crm["snapshot_id"])
            assert (
                await client.get(
                    scoped + "/export",
                    headers=headers[a],
                    params=dict(params, table="payroll"),
                )
            ).status_code == 422
            assert (
                await client.get(scoped + "/export", headers=headers[a], params=params)
            ).status_code == 200
            archive = await get(a, "/company-history?scope=archive:orders")
            assert archive["through_round"] == 6 and archive["owner"] == "legacy"
            staff = await get(a, "/company-history?scope=book:employees")
            assert (
                staff["owner"] == "workday"
                and "Worker ID" in staff["tables"][0]["columns"]
            )
            tables = {t["key"] for t in (await get(a, "/company-history"))["tables"]}
            for module in pf.MODULES.values():
                assert set(module.tables) <= tables

    asyncio.run(exercise())


def test_enterprise_planning_uses_real_prior_orders(expanded):
    from app.transformation.measured import next_plan

    signal = {"data_store": 0.75}
    assert next_plan(1000, 2000, signal, 1) == next_plan(1000, 2000, {}, 1)
    assert next_plan(1000, 2000, signal, 1, enterprise=True)["forecast_milli"] > 1450
    s = new_section(
        expanded["competition"], [dict(key="A", name="A", strategy="cost_leadership")]
    )
    step(s, [dict(buy="salesforce")])
    r = step(s)
    assert r["capabilities"]["sales_pipeline"] > 0
    forecast = round(r["ops"]["forecast"] * 1000)
    orders = r["payables"]["sales"]["ordered_milli"]
    assert r["outlook"] != next_plan(forecast, orders, r["capabilities"], 2)
    assert r["outlook"] == next_plan(
        forecast, orders, r["capabilities"], 2, enterprise=True
    )
    assert step(reload(s))["ops"]["forecast"] == r["outlook"]["forecast_milli"] / 1000


@pytest.mark.parametrize("version", [0, 1])
def test_group_portfolios_replay(expanded, content, version):
    from test_module_implementation import plan

    if version:
        expanded = ops.configure(
            content, ops.CONTROL_PROFILE, enterprise=True, implementation=1
        )
    from app.transformation import company_history, handover, score_evidence
    from app.transformation.competition import run_round, section_from_state

    paths = (
        ("salesforce", "power_bi"),
        ("scm_suite", "siemens_mes"),
        ("workday", "knowledge"),
        ("cloud", "sql_server"),
        ("netsuite", "integration"),
        ("hubspot", "tableau"),
    )
    specs = [
        dict(key=str(i), name=f"Firm {i}", strategy="cost_leadership", objectives=[])
        for i in range(1, 7)
    ]
    initial, records = handover.generate(expanded, specs)
    s = section_from_state(
        dict(expanded["competition"], legacy_year=True), initial, records
    )
    for quarter in range(1, 11):
        choices = {}
        if quarter in (1, 4):
            choices = {
                str(i): [dict(buy=path[0 if quarter == 1 else 1])]
                for i, path in enumerate(paths, 1)
            }
        if quarter == 3:
            choices["5"] = [dict(ap_parallel="netsuite")]
        if quarter == 4:
            choices["5"].append(dict(ap_transfer="netsuite"))
        if version:
            for i, (module, path) in enumerate(
                zip(("orders", "inventory", "employees", None, None, "orders"), paths),
                1,
            ):
                if module and quarter in (5, 6):
                    choices.setdefault(str(i), []).append(
                        plan(module, path[0], "test" if quarter == 5 else "deploy")
                    )
                if quarter == 9:
                    choices.setdefault(str(i), []).append(plan("service", path[1]))
        run_round(s, choices)
        s = reload(s)
    for team, path in zip(s.teams, paths, strict=True):
        modules = pf.project(team.records[-1], team, s.pack)
        assert {m["key"] for m in modules} == set(path)
        company_history.project(team.records, team.key)
        history = [(r["round"], r) for r in team.records]
        assert score_evidence.audit(s, team, history)["round_no"] == 10
