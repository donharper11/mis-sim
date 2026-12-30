"""V8 from instructor start to score evidence, workload exports and course grades."""

import asyncio
import csv
import io
import json
from copy import deepcopy

import pytest

from app.transformation import operations, score_evidence
from app.transformation.competition import (
    run_round,
    section_from_state,
    section_to_state,
    new_section,
    DecisionError,
)
from app.simulation.content import load_runtime_pack
from test_workforce_pilot import _section
from test_operations_pilot import buy, PACK


@pytest.mark.parametrize("control,limited", [(False, False), (True, False), (True, True)])
def test_measured_course(tmp_path, monkeypatch, control, limited):
    async def exercise():
        async with _section(tmp_path, monkeypatch, measured=True, control=control, limited=limited) as (
            client,
            svc,
            iid,
            headers,
            owner,
        ):
            a, b = headers
            url = f"/api/instances/{iid}/transformation"
            grades = f"/api/instructor/instances/{iid}/grades"
            history = {a: [], b: []}
            opening = (await client.get(url + "/company-history", headers=headers[a])).json()
            assert opening["opening"] and opening["through_round"] == 0
            tables = {t["key"]: t["rows"] for t in opening["tables"]}
            before = (await client.get(url, headers=headers[a])).json()
            baseline = before["competition"]["baseline"]
            income = {r["line"]: r["amount_cents"] for r in tables["benchmark_income_statement"]}
            assert income["Revenue"] == round(baseline["revenue"] * 100_000_000)
            assert len(tables["benchmark_kpis"]) == len(baseline["kpi_indices"])
            for t in range(1, 4):
                for team, auth in headers.items():
                    commands = []
                    if t == 1:
                        commands = [dict(buy("cloud"), train=0.2)]
                    elif t == 2 and team == a:
                        commands = [
                            dict(
                                key="training_cloud",
                                op="model_training",
                                target="cloud",
                                train=1.0,
                            )
                        ]
                    elif t == 3:
                        commands = [
                            dict(
                                key="guide_access",
                                op="model_guide_access",
                                choice="offline",
                            )
                        ]
                    resp = await client.patch(
                        url,
                        headers=auth,
                        json=dict(expected_revision=0, commands=commands),
                    )
                    assert resp.status_code == 200, resp.text[:500]
                    svc.lock(iid, team, t, resp.json()["revision"])
                for team in headers:
                    record = svc.advance(iid, team, t, 1)["transformation"]["record"]
                    if t == 2:
                        assert record["kpis"]["trained"] == pytest.approx(
                            (16 if team == a else 3.2) / 273
                        )
                    history[team].append(record)
                for team, auth in headers.items():
                    payload = (await client.get(url, headers=auth)).json()
                    view = payload["competition"]
                    if control:
                        base = 60 if limited else 2000
                        assert view["payables"]["support_base"] == base
                        assert view["payables"]["periods"][-1]["it_support"]["available"] == base
                        assert any("400 IT support hours" in r["cost_text"] for r in payload["hires"])
                    baseline = next(
                        x
                        for x in payload["baseline"]["kpis"]
                        if x["key"] == "K15_ap_match"
                    )
                    if control:
                        assert baseline["name"] == "Invoice processing and controls"
                        assert (
                            payload["baseline"]["scorecard"]["index"]
                            == view["baseline"]["firm_score"]
                        )
                        assert (baseline["value"], baseline["best"]) == (
                            f"{view['baseline']['kpis']['ap_match']:.1%}",
                            "100.0%",
                        )
                        assert any(
                            x["name"] == baseline["name"]
                            for x in payload["history"][-1]["measures"]
                        )
                    else:
                        assert baseline["best"] == "97.0%"
                    report = view["score_evidence"]
                    assert report["profile"] == (
                        operations.CONTROL_PROFILE
                        if control
                        else operations.MEASURED_PROFILE
                    )
                    assert report["firm_score"] == pytest.approx(
                        history[team][-1]["firm_score"]
                    )
                    assert len([r for r in report["rows"] if r.get("details")]) == 6
                    if control:
                        ap = next(r for r in report["rows"] if r["key"] == "ap_match")
                        report_ap = history[team][-1]["payables"]
                        assert ap["value"] == report_ap["controls"]["score"]
                        assert len(ap["details"]) >= 1 + len(report_ap["rows"])
                        assert (ap["low"], ap["high"]) == (0, 1)
                    evidence = next(r for r in report["rows"] if r["key"] == "on_time")
                    assert all(
                        x["Order"].startswith(f"SO-{team}-")
                        for x in evidence["details"]
                    )
                    snap = await client.get(url + "/company-history", headers=auth)
                    assert (
                        snap.json()["schema_version"] == (6 if control else 5)
                        and snap.json()["through_round"] == t
                    )
                    if control:
                        tables = {x["key"]: x["rows"] for x in snap.json()["tables"]}
                        assert tables["ap_controls"][-1] == dict(
                            period=t, **report_ap["controls"]
                        )
                        latest = tables["round_results"][-1]
                        assert latest["ap_match"] == report_ap["rate"]
                        assert latest["ap_index"] == ap["value"]
            for mode in ("final", "average"):
                if mode == "average":
                    resp = await client.put(
                        grades + "/config",
                        headers=owner,
                        json=dict(
                            rounds_mode=mode,
                            weight_financial=0.25,
                            weight_customer=0.25,
                            weight_learning_growth=0.25,
                            weight_internal_process=0.25,
                        ),
                    )
                    assert resp.status_code == 200, resp.text
                export = await client.get(grades + "/export", headers=owner)
                assert export.status_code == 200, export.text
                rows = list(csv.DictReader(io.StringIO(export.text)))
                assert len(rows) == 2
                for team, name in ((a, "Team A"), (b, "Team B")):
                    row = next(x for x in rows if x["team_name"] == name)
                    group = row["comparison_group"]
                    assert ("limited support" if limited else "standard support") in group
                    assert ("v9" if control else "v8") in group
                    assert f"{mode} | 3 rounds" in group
                    scores = [x["firm_score"] for x in history[team]]
                    expected = (
                        scores[-1] if mode == "final" else sum(scores) / len(scores)
                    )
                    assert float(row["final_grade"]) == pytest.approx(
                        expected, abs=1e-6
                    )
                    assert float(row["final_realised_value"]) == pytest.approx(
                        scores[-1], abs=1e-6
                    )

    asyncio.run(exercise())


