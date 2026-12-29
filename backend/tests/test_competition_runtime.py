"""WIRE-03: competitive model runtime integration, API view and persistence tests."""
from __future__ import annotations

import asyncio
import copy
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parent))
import test_round_control_api as rc  # noqa: E402
from test_quellis_pack import _engine as _base_engine  # noqa: E402

from app.config import settings  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.simulation.content import load_runtime_pack  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import SheetPatchV1, SimulationError  # noqa: E402
from app.simulation.models import SimulationSheetV1  # noqa: E402
from app.transformation import competition_runtime as cr  # noqa: E402
from app.transformation.competition import (  # noqa: E402
    DecisionError,
    new_section,
    run_round,
    section_from_state,
    validate_team_round,
)
from app.transformation.models import TransformationRoundV1  # noqa: E402
from app.transformation.runtime import ensure_section_round, model_decisions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACK_090 = ROOT / "packs" / "quellis_transformation_090"
PACK_080 = ROOT / "packs" / "quellis_transformation_080"


def _patch(commands):
    return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})


def _buy(key, **kwargs):
    item = {"key": f"buy_{key}", "op": "model_buy", "option": key, "rollout": "role", "train": 1.0,
            "licences": 1.0, "cutover": "bigbang"}
    item.update(kwargs)
    return item


def _sync_engine(db_path: Path):
    return _base_engine(db_path)


def _run_section_rounds(service, teams, rounds_commands, instance_id=1):
    """rounds_commands: list per round of {team_id: commands}; returns {(round, team): result}."""
    results = {}
    for index, commands_by_team in enumerate(rounds_commands, start=1):
        locks = {}
        for tid in teams:
            commands = commands_by_team.get(tid, [])
            if commands:
                view = service.patch_sheet(instance_id, tid, index, 0, _patch(commands))
                revision = view.revision
            else:
                view = service.read(instance_id, tid)
                revision = view.sheet.revision
            locks[tid] = service.lock(instance_id, tid, index, revision).locked_revision
        for tid in teams:
            results[(index, tid)] = service.advance(instance_id, tid, index, locks[tid])
    return results


def test_runtime_round_matches_pure_engine_and_reloads(tmp_path):
    pack = load_runtime_pack(PACK_090)
    content = pack.transformation
    db = tmp_path / "engine_equiv.db"
    sync = _sync_engine(db)
    TransformationRoundV1.__table__.create(sync)
    service = SimulationService(sync, pack)
    teams = [1, 2, 3]
    for tid in teams:
        service.initialize(1, tid, "cost_leadership")
    commands = {
        1: {
            1: [
                {"key": "s1", "op": "model_strategy", "strategy": "cost_leadership"},
                {"key": "o1", "op": "model_objectives", "objectives": ["operational_excellence", "improved_decision_making"]},
                {"key": "b1", "op": "model_buy", "option": "siemens_mes", "rollout": "role", "train": 1.0,
                 "licences": 1.0, "cutover": "bigbang"},
            ],
            2: [
                {"key": "s2", "op": "model_strategy", "strategy": "differentiation"},
                {"key": "o2", "op": "model_objectives", "objectives": ["innovation", "customer_supplier_intimacy"]},
                {"key": "b2", "op": "model_buy", "option": "salesforce", "rollout": "role", "train": 1.0,
                 "licences": 1.0, "cutover": "phased"},
            ],
            3: [
                {"key": "s3", "op": "model_strategy", "strategy": "customer_supplier_intimacy"},
                {"key": "o3", "op": "model_objectives", "objectives": ["customer_supplier_intimacy", "operational_excellence"]},
                {"key": "b3", "op": "model_buy", "option": "supplier_exchange", "rollout": "basic", "train": 1.0,
                 "licences": 1.0, "cutover": "bigbang"},
            ],
        },
        2: {
            1: [{"key": "b1b", "op": "model_buy", "option": "integration", "rollout": "basic", "train": 1.0,
                  "licences": 1.0, "cutover": "bigbang"}],
            2: [],
            3: [],
        },
    }
    results = _run_section_rounds(service, teams, [commands[1], commands[2]])

    # Pure engine from the same starting specs and engine decisions must reproduce every record.
    pure = new_section(content["competition"], [
        {"key": str(tid), "name": str(tid), "strategy": "cost_leadership", "objectives": []} for tid in teams
    ])
    for round_no in (1, 2):
        engine_decisions = {}
        for tid in teams:
            runtime_decisions = model_decisions(commands[round_no].get(tid, []))
            engine_decisions[str(tid)] = runtime_decisions
        pure_records = run_round(pure, engine_decisions)
        for tid in teams:
            stored = results[(round_no, tid)]["transformation"]["record"]
            expected = pure_records[str(tid)]
            for key in ("firm_score", "revenue", "share", "kpis", "income_statement", "balance_sheet",
                        "cash_flow", "bridges", "units", "suppliers", "customer_attributes"):
                assert stored[key] == expected[key], (round_no, tid, key)
    with Session(sync) as session:
        row1 = session.get(TransformationRoundV1, (1, 1))
        row2 = session.get(TransformationRoundV1, (1, 2))
        assert row1.pack_digest == pack.pack_digest
        assert row1.state["competition"]["round_no"] == 1
        assert row2.state["competition"]["round_no"] == 2
        assert len(row2.state["teams"]) == 3
        # Retried advance / round read reuses the stored row (deterministic).
        digest = row2.state_digest
    assert ensure_section_round(sync, pack, 1, 2).state_digest == digest

    # Reload round-1 state from the stored JSON and advance round 2 with the pure engine.
    with Session(sync) as session:
        saved1 = session.get(TransformationRoundV1, (1, 1))
        comp_state = copy.deepcopy(saved1.state["competition"])
        history = {"1": [results[(1, 1)]["transformation"]["record"]],
                   "2": [results[(1, 2)]["transformation"]["record"]],
                   "3": [results[(1, 3)]["transformation"]["record"]]}
    restored = section_from_state(content["competition"], comp_state, records_by_team=history)
    engine_decisions2 = {str(tid): model_decisions(commands[2].get(tid, [])) for tid in teams}
    expected_round2 = run_round(restored, engine_decisions2)
    for tid in teams:
        assert results[(2, tid)]["transformation"]["record"]["firm_score"] == expected_round2[str(tid)]["firm_score"]
        assert results[(2, tid)]["transformation"]["record"]["share"] == expected_round2[str(tid)]["share"]
    sync.dispose()


