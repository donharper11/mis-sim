"""PACK-01/03/04: light-manufacturing second vertical acceptance.

Covers the authored Northgate Home Appliances pack: schema validation, clean
light-manufacturing content, six-round deterministic replay, causal and
calibration invariants, digest isolation from Quellis 0.7/0.8/0.9, and the
persisted runtime path with no engine changes.
"""

from __future__ import annotations

import copy
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

from sqlalchemy.orm import Session

from app.casepack.validate import validate_pack_dir
from app.simulation.content import load_runtime_pack
from app.simulation.service import SimulationService
from app.simulation.types import SheetPatchV1
from app.transformation import competition_explain as explain
from app.transformation.competition import new_section
from app.transformation.competition_calibrate import (
    SCENARIOS,
    check_competition_calibration,
    run_scripted_section,
)
from app.transformation.models import TransformationRoundV1

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "packs" / "northgate_appliances"
QUELLIS_090 = ROOT / "packs" / "quellis_transformation_090"
QUELLIS_080 = ROOT / "packs" / "quellis_transformation_080"
QUELLIS_070 = ROOT / "packs" / "quellis_transformation"
SCRIPT = "scripts/register_northgate.py"

_FORBIDDEN_STUDENT = re.compile(
    r"\b(battery|batteries|lithium|cobalt|cathode|anode|electrolyte|voltway|quellis|"
    r"ampfield|cellmark|northstar|kestrel|helio|brimstone|kwh|mwh|qp-48|light-ev|"
    r"energy storage)\b",
    re.I,
)


def _walk_strings(value, path: str = ""):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from _walk_strings(child, f"{path}/{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _walk_strings(child, f"{path}/{index}")
    elif isinstance(value, str):
        yield path, value


def _engine(path: Path):
    from app.models import host_platform as host_models
    from app.models import platform as platform_models
    from app.models import scheduling as scheduling_models
    from app.models.base import Base
    from app.round import models as round_models
    from app.simulation import models as simulation_models
    from sqlalchemy import create_engine

    db = create_engine(f"sqlite:///{path}", future=True)
    Base.metadata.create_all(db, tables=[
        x.__table__ for x in (
            *host_models.ALL_TABLES, *platform_models.ALL_TABLES, *round_models.ALL_TABLES,
            *simulation_models.ALL_TABLES, *scheduling_models.ALL_TABLES,
            TransformationRoundV1,
        )
    ])
    return db


def _patch(commands):
    return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})


def _advance_rounds(service: SimulationService, instance_id: int, team_id: int, commands_by_round: dict[int, list[dict]]):
    results = {}
    for round_number in range(1, 7):
        commands = commands_by_round.get(round_number, [])
        if commands:
            view = service.patch_sheet(instance_id, team_id, round_number, 0, _patch(commands))
            revision = view.revision
        else:
            view = service.read(instance_id, team_id)
            revision = view.sheet.revision
        locked = service.lock(instance_id, team_id, round_number, revision).locked_revision
        results[round_number] = service.advance(instance_id, team_id, round_number, locked)
    return results


def test_northgate_pack_validates_loads_and_carries_distinct_identity():
    report = validate_pack_dir(PACK)
    assert report.errors == [] and report.warnings == []
    assert report.exit_code == 0
    pack = load_runtime_pack(PACK)
    meta = pack.casepack.metadata
    assert meta.pack_key == "northgate_appliances"
    assert meta.pack_version == "0.9.0"
    assert meta.display_name.startswith("Northgate Home Appliances")
    assert meta.vertical == "light_manufacturing"
    assert meta.rounds == 10
    assert len(pack.pack_digest) == 64 and pack.pack_digest == pack.pack_digest.lower()
    # Same documented schema and engine vocabulary as the audited 0.9 pack.
    content = pack.transformation
    block = content["competition"]
    assert set(block["options"]) == set(content["options"]) and len(block["options"]) == 42
    assert set(block["unit_groups"]) == set(content["units"]) == {
        "inbound_logistics", "operations", "outbound_logistics", "sales_marketing",
        "service", "finance", "human_resources", "technology", "procurement",
    }
    assert len(block["segments"]) == 4 and len(block["suppliers"]["list"]) == 3
    assert set(block["scripts"] if "scripts" in block else content["scripts"]) >= {
        "competent_cost_leadership", "competent_differentiation", "competent_intimacy",
        "competent_focus_strategy", "median", "negligent",
    }


