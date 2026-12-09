"""Quellis Energy Systems pack (design/13 Q1–Q2): valid, loadable, and a faithful port.

Quellis starts from Riverside's validated numeric skeleton under Quellis names, so the
same six-round decision plans must produce the same numbers on both packs. This guards
the generator (scripts/build_quellis_pack.py) until Q5 calibrates Quellis on its own.
"""

import importlib.util
import json
import re
from pathlib import Path

import pytest
from sqlalchemy import create_engine

from app.casepack.validate import validate_pack_dir
from app.models import host_platform as host_models
from app.models import platform as platform_models
from app.models.base import Base
from app.round import models as round_models
from app.simulation import models as simulation_models
from app.simulation.content import load_runtime_pack
from app.simulation import games
from app.simulation.games import ARCHETYPES, run_game
from app.simulation.service import initialize_state
from app.simulation.types import SheetPatchV1

ROOT = Path(__file__).parents[1]
QUELLIS = ROOT / "packs" / "quellis_energy"
RIVERSIDE = ROOT / "packs" / "riverside_grocery"

_spec = importlib.util.spec_from_file_location("build_quellis_pack", ROOT / "scripts" / "build_quellis_pack.py")
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)


def _engine(path):
    db = create_engine(f"sqlite:///{path}", future=True)
    Base.metadata.create_all(db, tables=[x.__table__ for x in (*platform_models.ALL_TABLES, *host_models.ALL_TABLES, *round_models.ALL_TABLES, *simulation_models.ALL_TABLES)])
    return db


def _canonical(value):
    """Order-free form: the engine sorts rows by key, and renamed keys sort differently."""
    if isinstance(value, dict):
        return {k: _canonical(v) for k, v in value.items()}
    if isinstance(value, list):
        return sorted((_canonical(v) for v in value), key=lambda v: json.dumps(v, sort_keys=True, default=str))
    return value


