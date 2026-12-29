"""End-to-end disposable invoice pilot and isolated contract tests."""

import asyncio
from pathlib import Path
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete

import test_round_control_api as rc
from app.config import settings
from app.models.base import Base
from app.models.platform import SimulationInstance, Team
from app.services.instructor_start import RUNTIME_TABLES
from app.simulation.content import load_runtime_pack
from app.simulation.service import SimulationService
from app.round.db import make_engine
from app.transformation import operations as ops
from app.transformation.competition import (
    new_section,
    run_round,
    section_to_state,
    section_from_state,
)
from app.transformation.model import DecisionError
from app.transformation.enterprise_data import validate_snapshot

PACK = Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"


def buy(key, **values):
    return dict(
        key="buy_" + key,
        op="model_buy",
        option=key,
        rollout="role",
        cutover="phased",
        train=1.0,
        licences=1.0,
        **values,
    )


def test_start_plan_advance_reload(tmp_path, monkeypatch):
    monkeypatch.setattr(rc, "PACK", PACK)

    async def run():
        engine, factory, data = await rc._fixture(tmp_path)
        async with engine.begin() as conn:
            await conn.run_sync(
                Base.metadata.create_all, tables=[x.__table__ for x in RUNTIME_TABLES]
            )
        iid = data["instance"].instance_id
        tid = data["team_a"].id
        async with factory() as session:
            instance = await session.get(SimulationInstance, iid)
            instance.status = "setup"
            instance.current_round = 0
            await session.execute(delete(Team).where(Team.id == data["team_b"].id))
            await session.commit()
        app = rc._app(factory)
        db_url = f"sqlite:///{data['db_path']}"
        sync = make_engine(db_url)
        owner = rc._headers(data["owner"])
        student = rc._headers(data["student"])
        start = f"/api/instructor/instances/{iid}/start"
        url = f"/api/instances/{iid}/transformation"
        try:
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                readiness = (
                    await client.get(start + "-readiness", headers=owner)
                ).json()
                assert (
                    readiness.get("ready") and readiness["invoice_pilot_available"]
                ), readiness
                body = dict(
                    invoice_pilot=True,
                    confirm_instance_id=iid,
                    expected_pack_digest=readiness["pack_digest"],
                    team_strategies=[dict(team_id=tid, strategy_key="cost_leadership")],
                )
                resp = await client.post(start, headers=owner, json=body)
                assert resp.status_code == 200, resp.text
                service = SimulationService(sync, data["runtime"])

                async def get():
                    resp = await client.get(url, headers=student)
                    assert resp.status_code == 200, resp.text
                    assert resp.json()["budget"]["problem"] is None
                    return resp.json()

                async def save(cmd, revision=0):
                    with patch.object(settings, "DATABASE_URL", db_url):
                        return await client.patch(
                            url,
                            headers=student,
                            json=dict(
                                expected_revision=revision,
                                commands=cmd if isinstance(cmd, list) else [cmd],
                            ),
                        )

                view = await get()
                assert {x["key"] for x in view["options"]} == ops.PRODUCTS.keys()
                assert (
                    len(view["competition"]["payables"]["dictionary"]["records"]) == 8
                )
                assert {m["code"] for m in view["lab"]["modules"]} == {"LB-01", "LB-04"}
                for cmd in (
                    dict(key="ap_route", op="model_ap_route", choice="invalid"),
                    buy("workday"),
                    buy("cloud", addons={"automation": 100}),
                    buy("ai_invoice"),
                    buy("custom_erp"),
                ):
                    assert (await save(cmd)).status_code == 422
                assert (await get())["revision"] == 0
                for t in range(1, 8):
                    transfer = dict(
                        key="ap_transfer", op="model_ap_transfer", choice="kingdee"
                    )
                    if t in (2, 3):
                        preview = (await get())["competition"]["payables"]["register"]
                        target = preview["targets"][0]
                        assert target["ready"] == (t == 3)
                        assert "blocked" in target["trials"][0]
                        assert target["trials"][1]["balance"] == preview["balance"] > 0
                        if t == 2:
                            assert (await save(transfer)).status_code == 422
                    if t == 3:
                        assert (
                            await save(dict(transfer, target="cloud"))
                        ).status_code == 422
                    cmd = {
                        1: buy("kingdee", addons={"automation": 100}),
                        3: [
                            buy("ai_invoice"),
                            transfer,
                        ],
                        4: buy("integration"),
                        6: dict(key="ap_route", op="model_ap_route", choice="manual"),
                        7: dict(key="ap_route", op="model_ap_route", choice="auto"),
                    }.get(t)
                    if cmd:
                        saved = await save(cmd)
                        assert saved.status_code == 200, saved.text
                        assert saved.json()["budget"]["problem"] is None
                    view = await get()
                    if t == 3:
                        assert (
                            view["competition"]["payables"]["register"]["planned"]
                            == "kingdee"
                        )
                        assert (await save([])).status_code == 409
                    if t in (6, 7):
                        state = view["competition"]["payables"]["register"]["delivery"]
                        assert state["route"] == cmd["choice"]
                    lock = service.lock(iid, tid, t, view["revision"])
                    if t == 3:
                        assert (await save([], lock.locked_revision)).status_code == 409
                    result = service.advance(iid, tid, t, lock.locked_revision)
                    report = result["transformation"]["record"]["payables"]
                    delivery = report["delivery"]
                    if t == 5:
                        pending = {m["ref"] for m in delivery["pending"]}
                        assert pending and delivery["route"] == "integration"
                    if t == 6:
                        assert delivery["route"] == "file"
                        assert pending == {m["ref"] for m in delivery["recovered"]}
                    if t == 7:
                        assert delivery["route"] == "integration"
                    if t < 3:
                        assert not report["sources"]
                    if t == 3:
                        assert report["sources"] == {"ap_three_way_match": "kingdee"}
                assert report["sources"]["ai_invoice_matching"] == "ai_invoice"
                assert len((await get())["competition"]["payables"]["periods"]) == 7
        finally:
            sync.dispose()
            await engine.dispose()

    asyncio.run(run())


