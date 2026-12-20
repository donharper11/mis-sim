"""Calibration and regression harness for the 0.9.0 competitive model.

Runs the authored rival scripts through the pure engine, verifies competitive ordering,
non-dominance, viability, KPI discrimination and explanation reconstruction, and returns
a report that the CLI and tests print. It never edits a pack and never touches 0.7/0.8.
"""
from __future__ import annotations

from typing import Any

from app.transformation import competition_explain as explain
from app.transformation.competition import new_section, run_round

SCENARIOS = {
    "benchmark_4": ["competent_cost_leadership", "competent_differentiation",
                    "competent_intimacy", "misaligned_cost_leader"],
    "cost_vs_weak": ["competent_cost_leadership", "misaligned_cost_leader", "median", "negligent"],
    "diff_vs_weak": ["competent_differentiation", "competent_intimacy", "median", "negligent"],
    "intimacy_vs_cost": ["competent_intimacy", "competent_cost_leadership", "median", "negligent"],
    "mixed_6": ["competent_cost_leadership", "competent_cost_leadership", "competent_differentiation",
                "competent_intimacy", "median", "negligent"],
}
ALIGNED = ("competent_cost_leadership", "competent_differentiation", "competent_intimacy")
MISALIGNED = "misaligned_cost_leader"


def script_decisions(content: dict[str, Any], script: str, round_no: int) -> list[dict[str, Any]]:
    return [{key: value for key, value in row.items() if key != "round"}
            for row in content["scripts"][script] if int(row["round"]) == round_no]


def run_scripted_section(content: dict[str, Any], names: list[str], rounds: int = 10):
    block = content["competition"]
    specs = [{"key": name, "name": name, "strategy": "cost_leadership", "objectives": []} for name in names]
    section = new_section(block, specs)
    rounds = min(rounds, int(block["meta"]["rounds"]))
    for t in range(1, rounds + 1):
        run_round(section, {name: script_decisions(content, name, t) for name in names})
    return section


def run_scenarios(content: dict[str, Any]) -> dict[str, Any]:
    return {label: run_scripted_section(content, names) for label, names in SCENARIOS.items()}


def _check(checks: list[dict[str, Any]], label: str, passed: bool, detail: str = "") -> None:
    checks.append({"label": label, "passed": bool(passed), "detail": detail})


def calibration_settings(content: dict[str, Any]) -> dict[str, Any]:
    block = content["competition"]
    return {
        "pack_version": content.get("version"),
        "rounds": content["rounds"],
        "strategies": sorted(block["strategies"]),
        "objectives": sorted(block["objectives"]),
        "unit_groups": {key: dict(row) for key, row in block["unit_groups"].items()},
        "segments": [{"key": seg["key"], "base_units": seg["base_units"],
                      "growth_max": seg.get("market_growth_max"), "beta": seg["beta"]}
                     for seg in block["segments"]],
        "suppliers": {"total_capacity_base": block["suppliers"]["total_capacity_base"],
                      "capacity_growth": block["suppliers"]["capacity_growth"]},
        "kpi_scales": {key: {"perspective": spec["perspective"], "weight": spec["weight"],
                             "low": spec["low"], "high": spec["high"]}
                       for key, spec in block["kpis"].items()},
        "options": len(block["options"]), "addons": len(block["addons"]),
        "programs": sorted(block["programs"]), "hires": sorted(block["hires"]),
        "scripts": sorted(content["scripts"]),
    }


def _winner(section) -> str:
    return max(section.teams, key=lambda team: team.records[-1]["firm_score"]).key


def _final_scores(section) -> dict[str, float]:
    return {team.key: team.records[-1]["firm_score"] for team in section.teams}