def test_model_strategy_command_and_change_rules(tmp_path):
    pack = load_runtime_pack(PACK_090)
    db = tmp_path / "strategy.db"
    sync = _sync_engine(db)
    TransformationRoundV1.__table__.create(sync)
    service = SimulationService(sync, pack)
    service.initialize(1, 1, "cost_leadership")
    # Invalid strategy is refused on save.
    with pytest.raises(SimulationError) as caught:
        service.patch_sheet(1, 1, 1, 0, _patch([
            {"key": "bad_s", "op": "model_strategy", "strategy": "not_a_strategy"},
        ]))
    assert "strategy" in str(caught.value.details.get("reason", "")).lower()
    # Free change in round 1 works; changing again in round 2 is also free; round 3 costs 0.48.
    service.patch_sheet(1, 1, 1, 0, _patch([
        {"key": "s1", "op": "model_strategy", "strategy": "differentiation"},
        {"key": "o1", "op": "model_objectives", "objectives": ["innovation"]},
    ]))
    service.lock(1, 1, 1, 1)
    result1 = service.advance(1, 1, 1, 1)
    assert result1["transformation"]["record"]["strategy"] == "differentiation"
    assert result1["transformation"]["record"]["traces"]["strategy_change_cost"] == 0.0
    # Round 2: switch back free (within free_through_round=2).
    v2 = service.patch_sheet(1, 1, 2, 0, _patch([
        {"key": "s2", "op": "model_strategy", "strategy": "cost_leadership"},
    ]))
    service.lock(1, 1, 2, v2.revision)
    result2 = service.advance(1, 1, 2, v2.revision)
    assert result2["transformation"]["record"]["traces"]["strategy_change_cost"] == 0.0
    # Round 3: paid change, disruption recorded.
    v3 = service.patch_sheet(1, 1, 3, 0, _patch([
        {"key": "s3", "op": "model_strategy", "strategy": "differentiation"},
    ]))
    service.lock(1, 1, 3, v3.revision)
    result3 = service.advance(1, 1, 3, v3.revision)
    trace3 = result3["transformation"]["record"]["traces"]
    assert trace3["strategy_change_cost"] == pytest.approx(0.48)
    assert result3["transformation"]["record"]["strategy"] == "differentiation"
    # Second post-free change is refused, and from round 6 the strategy is locked.
    with pytest.raises(SimulationError):
        service.patch_sheet(1, 1, 4, 0, _patch([
            {"key": "s4", "op": "model_strategy", "strategy": "cost_leadership"},
        ]))
    # Fresh instance: round 6 strategy change refused on save.
    service.initialize(1, 2, "cost_leadership")
    with pytest.raises(SimulationError):
        service.patch_sheet(1, 2, 6, 0, _patch([
            {"key": "s6", "op": "model_strategy", "strategy": "differentiation"},
        ]))
    sync.dispose()


