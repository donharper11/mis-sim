"""WIRE-01: 0.9.0 competitive pack content and validation.

Checks that the generated pack is a 0.8.0 superset with a complete, validated competition
block, that 0.7.0/0.8.0 stay frozen, and that planted content defects are rejected.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
from pathlib import Path

import pytest
import yaml

from app.casepack.validate import validate_pack_dir
from app.simulation.content import load_runtime_pack
from app.transformation.competition_content import validate_competition_block
from app.transformation.model import load_content

ROOT = Path(__file__).resolve().parents[1]
PACK_070 = ROOT / "packs" / "quellis_transformation"
PACK_080 = ROOT / "packs" / "quellis_transformation_080"
PACK_090 = ROOT / "packs" / "quellis_transformation_090"

_HASH_070 = "b487377d4655ba8e81cbfc918b1c96cdab7f994c238cda7166de7209eca06493"
_HASH_080 = "99e157f84e5f06f089654eb2053410fd9864a9577a34d6231688a1ac5ba3bef6"


def _spec(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_070_and_080_packs_are_frozen():
    assert _sha(PACK_070 / "transformation.yaml") == _HASH_070
    assert _sha(PACK_080 / "transformation.yaml") == _HASH_080
    assert "competition" not in yaml.safe_load((PACK_080 / "transformation.yaml").read_text())


def test_090_pack_validates_loads_and_covers_everything():
    report = validate_pack_dir(PACK_090)
    assert report.errors == [] and report.warnings == []
    pack = load_runtime_pack(PACK_090)
    meta = pack.casepack.metadata
    assert (meta.pack_key, meta.pack_version, meta.rounds) == ("quellis_transformation", "0.9.0", 10)
    content = pack.transformation
    block = content["competition"]
    assert set(block["options"]) == set(content["options"])
    assert len(block["options"]) == 42
    assert set(block["unit_groups"]) == set(content["units"]) == {
        "inbound_logistics", "operations", "outbound_logistics", "sales_marketing",
        "service", "finance", "human_resources", "technology", "procurement",
    }
    assert sum(row["users"] for row in block["unit_groups"].values()) == 273
    assert set(block["addons"]) == set(content["decision_fields"]["addons"]) == {
        "integration", "analytics", "automation", "security", "mobile_portal",
    }
    assert set(block["strategies"]) == set(content["display"]["strategy_notes"])
    assert set(block["objectives"]) == {row["key"] for row in content["objectives"]["selectable"]}
    assert len(block["segments"]) == 4
    assert len(block["suppliers"]["list"]) == 3
    assert [i["name"] for i in block["incumbents"]] == list(content["display"]["incumbents"])
    assert len(block["kpis"]) == 21
    assert set(block["hires"]) == set(content["hires"])
    assert "change_sprint" in content["programs"]["items"]
    assert "change_sprint" in block["programs"]
    # Every production capability appears in at least one unit preference and data dependency.
    all_caps = {cap for option in content["options"].values() for cap in option["caps"]}
    all_caps |= {cap for addon in content["decision_fields"]["addons"].values() for cap in addon["caps"]}
    pref_caps = {cap for prefs in block["unit_cap_prefs"].values() for cap in prefs}
    assert all_caps <= pref_caps
    assert all_caps <= set(block["data"]["cap_entity"])


def test_090_matches_generator_and_080_generator_output_is_unchanged():
    builder = _spec("build_competition_content_check", ROOT / "scripts" / "build_competition_content.py")
    content_builder = _spec("build_transformation_content_check", ROOT / "scripts" / "build_transformation_content.py")
    loaded_090 = yaml.safe_load((PACK_090 / "transformation.yaml").read_text())
    generated = builder.build_competition_block(loaded_090)
    assert generated == loaded_090["competition"]
    # 0.8 content generated from the same code path must remain byte-equivalent data to the frozen file.
    generated_080 = content_builder.content("0.8.0")
    frozen_080 = yaml.safe_load((PACK_080 / "transformation.yaml").read_text())
    assert generated_080 == frozen_080


def _mutated(block: dict) -> dict:
    content = copy.deepcopy(load_content(PACK_090))
    clone = copy.deepcopy(block)
    return content, clone


@pytest.mark.parametrize("defect,needle", [
    ("missing_option", "must cover every transformation option"),
    ("bad_unit", "must cover all production units"),
    ("bad_scope_sum", "unit_scope weights must sum to 1"),
    ("negative_constant", "must be non-negative"),
    ("capex_drift", "capex must equal"),
    ("cap_drift", "caps must equal"),
    ("unknown_pref_cap", "unknown capabilities"),
    ("missing_addon", "must cover every production add-on"),
    ("kpi_weight_sum", "must sum to 1"),
    ("cosmetic_hire", "cosmetic hire"),
    ("cosmetic_program", "cosmetic programme"),
    ("supplier_weights", "weights must sum to 1"),
    ("kpi_interval", "interval does not match"),
])
def test_validator_rejects_planted_defects(defect, needle):
    content = copy.deepcopy(load_content(PACK_090))
    block = copy.deepcopy(content["competition"])
    if defect == "missing_option":
        block["options"].pop("cloud")
    elif defect == "bad_unit":
        block["unit_groups"]["warehouse"] = copy.deepcopy(block["unit_groups"]["operations"])
        block["unit_groups"].pop("technology")
    elif defect == "bad_scope_sum":
        block["options"]["cloud"]["unit_scope"]["technology"] += 0.05
    elif defect == "negative_constant":
        block["constants"]["plant"]["conversion_fixed"] = -1
    elif defect == "capex_drift":
        block["options"]["cloud"]["capex"] += 0.1
    elif defect == "cap_drift":
        block["options"]["cloud"]["caps"]["it_monitoring"] = 0.1
    elif defect == "unknown_pref_cap":
        prefs = block["unit_cap_prefs"]["operations"]
        moved = prefs.pop("production_execution")
        prefs["not_a_cap"] = moved
    elif defect == "missing_addon":
        block["addons"].pop("mobile_portal")
    elif defect == "kpi_weight_sum":
        block["kpis"]["revenue_growth"]["weight"] += 0.05
    elif defect == "cosmetic_hire":
        block["hires"]["support"] = {**block["hires"]["support"], "support_hours": 0,
                                     "change_capacity_bonus": 0, "capability_bonus": {}}
    elif defect == "cosmetic_program":
        row = block["programs"]["industry_standards_group"]
        block["programs"]["industry_standards_group"] = {**row, "capture_bonus": 0, "adoption_bonus": 0,
                                                         "alignment_bonus": 0, "lead_reduction": 0,
                                                         "change_capacity_bonus": 0, "trust_bonus": 0,
                                                         "turnover_bonus": 0, "kpi_effects": {},
                                                         "governance_drift_multiplier": None}
    elif defect == "supplier_weights":
        block["suppliers"]["list"][0]["weights"]["visibility"] += 0.1
    elif defect == "kpi_interval":
        block["kpis"]["cost_kwh"]["high"] = 120.0
    with pytest.raises(ValueError) as caught:
        validate_competition_block(content, block)
    assert needle in str(caught.value)