def test_forecast_and_profile_replay():
    content = load_runtime_pack(PACK).transformation
    v7 = operations.configure(content, operations.PEOPLE_PROFILE)["competition"]
    pack = operations.configure(content, operations.MEASURED_PROFILE)["competition"]
    s = new_section(pack, [dict(key="1", name="A", strategy="cost_leadership")])
    first = run_round(s, {"1": [dict(buy="knowledge", licences=0.25)]})["1"]
    assert first["kpis"]["trained"] == 0
    state = json.loads(json.dumps(section_to_state(s)))
    with pytest.raises(DecisionError):
        section_from_state(v7, state)
    restored = section_from_state(pack, state, {"1": [json.loads(json.dumps(first))]})
    second = run_round(restored, {})["1"]
    assert second["kpis"]["trained"] == 0.25
    assert second == run_round(s, {})["1"]
    assert second["ops"]["forecast"] == first["outlook"]["forecast_milli"] / 1000
    due = second["payables"]["sales"]["ordered_milli"]
    forecast = first["outlook"]["forecast_milli"]
    assert second["kpis"]["forecast_accuracy"] == min(due, forecast) / max(
        due, forecast
    )
    assert v7["kpis"]["inventory_accuracy"]["low"] == 0.7
    with pytest.raises(DecisionError):
        run_round(section_from_state(pack, state), {})
    broken = deepcopy(s)
    broken.teams[0].records[0]["outlook"]["forecast_milli"] += 1
    with pytest.raises(DecisionError):
        run_round(broken, {})
    assert broken.round_no == 2
    for key in (
        "forecast_accuracy",
        "on_time",
        "inventory_accuracy",
        "trained",
        "change_health",
    ):
        altered = deepcopy(second)
        altered["kpi_contributions"][key] = {"extra": 0.05}
        with pytest.raises(ValueError):
            score_evidence.audit(s, s.teams[0], [(1, first), (2, altered)])