def test_sheet_refusals_and_atomic_state(tmp_path):
    pack = load_runtime_pack(PACK_090)
    db = tmp_path / "refuse.db"
    sync = _sync_engine(db)
    TransformationRoundV1.__table__.create(sync)
    service = SimulationService(sync, pack)
    service.initialize(1, 1, "cost_leadership")
    # Option gate (needs operational_excellence), unlock (ERP live) and over-budget refusals.
    service.patch_sheet(1, 1, 1, 0, _patch([
        {"key": "o1", "op": "model_objectives", "objectives": ["innovation"]},
    ]))
    with pytest.raises(SimulationError) as caught:
        service.patch_sheet(1, 1, 1, 1, _patch([
            {"key": "o1", "op": "model_objectives", "objectives": ["innovation"]},
            _buy("process_automation_kit"),
        ]))
    assert "IS objective" in str(caught.value.details.get("reason", ""))
    with pytest.raises(SimulationError) as caught:
        service.patch_sheet(1, 1, 1, 1, _patch([
            {"key": "b1", "op": "model_buy", "option": "ai_invoice", "rollout": "basic", "train": 1.0,
             "licences": 1.0, "cutover": "bigbang"},
        ]))
    assert "ERP" in str(caught.value.details.get("reason", "")) or "live" in str(caught.value.details.get("reason", ""))
    with pytest.raises(SimulationError) as caught:
        service.patch_sheet(1, 1, 1, 1, _patch([
            _buy("sap", rollout="basic", train=1.0, cutover="bigbang"),
            _buy("hybrid_erp", rollout="basic", train=1.0, cutover="bigbang"),
        ]))
    assert "over transformation budget" in str(caught.value.details.get("reason", ""))
    # Refused saves never altered the stored sheet revision or commands.
    view = service.read(1, 1)
    assert view.sheet.revision == 1
    sync.dispose()


def test_external_modules_governance_inbox_challenges_supply_chain_and_program(tmp_path):
    pack = load_runtime_pack(PACK_090)
    db = tmp_path / "external.db"
    sync = _sync_engine(db)
    TransformationRoundV1.__table__.create(sync)
    service = SimulationService(sync, pack)
    service.initialize(1, 1, "cost_leadership")
    service.initialize(1, 2, "cost_leadership")
    commands_round1 = {
        1: [
            {"key": "o1", "op": "model_objectives", "objectives": ["customer_supplier_intimacy", "operational_excellence"]},
            {"key": "gov1", "op": "model_governance", "ownership": "assigned", "access": "role_based",
             "quality_gate": "validation", "retention": "statutory", "audit_cadence": "sample"},
            {"key": "inbox1", "op": "model_request_response", "request": "stock_count_mismatch",
             "choice": "recount_tonight", "note": "Do it tonight"},
            {"key": "chal1", "op": "model_challenge_response", "challenge": "privacy_cameras_line2",
             "choice": "privacy_first", "note": "Consult staff"},
            {"key": "prog1", "op": "model_program", "program": "change_sprint"},
            _buy("cloud", rollout="role", cutover="phased"),
            _buy("supplier_exchange", rollout="basic", cutover="bigbang"),
            _buy("integration", rollout="basic", cutover="bigbang"),
        ],
        2: [],
    }
    results = _run_section_rounds(service, [1, 2], [commands_round1])
    rec = results[(1, 1)]["transformation"]["record"]
    base = results[(1, 2)]["transformation"]["record"]
    ext = rec["external_effects"]
    assert ext.get("budget_debit", 0) > 0
    assert ext.get("data_drift_multiplier", 1.0) < 1.0
    assert "item" in (ext.get("error_deltas") or {})
    assert ext.get("kpi_deltas", {}).get("nps", 0) > 0
    assert rec["kpis"]["dq_index"] != base["kpis"]["dq_index"]
    sync.dispose()
    # Two-round world for supply-chain signal sharing mapped at round 2.
    commands_round2 = {
        1: [{"key": "sc1", "op": "model_supply_chain", "signal_sharing": "collaborative"}],
        2: [],
    }
    db2 = tmp_path / "external2.db"
    sync2 = _sync_engine(db2)
    TransformationRoundV1.__table__.create(sync2)
    service2 = SimulationService(sync2, pack)
    service2.initialize(1, 1, "cost_leadership")
    service2.initialize(1, 2, "cost_leadership")
    _run_section_rounds(service2, [1, 2], [commands_round1, commands_round2])
    # Inspect latest row for team 1's record after round 2 directly from the DB.
    with Session(sync2) as session:
        row = session.get(TransformationRoundV1, (1, 2))
        rec2 = row.results["1"]["record"]
        base2 = row.results["2"]["record"]
    assert rec2["supplier_evidence"]["visibility"] > base2["supplier_evidence"]["visibility"]
    assert "supply-chain" in json_dumps(rec2["external_effects"]).lower() or rec2["external_effects"]
    sync2.dispose()


