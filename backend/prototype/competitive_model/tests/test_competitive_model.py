"""Prototype invariants, competition, causality and explanation tests."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]  # backend/prototype
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from competitive_model import DecisionError, explain, load_pack, new_section, run_round, run_section  # noqa: E402
from competitive_model.model import flex_operations  # noqa: E402
from competitive_model import demo  # noqa: E402

ONE_TEAM = [{"key": "alpha", "name": "Alpha Energy", "strategy": "cost_leadership",
             "objectives": ["operational_excellence", "improved_decision_making"]}]


def buy(option, **kwargs):
    base = {"op": "buy", "option": option, "train": 1.0, "rollout": "role",
            "cutover": "phased", "redesign": 0, "rights": 0, "sponsor": 0,
            "power_users": 0, "incentives": 0}
    base.update(kwargs)
    return base


def data(action, entity):
    return {"op": "data", "action": action, "entity": entity}


def run(team_specs, script, rounds, pack=None):
    pack = pack or load_pack()
    section = new_section(pack, team_specs)
    out = run_section(section, script, rounds=rounds)
    return section, out


@pytest.fixture(scope="module")
def demo_run():
    pack = load_pack()
    section = new_section(pack, demo.DEMO_TEAMS)
    script = demo.build_script()
    out = []
    for t in range(1, 11):
        out.append(run_round(section, script.get(t, {})))
    return pack, section, out


# ---------------------------------------------------------------------------
# Conservation, ledger and accounting invariants
# ---------------------------------------------------------------------------

def test_conservation_and_statement_invariants_demo(demo_run):
    pack, section, out = demo_run
    assert len(out) == 10
    # Baseline index equal for all teams (same yardstick; different starting share is fine)
    baseline_scores = [team.baseline_score["firm_score"] for team in section.teams]
    assert max(baseline_scores) - min(baseline_scores) < 1e-9
    assert 0.35 < baseline_scores[0] < 0.50
    for round_index in range(10):
        round_no = round_index + 1
        # Shares sum to 1 for every segment (teams + incumbents) at this round
        for seg in pack["segments"]:
            sk = seg["key"]
            total = sum(team.share_history[sk][round_no] for team in section.teams)
            total += sum(inc.share_history[sk][round_no] for inc in section.incumbents)
            assert abs(total - 1.0) < 1e-9, (round_no, sk, total)
        for key, record in out[round_index].items():
            # Statements
            bs = record["balance_sheet"]
            assert bs["balanced"], (key, round_no, bs)
            assert abs(bs["assets"] - (bs["liabilities"] + bs["equity"])) < 1e-6
            assert record["cash_flow"]["reconciles"], (key, round_no)
            assert abs(record["trial_balance_sum"]) < 1e-6
            assert record["budget_left"] >= -1e-7
            for value in record["kpis"].values():
                assert value == value  # no NaN
            # Bridges exact
            assert record["bridges"]["score"]["check"] < 1e-6
            assert record["bridges"]["share"]["total"]["check"] < 1e-6
            assert record["bridges"]["demand"]["check"] < 1e-6
            assert record["bridges"]["pl"]["check"] < 1e-6
            for seg_bridge in record["bridges"]["share"]["segments"].values():
                assert abs(seg_bridge["residual"]) < 1e-6
            # Internal work share closes (new + workaround = 1)
            for unit in record["units"].values():
                assert abs(unit["adoption"] + unit["workaround_share"] - 1.0) < 1e-9
            # Supplier allocation closed within capacity
            for supplier_key in record["suppliers"]:
                cap = record["suppliers"][supplier_key]["capacity"]
                total_alloc = sum(rec["suppliers"][supplier_key]["allocation"]
                                  for rec in out[round_index].values())
                total_want = record["suppliers"][supplier_key]["total_want"]
                assert total_alloc <= cap + 1e-6
                if total_want >= cap - 1e-9:
                    assert abs(total_alloc - cap) < 1e-5, (round_no, supplier_key, total_alloc, cap)
            assert "value_ledger" in record
    # Inventory balance ties to ledger balance on the last round
    for team in section.teams:
        last = team.records[-1]
        assert abs(last["balance_sheet"]["inventory"] - team.inventory_value) < 1e-6
        assert last["budget_left"] >= -1e-7


def test_baseline_and_aligned_beats_misaligned(demo_run):
    pack, section, out = demo_run
    final = {team.key: team.records[-1] for team in section.teams}
    aligned = ["ampfield", "northstar", "cellmark"]
    for key in aligned:
        assert final[key]["firm_score"] > final["helio"]["firm_score"] + 0.03, (key, final[key]["firm_score"], final["helio"]["firm_score"])
    # Misaligned cost leader (Helio) is flagged with low coherence / low strategy fit
    helio_final = final["helio"]
    assert helio_final["coherence"]["objective_coherence"] < 0.6 or any(
        meta["strategy_fit"] < 0.5 for meta in helio_final["option_meta"].values()
    )
    # Runner-up/leader ordering uses common yardstick; ranks are 1..4 unique
    assert sorted(rec["rank"] for rec in final.values()) == [1, 2, 3, 4]


# ---------------------------------------------------------------------------
# Flex band and no spillover
# ---------------------------------------------------------------------------

def test_flex_band_worked_cases():
    # Firm A: plan 300, potential 400, band 20% -> produce 360, lost 40, fill 0.90
    a = flex_operations(300, 300, 400, 0, 500, 0.20)
    assert a["flex_up"] == pytest.approx(60.0)
    assert a["production"] == pytest.approx(360.0)
    assert a["sold"] == pytest.approx(360.0)
    assert a["lost"] == pytest.approx(40.0)
    assert a["fill"] == pytest.approx(0.90)
    # Firm B: plan 300, potential 200 -> produce 240, sell 200, inventory 40
    b = flex_operations(300, 300, 200, 0, 500, 0.20)
    assert b["flex_down"] == pytest.approx(60.0)
    assert b["production"] == pytest.approx(240.0)
    assert b["sold"] == pytest.approx(200.0)
    assert b["lost"] == pytest.approx(0.0)
    assert b["end_inventory"] == pytest.approx(40.0)
    # No spillover: B does not sell A's shortfall
    assert b["sold"] == pytest.approx(200.0)
    assert b["sold"] + a["sold"] == pytest.approx(560.0)


def test_zero_sum_share_shift():
    teams = [
        {"key": "a", "name": "A", "strategy": "cost_leadership", "objectives": ["operational_excellence"]},
        {"key": "b", "name": "B", "strategy": "cost_leadership", "objectives": ["operational_excellence"]},
    ]
    pack = load_pack()
    # Control: no decisions for two rounds
    sec_c = new_section(copy.deepcopy(pack), copy.deepcopy(teams))
    run_section(sec_c, {}, rounds=2)
    # Treatment: A buys Salesforce in round 1 (live round 2)
    script = {1: {"a": [buy("salesforce", train=1.0, rollout="role", cutover="phased",
                            redesign=60, rights=100, sponsor=60, power_users=60, incentives=40)]}}
    sec_t = new_section(copy.deepcopy(pack), copy.deepcopy(teams))
    out_t = run_section(sec_t, script, rounds=2)
    rec_a_t = out_t[1]["a"]
    rec_b_t = out_t[1]["b"]
    rec_a_c = sec_c.teams[0].records[1]
    rec_b_c = sec_c.teams[1].records[1]
    assert rec_a_t["share"] > rec_a_c["share"] + 1e-4
    assert rec_b_t["share"] < rec_b_c["share"] - 1e-4


# ---------------------------------------------------------------------------
# Strategy veins and gates
# ---------------------------------------------------------------------------

def test_strategy_declaration_changes_outcomes():
    pack = load_pack()
    outcomes = {}
    for strategy in ("cost_leadership", "differentiation"):
        teams = [{"key": "alpha", "name": "Alpha", "strategy": strategy,
                  "objectives": ["operational_excellence", "improved_decision_making"]}]
        script = {1: {"alpha": [buy("siemens_mes", train=1.0, rollout="role", cutover="phased",
                                     redesign=40, rights=100)]}}
        section, out = run(teams, script, rounds=4, pack=copy.deepcopy(pack))
        rec = out[-1]["alpha"]
        outcomes[strategy] = rec
    assert outcomes["cost_leadership"]["firm_score"] != outcomes["differentiation"]["firm_score"]
    # Cost leadership gives MES a higher strategy fit and objective coherence than differentiation
    coh_cl = outcomes["cost_leadership"]["coherence"]["objective_coherence"]
    coh_df = outcomes["differentiation"]["coherence"]["objective_coherence"]
    assert coh_cl > coh_df + 0.2
    assert outcomes["cost_leadership"]["capabilities"]["production_execution"] > \
        outcomes["differentiation"]["capabilities"]["production_execution"] * 0.99
    # Price policy differs (differentiation charges a quality/service premium at the same attributes)
    assert outcomes["cost_leadership"]["price_factor"] != outcomes["differentiation"]["price_factor"]


def test_objective_coherence_dilution_and_mismatch():
    pack = load_pack()
    scores = {}
    for label, objectives in (
        ("single", ["operational_excellence"]),
        ("spread", ["operational_excellence", "improved_decision_making", "customer_supplier_intimacy"]),
        ("mismatch", ["innovation"]),
    ):
        teams = [{"key": "alpha", "name": "Alpha", "strategy": "cost_leadership",
                  "objectives": objectives}]
        section = new_section(copy.deepcopy(pack), teams)
        rec = run_round(section, {})["alpha"]
        scores[label] = rec["coherence"]["objective_coherence"]
    assert scores["single"] > scores["spread"] > scores["mismatch"]
    assert scores["single"] == pytest.approx(1.0)
    assert scores["mismatch"] < 0.25


def test_objective_gate_and_unlock_rules():
    pack = load_pack()
    # process_kit requires operational_excellence
    teams = [{"key": "alpha", "name": "Alpha", "strategy": "cost_leadership",
              "objectives": ["innovation"]}]
    section = new_section(copy.deepcopy(pack), teams)
    with pytest.raises(DecisionError):
        run_round(section, {"alpha": [buy("process_kit")]})
    # ai_invoice requires ERP live
    teams = [{"key": "alpha", "name": "Alpha", "strategy": "cost_leadership",
              "objectives": ["operational_excellence"]}]
    section = new_section(copy.deepcopy(pack), teams)
    with pytest.raises(DecisionError):
        run_round(section, {"alpha": [buy("ai_invoice")]})
    # ml_forecast requires data store + integration live and clean data
    with pytest.raises(DecisionError):
        run_round(section, {"alpha": [buy("ml_forecast")]})
    # Over-budget decision is refused (fresh section; refusal must leave state untouched)
    fresh = new_section(copy.deepcopy(pack), teams)
    before = copy.deepcopy(fresh.__dict__)
    with pytest.raises(DecisionError):
        run_round(fresh, {"alpha": [buy("hybrid_erp", redesign=100, rights=100),
                                    buy("hybrid_mes", redesign=100, rights=100)]})
    assert fresh.round_no == 0


# ---------------------------------------------------------------------------
# No cosmetic decisions: every option field moves an outcome
# ---------------------------------------------------------------------------

def _final_after_buy(option="siemens_mes", rounds=4, pack_mut=None, **buy_kwargs):
    pack = copy.deepcopy(load_pack())
    if pack_mut:
        pack_mut(pack)
    script = {1: {"alpha": [buy(option, **buy_kwargs)]}}
    section, out = run(ONE_TEAM, script, rounds=rounds, pack=pack)
    return out[-1]["alpha"], out[0]["alpha"]


def test_buy_training_rollout_cutover_and_asset_fields_matter():
    base, base_r1 = _final_after_buy(train=0.2, rollout="role", cutover="bigbang")
    # training
    trained, trained_r1 = _final_after_buy(train=1.0, rollout="role", cutover="bigbang")
    assert trained["kpis"]["trained"] > base["kpis"]["trained"]
    assert trained["units"]["operations"]["ease"] > base["units"]["operations"]["ease"] + 1e-4
    assert trained_r1["income_statement"]["change_expense"] > base_r1["income_statement"]["change_expense"]
    # rollout approach (role vs none) at the same training share
    rollout, rollout_r1 = _final_after_buy(train=1.0, rollout="role", cutover="bigbang")
    no_rollout, no_rollout_r1 = _final_after_buy(train=1.0, rollout="none", cutover="bigbang")
    assert rollout["units"]["operations"]["ease"] > no_rollout["units"]["operations"]["ease"] + 1e-4
    assert rollout["units"]["operations"]["adoption"] >= no_rollout["units"]["operations"]["adoption"]
    assert rollout_r1["income_statement"]["change_expense"] > no_rollout_r1["income_statement"]["change_expense"]
    # cutover (phased vs bigbang) -> capex multiplier, ease and switching cost
    phased, _ = _final_after_buy(train=0.2, rollout="role", cutover="phased")
    assert phased["units"]["operations"]["ease"] > base["units"]["operations"]["ease"] + 1e-4
    assert phased["units"]["operations"]["switching"] < base["units"]["operations"]["switching"] - 1e-4
    assert phased["income_statement"]["depreciation"] > base["income_statement"]["depreciation"]
    # redesign/rights -> capture multiplier on capability offer
    no_assets, _ = _final_after_buy()
    redesign, _ = _final_after_buy(redesign=100)
    rights, _ = _final_after_buy(rights=100)
    assert redesign["capabilities"]["production_execution"] > no_assets["capabilities"]["production_execution"] + 1e-4
    assert rights["capabilities"]["production_execution"] > no_assets["capabilities"]["production_execution"] + 1e-4
    # sponsor, power users, incentives
    sponsor, _ = _final_after_buy(sponsor=100)
    power, _ = _final_after_buy(power_users=100)
    incentives, _ = _final_after_buy(incentives=100)
    assert sponsor["units"]["operations"]["trust"] > no_assets["units"]["operations"]["trust"] + 1e-4
    assert incentives["units"]["operations"]["trust"] > no_assets["units"]["operations"]["trust"] + 1e-4
    assert power["units"]["operations"]["ease"] > no_assets["units"]["operations"]["ease"] + 1e-4
    assert power["units"]["operations"]["change_load"] < no_assets["units"]["operations"]["change_load"] - 1e-4


@pytest.mark.parametrize("addon,option", [
    ("automation", "siemens_mes"),
    ("analytics", "salesforce"),
    ("integration", "integration"),
    ("security", "cloud"),
])
def test_addons_matter(addon, option):
    pack = copy.deepcopy(load_pack())
    base_script = {1: {"alpha": [buy(option, train=1.0, rollout="role", cutover="phased")]}}
    with_script = {1: {"alpha": [buy(option, train=1.0, rollout="role", cutover="phased",
                                   addons={addon: 100})]}}
    sec_base = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_base = run_section(sec_base, base_script, rounds=3)[-1]["alpha"]
    sec_add = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_add = run_section(sec_add, with_script, rounds=3)[-1]["alpha"]
    assert rec_add["capabilities"] != rec_base["capabilities"]
    # add-on costs are charged too
    assert rec_add["income_statement"]["change_expense"] + rec_add["income_statement"]["depreciation"] != \
        rec_base["income_statement"]["change_expense"] + rec_base["income_statement"]["depreciation"]


def test_data_actions_govern_cleanse_audit_matter():
    pack = load_pack()
    # govern stops drift; no action drifts after round 1
    sec_none = new_section(copy.deepcopy(pack), ONE_TEAM)
    run_section(sec_none, {}, rounds=3)
    err_none = sec_none.teams[0].err["vendor"]
    sec_gov = new_section(copy.deepcopy(pack), ONE_TEAM)
    run_section(sec_gov, {1: {"alpha": [data("govern", "vendor")]}}, rounds=3)
    err_gov = sec_gov.teams[0].err["vendor"]
    assert err_none > err_gov + 1e-4
    # cleanse reduces error and dq improves; costs money
    sec_clean = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_clean = run_section(sec_clean, {1: {"alpha": [data("cleanse", "vendor")]}}, rounds=1)[0]["alpha"]
    sec_no = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_no = run_section(sec_no, {}, rounds=1)[0]["alpha"]
    assert sec_clean.teams[0].err["vendor"] < sec_no.teams[0].err["vendor"] - 0.02
    assert rec_clean["kpis"]["dq_index"] > rec_no["kpis"]["dq_index"] + 1e-4
    assert rec_clean["income_statement"]["change_expense"] > rec_no["income_statement"]["change_expense"]
    # audit reduces error, raises compliance/trust and costs money
    sec_audit = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_audit = run_section(sec_audit, {1: {"alpha": [data("audit", "vendor")]}}, rounds=1)[0]["alpha"]
    assert sec_audit.teams[0].err["vendor"] < sec_no.teams[0].err["vendor"] - 1e-4
    assert rec_audit["supplier_evidence"]["compliance"] > rec_no["supplier_evidence"]["compliance"] + 1e-4
    assert rec_audit["units"]["operations"]["trust"] > rec_no["units"]["operations"]["trust"] + 1e-4
    assert rec_audit["income_statement"]["change_expense"] > rec_no["income_statement"]["change_expense"]


def test_train_existing_and_hire_support_matter():
    pack = load_pack()
    sec_none = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_none = run_section(sec_none, {}, rounds=1)[0]["alpha"]
    sec_train = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_train = run_section(sec_train, {1: {"alpha": [
        {"op": "train_existing", "target": "email", "train": 1.0}
    ]}}, rounds=1)[0]["alpha"]
    assert rec_none["kpis"]["trained"] == 0.0
    assert rec_train["kpis"]["trained"] == pytest.approx(1.0)
    assert rec_train["income_statement"]["change_expense"] > rec_none["income_statement"]["change_expense"]

    # Support hire matters under constrained support hours.
    def tight_support(p):
        p["constants"]["support"]["base_hours"] = 1
    script_no = {1: {"alpha": [
        buy("erp_core", train=1.0, rollout="role", cutover="phased"),
        buy("siemens_mes", train=1.0, rollout="role", cutover="phased"),
    ]}}
    script_hire = {1: {"alpha": [
        buy("erp_core", train=1.0, rollout="role", cutover="phased"),
        buy("siemens_mes", train=1.0, rollout="role", cutover="phased"),
        {"op": "hire", "kind": "support", "units": 1},
    ]}}
    pack_tight = copy.deepcopy(pack)
    tight_support(pack_tight)
    sec_a = new_section(copy.deepcopy(pack_tight), ONE_TEAM)
    rec_a = run_section(sec_a, script_no, rounds=3)[-1]["alpha"]
    sec_b = new_section(copy.deepcopy(pack_tight), ONE_TEAM)
    rec_b = run_section(sec_b, script_hire, rounds=3)[-1]["alpha"]
    assert rec_b["support_ratio"] > rec_a["support_ratio"] + 0.1
    assert rec_b["units"]["operations"]["adoption"] > rec_a["units"]["operations"]["adoption"] + 1e-4
    assert any("Support constraint" in n for n in explain.diagnostics(pack_tight, rec_a))


def test_programs_matter():
    pack = load_pack()
    # technical college: buy siemens_mes in R2 -> lives R3 with program, R4 without
    base_script = {2: {"alpha": [buy("siemens_mes")]}}
    prog_script = {1: {"alpha": [{"op": "program", "program": "technical_college_partnership"}]},
                   2: {"alpha": [buy("siemens_mes")]}}
    sec_base = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_base_r3 = run_section(sec_base, base_script, rounds=3)[-1]["alpha"]
    sec_prog = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_prog_r3 = run_section(sec_prog, prog_script, rounds=3)[-1]["alpha"]
    assert rec_prog_r3["capabilities"].get("production_execution", 0) > 0
    assert rec_base_r3["capabilities"].get("production_execution", 0) == 0
    assert any(row["option"] == "siemens_mes" for row in rec_prog_r3["in_flight"]) is False
    assert any(row["option"] == "siemens_mes" for row in rec_base_r3["in_flight"]) is True

    # change sprint: trust and change capacity rise on its active round (R2)
    script_sf = {1: {"alpha": [buy("salesforce", train=1.0, rollout="role", cutover="phased")]}}
    script_sf_sprint = {
        1: {"alpha": [buy("salesforce", train=1.0, rollout="role", cutover="phased"),
                      {"op": "program", "program": "change_sprint"}]},
    }
    sec_a = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_a = run_section(sec_a, script_sf, rounds=2)[-1]["alpha"]
    sec_b = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec_b = run_section(sec_b, script_sf_sprint, rounds=2)[-1]["alpha"]
    assert rec_b["units"]["commercial"]["trust"] > rec_a["units"]["commercial"]["trust"] + 1e-4
    assert rec_b["units"]["commercial"]["change_capacity"] > rec_a["units"]["commercial"]["change_capacity"]


# ---------------------------------------------------------------------------
# Explanation and diagnostics
# ---------------------------------------------------------------------------

def test_diagnostics_and_explanation_bridges(demo_run):
    pack, section, out = demo_run
    # Every KPI behind score bridge reconstructs the score exactly
    for round_recs in out:
        for rec in round_recs.values():
            bridge = rec["bridges"]["score"]
            assert abs(bridge["check"]) < 1e-6
            assert abs(sum(r["contribution"] for r in bridge["kpi_contributions"]) - bridge["delta"]) < 1e-6
    # In-flight lag diagnostics
    lag_rec = out[0]["ampfield"]
    assert any("Lag:" in note for note in explain.diagnostics(pack, lag_rec))
    # Stockout diagnostics on some record in the demo (tight supply / demand growth)
    stockout_seen = False
    for round_recs in out:
        for rec in round_recs.values():
            if rec["ops"]["lost"] > 1.0:
                assert any("Stockout" in note for note in explain.diagnostics(pack, rec))
                stockout_seen = True
                break
        if stockout_seen:
            break
    assert stockout_seen
    # Share bridge diagnostic text
    report = explain.firm_report(pack, out[4]["ampfield"])
    assert "Share bridge" in report and "P&L bridge" in report and "Internal market" in report


def test_change_overload_and_excess_inventory_diagnostics():
    pack = load_pack()
    pack["unit_groups"]["operations"]["change_capacity"] = 5
    script = {1: {"alpha": [
        buy("cloud", train=1.0, rollout="role", cutover="phased"),
        buy("siemens_mes", train=1.0, rollout="role", cutover="phased"),
    ]}}
    section = new_section(copy.deepcopy(pack), ONE_TEAM)
    rec = run_section(section, script, rounds=3)[-1]["alpha"]
    assert rec["units"]["operations"]["fatigue"] > 0.1
    assert any("Change overload" in note for note in explain.diagnostics(pack, rec))

    # Excess inventory: high safety-stock target relative to flex band
    pack2 = load_pack()
    pack2["constants"]["plant"]["safety_stock"] = 1.0
    section2 = new_section(copy.deepcopy(pack2), ONE_TEAM)
    rec2 = run_section(section2, {}, rounds=1)[0]["alpha"]
    assert rec2["ops"]["end_inventory"] > 0.10 * rec2["ops"]["sold"]
    assert any("Excess inventory" in note for note in explain.diagnostics(pack2, rec2))

def test_saved_strategy_and_objectives_ops_are_not_cosmetic():
    pack = load_pack()
    teams = [{"key": "alpha", "name": "Alpha", "strategy": "cost_leadership",
              "objectives": ["operational_excellence", "improved_decision_making"]}]
    # Strategy op in round 1 changes the declared strategy and moves price/share/score
    sec_a = new_section(copy.deepcopy(pack), copy.deepcopy(teams))
    rec_a = run_section(sec_a, {}, rounds=1)[0]["alpha"]
    sec_b = new_section(copy.deepcopy(pack), copy.deepcopy(teams))
    rec_b = run_section(sec_b, {1: {"alpha": [{"op": "strategy", "strategy": "differentiation"}]}}, rounds=1)[0]["alpha"]
    assert rec_b["strategy"] == "differentiation"
    assert rec_b["price_factor"] != rec_a["price_factor"]
    assert rec_b["share"] != rec_a["share"]
    assert rec_b["firm_score"] != rec_a["firm_score"]
    # Objectives op changes coherence and gate availability
    sec_c = new_section(copy.deepcopy(pack), copy.deepcopy(teams))
    rec_c = run_section(sec_c, {1: {"alpha": [{"op": "objectives", "objectives": ["operational_excellence"]}]}}, rounds=1)[0]["alpha"]
    assert rec_c["objectives"] == ["operational_excellence"]
    assert rec_c["coherence"]["objective_coherence"] > rec_a["coherence"]["objective_coherence"] + 0.1
    # Changing strategy after the free window costs money; locked from round 6
    sec_d = new_section(copy.deepcopy(pack), copy.deepcopy(teams))
    out = run_section(sec_d, {3: {"alpha": [{"op": "strategy", "strategy": "differentiation"}]}}, rounds=3)
    assert out[-1]["alpha"]["income_statement"]["change_expense"] >= 0.48 - 1e-9
    sec_e = new_section(copy.deepcopy(pack), copy.deepcopy(teams))
    with pytest.raises(DecisionError):
        run_section(sec_e, {6: {"alpha": [{"op": "strategy", "strategy": "differentiation"}]}}, rounds=6)