def _numbers(value, path=""):
    if isinstance(value, bool) or value is None:
        return {}
    if isinstance(value, (int, float)):
        return {path: value}
    out = {}
    if isinstance(value, dict):
        for key, child in value.items():
            out.update(_numbers(child, f"{path}/{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            out.update(_numbers(child, f"{path}/{index}"))
    return out


def test_quellis_validates_clean_and_loads():
    report = validate_pack_dir(QUELLIS)
    assert report.errors == [] and report.warnings == []
    pack = load_runtime_pack(QUELLIS)
    meta = pack.casepack.metadata
    assert (meta.pack_key, meta.display_name, meta.company.employees) == ("quellis_energy", "Quellis Energy Systems", 614)
    assert {c.key for c in pack.casepack.capabilities} == {"order_to_cash", "plan_to_produce", "record_to_report", "customer_insight", "procure_to_pay", "service", "firm_infrastructure"}


def test_quellis_wording_has_no_grocery_terms():
    labels = load_runtime_pack(QUELLIS).casepack.labels.model_dump()
    grocery = re.compile(r"\b(grocer\w*|riverside|checkouts?|point-of-sale|shopping|shoppers?|households?|aisles?|stores)\b", re.I)
    hits = [f"{section}.{key}: {text}" for section, rows in labels.items() if isinstance(rows, dict)
            for key, text in rows.items() if grocery.search(str(text))]
    assert hits == []


def test_quellis_overrides_are_facts_not_renames():
    pack = load_runtime_pack(QUELLIS).casepack
    users = {x.key: x.people_affected.count for x in pack.catalog}
    assert users["sage_300_ledger"] == 35 and users["line_terminals_2014"] == 90 and users["perimeter_firewall"] == 614
    assert "supplier" in {e.key for e in pack.entities}


def _order_preserving_build():
    """A fresh copy of the generator whose renames keep Riverside's sort order.

    The engine breaks ties by key name (e.g. graph.serving_path takes the shortest,
    then lexicographically first, path), so Quellis names legitimately change which
    node wins a tie. Appending a suffix to every renamed key keeps the order, so any
    numeric difference left can only come from a reference the rename broke."""
    spec = importlib.util.spec_from_file_location("build_quellis_pack_suffix", ROOT / "scripts" / "build_quellis_pack.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    maps = (b.CAPABILITIES, b.CATALOG, b.ROLES, b.ENTITIES, b.LEVELS, b.DRIVERS_AND_UNITS, b.EVENTS, b.LABEL_KEYS, b.WATCH, b.PERSONAS, b.UNITS)
    old_personas = dict(b.PERSONAS)
    for m in maps:
        for k in m:
            m[k] = k + "_q"
    b.TOKENS.clear()
    for m in (*maps[:-1], b.OBLIGATIONS):
        b.TOKENS.update(m)
    b.SUBSTRING.clear()
    b.SUBSTRING.update({**b.CATALOG, **b.PERSONAS})
    for section in b.LABELS.values():
        section.clear()
    b.PERSONA_TEXT = {k + "_q": b.PERSONA_TEXT[v] for k, v in old_personas.items()}
    return b


@pytest.mark.parametrize("archetype", ARCHETYPES)
def test_quellis_rename_replays_riverside_numbers(tmp_path, monkeypatch, archetype):
    """Names and wording only: every number of a six-round game must match Riverside's."""
    b = _order_preserving_build()
    skeleton = b.build(tmp_path / "skeleton", facts=False)
    riverside_fixture = games.GAME_FIXTURES["riverside_grocery"]
    decisions = tmp_path / "decisions.json"
    decisions.write_text(json.dumps(b.walk(json.loads(Path(riverside_fixture["decisions"]).read_text()))))
    renamed = b.walk({k: v for k, v in riverside_fixture.items() if k != "decisions"})
    monkeypatch.setitem(games.GAME_FIXTURES, "quellis_energy", {**renamed, "decisions": decisions})
    reports = {}
    for name, path in (("riverside", RIVERSIDE), ("quellis", skeleton)):
        db = _engine(tmp_path / f"{name}.db")
        reports[name] = run_game(db, load_runtime_pack(path), archetype, "cost_leadership", 1, 1)
        db.dispose()
    expected = _numbers(_canonical(b.walk(reports["riverside"])))
    actual = _numbers(_canonical(reports["quellis"]))
    assert expected.keys() == actual.keys()
    assert expected == actual


def test_quellis_fixture_is_riverside_renamed():
    riverside, quellis = games.GAME_FIXTURES["riverside_grocery"], games.GAME_FIXTURES["quellis_energy"]
    for key in riverside:
        if key != "decisions":
            assert build.walk(riverside[key]) == quellis[key], key
    shipped = json.loads(Path(quellis["decisions"]).read_text())
    assert shipped == build.quellis_decisions(json.loads(Path(riverside["decisions"]).read_text()))
    # Apart from the responses to Quellis-only events, the plans are Riverside's renamed.
    quellis_only = {r["event"] for rows in build.QUELLIS_RESPONSES.values() for r in rows}
    added_owners = {g["key"] for g in build.COMPETENT_GOVERNANCE}
    for row in shipped:
        for rnd in row["rounds"]:
            owners = rnd["accepted"]["replace_categories"].get("governance")
            if owners is not None:
                owners[:] = [g for g in owners if g["key"] not in added_owners]
                if not owners:
                    del rnd["accepted"]["replace_categories"]["governance"]
            rows = rnd["accepted"]["replace_categories"].get("event_response")
            if rows is not None:
                kept = [r for r in rows if r["event"] not in quellis_only]
                if kept:
                    rnd["accepted"]["replace_categories"]["event_response"] = kept
                else:
                    del rnd["accepted"]["replace_categories"]["event_response"]
    assert shipped == build.walk(json.loads(Path(riverside["decisions"]).read_text()))


@pytest.mark.parametrize("strategy", ("cost_leadership", "differentiation", "customer_supplier_intimacy", "focus_strategy"))
def test_quellis_plays_six_rounds_and_controls_trail(tmp_path, strategy):
    pack = load_runtime_pack(QUELLIS)
    final = {}
    for archetype in ARCHETYPES:
        db = _engine(tmp_path / f"{archetype}.db")
        reports = run_game(db, pack, archetype, strategy, 1, 1)
        db.dispose()
        assert len(reports) == 6
        assert all(0 <= r["score"]["firm_score"] <= 1 for r in reports)
        final[archetype] = reports[-1]["score"]["firm_score"]
    assert all(final["balanced"] > final[a] for a in ARCHETYPES if a != "balanced"), final


def test_quellis_events_come_from_the_walks():
    events = {e.key: e for e in load_runtime_pack(QUELLIS).casepack.events}
    assert {"dangerous_goods_hold", "cash_in_suspense", "two_quotes_one_order"} <= events.keys()
    assert events["cash_in_suspense"].outcomes.revenue_loss == 12767  # the o2c walk's suspense gap


def _median_plan(pack, strategy):
    """The competent plan with basic instead of full training and no process redesign or
    communication: a team that buys the same technology but does half the organisational work."""
    plans = []
    for patch in games.decision_plan("balanced", pack, strategy):
        categories = {c: [games._command_payload(x) for x in cmds] for c, cmds in patch.replace_categories.items()
                      if c not in ("process_redesign", "communication")}
        for row in categories.get("training", []):
            if row.get("option") == "full":
                row["option"] = "basic"
        plans.append(SheetPatchV1.model_validate({"version": 1, "replace_categories": categories}))
    return plans


def test_quellis_rehearsal_orders_competent_median_negligent(tmp_path):
    """Q5 rehearsal: organisational effort is graded, not a cliff (design/13 §3e)."""
    pack = load_runtime_pack(QUELLIS)
    final = {}
    for name, archetype, plans in (("competent", "balanced", None), ("median", "balanced", _median_plan(pack, "cost_leadership")),
                                   ("negligent", "all_tech_no_org", None)):
        db = _engine(tmp_path / f"{name}.db")
        final[name] = run_game(db, pack, archetype, "cost_leadership", 1, 1, plans=plans)[-1]["score"]["firm_score"]
        db.dispose()
    assert final["competent"] > final["median"] > final["negligent"], final
    assert 0.5 < final["median"] / final["competent"] < 0.95, final
    assert final["competent"] > 0.3 and final["negligent"] > 0, final  # graded, no flat zero bottom


def test_quellis_starting_margin_is_the_case_margin(tmp_path):
    """Q5 economics: before events, a team that changes nothing earns the case's 5.2% margin on $15M a round."""
    pack = load_runtime_pack(QUELLIS)
    economics = pack.casepack.metadata.economics
    db = _engine(tmp_path / "idle.db")
    first = run_game(db, pack, "do_nothing", "cost_leadership", 1, 1)[0]["financial_model"]
    db.dispose()
    assert first["revenue"] == 15_000_000
    assert (first["operating_cost"], first["benefit"]) == (economics.baseline_it_runrate, economics.baseline_benefit)
    assert first["profit_margin"] == pytest.approx(0.052 - first["event_loss"] / 15_000_000, abs=1e-6)


def test_quellis_money_is_on_the_case_scale():
    """Q5 money: a $1.5M-a-round budget; wages and the walk's $12,767 keep their real values."""
    meta = load_runtime_pack(QUELLIS).casepack.metadata
    riverside = load_runtime_pack(RIVERSIDE)
    assert meta.budget.capex_per_round == [6 * x for x in riverside.casepack.metadata.budget.capex_per_round]
    assert sum(meta.budget.capex_per_round) / meta.rounds == pytest.approx(1_500_000, rel=0.2)
    people, before = load_runtime_pack(QUELLIS).runtime.people, riverside.runtime.people
    assert people.starting_wage_per_fte == before.starting_wage_per_fte == 31000
    assert riverside.casepack.metadata.economics is None and riverside.casepack.metadata.scoring is None


def _with_hr_system(pack, product):
    """The competent plan plus an HR system bought in round 1 and rolled out when it arrives (round 3)."""
    plans = []
    for number, patch in enumerate(games.decision_plan("balanced", pack, "cost_leadership"), 1):
        categories = {c: [games._command_payload(x) for x in cmds] for c, cmds in patch.replace_categories.items()}
        if number == 1:
            categories.setdefault("application", []).append({"catalog": product, "config": "core", "key": "hr_system", "op": "buy_application",
                                                             "placement": "saas", "primary_for": None, "tco_categories": ["integration", "training"]})
        if number == 3:
            categories.setdefault("governance", []).append({"asset": "r1_hr_system", "capability": "firm_infrastructure", "key": "primary_firm", "op": "set_primary"})
            categories.setdefault("training", []).append({"asset": "r1_hr_system", "key": "train_hr", "op": "train", "option": "full"})
            categories.setdefault("process_redesign", []).append({"asset": "r1_hr_system", "choice": "redesigned", "key": "process_hr", "op": "set_process"})
        plans.append(SheetPatchV1.model_validate({"version": 1, "replace_categories": categories}))
    return plans


def test_quellis_hr_unit_and_systems():
    pack = load_runtime_pack(QUELLIS)
    assert pack.runtime.people.units["human_resources"].label == "Human resources"
    items = {item.key: item for item in pack.casepack.catalog}
    firm = next(c for c in pack.casepack.capabilities if c.key == "firm_infrastructure")
    assert "employee_records" in firm.required_roles
    for key, label, capex in (("workday_hcm", "Workday HCM (SW-132)", 350000), ("sap_successfactors", "SAP SuccessFactors (SW-133)", 300000)):
        item = items[key]
        assert (item.people_affected.org_unit, item.people_affected.count) == ("human_resources", 12)
        assert item.serves == ["firm_infrastructure"] and item.roles_filled == ["employee_records"]
        assert item.deployment_modes["saas"].capex == capex and item.deployment_modes["saas"].opex == 40000  # design/10 §6, not x6
        assert pack.casepack.labels.catalog[key] == label
    # Nothing Quellis runs at the start holds employee records (design/10: HR in spreadsheets).
    assert not any(a.source_key in items and "employee_records" in items[a.source_key].roles_filled
                   for a in initialize_state(pack, "cost_leadership").assets.values())


def test_quellis_hr_system_rollout_lifts_firm_infrastructure(tmp_path):
    """Buying an HR system and rolling it out makes firm infrastructure count; buying nothing leaves it at 0."""
    pack = load_runtime_pack(QUELLIS)
    final = {}
    for name, plans in (("without", None), ("with", _with_hr_system(pack, "workday_hcm"))):
        db = _engine(tmp_path / f"{name}.db")
        report = run_game(db, pack, "balanced", "cost_leadership", 1, 1, plans=plans)[-1]
        db.dispose()
        firm = next(c for c in report["score"]["capabilities"] if c["capability"] == "firm_infrastructure")
        final[name] = (firm["realised"], report["score"]["firm_score"], report["financial_model"]["profit_margin"])
    assert final["without"][0] == 0 and final["with"][0] > 0.4, final
    assert final["with"][1] > final["without"][1] and final["with"][2] > final["without"][2], final