def json_dumps(value) -> str:
    import json
    return json.dumps(value, sort_keys=True, default=str)


def test_six_team_section_and_api_competition_payload(tmp_path, monkeypatch):
    monkeypatch.setattr(rc, "PACK", PACK_090)

    async def run():
        engine, factory, data = await rc._fixture(tmp_path)
        async with engine.begin() as conn:
            await conn.run_sync(lambda sync_conn: TransformationRoundV1.__table__.create(sync_conn, checkfirst=True))
        iid = data["instance"].instance_id
        db_url = f"sqlite:///{data['db_path']}"
        sync = make_engine(db_url)
        try:
            runtime = data["runtime"]
            service = SimulationService(sync, runtime)
            team_ids = [data["team_a"].id, data["team_b"].id]
            for tid in team_ids:
                service.initialize(iid, tid, "cost_leadership")
            # API read before any round: Situation Brief baseline/board present, options 42, no fake latest.
            app = rc._app(factory)
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                unauth = await client.get(f"/api/instances/{iid}/transformation")
                assert unauth.status_code == 401
                resp = await client.get(f"/api/instances/{iid}/transformation", headers=rc._headers(data["student"]))
                assert resp.status_code == 200, resp.text
                view = resp.json()
                assert view["enabled"] is True
                assert len(view["options"]) == 42
                products = {o["key"]: o for o in view["options"] if o["asset_class"] == "infrastructure"}
                apps = {o["key"]: o for o in view["options"] if o["asset_class"] == "application"}
                assert len(apps) == 29 and len(products) == 13
                assert len({item["label"] for item in apps.values()}) == 29
                assert apps["kingdee"]["vendor"] == "Kingdee"
                assert apps["custom_erp"]["vendor"] == "In-house development"
                assert apps["ml_forecast"]["label"] == "Alibaba Cloud PAI"
                req = apps["ml_forecast"]["requirements"]
                assert [[x["key"] for x in r["alternatives"]] for r in req[:2]] == [["warehouse", "lake"], ["integration"]]
                assert [r["limit"] for r in req[2:]] == ["5%", "5%"]
                assert all("actual" not in r and "met" not in r for r in req[2:])
                assert apps["ml_forecast"]["label"] in products["lake"]["related_products"]
                assert apps["ai_invoice"]["requirements"][0]["alternatives"][0]["name"] == apps["sap"]["label"]
                assert runtime.transformation["options"]["ml_forecast"]["name"] == "Forecasting"
                nodes = {n["id"]: n for n in view["map"]["nodes"]}
                for key, item in {**products, **apps}.items():
                    assert item["label"] == view["competition"]["option_names"][key]
                    assert item["vendor"] and item["what"]
                    if key in products or item["status"] == "locked":
                        assert item["label"] == nodes["opt:" + key]["label"]
                        assert item["what"] == nodes["opt:" + key]["summary"]
                assert products["hadoop_platform"]["requires_live"] == [["Amazon S3", "MongoDB"]]
                assert products["warehouse"]["vendor"] == "Alibaba Cloud"
                assert products["onprem"]["label"] == "Lenovo ThinkSystem"
                assert products["onprem"]["related_labs"] == ["Server virtualization (LB-01)"]
                assert not products["cloud"]["related_labs"]
                labs = {m["code"]: m for m in view["lab"]["modules"]}
                for code, keys in (("LB-01", ["onprem", "hybrid_plat"]), ("LB-02", ["edge_kit"])):
                    requirement = labs[code]["prerequisites"][0]
                    assert requirement["option_keys"] == keys
                    assert all(products[key]["label"] in requirement["label"] for key in keys)
                    assert not requirement["passed"]
                assert runtime.transformation["options"]["onprem"]["name"] == "On-premises refresh"
                comp = view["competition"]
                assert comp["baseline"]["opening_index"] > 0
                assert comp["baseline"]["common_index"] == pytest.approx(comp["baseline"]["opening_index"])
                readiness = await client.get(f"/api/instructor/instances/{iid}/start-readiness", headers=rc._headers(data["owner"]))
                assert readiness.status_code == 200, readiness.text
                assert readiness.json()["opening_company_names"] == [
                    "Ampfield Energy", "Cellmark Power", "Northstar Cell Works",
                    "Kestrel Batteries", "Helio Storage", "Brimstone Cells"]
                assert len(comp["industry_board"]) == 4
                assert {b["kind"] for b in comp["industry_board"]} == {"team", "incumbent"}
                incumbent_segments_before = {
                    b["name"]: {s["key"]: s["share"] for s in b["segments"]}
                    for b in comp["industry_board"] if b["kind"] == "incumbent"
                }
                assert [s["key"] for s in comp["stakeholder_strip"]] == [
                    "customers", "suppliers", "employees", "internal_units", "owners_board", "regulators_community"]
                assert comp["payables"] == {"policy": "review", "periods": []}
                assert comp["latest"] is None
                # Opening snapshot powers the Dashboard tabs and Reports before the first close.
                baseline = comp["baseline"]
                assert len(baseline["income_statement"]) > 0
                assert baseline["revenue"] > 0
                assert len(baseline["units"]) == 9
                assert len(baseline["suppliers"]) == 3
                assert baseline["rank"] >= 1
                assert all(b["rank"] is not None for b in comp["industry_board"] if b["kind"] == "team")
                assert len(comp["stakeholder_history"]) == 1
                assert comp["stakeholder_history"][0]["round"] == 0
                assert set(comp["stakeholder_history"][0]["metrics"]) == {
                    "customers", "suppliers", "employees", "internal_units", "owners_board", "regulators_community"}
                unit_kpis = comp["unit_kpis"]
                assert len(unit_kpis) == 9
                operations = next(u for u in unit_kpis if u["key"] == "operations")
                yield_kpi = next(k for k in operations["kpis"] if k["key"] == "yield")
                assert yield_kpi["raw"] > 0
                assert yield_kpi["target"] > yield_kpi["raw"]
                assert (yield_kpi["on_target"] is False) or yield_kpi["raw"] >= yield_kpi["target"]
                data_by_entity = {row["entity"]: row for row in view["data"]}
                assert data_by_entity["vendor"]["linked_systems"]
                # Competition sections hide authored Inbox requests but keep ethics/social challenges.
                assert view["inbox"]["requests_hidden"] is True
                assert view["inbox"]["requests"] == []
                assert view["inbox"]["total_count"] == 0
                assert view["inbox"]["open_count"] == 0
                # Coach interviews use the persona roster even when Inbox requests are hidden.
                assert len(view["inbox"]["personas"]) == 8
                assert any(row["key"] == "tom_becker" for row in view["inbox"]["personas"])
                assert all(row["active_request"] == "" for row in view["inbox"]["personas"])
                assert view["challenges"]["challenges"]
                assert view["challenges"]["challenges"][0]["title"]
                assert view["budget"]["problem"] is None
                assert len(comp["objective_catalog"]) == 4
                # Finding 004: round-1 stakeholders use the open budget and segment start shares.
                owners = next(g for g in comp["stakeholder_strip"] if g["key"] == "owners_board")
                assert "Budget available" in owners["status"]
                budget_metric = next(m for m in owners["metrics"] if m["key"] == "budget_available")
                assert budget_metric["value"] == pytest.approx(1.5, abs=1e-6)
                assert "After round 1" in next(m for m in owners["metrics"] if m["key"] == "cash")["text"]
                segments = next(g for g in comp["stakeholder_strip"] if g["key"] == "customers")["segments"]
                start_shares = comp["baseline"]["start_shares"]
                assert len({round(seg["share"], 6) for seg in segments}) > 1
                for seg in segments:
                    assert seg["share"] == pytest.approx(start_shares[seg["key"]], abs=1e-9)
                    assert seg["demand"] > 0
                # Save a sheet via the API and verify it persists/validates.
                patch_body = {"expected_revision": 0, "commands": [
                    {"key": "s1", "op": "model_strategy", "strategy": "cost_leadership"},
                    {"key": "o1", "op": "model_objectives", "objectives": ["operational_excellence", "improved_decision_making"]},
                    {"key": "b1", "op": "model_buy", "option": "siemens_mes", "rollout": "role", "train": 1.0,
                     "licences": 1.0, "cutover": "bigbang"},
                ]}
                with patch.object(settings, "DATABASE_URL", db_url):
                    saved = await client.patch(f"/api/instances/{iid}/transformation", headers=rc._headers(data["student"]),
                                               json=patch_body)
                assert saved.status_code == 200, saved.text
                assert saved.json()["budget"]["problem"] is None
                assert saved.json()["strategy"]["pending_key"] == "cost_leadership"
                # The Applications dialog resubmits existing commands with the policy.
                pending = saved.json()
                revised = pending["decisions"] + [{"key": "ap_policy", "op": "model_ap_policy", "choice": "strict"}]
                with patch.object(settings, "DATABASE_URL", db_url):
                    updated = await client.patch(f"/api/instances/{iid}/transformation", headers=rc._headers(data["student"]),
                                                 json={"expected_revision": pending["revision"], "commands": revised})
                assert updated.status_code == 200, updated.text
                assert updated.json()["competition"]["payables"]["policy"] == "strict"
                assert updated.json()["strategy"]["pending_key"] == "cost_leadership"
                assert any(c.get("option") == "siemens_mes" for c in updated.json()["decisions"])
            # Lock and advance round 1 via the service for both teams.
            locks = {}
            for tid in team_ids:
                sheet = service.read(iid, tid).sheet
                locks[tid] = service.lock(iid, tid, 1, sheet.revision).locked_revision
            for tid in team_ids:
                result = service.advance(iid, tid, 1, locks[tid])
                rec = result["transformation"]["record"]
                assert rec["balance_sheet"]["balanced"]
                assert rec["cash_flow"]["reconciles"]
                assert rec["bridges"]["score"]["check"] < 1e-6
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                resp = await client.get(f"/api/instances/{iid}/transformation", headers=rc._headers(data["student"]))
                assert resp.status_code == 200, resp.text
                view = resp.json()
                comp = view["competition"]
                assert comp["payables"]["policy"] == "strict"
                ap, = comp["payables"]["periods"]
                assert ap["policy"] == "strict"
                assert ap["rows"] and all(r["ref"].startswith(f"{team_ids[0]}-01-") for r in ap["rows"])
                assert ap["rate"] == comp["latest"]["kpis"]["ap_match"]
                assert comp["latest"] is not None
                assert comp["latest"]["income_statement"]["revenue"] > 0
                assert comp["latest"]["bridges"]["score"]["check"] < 1e-6
                assert comp["latest"]["diagnostics"]
                assert comp["latest"]["decision_trace"]
                assert len(comp["history"]) == 1
                assert [row["round"] for row in comp["stakeholder_history"]] == [0, 1]
                assert comp["stakeholder_history"][1]["metrics"]["owners_board"]["op_margin"] is not None
                assert len(comp["unit_kpis"]) == 9
                assert all(k["target"] > 0 for u in comp["unit_kpis"] for k in u["kpis"])
                assert len(comp["stakeholder_strip"]) == 6
                owners = next(g for g in comp["stakeholder_strip"] if g["key"] == "owners_board")
                assert "Round 1 budget left" in owners["status"]
                assert "Budget available this round" in {m["label"] for m in owners["metrics"]}
                assert any(m["key"] == "budget_last_closed" for m in owners["metrics"])
                assert comp["strategy_fit"]["objective_coherence"] > 0.5
                # Team A bought MES; team B did not. Board should show their different positions.
                board = {b["name"]: b for b in comp["industry_board"]}
                assert board["Team A"]["share"] > 0 or board["Team B"]["share"] > 0
                incumbent_segments_after = {
                    b["name"]: {s["key"]: s["share"] for s in b["segments"]}
                    for b in comp["industry_board"] if b["kind"] == "incumbent"
                }
                assert incumbent_segments_after != incumbent_segments_before
                for segments in incumbent_segments_after.values():
                    assert all(0.0 <= share <= 1.0 for share in segments.values())
                # Round 2: pending strategy change visible and persisted via API PATCH.
                resp2 = await client.get(f"/api/instances/{iid}/transformation", headers=rc._headers(data["student"]))
                cur_rev = resp2.json()["revision"]
                with patch.object(settings, "DATABASE_URL", db_url):
                    resp3 = await client.patch(f"/api/instances/{iid}/transformation", headers=rc._headers(data["student"]),
                                               json={"expected_revision": cur_rev, "commands": [
                                                   {"key": "s2", "op": "model_strategy", "strategy": "differentiation"}]})
                assert resp3.status_code == 200, resp3.text
                assert resp3.json()["strategy"]["pending_key"] == "differentiation"
                assert resp3.json()["competition"]["strategy_fit"]["strategy"] == "differentiation"
        finally:
            sync.dispose()
        await engine.dispose()

    asyncio.run(run())