def test_orders_are_unknown_at_forecast_time_and_no_proxy_grade_is_added():
    content = load_runtime_pack(PACK).transformation
    pack = operations.configure(content, operations.MEASURED_PROFILE)["competition"]
    s = new_section(pack, [dict(key="1", name="A", strategy="cost_leadership")])
    run_round(s, {"1": [dict(buy="knowledge")]})
    frozen = s.teams[0].records[0]["outlook"]["forecast_milli"]
    control = run_round(deepcopy(s), {})["1"]
    effects = {
        "1": {
            "kpi_deltas": dict(
                forecast_accuracy=0.10,
                trained=0.10,
                inventory_accuracy=0.20,
                on_time=0.1,
                change_health=0.12,
            )
        }
    }
    changed = run_round(s, {}, effects)["1"]
    assert control["firm_score"] == changed["firm_score"]
    assert changed["ops"]["forecast"] == frozen / 1000
    assert changed["outlook"]["recent_weight"] > 0.45
    assert changed["outlook"]["forecast_milli"] == round(
        frozen
        + (changed["payables"]["sales"]["ordered_milli"] - frozen)
        * changed["outlook"]["recent_weight"]
    )


@pytest.mark.parametrize("control", [False, True])
def test_terminal_view_uses_last_commit_and_no_next_round(
    tmp_path, monkeypatch, control
):
    async def exercise():
        async with _section(tmp_path, monkeypatch, measured=True, control=control) as (
            client,
            svc,
            iid,
            headers,
            owner,
        ):
            a, _ = headers
            url = f"/api/instances/{iid}/transformation"
            for t in range(1, 11):
                for team, auth in headers.items():
                    if t == 10:
                        resp = await client.patch(
                            url,
                            headers=auth,
                            json=dict(
                                expected_revision=0,
                                commands=[
                                    dict(
                                        key="stock_count",
                                        op="model_stock_count",
                                        choice="count",
                                    )
                                ],
                            ),
                        )
                        assert resp.status_code == 200, resp.text[:500]
                    svc.lock(iid, team, t, int(t == 10))
                for team in headers:
                    result = svc.advance(iid, team, t, int(t == 10))
                    if t == 10 and team == a:
                        record = result["transformation"]["record"]

            payload = (await client.get(url, headers=headers[a])).json()
            view = payload["competition"]
            assert payload["locked"] and not payload["decisions"]
            assert payload["round"] == view["round"] == 10
            assert view["closed_rounds"] == list(range(1, 11))
            assert view["history"][-1]["round"] == view["latest"]["round"] == 10
            assert view["latest"]["balance_sheet"] == record["balance_sheet"]
            assert view["score_evidence"]["round_no"] == 10
            assert view["score_evidence"]["firm_score"] == record["firm_score"]
            assert "Next quarter forecast" not in json.dumps(view["score_evidence"])
            ap = view["payables"]
            assert len(ap["periods"]) == 10
            assert ap["periods"][-1]["stock"]["counted"]
            assert not ap["register"]["stock"]["planned"]
            assert ap["register"]["balance"] == record["payables"]["credit"]["closing"]
            budget = payload["budget"]
            assert (
                budget["available"]
                == budget["after_decisions"]
                == round(record["budget_left"] * 1_000_000)
            )
            snapshot = (
                await client.get(url + "/company-history", headers=headers[a])
            ).json()
            assert snapshot["through_round"] == 10
            results = next(t for t in snapshot["tables"] if t["key"] == "round_results")
            assert results["rows"][-1]["firm_score"] == record["firm_score"]
            grades = await client.get(
                f"/api/instructor/instances/{iid}/grades/export", headers=owner
            )
            row = next(
                x
                for x in csv.DictReader(io.StringIO(grades.text))
                if x["team_name"] == "Team A"
            )
            assert float(row["final_realised_value"]) == pytest.approx(
                record["firm_score"], abs=1e-6
            )

    asyncio.run(exercise())
