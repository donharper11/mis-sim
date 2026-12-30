"""WIRE-02: pure competitive engine invariants, causality and no-cosmetic coverage."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import competition_explain as explain
from app.transformation.competition import (
    DecisionError,
    OptionState,
    new_section,
    run_round,
    run_section,
    section_from_state,
    section_to_state,
    flex_operations,
)

PACK_090 = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation_090"
_CONTENT = None


def content() -> dict:
    global _CONTENT
    if _CONTENT is None:
        _CONTENT = load_runtime_pack(PACK_090).transformation["competition"]
    return copy.deepcopy(_CONTENT)


def buy(option: str, **kwargs) -> dict:
    base = {
        "op": "buy", "option": option, "rollout": "basic", "train": 1.0, "licences": 1.0,
        "cutover": "phased", "addons": {}, "redesign": 0, "rights": 0, "sponsor": 0,
        "power_users": 0, "incentives": 0, "project_team": 0,
    }
    base.update(kwargs)
    return base


def data(action: str, entity: str) -> dict:
    return {"op": "data", "action": action, "entity": entity}


def program(key: str, target: str | None = None) -> dict:
    item = {"op": "program", "program": key}
    if target is not None:
        item["target"] = target
    return item


def team_spec(key: str = "alpha", strategy: str = "cost_leadership",
              objectives: list[str] | None = None) -> dict:
    return {"key": key, "name": key.title(), "strategy": strategy,
            "objectives": list(objectives or ["operational_excellence", "improved_decision_making"])}


def run(teams: list[dict], script: dict[int, dict[str, list[dict]]], rounds: int,
        pack: dict | None = None, effects: dict[int, dict[str, dict]] | None = None):
    pack = pack or content()
    section = new_section(pack, copy.deepcopy(teams))
    out = []
    for t in range(1, rounds + 1):
        out.append(run_round(section, script.get(t, {}), (effects or {}).get(t)))
    return section, out


TEAMS3 = [
    team_spec("t1", "cost_leadership", ["operational_excellence", "improved_decision_making"]),
    team_spec("t2", "differentiation", ["innovation", "customer_supplier_intimacy"]),
    team_spec("t3", "customer_supplier_intimacy", ["customer_supplier_intimacy", "operational_excellence"]),
]

SCRIPT3 = {
    1: {
        "t1": [buy("cloud", rollout="basic", cutover="bigbang"), buy("integration", rollout="basic", cutover="bigbang")],
        "t2": [buy("salesforce", rollout="basic", cutover="bigbang")],
        "t3": [buy("supplier_exchange", rollout="basic", cutover="bigbang"),
               buy("edi", rollout="basic", cutover="bigbang")],
    },
    2: {
        "t1": [buy("siemens_mes", rollout="role", cutover="bigbang")],
        "t2": [buy("customer_value_platform", rollout="basic", cutover="bigbang")],
        "t3": [buy("customer_value_platform", rollout="basic", cutover="bigbang")],
    },
    3: {
        "t1": [buy("hybrid_erp", rollout="basic", cutover="bigbang")],
    },
}


def test_conservation_statements_and_bridges():
    pack = content()
    section, out = run(TEAMS3, SCRIPT3, rounds=5)
    assert all(0.0 < team.baseline_score["firm_score"] < 1.0 for team in section.teams)
    for t, recs in enumerate(out, start=1):
        # Client-side conservation: shares over all actors sum to 1 per segment.
        for seg in pack["segments"]:
            sk = seg["key"]
            total = sum(section.prev_shares[actor.key][sk] for actor in section.all_actors())
            assert abs(total - 1.0) < 1e-9, (t, sk, total)
        supplier_caps = {}
        allocations = {}
        for team_key, record in recs.items():
            bs = record["balance_sheet"]
            assert bs["balanced"], (t, team_key)
            assert abs(bs["assets"] - (bs["liabilities"] + bs["equity"])) < 1e-6
            assert record["cash_flow"]["reconciles"]
            assert abs(record["trial_balance_sum"]) < 1e-6
            assert record["budget_left"] >= -1e-7
            assert all(value == value for value in record["kpis"].values())
            assert all(value == value for value in record["kpis"].values())
            for bridge in ("score",):
                assert record["bridges"][bridge]["check"] < 1e-6
            assert record["bridges"]["share"]["total"]["check"] < 1e-6
            assert record["bridges"]["demand"]["check"] < 1e-6
            assert record["bridges"]["pl"]["check"] < 1e-6
            for seg_bridge in record["bridges"]["share"]["segments"].values():
                assert abs(seg_bridge["residual"]) < 1e-6
            assert len(record["units"]) == 9
            for unit in record["units"].values():
                assert abs(unit["adoption"] + unit["workaround_share"] - 1.0) < 1e-9
            for skey, row in record["suppliers"].items():
                supplier_caps[skey] = row["capacity"]
                allocations[skey] = allocations.get(skey, 0.0) + row["allocation"]
            assert record["ledger_entries"]
            assert "explanations" in record
            # Deterministic record is JSON-safe.
            json.dumps(record)
        for skey, cap in supplier_caps.items():
            assert allocations[skey] <= cap + 1e-6
            total_want = next(iter(recs.values()))["suppliers"][skey]["total_want"]
            if total_want >= cap - 1e-9:
                assert abs(allocations[skey] - cap) < 1e-5


def test_baseline_equal_and_alignment_beats_misalignment():
    aligned = team_spec("aligned", "cost_leadership", ["operational_excellence", "improved_decision_making"])
    misaligned = team_spec("misaligned", "cost_leadership", ["innovation", "customer_supplier_intimacy"])
    script = {
        1: {
            "aligned": [buy("siemens_mes", rollout="role", cutover="bigbang")],
            "misaligned": [buy("innovation_lab", rollout="basic", cutover="bigbang"),
                           buy("servitization_platform", rollout="basic", cutover="bigbang"),
                           buy("customer_value_platform", rollout="basic", cutover="bigbang")],
        },
        2: {
            "aligned": [buy("hybrid_erp", rollout="basic", cutover="bigbang")],
        },
        4: {
            "aligned": [buy("integration", rollout="basic", cutover="bigbang"),
                        buy("warehouse", rollout="basic", cutover="bigbang")],
        },
        5: {
            "aligned": [buy("bi_olap", rollout="basic", cutover="bigbang")],
        },
    }
    section, out = run([aligned, misaligned], script, rounds=6)
    base = [team.baseline_score["firm_score"] for team in section.teams]
    assert abs(base[0] - base[1]) < 1e-9
    final = out[-1]
    assert final["aligned"]["firm_score"] > final["misaligned"]["firm_score"] + 0.02
    assert final["aligned"]["coherence"]["objective_coherence"] > final["misaligned"]["coherence"]["objective_coherence"] + 0.2
    assert max(meta["strategy_fit"] for meta in final["misaligned"]["option_meta"].values()) < \
        max(meta["strategy_fit"] for meta in final["aligned"]["option_meta"].values())


def test_zero_sum_share_shift_and_no_spillover():
    teams = [
        team_spec("a", "cost_leadership", ["operational_excellence"]),
        team_spec("b", "cost_leadership", ["operational_excellence"]),
    ]
    script = {1: {"a": [buy("salesforce", rollout="role", cutover="phased",
                            redesign=60, rights=100, sponsor=60, power_users=60, incentives=40)]}}
    _sec_c, out_c = run(teams, {}, rounds=2)
    _sec_t, out_t = run(teams, script, rounds=2)
    assert out_t[1]["a"]["share"] > out_c[1]["a"]["share"] + 1e-4
    assert out_t[1]["b"]["share"] < out_c[1]["b"]["share"] - 1e-4
    # A's gain is roughly B's loss + incumbent loss; all shares still sum to 1.
    assert out_t[1]["a"]["share"] - out_c[1]["a"]["share"] > 0
    assert out_t[1]["b"]["share"] - out_c[1]["b"]["share"] < 0


def test_flex_band_worked_cases():
    a = flex_operations(300, 300, 400, 0, 500, 0.20)
    assert (a["flex_up"], a["production"], a["sold"], a["lost"], a["fill"]) == pytest.approx((60, 360, 360, 40, 0.9))
    b = flex_operations(300, 300, 200, 0, 500, 0.20)
    assert b["flex_down"] == pytest.approx(60)
    assert b["production"] == pytest.approx(240)
    assert b["sold"] == pytest.approx(200)
    assert b["lost"] == pytest.approx(0)
    assert b["end_inventory"] == pytest.approx(40)
    assert b["sold"] == pytest.approx(200)  # no spillover: B cannot sell A's shortfall


def test_strategy_veins_and_objective_coherence():
    outs = {}
    for strategy in ("cost_leadership", "differentiation"):
        teams = [team_spec("alpha", strategy, ["operational_excellence", "improved_decision_making"])]
        script = {1: {"alpha": [buy("siemens_mes", rollout="role", cutover="phased", redesign=40, rights=100)]}}
        _sec, out = run(teams, script, rounds=4)
        outs[strategy] = out[-1]["alpha"]
    cl, df = outs["cost_leadership"], outs["differentiation"]
    assert cl["coherence"]["objective_coherence"] > df["coherence"]["objective_coherence"] + 0.2
    assert cl["capabilities"]["production_execution"] > df["capabilities"]["production_execution"]
    assert cl["price_factor"] != df["price_factor"]
    assert cl["firm_score"] != df["firm_score"]

    scores = {}
    for label, objectives in (
        ("single", ["operational_excellence"]),
        ("spread", ["operational_excellence", "improved_decision_making", "customer_supplier_intimacy"]),
        ("mismatch", ["innovation"]),
    ):
        teams = [team_spec("alpha", "cost_leadership", objectives)]
        _sec, out = run(teams, {}, rounds=1)
        scores[label] = out[0]["alpha"]["coherence"]["objective_coherence"]
    assert scores["single"] == pytest.approx(1.0)
    assert scores["single"] > scores["spread"] > scores["mismatch"]
    assert scores["mismatch"] < 0.2


def test_gates_unlocks_overbudget_and_atomic_refusal():
    pack = content()
    # Objective gate
    section = new_section(pack, [team_spec("alpha", "cost_leadership", ["innovation"])])
    with pytest.raises(DecisionError):
        run_round(section, {"alpha": [buy("process_automation_kit")]})
    # Unlock: ai_invoice needs an ERP live
    section = new_section(pack, [team_spec("alpha")])
    with pytest.raises(DecisionError):
        run_round(section, {"alpha": [buy("ai_invoice")]})
    # Unlock: ml_forecast needs warehouse/lake + integration and clean data
    with pytest.raises(DecisionError):
        run_round(section, {"alpha": [buy("ml_forecast")]})
    # Over budget (+ atomic refusal)
    before = copy.deepcopy(section_to_state(section))
    with pytest.raises(DecisionError) as caught:
        run_round(section, {"alpha": [buy("sap", rollout="basic", cutover="bigbang"),
                                      buy("hybrid_erp", rollout="basic", cutover="bigbang")]})
    assert "over transformation budget" in str(caught.value)
    assert section_to_state(section) == before
    assert section.round_no == 0


def _after_buy(option: str = "siemens_mes", rounds: int = 4, pack: dict | None = None, **kwargs):
    teams = [team_spec("alpha")]
    script = {1: {"alpha": [buy(option, **kwargs)]}}
    _section, out = run(teams, script, rounds=rounds, pack=pack)
    return out[-1]["alpha"], out[0]["alpha"]


def test_no_cosmetic_buy_fields():
    base, base_r1 = _after_buy()
    trained, trained_r1 = _after_buy(train=1.0, rollout="basic")
    untrained, untrained_r1 = _after_buy(train=0.2, rollout="basic")
    assert trained["kpis"]["trained"] > untrained["kpis"]["trained"]
    assert trained["units"]["operations"]["ease"] > untrained["units"]["operations"]["ease"]
    assert trained_r1["income_statement"]["change_expense"] > untrained_r1["income_statement"]["change_expense"]

    rollout_role, _ = _after_buy(rollout="role")
    rollout_none, _ = _after_buy(rollout="none")
    assert rollout_role["units"]["operations"]["ease"] > rollout_none["units"]["operations"]["ease"] + 1e-4
    assert rollout_role["units"]["operations"]["adoption"] >= rollout_none["units"]["operations"]["adoption"]

    phased, _ = _after_buy(cutover="phased")
    bigbang, _ = _after_buy(cutover="bigbang")
    assert phased["units"]["operations"]["ease"] > bigbang["units"]["operations"]["ease"] + 1e-4
    assert phased["units"]["operations"]["switching"] < bigbang["units"]["operations"]["switching"] - 1e-4
    assert phased["income_statement"]["depreciation"] > bigbang["income_statement"]["depreciation"]

    no_assets, _ = _after_buy(redesign=0, rights=0, sponsor=0, power_users=0, incentives=0)
    redesign, _ = _after_buy(redesign=100)
    rights, _ = _after_buy(rights=100)
    sponsor, _ = _after_buy(sponsor=100)
    power, _ = _after_buy(power_users=100)
    incentives, _ = _after_buy(incentives=100)
    project, _ = _after_buy(project_team=100)
    assert redesign["capabilities"]["production_execution"] > no_assets["capabilities"]["production_execution"] + 1e-4
    assert rights["capabilities"]["production_execution"] > no_assets["capabilities"]["production_execution"] + 1e-4
    assert sponsor["units"]["operations"]["trust"] > no_assets["units"]["operations"]["trust"] + 1e-4
    assert incentives["units"]["operations"]["trust"] > no_assets["units"]["operations"]["trust"] + 1e-4
    assert power["units"]["operations"]["ease"] > no_assets["units"]["operations"]["ease"] + 1e-4
    assert power["units"]["operations"]["change_load"] < no_assets["units"]["operations"]["change_load"] - 1e-4
    assert project["support_hours"] > no_assets["support_hours"] + 1e-4
    assert project["units"]["operations"]["ease"] > no_assets["units"]["operations"]["ease"] + 1e-4

    standard, _ = _after_buy(tier="standard")
    premium, _ = _after_buy(tier="premium")
    basic_tier, _ = _after_buy(tier="basic")
    assert premium["income_statement"]["depreciation"] > standard["income_statement"]["depreciation"] > \
        basic_tier["income_statement"]["depreciation"]
    assert premium["capabilities"]["production_execution"] > standard["capabilities"]["production_execution"] > \
        basic_tier["capabilities"]["production_execution"]

    lic_full, lic_r1 = _after_buy(licences=1.0)
    lic_low, lic_low_r1 = _after_buy(licences=0.05)
    assert lic_low["units"]["operations"]["adoption"] < lic_full["units"]["operations"]["adoption"] - 1e-4
    assert lic_low_r1["income_statement"]["change_expense"] < lic_r1["income_statement"]["change_expense"]

    short, short_r1 = _after_buy(training_hours=2, training_practice=0, training_coach=0)
    deep, deep_r1 = _after_buy(training_hours=40, training_practice=100, training_coach=100)
    assert deep_r1["income_statement"]["change_expense"] > short_r1["income_statement"]["change_expense"]
    assert deep["units"]["operations"]["ease"] > short["units"]["operations"]["ease"] + 1e-4
    assert deep["kpis"]["trained"] > short["kpis"]["trained"]


@pytest.mark.parametrize("addon,option", [
    ("automation", "siemens_mes"),
    ("analytics", "salesforce"),
    ("integration", "integration"),
    ("security", "cloud"),
    ("mobile_portal", "salesforce"),
])
def test_all_five_addons_matter(addon, option):
    base, base_r1 = _after_buy(option=option, rounds=3, rollout="role", cutover="phased")
    with_addon, add_r1 = _after_buy(option=option, rounds=3, rollout="role", cutover="phased",
                                    addons={addon: 100})
    assert with_addon["capabilities"] != base["capabilities"]
    assert add_r1["balance_sheet"]["systems_gross"] > base_r1["balance_sheet"]["systems_gross"]


def test_data_actions_and_existing_training_matter():
    teams = [team_spec("alpha")]
    _s, none = run(teams, {}, rounds=3)
    _s, governed = run(teams, {1: {"alpha": [data("govern", "vendor")]}}, rounds=3)
    assert none[-1]["alpha"]["kpis"]["dq_index"] < governed[-1]["alpha"]["kpis"]["dq_index"]
    _s, cleansed = run(teams, {1: {"alpha": [data("cleanse", "vendor")]}}, rounds=1)
    _s, base1 = run(teams, {}, rounds=1)
    assert cleansed[0]["alpha"]["kpis"]["dq_index"] > base1[0]["alpha"]["kpis"]["dq_index"] + 1e-4
    assert cleansed[0]["alpha"]["income_statement"]["change_expense"] > base1[0]["alpha"]["income_statement"]["change_expense"]
    _s, audited = run(teams, {1: {"alpha": [data("audit", "vendor")]}}, rounds=1)
    assert audited[0]["alpha"]["supplier_evidence"]["compliance"] > base1[0]["alpha"]["supplier_evidence"]["compliance"] + 1e-4
    assert audited[0]["alpha"]["units"]["operations"]["trust"] > base1[0]["alpha"]["units"]["operations"]["trust"] + 1e-4
    _s, trained = run(teams, {1: {"alpha": [{"op": "train_existing", "target": "email", "train": 1.0}]}}, rounds=1)
    assert trained[0]["alpha"]["kpis"]["trained"] > base1[0]["alpha"]["kpis"]["trained"] + 0.5
    assert trained[0]["alpha"]["income_statement"]["change_expense"] > base1[0]["alpha"]["income_statement"]["change_expense"]


def test_all_hire_kinds_non_cosmetic_and_support_constraint():
    # Support constraint: base hours 1, two live systems in round 3.
    tight = content()
    tight["constants"]["support"]["base_hours"] = 1
    script_base = {1: {"alpha": [buy("kingdee", rollout="role", cutover="phased"),
                                  buy("siemens_mes", rollout="role", cutover="phased")]}}
    script_hire = copy.deepcopy(script_base)
    script_hire[1]["alpha"].append({"op": "hire", "kind": "support", "units": 1})
    _s, without = run([team_spec("alpha")], script_base, rounds=3, pack=copy.deepcopy(tight))
    _s, with_hire = run([team_spec("alpha")], script_hire, rounds=3, pack=copy.deepcopy(tight))
    assert with_hire[-1]["alpha"]["support_ratio"] > without[-1]["alpha"]["support_ratio"] + 0.1
    assert with_hire[-1]["alpha"]["units"]["operations"]["adoption"] > without[-1]["alpha"]["units"]["operations"]["adoption"] + 1e-4

    # Each hire role adds cost and a real capability/support effect.
    probes = {
        "support": ("cloud", "support_hours"),
        "integration": ("integration", "data_integration"),
        "developer": ("siemens_mes", "production_execution"),
        "data_engineer": ("warehouse", "data_store"),
    }
    for kind, (option, cap) in probes.items():
        base_script = {1: {"alpha": [buy(option, rollout="role", cutover="phased")]}}
        hire_script = copy.deepcopy(base_script)
        hire_script[1]["alpha"].append({"op": "hire", "kind": kind, "units": 1})
        _s, no_hire = run([team_spec("alpha")], base_script, rounds=4)
        _s, hired = run([team_spec("alpha")], hire_script, rounds=4)
        a, b = no_hire[-1]["alpha"], hired[-1]["alpha"]
        assert b["support_hours"] > a["support_hours"] or b["capabilities"].get(cap, 0) > a["capabilities"].get(cap, 0)
        assert b["income_statement"]["it_opex"] > a["income_statement"]["it_opex"]


def test_programmes_are_not_cosmetic():
    teams = [team_spec("alpha", "differentiation", ["innovation", "customer_supplier_intimacy"])]
    # Capture bonus programmes targeting a go-live or a unit.
    base_cloud = {1: {"alpha": [buy("cloud", rollout="role", cutover="phased")]}}
    _s, no_prog = run(teams, base_cloud, rounds=2)
    for prog_key, target, cap in (
        ("process_redesign_sprint", "cloud", "it_monitoring"),
        ("vendor_implementation_partner", "cloud", "it_monitoring"),
    ):
        script = copy.deepcopy(base_cloud)
        script[1]["alpha"].append(program(prog_key, target))
        _s, out = run(teams, script, rounds=2)
        assert out[1]["alpha"]["capabilities"][cap] > no_prog[1]["alpha"]["capabilities"][cap] + 1e-6, prog_key

    base_crm = {1: {"alpha": [buy("salesforce", rollout="role", cutover="phased")]}}
    _s, no_crm = run(teams, base_crm, rounds=2)
    script = copy.deepcopy(base_crm)
    script[1]["alpha"].append(program("decision_rights_workshop", "sales_marketing"))
    _s, out = run(teams, script, rounds=2)
    assert out[1]["alpha"]["capabilities"]["customer_360"] > no_crm[1]["alpha"]["capabilities"]["customer_360"] + 1e-6

    for prog_key in ("executive_roadshow", "power_user_bootcamp"):
        target = None if prog_key == "executive_roadshow" else "sales_marketing"
        script = copy.deepcopy(base_crm)
        script[1]["alpha"].append(program(prog_key, target))
        _s, out = run(teams, script, rounds=2)
        unit = "sales_marketing"
        assert out[1]["alpha"]["units"][unit]["adoption"] > no_crm[1]["alpha"]["units"][unit]["adoption"] + 1e-6

    # Alignment programme: innovation challenge lifts objective coherence when objectives fit.
    script = {1: {"alpha": [program("innovation_challenge")]}}
    _s, no_align = run(teams, {}, rounds=2)
    _s, aligned = run(teams, script, rounds=2)
    assert aligned[1]["alpha"]["coherence"]["objective_mult"] > no_align[1]["alpha"]["coherence"]["objective_mult"] + 1e-6

    # Technical college: lead reduction and turnover bonus.
    base_mes = {2: {"alpha": [buy("siemens_mes", rollout="basic", cutover="phased")]}}
    _s, plain = run(teams, base_mes, rounds=3)
    tech = copy.deepcopy(base_mes)
    tech[1] = {"alpha": [program("technical_college_partnership")]}
    _s, sped = run(teams, tech, rounds=3)
    assert sped[2]["alpha"]["capabilities"].get("production_execution", 0) > 0
    assert plain[2]["alpha"]["capabilities"].get("production_execution", 0) == 0

    # Change sprint: trust and change capacity.
    sprint = copy.deepcopy(base_crm)
    sprint[1]["alpha"].append(program("change_sprint"))
    _s, sprinted = run(teams, sprint, rounds=2)
    assert sprinted[1]["alpha"]["units"]["sales_marketing"]["trust"] > no_crm[1]["alpha"]["units"]["sales_marketing"]["trust"] + 1e-6
    assert sprinted[1]["alpha"]["units"]["sales_marketing"]["change_capacity"] > no_crm[1]["alpha"]["units"]["sales_marketing"]["change_capacity"]

    # Industry standards group: lowers ungoverned drift and adds supplier visibility.
    _s, drift = run(teams, {}, rounds=2)
    standards = {1: {"alpha": [program("industry_standards_group")]}}
    _s, governed = run(teams, standards, rounds=2)
    assert governed[1]["alpha"]["kpis"]["dq_index"] > drift[1]["alpha"]["kpis"]["dq_index"] + 1e-4
    assert governed[1]["alpha"]["supplier_evidence"]["visibility"] > drift[1]["alpha"]["supplier_evidence"]["visibility"] + 1e-4


def test_external_effects_hooks():
    script = {1: {"alpha": [buy("cloud", rollout="role", cutover="phased"),
                             buy("siemens_mes", rollout="basic", cutover="phased")]}}
    effects = {2: {"alpha": {
        "error_deltas": {"vendor": -0.05},
        "kpi_deltas": {"op_margin": 0.02},
        "customer_attr_deltas": {"quality": 0.10},
        "supplier_evidence_deltas": {"visibility": 0.20},
        "unit_trust_delta": 0.10,
        "unit_adoption_delta": 0.05,
        "change_capacity_bonus": 0.50,
        "lead_slip": {"siemens_mes": 1},
        "budget_debit": 0.05,
        "cost_events": [{"amount": 0.03, "line": "it_opex", "description": "External test cost"}],
        "notes": ["External note ok"],
    }}}
    _sec, plain = run([team_spec("alpha")], script, rounds=2)
    _sec, hooked = run([team_spec("alpha")], script, rounds=2, effects=effects)
    base, got = plain[1]["alpha"], hooked[1]["alpha"]
    assert got["decision_trace"]["external_notes"] == ["External note ok"]
    assert got["external_effects"]["notes"] == ["External note ok"]
    assert got["kpis"]["dq_index"] > base["kpis"]["dq_index"]
    assert got["kpis"]["op_margin"] != base["kpis"]["op_margin"]
    assert got["customer_attributes"]["quality"] > base["customer_attributes"]["quality"]
    assert got["supplier_evidence"]["visibility"] > base["supplier_evidence"]["visibility"]
    assert got["units"]["finance"]["trust"] > base["units"]["finance"]["trust"]
    assert got["units"]["technology"]["adoption"] > base["units"]["technology"]["adoption"]
    assert got["units"]["finance"]["change_capacity"] > base["units"]["finance"]["change_capacity"]
    assert got["support_ratio"] >= base["support_ratio"]
    assert got["budget_left"] < base["budget_left"]
    assert got["income_statement"]["it_opex"] > base["income_statement"]["it_opex"]
    # Lead slip pushes the in-flight MES go-live by one round.
    base_mes = next(row for row in base["in_flight"] if row["option"] == "siemens_mes")
    got_mes = next(row for row in got["in_flight"] if row["option"] == "siemens_mes")
    assert got_mes["go_live"] == base_mes["go_live"] + 1
    # Explanation diagnostics still work on 0.9 records.
    notes = explain.diagnostics(content(), got)
    assert any("Lag:" in note for note in notes)


def test_json_state_roundtrip_and_determinism():
    script = copy.deepcopy(SCRIPT3)
    section_a, out_a = run(TEAMS3, script, rounds=2)
    section_b, out_b = run(TEAMS3, script, rounds=2)
    assert json.dumps(out_a, sort_keys=True) == json.dumps(out_b, sort_keys=True)
    state = json.loads(json.dumps(section_to_state(section_a)))
    history = out_a  # list of round dicts aligned by round
    records_by_team = {team.key: [out_a[t][team.key] for t in range(len(out_a))] for team in section_a.teams}
    restored = section_from_state(content(), state, records_by_team=records_by_team)
    decisions3 = script.get(3, {})
    expected = run_round(section_a, copy.deepcopy(decisions3))
    actual = run_round(restored, copy.deepcopy(decisions3))
    assert json.dumps(expected, sort_keys=True) == json.dumps(actual, sort_keys=True)
    assert section_to_state(section_a) == section_to_state(restored)


def _seed_live_options(pack: dict, firm, option_key: str) -> None:
    """Seed prerequisite options live at zero cost so every option can be exercised legally."""
    option = pack["options"][option_key]
    for group in option.get("requires_live") or []:
        req = group[0]
        if req in firm.options:
            continue
        spec = pack["options"][req]
        firm.options[req] = OptionState(
            key=req, decision={}, purchased_round=0, go_live=1, gross_cost=0.0,
            pending_installment=0.0, pending_rounds=0, it_opex=0.0, addon_caps={},
            rollout="role", cutover="bigbang", train=1.0, redesign=0, rights=0, sponsor=0,
            power_users=0, incentives=0, addons={}, service_life=8,
            family_mix=dict(spec["family_mix"]), caps={cap: 0.0 for cap in spec["caps"]},
            change_load=float(spec["change_load"]), unit_scope=dict(spec["unit_scope"]),
            depreciation_per_round=0.0,
        )
    for entity in (option.get("max_error") or {}):
        firm.err[entity] = 0.01


def test_all_42_options_purchasable_and_effectful():
    pack = content()
    option_keys = sorted(pack["options"])
    assert len(option_keys) == 42
    checked = 0
    for key in option_keys:
        option = pack["options"][key]
        gate = option.get("objective_gate")
        if isinstance(gate, str):
            objectives = [gate]
        elif isinstance(gate, dict):
            objectives = list(gate.get("all_of") or gate.get("any_of") or [])
        else:
            objectives = []
        objectives = objectives or ["operational_excellence", "improved_decision_making"]
        objectives = objectives[:3]
        teams = [team_spec("alpha", "cost_leadership", objectives)]
        lead = int(option["lead"])
        rounds = lead + 1
        # Seed the same prerequisites in control and treatment so only the bought option differs.
        control = new_section(copy.deepcopy(pack), copy.deepcopy(teams))
        target = new_section(copy.deepcopy(pack), copy.deepcopy(teams))
        _seed_live_options(pack, control.teams[0], key)
        _seed_live_options(pack, target.teams[0], key)
        control_records = []
        target_records = []
        for round_no in range(1, rounds + 1):
            control_records.append(run_round(control, {}))
            decision = {"alpha": [buy(key, rollout="role", cutover="bigbang", train=1.0)]} if round_no == 1 else {}
            target_records.append(run_round(target, decision))
        base_rec = control_records[-1]["alpha"]
        live_rec = target_records[-1]["alpha"]
        assert key in target.teams[0].options and target.teams[0].options[key].go_live <= rounds, key
        assert target.teams[0].budget_left >= -1e-7, key
        assert live_rec["cap_offer"] != base_rec["cap_offer"] or live_rec["units"] != base_rec["units"], key
        assert live_rec["income_statement"] != base_rec["income_statement"] or live_rec["units"] != base_rec["units"], key
        checked += 1
    assert checked == 42



def test_company_opening_portfolios_genuine_baseline_and_profile_rules():
    from app.transformation import competition_scoring as scoring
    from app.transformation.competition import (
        INCUMBENT_OPENING_TARGET_SHARE,
        OPENING_COMPANY_NAMES,
        _effective_segment_presence,
        strategy_affinity,
    )
    pack = content()
    names = list(OPENING_COMPANY_NAMES)
    assert names == ["Ampfield Energy", "Cellmark Power", "Northstar Cell Works",
                     "Kestrel Batteries", "Helio Storage", "Brimstone Cells"]
    specs = [{"key": str(i), "name": name, "strategy": "cost_leadership", "objectives": []}
             for i, name in enumerate(names)]
    section = new_section(pack, specs)
    # Different raw market positions and cost structures.
    assert len({round(team.start_share, 6) for team in section.teams}) >= 5
    assert len({round(team.start_revenue, 4) for team in section.teams}) >= 5
    assert len({round(team.baseline_kpis["cost_kwh"], 2) for team in section.teams}) >= 5
    assert len({team.cost_multiplier for team in section.teams}) >= 4
    # Different segment strengths; Northstar has the sole-source innovation product.
    for team in section.teams:
        assert len(set(round(team.start_shares[seg], 6) for seg in team.start_shares)) == 4
    northstar = next(team for team in section.teams if team.name == "Northstar Cell Works")
    assert northstar.segment_offers["innovation_ev"]["exclusive"] is True
    assert northstar.start_shares["innovation_ev"] > northstar.start_shares["volume_oem"] * 5

    def incumbent_opening_share(sec) -> float:
        total = sum(sec.prev_potential.values())
        return sum(
            sum(sec.prev_shares[inc.key][sk] * sec.prev_potential[sk] for sk in sec.prev_potential) / total
            for inc in sec.incumbents
        )

    # Genuine opening baseline: same scorecard as rounds, no baseline-only index shift.
    # An empty opening close leaves every team's index unchanged and every profile viable.
    assert incumbent_opening_share(section) == pytest.approx(INCUMBENT_OPENING_TARGET_SHARE, abs=1e-6)
    records = run_round(section, {})
    assert len({round(record["share"], 4) for record in records.values()}) >= 5
    assert len({record["rank"] for record in records.values()}) == 6
    assert any(record["segment_offers"]["innovation_ev"]["exclusive"] for record in records.values())
    for team in section.teams:
        raw = scoring.score_record(pack, team.baseline_kpis,
                                   {"share": team.start_share, "revenue": team.start_revenue})
        assert team.baseline_score["firm_score"] == pytest.approx(raw["firm_score"], abs=1e-9)
        assert records[team.key]["firm_score"] == pytest.approx(team.baseline_score["firm_score"], abs=1e-9)
        assert records[team.key]["op_margin"] > 0

    # A two-team profiled section keeps the same target incumbent opening share and viable
    # opening margins; the old fixed 0.78 multiplier left incumbents at ~67%.
    two = new_section(pack, specs[:2])
    assert incumbent_opening_share(two) == pytest.approx(INCUMBENT_OPENING_TARGET_SHARE, abs=1e-6)
    two_records = run_round(two, {})
    for team in two.teams:
        assert two_records[team.key]["firm_score"] == pytest.approx(
            team.baseline_score["firm_score"], abs=1e-9)
        assert two_records[team.key]["op_margin"] > 0

    # Strategy affinity is applied once in clearing, not folded into segment presence.
    ampfield = next(team for team in section.teams if team.name == "Ampfield Energy")
    assert _effective_segment_presence(pack, ampfield, "volume_oem", 1.0, {}) == pytest.approx(1.0)
    affinity = strategy_affinity(pack, ampfield, "volume_oem")
    assert affinity == pytest.approx(
        0.85 + 0.30 * pack["strategies"]["cost_leadership"]["segment_affinity"]["volume_oem"])
    assert ampfield.segment_offers["volume_oem"]["presence"] > 1.0

    # Generic/calibration teams with identical profiles and strategies stay level; strategy
    # differences act causally through the genuine baseline.
    identical = new_section(pack, [
        {"key": "a", "name": "Alpha", "strategy": "cost_leadership", "objectives": []},
        {"key": "b", "name": "Beta", "strategy": "cost_leadership", "objectives": []},
    ])
    assert identical.teams[0].baseline_score["firm_score"] == pytest.approx(
        identical.teams[1].baseline_score["firm_score"])
    assert identical.teams[0].start_share == pytest.approx(identical.teams[1].start_share)
    neutral = new_section(pack, [
        {"key": "a", "name": "Alpha", "strategy": "cost_leadership", "objectives": []},
        {"key": "b", "name": "Beta", "strategy": "differentiation", "objectives": []},
    ])
    assert all(team.opening_profile == "" for team in neutral.teams)
    assert neutral.teams[0].baseline_score["firm_score"] != pytest.approx(
        neutral.teams[1].baseline_score["firm_score"])


def test_cumulative_leader_survives_a_lost_quarter():
    from app.transformation.competition_scoring import standings

    histories = {
        "steady": [{"firm_score": 0.9}, {"firm_score": 0.5, "share": 0.3}],
        "late": [{"firm_score": 0.2}, {"firm_score": 0.8, "share": 0.4}],
        "peer": [{"firm_score": 0.6}, {"firm_score": 0.4, "share": 0.2}],
    }
    board = standings(histories)
    assert board["steady"] == dict(cumulative_score=0.7, round_rank=2, rank=1)
    assert board["late"] == dict(cumulative_score=0.5, round_rank=1, rank=2)
    assert board["peer"]["rank"] == 3