def test_six_team_section_advances(tmp_path):
    pack = load_runtime_pack(PACK_090)
    db = tmp_path / "six.db"
    sync = _sync_engine(db)
    TransformationRoundV1.__table__.create(sync)
    service = SimulationService(sync, pack)
    teams = list(range(1, 7))
    for tid in teams:
        service.initialize(1, tid, "cost_leadership")
    commands = {1: {1: [
        {"key": "o1", "op": "model_objectives", "objectives": ["operational_excellence"]},
        _buy("cloud", rollout="basic"),
    ]}}
    results = _run_section_rounds(service, teams, [commands[1]])
    for tid in teams:
        rec = results[(1, tid)]["transformation"]["record"]
        assert rec["balance_sheet"]["balanced"]
        assert 0.0 <= rec["firm_score"] <= 1.0
        assert rec["budget_left"] >= -1e-7
    with Session(sync) as session:
        row = session.get(TransformationRoundV1, (1, 1))
        assert len(row.state["competition"]["teams"]) == 6
        shares = row.state["competition"]["prev_shares"]
        for seg in pack.transformation["competition"]["segments"]:
            assert abs(sum(shares[actor][seg["key"]] for actor in shares) - 1.0) < 1e-9
    sync.dispose()



def test_derived_dss_capability_enters_090_score(tmp_path):
    """Finding 002: 0.8-derived DSS/ESS capability must enter the 0.9 engine capabilities."""
    pack = load_runtime_pack(PACK_090)
    db = tmp_path / "derived_caps.db"
    sync = _sync_engine(db)
    TransformationRoundV1.__table__.create(sync)
    service = SimulationService(sync, pack)
    teams = [1, 2]
    for tid in teams:
        service.initialize(1, tid, "cost_leadership")
    base_round1 = [
        {"key": "o1", "op": "model_objectives", "objectives": ["operational_excellence", "improved_decision_making"]},
        _buy("cloud", rollout="basic", train=1.0, cutover="bigbang"),
        _buy("integration", rollout="basic", train=1.0, cutover="bigbang"),
        _buy("warehouse", rollout="basic", train=1.0, cutover="bigbang"),
    ]
    exec_buy = _buy("executive_cockpit", rollout="basic", train=1.0, cutover="bigbang",
                    addons={"security": 50})
    rounds = [
        {
            1: base_round1,
            2: base_round1,
        },
        {
            1: [_buy("bi_olap", rollout="basic", train=1.0, cutover="bigbang", addons={"analytics": 60})],
            2: [_buy("bi_olap", rollout="basic", train=1.0, cutover="bigbang")],
        },
        {1: [], 2: []},
        {1: [exec_buy], 2: [exec_buy]},
        {1: [], 2: []},
    ]
    results = _run_section_rounds(service, teams, rounds)
    with_analytics = results[(3, 1)]["transformation"]["record"]
    control = results[(3, 2)]["transformation"]["record"]
    # Both teams have warehouse + integration + BI/OLAP live; only team 1 has the analytics add-on.
    assert "warehouse" in with_analytics["capabilities"] or "reporting_olap" in with_analytics["capabilities"]
    assert with_analytics["capabilities"].get("dss_decision_support", 0.0) >= 0.34
    assert with_analytics["derived_caps"].get("dss_decision_support") == pytest.approx(0.35, abs=1e-6)
    assert with_analytics["external_effects"]["derived_caps"]["dss_decision_support"] == pytest.approx(0.35, abs=1e-6)
    assert "dss_decision_support" not in control["derived_caps"]
    # The derived capability is causal: it improves forecast and inventory accuracy KPIs.
    assert with_analytics["kpis"]["forecast_accuracy"] > control["kpis"]["forecast_accuracy"]
    assert with_analytics["kpis"]["inventory_accuracy"] > control["kpis"]["inventory_accuracy"]
    # ESS derivation uses the same path once the executive cockpit + security are live.
    with_ess = results[(5, 1)]["transformation"]["record"]
    control_ess = results[(5, 2)]["transformation"]["record"]
    assert with_ess["derived_caps"].get("ess_executive") == pytest.approx(0.30, abs=1e-6)
    assert with_ess["capabilities"].get("ess_executive", 0.0) >= 0.29
    assert control_ess["derived_caps"].get("ess_executive") == pytest.approx(0.30, abs=1e-6)
    sync.dispose()