@pytest.fixture(scope="module")
def content():
    return load_runtime_pack(PACK).transformation


def test_matrix(content):
    from app.transformation.runtime import _known, model_decisions

    profile = ops.configure(content, ops.PROFILE)
    assert len(content["options"]) == 42 and len(profile["options"]) == 6
    assert ops.configure(content, None) is content
    with pytest.raises(DecisionError):
        ops.configure(content, "unknown")
    for key in content["options"]:
        for addon in content["competition"]["addons"]:
            for level in (0, 1, 25, 26, 50, 51, 100):
                for tier in content["competition"]["tiers"]:
                    chosen = {addon: level} if level else {}
                    plan = model_decisions([buy(key, tier=tier, addons=chosen)])
                    if key in ops.PRODUCTS and (
                        not level or addon in ops.PRODUCTS[key].addons
                    ):
                        _known(profile, plan)
                    else:
                        with pytest.raises(DecisionError):
                            _known(profile, plan)
    assert profile["competition"]["addons"]["automation"]["caps"] == {
        "ap_three_way_match": 0.04
    }


@pytest.mark.parametrize("host", ["onprem", "cloud"])
def test_placement_gate_and_live_sources(content, host):
    from app.transformation.competition_runtime import run_section_competition
    from app.transformation.runtime import model_decisions
    from types import SimpleNamespace

    profile = ops.configure(content, ops.PROFILE)
    history = []
    for t in range(1, 11):
        item = {
            1: (host, {"security": 100}),
            3: ("custom_erp", {"automation": 100}),
            7: ("integration", {"integration": 100}),
            8: ("ai_invoice", {}),
        }.get(t)
        ds = model_decisions([buy(item[0], addons=item[1])]) if item else []
        if t == 7:
            ds.append({"ap_transfer": "custom_erp"})
        state, results = run_section_competition(
            profile,
            [1, 2],
            {1: ds},
            {1: "cost_leadership", 2: "cost_leadership"},
            history[-1] if history else None,
            history,
            t,
        )
        history.append(SimpleNamespace(round=t, state=state, results=results))
        assert state["competition"][ops.SETTING] == ops.PROFILE
        assert not results["2"]["record"]["payables"]["sources"]
        sources = results["1"]["record"]["payables"]["sources"]
        expected = {}
        if t >= 7:
            expected["ap_three_way_match"] = "custom_erp"
        if t >= 8:
            expected["data_integration"] = "integration"
        if t >= 9:
            expected["ai_invoice_matching"] = "ai_invoice"
        assert sources == expected
        assert results["1"]["record"]["balance_sheet"]["balanced"]
    with pytest.raises(DecisionError):
        section_from_state(content["competition"], state["competition"])