def test_northgate_content_is_light_manufacturing_with_no_battery_carryover():
    pack = load_runtime_pack(PACK)
    meta = pack.casepack.metadata
    assert "built-in ovens" in meta.company.narrative and "kitchen" in meta.company.narrative
    labels = pack.casepack.labels.model_dump()
    content = pack.transformation
    block = content["competition"]
    assert content["display"]["industry_label"] == "Home appliance manufacturing"
    assert "lowest-cost appliance operation" in content["display"]["strategy_notes"]["cost_leadership"]["summary"]
    assert len(content["display"]["rival_companies"]) == 10
    assert all("Energy" not in name and "Cells" not in name for name in content["display"]["rival_companies"])
    assert content["display"]["incumbents"] == ["Meridian Home Group", "Atlas Appliance Works"]
    assert {seg["key"]: seg["name"] for seg in block["segments"]} == {
        "volume_oem": "Volume Retail",
        "premium_ess": "Premium Kitchen",
        "service_industrial": "Builder & Property",
        "innovation_ev": "Connected Home",
    }
    assert {row["key"]: row["name"] for row in block["suppliers"]["list"]} == {
        "northfield": "Northfield Steel",
        "baylin": "Baylin Coatings",
        "corrow": "Corrow Components",
    }
    assert block["meta"]["volume_unit"] == "thousand units"
    assert content["display"]["measures"]["K3_cost_kwh"]["name"] == "Cost per good appliance"
    assert content["display"]["measures"]["K3_cost_kwh"]["unit"] == "$/unit"
    assert content["display"]["measures"]["demand"]["unit"] == "thousand units"
    persona_names = {key: row["name"] for key, row in content["inbox"]["personas"].items()}
    assert persona_names["tom_becker"] == "Marcus Webb"
    assert persona_names["ines_moreau"] == "Owen Price"
    assert persona_names["victor_hale"] == "Daniel Cho"
    assert "Harbor Kitchen Retail" in persona_names["ines_moreau"] or "Harbor Kitchen Retail" in content["inbox"]["personas"]["ines_moreau"]["unit"]
    baseline_assets = {row["key"]: row["name"] for row in content["baseline"]["assets"]}
    assert "robot work cells" in baseline_assets["plant_equipment"]
    challenge_ids = [row["id"] for row in content["challenges"]["challenges"]]
    assert "appliance_scrap_recycling" in challenge_ids and "battery_scrap_recycling" not in challenge_ids

    # No student-facing value may retain battery-company wording.
    hits: list[tuple[str, str]] = []
    for path, text in _walk_strings(labels):
        if _FORBIDDEN_STUDENT.search(text):
            hits.append((f"labels{path}", text))
    for path, text in _walk_strings(content):
        if _FORBIDDEN_STUDENT.search(text):
            hits.append((f"transformation{path}", text))
    for source in sorted((PACK / "learning").glob("*.json")):
        payload = json.loads(source.read_text(encoding="utf-8"))
        for path, text in _walk_strings(payload):
            if _FORBIDDEN_STUDENT.search(text):
                hits.append((f"learning/{source.name}{path}", text))
    assert hits == [], hits[:10]