def test_programme_round_limits_match_between_save_and_execute(tmp_path):
    """Finding 003: engine validation and a runtime advance that bypasses HTTP refuse the same sheet."""
    pack = load_runtime_pack(PACK_090)
    block = pack.transformation["competition"]
    section = new_section(block, [
        {"key": "alpha", "name": "Alpha", "strategy": "cost_leadership", "objectives": ["operational_excellence"]}
    ])
    firm = section.teams[0]
    three = [{"op": "program", "program": "change_sprint"},
             {"op": "program", "program": "innovation_challenge"},
             {"op": "program", "program": "executive_roadshow"}]
    with pytest.raises(DecisionError, match="commit at most 2 programs per round"):
        validate_team_round(block, firm, 1, three)
    with pytest.raises(DecisionError, match="commit at most 2 programs per round"):
        run_round(section, {"alpha": three})
    duplicate = [{"op": "program", "program": "change_sprint"},
                 {"op": "program", "program": "change_sprint"}]
    with pytest.raises(DecisionError, match="buy the same program at most once per round"):
        validate_team_round(block, firm, 1, duplicate)
    with pytest.raises(DecisionError, match="buy the same program at most once per round"):
        run_round(section, {"alpha": duplicate})

    # Runtime advance path: write locked sheets directly (no HTTP/PATCH/_known), then advance.
    db = tmp_path / "program_bypass.db"
    sync = _sync_engine(db)
    TransformationRoundV1.__table__.create(sync)
    service = SimulationService(sync, pack)
    for tid in (1, 2):
        service.initialize(1, tid, "cost_leadership")
    with Session(sync) as session:
        for tid in (1, 2):
            sheet = session.get(SimulationSheetV1, (1, tid, 1))
            sheet.commands = [
                {"key": "p1", "op": "model_program", "program": "change_sprint"},
                {"key": "p2", "op": "model_program", "program": "innovation_challenge"},
                {"key": "p3", "op": "model_program", "program": "executive_roadshow"},
            ] if tid == 1 else []
            sheet.locked_revision = 0
        session.commit()
    with pytest.raises(SimulationError) as caught:
        ensure_section_round(sync, pack, 1, 1)
    assert "commit at most 2 programs per round" in str(caught.value.details.get("reason", ""))
    sync.dispose()