def test_engine_refusal_bonus_and_atomicity(content):
    b = ops.configure(content, ops.PROFILE)["competition"]
    s = new_section(
        b, [dict(key="1", name="Test", strategy="cost_leadership", objectives=[])]
    )
    before = section_to_state(s)
    for decision in (
        dict(buy="workday"),
        dict(buy="cloud", addons={"automation": 1}),
        dict(buy="kingdee", addons={"analytics": 100}),
        dict(buy="ai_invoice"),
        dict(buy="custom_erp"),
    ):
        with pytest.raises(DecisionError):
            run_round(s, {"1": [decision]})
        assert before == section_to_state(s)
    bonus = dict.fromkeys(ops.AP_ROLES, 1.0)
    r = run_round(
        s,
        {},
        external_effects={
            "1": {"capability_offer_bonus": bonus, "derived_caps": bonus}
        },
    )["1"]
    assert not ops.AP_ROLES.keys() & r["capabilities"].keys()
    assert not r["payables"]["sources"]


def test_dictionary_reconciliation():
    rows = {
        "supplier": [
            dict(id="001", name="Baylin", currency="USD", terms="NET30", active=True)
        ],
        "item": [dict(id="cell", description="Cell", unit="each", units_per_pack=10)],
        "order_line": [
            dict(
                id="L1",
                order_id="P1",
                supplier="001",
                item="cell",
                issued="2026-01-01",
                quantity=1000000,
                unit_price=2000,
                currency="USD",
            )
        ],
        "receipt": [
            dict(
                id="R1",
                order_line="L1",
                received="2026-01-03",
                accepted=980000,
                unit="each",
            )
        ],
        "invoice": [
            dict(
                id="INV1",
                reference="0007",
                supplier="001",
                order_line="L1",
                billed=980000,
                unit_price=2000,
                net=1960000,
                tax=0,
                gross=1960000,
                currency="USD",
                due="2026-02-01",
                status="open",
            )
        ],
        "payment": [
            dict(
                id="A1",
                payment_id="P1",
                invoice="INV1",
                amount=500000,
                currency="USD",
                paid="2026-01-06",
                posting="J1",
            )
        ],
        "copy": [
            dict(
                id="C1",
                record_type="supplier",
                business_id="001",
                system="erp",
                local_id="V001",
                owner=True,
                version=1,
                captured="2026-01-01",
                effective="2026-01-01",
                source="Opening",
                quality="checked",
            )
        ],
    }
    validate_snapshot(rows)
    for kind, delta in [
        ("supplier", dict(id=1)),
        ("order_line", dict(item="missing")),
        ("invoice", dict(net=1)),
        ("receipt", dict(unit="pack")),
        ("receipt", dict(accepted=1001000)),
        ("payment", dict(amount=1960001)),
        ("payment", dict(currency="EUR")),
    ]:
        with pytest.raises(ValueError):
            validate_snapshot(rows | {kind: [rows[kind][0] | delta]})
    for kind in ("invoice", "payment", "copy"):
        with pytest.raises(ValueError):
            validate_snapshot(
                rows | {kind: rows[kind] + [rows[kind][0] | {"id": "new"}]}
            )
    for delta in (dict(owner=False), dict(system="cloud"), dict(business_id="002")):
        with pytest.raises(ValueError):
            validate_snapshot(rows | {"copy": [rows["copy"][0] | delta]})
    with pytest.raises(ValueError):
        validate_snapshot(
            rows
            | {
                "payment": rows["payment"]
                + [rows["payment"][0] | dict(id="retry", posting="new")]
            }
        )
    rows["payment"].append(
        dict(rows["payment"][0], id="A2", payment_id="P2", amount=1460000, posting="J2")
    )
    validate_snapshot(rows)