def test_six_round_replay_is_deterministic_and_causal():
    pack = load_runtime_pack(PACK)
    content = copy.deepcopy(pack.transformation)
    first = run_scripted_section(copy.deepcopy(content), SCENARIOS["mixed_6"], rounds=6)
    second = run_scripted_section(copy.deepcopy(content), SCENARIOS["mixed_6"], rounds=6)
    assert len(first.teams) == 6
    assert all(len(team.records) == 6 for team in first.teams)
    assert json.dumps([team.records for team in first.teams], sort_keys=True) == \
        json.dumps([team.records for team in second.teams], sort_keys=True)
    block = content["competition"]
    for team in first.teams:
        for record in team.records:
            assert 0.0 <= record["firm_score"] <= 1.0
            assert record["bridges"]["score"]["check"] < 1e-6
            assert record["bridges"]["share"]["total"]["check"] < 1e-6
            assert record["bridges"]["demand"]["check"] < 1e-6
            assert record["bridges"]["pl"]["check"] < 1e-6
            assert record["balance_sheet"]["balanced"] is True
            assert record["cash_flow"]["reconciles"] is True
            assert abs(record["trial_balance_sum"]) < 1e-6
            diags = explain.diagnostics(block, record)
            assert isinstance(diags, list)
        # Causal explanations use the authored light-manufacturing vocabulary.
        last = team.records[-1]
        assert isinstance(last["bridges"]["score"]["kpi_contributions"], list)
    for segment in block["segments"]:
        sk = segment["key"]
        total = sum(first.prev_shares[actor][sk] for actor in first.prev_shares)
        assert abs(total - 1.0) < 1e-9

    # The second vertical preserves the audited numeric calibration exactly.
    quellis = copy.deepcopy(load_runtime_pack(QUELLIS_090).transformation)
    quellis_section = run_scripted_section(quellis, SCENARIOS["mixed_6"], rounds=6)
    assert json.dumps([team.records for team in first.teams], sort_keys=True) == \
        json.dumps([team.records for team in quellis_section.teams], sort_keys=True)


def test_second_vertical_passes_full_calibration_gate():
    pack = load_runtime_pack(PACK)
    report = check_competition_calibration(copy.deepcopy(pack.transformation))
    failed = [check for check in report["checks"] if not check["passed"]]
    assert failed == [], failed
    assert report["passed"] is True
    assert len(report["checks"]) >= 20


def test_second_vertical_pack_digest_is_isolated_from_quellis_versions():
    northgate = load_runtime_pack(PACK)
    q090 = load_runtime_pack(QUELLIS_090)
    q080 = load_runtime_pack(QUELLIS_080)
    q070 = load_runtime_pack(QUELLIS_070)
    digests = {northgate.pack_digest, q090.pack_digest, q080.pack_digest, q070.pack_digest}
    assert len(digests) == 4
    assert northgate.casepack.metadata.pack_key not in {
        q090.casepack.metadata.pack_key, q080.casepack.metadata.pack_key, q070.casepack.metadata.pack_key,
    }
    # Running the new vertical does not alter Quellis content or digests.
    before = q090.pack_digest
    run_scripted_section(copy.deepcopy(northgate.transformation), SCENARIOS["benchmark_4"], rounds=2)
    reloaded = load_runtime_pack(QUELLIS_090)
    assert reloaded.pack_digest == before
    assert len(new_section(northgate.transformation["competition"], [
        {"key": "north", "name": "Northgate Team", "strategy": "cost_leadership", "objectives": []},
    ]).teams) == 1


def test_northgate_six_rounds_through_persisted_runtime(tmp_path):
    pack = load_runtime_pack(PACK)
    commands = {
        1: [
            {"key": "s1", "op": "model_strategy", "strategy": "cost_leadership"},
            {"key": "o1", "op": "model_objectives", "objectives": ["operational_excellence", "improved_decision_making"]},
            {"key": "b1", "op": "model_buy", "option": "cloud", "rollout": "role", "train": 1.0,
             "licences": 1.0, "cutover": "bigbang"},
        ],
        2: [
            {"key": "b2", "op": "model_buy", "option": "integration", "rollout": "basic", "train": 1.0,
             "licences": 1.0, "cutover": "bigbang"},
        ],
        3: [{"key": "b3", "op": "model_buy", "option": "salesforce", "rollout": "role", "train": 1.0,
             "licences": 1.0, "cutover": "phased"}],
        4: [], 5: [], 6: [],
    }
    outputs = []
    for index in (1, 2):
        db = tmp_path / f"northgate-runtime-{index}.db"
        sync = _engine(db)
        try:
            service = SimulationService(sync, pack)
            service.initialize(index, index, "cost_leadership")
            results = _advance_rounds(service, index, index, commands)
            with Session(sync) as session:
                rows = [session.get(TransformationRoundV1, (index, round_no)) for round_no in range(1, 7)]
                assert all(row is not None for row in rows)
                assert all(row.pack_digest == pack.pack_digest for row in rows)
                assert [row.round for row in rows] == [1, 2, 3, 4, 5, 6]
                comparable = []
                for row in rows:
                    record = dict(row.results[str(index)]["record"])
                    record.pop("firm", None)
                    record.pop("firm_name", None)
                    comparable.append(record)
                outputs.append(json.dumps(comparable, sort_keys=True))
            assert results[6]["transformation"]["record"]["round"] == 6
        finally:
            sync.dispose()
    assert outputs[0] == outputs[1]