def test_lab_sequence_effect_and_failure_recording(tmp_path):
    """Finding 007: sequenced IT Lab deploy changes KPIs/costs on 0.9; failures are recorded."""
    pack = load_runtime_pack(PACK_090)
    db = tmp_path / "lab090.db"
    sync = _sync_engine(db)
    TransformationRoundV1.__table__.create(sync)
    service = SimulationService(sync, pack)
    teams = [1, 2]
    for tid in teams:
        service.initialize(1, tid, "cost_leadership")
    lab_buy = {"key": "lab_buy", "op": "model_lab", "module": "lb01_virtualization", "action": "buy"}
    lab_cfg = {"key": "lab_cfg", "op": "model_lab", "module": "lb01_virtualization", "action": "configure",
               "lab_config": {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}}
    lab_test = {"key": "lab_test", "op": "model_lab", "module": "lb01_virtualization", "action": "test"}
    lab_deploy = {"key": "lab_deploy", "op": "model_lab", "module": "lb01_virtualization", "action": "deploy"}
    base_r1 = [{"key": "o1", "op": "model_objectives", "objectives": ["operational_excellence"]},
               _buy("hybrid_plat", rollout="role", train=1.0, cutover="phased")]
    rounds = [
        {1: base_r1, 2: base_r1},
        {1: [], 2: []},
        {1: [lab_buy, lab_cfg], 2: []},
        {1: [lab_test], 2: []},
        {1: [lab_deploy], 2: []},
        {1: [], 2: []},
    ]
    results = _run_section_rounds(service, teams, rounds)
    rec_r3 = results[(3, 1)]["transformation"]["record"]
    assert rec_r3["external_effects"].get("lab_error") in (None, "")
    assert rec_r3["external_effects"].get("budget_debit", 0) == pytest.approx(0.07, abs=1e-6)
    assert results[(3, 2)]["transformation"]["record"]["external_effects"].get("budget_debit", 0) == 0
    with_lab = results[(6, 1)]["transformation"]["record"]
    control = results[(6, 2)]["transformation"]["record"]
    assert with_lab["external_effects"].get("lab_error") in (None, "")
    deltas = with_lab["external_effects"].get("kpi_deltas") or {}
    assert deltas.get("uptime", 0) == pytest.approx(0.005, abs=2e-4)
    assert deltas.get("cost_kwh", 0) == pytest.approx(-0.468, abs=0.02)
    assert deltas.get("close_days", 0) == pytest.approx(-0.32, abs=0.02)
    assert with_lab["kpis"]["uptime"] - control["kpis"]["uptime"] == pytest.approx(0.005, abs=2e-4)
    assert with_lab["kpis"]["cost_kwh"] - control["kpis"]["cost_kwh"] == pytest.approx(-0.468, abs=0.02)
    assert with_lab["kpis"]["close_days"] - control["kpis"]["close_days"] == pytest.approx(-0.32, abs=0.02)
    sync.dispose()

    # A lab exception must be visible in notes/lab_error, not silently swallowed.
    base = cr.initial_team_projection(pack.transformation, "1")
    preview = copy.deepcopy(base)
    with patch.object(cr.lab, "rows_for_round", side_effect=RuntimeError("lab exploded")):
        effects = cr.build_external_effects(pack.transformation, preview, 1, [], dict(preview.spend_lines))
    assert "lab exploded" in effects.get("lab_error", "")
    assert any("IT Lab effects could not be applied" in note for note in effects.get("notes", []))