def _assert_record_invariants(checks: list[dict[str, Any]], label: str, section) -> float:
    worst_balance = 0.0
    worst_bridge = 0.0
    worst_share = 0.0
    for team in section.teams:
        for round_index, record in enumerate(team.records, start=1):
            bs = record["balance_sheet"]
            cf = record["cash_flow"]
            worst_balance = max(worst_balance, abs(bs["assets"] - (bs["liabilities"] + bs["equity"])))
            if not bs["balanced"] or not cf["reconciles"] or record["budget_left"] < -1e-6:
                _check(checks, f"{label}: statements tie for {team.key} R{round_index}", False,
                       f"balanced={bs['balanced']} cf={cf['reconciles']} budget={record['budget_left']}")
                return worst_bridge
            for bridge in ("score",):
                worst_bridge = max(worst_bridge, float(record["bridges"][bridge]["check"]))
            for bridge in ("share", "demand", "pl"):
                check_value = (record["bridges"][bridge]["total"]["check"] if bridge == "share"
                               else record["bridges"][bridge]["check"])
                worst_bridge = max(worst_bridge, float(check_value))
            for seg_bridge in record["bridges"]["share"]["segments"].values():
                worst_bridge = max(worst_bridge, abs(float(seg_bridge["residual"])))
            for unit in record["units"].values():
                worst_share = max(worst_share, abs(unit["adoption"] + unit["workaround_share"] - 1.0))
    _check(checks, f"{label}: statements and budget invariants", True, f"worst BS residual {worst_balance:.2e}")
    _check(checks, f"{label}: explanation bridges reconstruct actuals", worst_bridge < 1e-6,
           f"worst bridge check {worst_bridge:.2e}")
    _check(checks, f"{label}: internal work shares close", worst_share < 1e-9,
           f"worst work-share residual {worst_share:.2e}")
    return worst_bridge