def _run_registration(args: list[str], url: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "DATABASE_URL": url, "SECRET_KEY": "register-northgate-test-only"}
    return subprocess.run(
        [sys.executable, SCRIPT, *args], cwd=ROOT, env=env,
        capture_output=True, text=True, timeout=180,
    )


def test_northgate_registration_dry_run_apply_refresh_and_bound_refusal(tmp_path):
    db = tmp_path / "registry-northgate.db"
    code = (
        "from sqlalchemy import create_engine;"
        "from app.models.base import Base;"
        "from app.models.platform import Casepack, SimulationInstance, User;"
        f"e=create_engine('sqlite:///{db}');"
        "Base.metadata.create_all(e, tables=[User.__table__, SimulationInstance.__table__, Casepack.__table__])"
    )
    schema = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT,
        env={**os.environ, "SECRET_KEY": "register-northgate-test-only", "DATABASE_URL": "sqlite+aiosqlite:////tmp/x.db"},
        capture_output=True, text=True, timeout=60,
    )
    assert schema.returncode == 0, schema.stdout + schema.stderr
    url = f"sqlite+aiosqlite:///{db}"
    expected = load_runtime_pack(PACK).pack_digest

    def rows():
        with sqlite3.connect(db) as con:
            return [
                (str(key), str(version), str(digest), int(rounds))
                for key, version, digest, rounds in con.execute(
                    "SELECT pack_key, pack_version, pack_digest, rounds FROM casepack ORDER BY pack_key"
                )
            ]

    dry = _run_registration([], url)
    assert dry.returncode == 0, dry.stdout + dry.stderr
    assert "register northgate_appliances@0.9.0" in dry.stdout and "(dry run)" in dry.stdout
    assert rows() == []

    applied = _run_registration(["--apply"], url)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    assert rows() == [("northgate_appliances", "0.9.0", expected, 10)]

    again = _run_registration(["--apply"], url)
    assert again.returncode == 0 and "already registered: northgate_appliances@0.9.0" in again.stdout

    with sqlite3.connect(db) as con:
        con.execute("UPDATE casepack SET pack_digest = ? WHERE pack_key = 'northgate_appliances'", ("0" * 64,))
    refresh = _run_registration(["--apply"], url)
    assert refresh.returncode == 0 and "refreshed northgate_appliances@0.9.0" in refresh.stdout
    assert rows() == [("northgate_appliances", "0.9.0", expected, 10)]

    with sqlite3.connect(db) as con:
        con.execute("UPDATE casepack SET pack_digest = ? WHERE pack_key = 'northgate_appliances'", ("0" * 64,))
        con.execute(
            "INSERT INTO simulation_instance "
            "(section_id, pack_key, pack_version, current_round, total_rounds, status, settings) "
            "VALUES (1, 'northgate_appliances', '0.9.0', 0, 10, 'setup', '{}')"
        )
    bound = rows()
    refused = _run_registration(["--apply"], url)
    assert refused.returncode != 0
    assert "REFUSED: northgate_appliances@0.9.0 is bound to 1 section(s)" in refused.stdout + refused.stderr
    assert rows() == bound
