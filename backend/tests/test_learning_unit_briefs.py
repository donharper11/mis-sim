"""PORT-01 wave 1: unit briefs come from the pack and agree with the case file and the walks."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
import yaml

from app.learning.unit_briefs import load_unit_briefs
from app.learning.walks import LearningContentError

ROOT = Path(__file__).resolve().parents[2]
QUELLIS = ROOT / "backend" / "packs" / "quellis_energy"
SOURCE = ROOT / "design" / "11-layered-flow" / "units" / "unit-briefs.json"


def test_quellis_ships_nine_briefs_matching_the_case_file():
    briefs = load_unit_briefs(QUELLIS)
    units = briefs["units"]
    assert len(units) == 9
    assert sum(u["headcount"] for u in units) == 614  # design/10 §3.1 total
    assert sum(u["system_users"] for u in units) == 273
    pack_units = set(yaml.safe_load((QUELLIS / "runtime.yaml").read_text())["people"]["units"])
    assert {u["unit"] for u in units} == pack_units - {"all_staff"}  # every business unit in the pack has a brief
    assert sum(len(u["kpis"]) for u in units) == 23  # K1..K23, each with one home unit
    hr = next(u for u in units if u["code"] == "HR")
    assert hr["processes"] == [] and hr["head"] is None and len(hr["kpis"]) == 3


def test_pack_copy_is_the_design_source():
    assert (QUELLIS / "learning" / "unit-briefs.json").read_bytes() == SOURCE.read_bytes()


def test_walk_headcounts_agree_with_the_briefs():
    headcount = {u["code"]: u["headcount"] for u in load_unit_briefs(QUELLIS)["units"]}
    for walk in ("p2p", "ptp", "o2c", "i2r"):
        data = json.loads((QUELLIS / "learning" / f"{walk}.json").read_text())
        for unit in data["units"]:
            assert unit["staff"] == headcount[unit["code"]], (walk, unit["code"])


def test_a_pack_without_briefs_has_none(tmp_path):
    assert load_unit_briefs(tmp_path)["units"] == []


@pytest.mark.parametrize("breakage", ["markup", "too_many_users", "repeat"])
def test_broken_briefs_are_refused(tmp_path, breakage):
    data = json.loads(SOURCE.read_text())
    if breakage == "markup":
        data["units"][0]["work"] = "<script>alert(1)</script>"
    elif breakage == "too_many_users":
        data["units"][0]["system_users"] = data["units"][0]["headcount"] + 1
    else:
        data["units"].append(data["units"][0])
    (tmp_path / "learning").mkdir()
    (tmp_path / "learning" / "unit-briefs.json").write_text(json.dumps(data))
    with pytest.raises(LearningContentError):
        load_unit_briefs(tmp_path)