def check_competition_calibration(content: dict[str, Any]) -> dict[str, Any]:
    """Run calibrated scripted scenarios and return checks + measurements."""
    checks: list[dict[str, Any]] = []
    runs = run_scenarios(content)
    block = content["competition"]

    # --- baseline parity ---------------------------------------------------
    probe = new_section(block, [
        {"key": "a", "name": "A", "strategy": "cost_leadership", "objectives": ["operational_excellence"]},
        {"key": "b", "name": "B", "strategy": "differentiation", "objectives": ["innovation"]},
        {"key": "c", "name": "C", "strategy": "customer_supplier_intimacy", "objectives": ["customer_supplier_intimacy"]},
    ])
    baseline_scores = [team.baseline_score["firm_score"] for team in probe.teams]
    _check(checks, "Baseline normalized index is identical for identical starting profiles",
           max(baseline_scores) - min(baseline_scores) < 1e-9, f"scores={[round(s, 4) for s in baseline_scores]}")

    # --- scenario invariants ----------------------------------------------
    worst_bridge = 0.0
    worst_share_conservation = 0.0
    for label, section in runs.items():
        worst_bridge = max(worst_bridge, _assert_record_invariants(checks, label, section))
        for seg in (seg["key"] for seg in section.pack["segments"]):
            total = sum(section.prev_shares[actor][seg] for actor in section.prev_shares)
            worst_share_conservation = max(worst_share_conservation, abs(total - 1.0))
    _check(checks, "Closed customer pools: shares sum to 1 for every actor and segment",
           worst_share_conservation < 1e-9, f"worst residual {worst_share_conservation:.2e}")

    # --- alignment vs misalignment ----------------------------------------
    bench = _final_scores(runs["benchmark_4"])
    margin = min(bench[name] for name in ALIGNED) - bench[MISALIGNED]
    _check(checks, "Aligned strategy/objective portfolios beat the misaligned cost leader by >= 0.05",
           margin >= 0.05, f"alignment margin {margin:.4f}; scores={ {k: round(v, 4) for k, v in bench.items()} }")

    # --- ordering vs median and negligent ---------------------------------
    for label, aligned_name in (("cost_vs_weak", "competent_cost_leadership"),
                                ("diff_vs_weak", "competent_differentiation"),
                                ("intimacy_vs_cost", "competent_intimacy")):
        scores = _final_scores(runs[label])
        aligned_score = scores[aligned_name]
        median_score = scores["median"]
        negligent_score = scores["negligent"]
        _check(checks, f"{label}: aligned team beats median and negligent",
               aligned_score > median_score + 0.10 and median_score > negligent_score + 0.08,
               f"{aligned_name}={aligned_score:.4f}, median={median_score:.4f}, negligent={negligent_score:.4f}")

    # --- no strategy dominance --------------------------------------------
    winners = {label: _winner(section) for label, section in runs.items()}
    aligned_winners = {winner for winner in winners.values() if winner in ALIGNED}
    _check(checks, "No single strategy dominates: each aligned strategy wins at least one scenario",
           set(ALIGNED) <= aligned_winners, f"winners={winners}")
    _check(checks, "No script wins every scenario",
           len(set(winners.values())) >= 2, f"unique winners={sorted(set(winners.values()))}")

    # --- viability and KPI discrimination ---------------------------------
    viability_details = []
    viable = True
    for label, section in runs.items():
        for team in section.teams:
            if team.key not in ALIGNED:
                continue
            baseline_margin = float(team.baseline_kpis.get("op_margin", 0.0))
            last4 = [float(record["kpis"]["op_margin"]) for record in team.records[-4:]]
            avg_last = sum(last4) / len(last4) if last4 else -1.0
            if baseline_margin <= 0 or avg_last <= 0:
                viable = False
            if any(record.get("survival_warning") for record in team.records):
                viable = False
            viability_details.append(f"{label}/{team.key}: baseline {baseline_margin:.1%}, last4 {avg_last:.1%}")
    _check(checks, "Competent aligned profiles keep viable operating margins without emergency debt",
           viable, "; ".join(viability_details[:4]))

    bench_section = runs["benchmark_4"]
    final_scores = sorted(_final_scores(bench_section).values())
    _check(checks, "Firm-score spread distinguishes leader/contender/follower bands",
           final_scores[-1] - final_scores[0] >= 0.08,
           f"min={final_scores[0]:.4f} max={final_scores[-1]:.4f}")
    interior_ok = True
    interior_ratio = 1.0
    for team in bench_section.teams:
        record = team.records[-1]
        indices = list(record["kpi_indices"].values())
        interior = sum(1 for idx in indices if 1e-6 < idx < 1 - 1e-6) / len(indices)
        interior_ratio = min(interior_ratio, interior)
        if interior < 0.5:
            interior_ok = False
    _check(checks, "KPI scales discriminate rather than clipping every measure at 0 or 1",
           interior_ok, f"minimum interior KPI fraction {interior_ratio:.2f}")

    # --- diagnostics coverage across scripted runs ------------------------
    needed = {
        "Lag:": "in-flight lag",
        "Strategy coherence": "strategy/objective coherence",
        "Low strategy fit": "low option strategy fit",
        "Unused capability": "unused capability capacity",
        "Stockout": "stockout",
        "Supplier constraint": "supplier constraint",
        "Supplier market tight": "supplier tightness",
        "Outgunned": "rival outpace",
        "Floor/ceiling": "KPI flooring/ceiling",
    }
    seen: set[str] = set()
    for section in runs.values():
        for team in section.teams:
            for record in team.records:
                for note in explain.diagnostics(block, record):
                    for prefix in needed:
                        if prefix in note:
                            seen.add(prefix)
    missing = [needed[key] for key in needed if key not in seen]
    _check(checks, "Explanation diagnostics fire for lag, coherence, fit, capacity, stockout, supply, outpace and clipping",
           not missing, f"missing={missing}")

    # --- pack content no-cosmetic coverage --------------------------------
    all_caps = {cap for option in content["options"].values() for cap in option["caps"]}
    all_caps |= {cap for addon in content["decision_fields"]["addons"].values() for cap in addon["caps"]}
    pref_caps = {cap for prefs in block["unit_cap_prefs"].values() for cap in prefs}
    program_effects_ok = all(
        any(float(row.get(field, 0) or 0) > 0 for field in
            ("capture_bonus", "adoption_bonus", "alignment_bonus", "lead_reduction",
             "change_capacity_bonus", "trust_bonus", "turnover_bonus"))
        or bool(row.get("kpi_effects")) or row.get("governance_drift_multiplier") is not None
        for row in block["programs"].values()
    )
    hire_effects_ok = all(
        float(row.get("support_hours", 0) or 0) > 0 or float(row.get("change_capacity_bonus", 0) or 0) > 0
        or bool(row.get("capability_bonus")) for row in block["hires"].values()
    )
    coverage_ok = (len(block["options"]) == 42 and len(content["options"]) == 42
                   and len(block["unit_groups"]) == 9 and len(block["addons"]) == 5
                   and all_caps <= pref_caps and program_effects_ok and hire_effects_ok
                   and set(block["programs"]) >= set(content["programs"]["items"]))
    _check(checks, "All options, units, add-ons, programmes and hires are authored with real effects",
           coverage_ok,
           f"options={len(block['options'])} units={len(block['unit_groups'])} addons={len(block['addons'])} "
           f"programs={len(block['programs'])} hires={len(block['hires'])}")

    return {
        "passed": all(check["passed"] for check in checks),
        "checks": checks,
        "scores": {label: {key: round(value, 5) for key, value in _final_scores(section).items()}
                   for label, section in runs.items()},
        "winners": winners,
        "settings": calibration_settings(content),
    }
