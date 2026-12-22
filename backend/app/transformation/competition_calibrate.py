"""Calibration and regression harness for the 0.9.0 competitive model.

Runs the authored rival scripts through the pure engine, verifies competitive ordering,
non-dominance (including segment edges for Focus Strategy), viability with explicit
emergency-debt/survival reporting for every competent firm, KPI discrimination and
explanation reconstruction. It never edits a pack and never touches 0.7/0.8.
"""
from __future__ import annotations

from typing import Any

from app.transformation import competition_explain as explain
from app.transformation.competition import new_section, run_round

# Roster entries are (team key, script name). Keys must be distinct within a section.
SCENARIOS: dict[str, list[Any]] = {
    "benchmark_4": [
        ("cost", "competent_cost_leadership"),
        ("diff", "competent_differentiation"),
        ("intimacy", "competent_intimacy"),
        ("misaligned", "misaligned_cost_leader"),
    ],
    "cost_vs_weak": [
        ("cost", "competent_cost_leadership"),
        ("misaligned", "misaligned_cost_leader"),
        ("median", "median"),
        ("negligent", "negligent"),
    ],
    "diff_vs_weak": [
        ("diff", "competent_differentiation"),
        ("intimacy", "competent_intimacy"),
        ("median", "median"),
        ("negligent", "negligent"),
    ],
    "intimacy_vs_cost": [
        ("intimacy", "competent_intimacy"),
        ("cost", "competent_cost_leadership"),
        ("median", "median"),
        ("negligent", "negligent"),
    ],
    "diff_vs_cost": [
        ("diff", "competent_differentiation"),
        ("cost", "competent_cost_leadership"),
        ("median", "median"),
        ("negligent", "negligent"),
    ],
    "focus_vs_cost": [
        ("focus", "competent_focus_strategy"),
        ("cost", "competent_cost_leadership"),
        ("median", "median"),
        ("negligent", "negligent"),
    ],
    "focus_vs_aligned": [
        ("focus", "competent_focus_strategy"),
        ("cost", "competent_cost_leadership"),
        ("diff", "competent_differentiation"),
        ("intimacy", "competent_intimacy"),
        ("median", "median"),
    ],
    "mixed_6": [
        ("cost_a", "competent_cost_leadership"),
        ("cost_b", "competent_cost_leadership"),
        ("diff", "competent_differentiation"),
        ("intimacy", "competent_intimacy"),
        ("median", "median"),
        ("negligent", "negligent"),
    ],
}
ALIGNED = (
    "competent_cost_leadership",
    "competent_differentiation",
    "competent_intimacy",
    "competent_focus_strategy",
)
MISALIGNED = "misaligned_cost_leader"


def _roster(entries: list[Any]) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for entry in entries:
        if isinstance(entry, str):
            out.append({"key": entry, "script": entry})
        elif isinstance(entry, dict):
            script = str(entry.get("script") or entry.get("key"))
            out.append({"key": str(entry.get("key") or script), "script": script})
        else:
            key, script = entry
            out.append({"key": str(key), "script": str(script)})
    return out


def script_decisions(content: dict[str, Any], script: str, round_no: int) -> list[dict[str, Any]]:
    return [{key: value for key, value in row.items() if key != "round"}
            for row in content["scripts"][script] if int(row["round"]) == round_no]


def run_scripted_section(content: dict[str, Any], roster: list[Any], rounds: int = 10):
    block = content["competition"]
    players = _roster(roster)
    specs = [{"key": p["key"], "name": p["key"], "strategy": "cost_leadership", "objectives": []}
             for p in players]
    section = new_section(block, specs)
    rounds = min(rounds, int(block["meta"]["rounds"]))
    for t in range(1, rounds + 1):
        run_round(section, {p["key"]: script_decisions(content, p["script"], t) for p in players})
    return section


def run_scenarios(content: dict[str, Any]) -> dict[str, Any]:
    return {label: run_scripted_section(content, roster) for label, roster in SCENARIOS.items()}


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
        "plant": dict(block["constants"]["plant"]),
        "kpi_scales": {key: {"perspective": spec["perspective"], "weight": spec["weight"],
                             "low": spec["low"], "high": spec["high"]}
                       for key, spec in block["kpis"].items()},
        "options": len(block["options"]), "addons": len(block["addons"]),
        "programs": sorted(block["programs"]), "hires": sorted(block["hires"]),
        "scripts": sorted(content["scripts"]),
        "scenarios": {label: _roster(roster) for label, roster in SCENARIOS.items()},
    }


def _final_scores(section) -> dict[str, float]:
    return {team.key: team.records[-1]["firm_score"] for team in section.teams}


def _roster_scripts(roster: list[Any]) -> dict[str, str]:
    return {p["key"]: p["script"] for p in _roster(roster)}


def _winner(section) -> str:
    return max(section.teams, key=lambda team: team.records[-1]["firm_score"]).key


def _segment_leaders(section) -> list[dict[str, Any]]:
    leaders = []
    for seg in section.pack["segments"]:
        key = seg["key"]
        best = max(section.teams, key=lambda team: float(team.records[-1]["shares"].get(key, 0.0)))
        leaders.append({"segment": key, "key": best.key,
                        "share": float(best.records[-1]["shares"].get(key, 0.0))})
    return leaders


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
            worst_bridge = max(worst_bridge, float(record["bridges"]["score"]["check"]))
            worst_bridge = max(worst_bridge, float(record["bridges"]["share"]["total"]["check"]))
            for bridge in ("demand", "pl"):
                worst_bridge = max(worst_bridge, float(record["bridges"][bridge]["check"]))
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
    # Compare teams with identical starting profiles, strategy and objectives. Different
    # strategies act causally through segment affinity and pricing, so their genuine
    # baseline indices are expected to differ.
    probe = new_section(block, [
        {"key": "a", "name": "A", "strategy": "cost_leadership", "objectives": ["operational_excellence"]},
        {"key": "b", "name": "B", "strategy": "cost_leadership", "objectives": ["operational_excellence"]},
        {"key": "c", "name": "C", "strategy": "cost_leadership", "objectives": ["operational_excellence"]},
    ])
    baseline_scores = [team.baseline_score["firm_score"] for team in probe.teams]
    _check(checks, "Baseline normalized index is identical for identical starting profiles",
           max(baseline_scores) - min(baseline_scores) < 1e-9, f"scores={[round(s, 4) for s in baseline_scores]}")

    # --- roster integrity and scenario invariants -------------------------
    roster_ok = True
    roster_detail = []
    for label, raw in SCENARIOS.items():
        players = _roster(raw)
        keys = [p["key"] for p in players]
        unique = len(keys) == len(set(keys))
        roster_ok = roster_ok and unique
        roster_detail.append(f"{label}={len(players)} unique={unique}")
    _check(checks, "Every scenario roster uses distinct team keys (including the 6-team gate)",
           roster_ok and len(_roster(SCENARIOS["mixed_6"])) == 6, "; ".join(roster_detail))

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
    bench_scripts = _roster_scripts(SCENARIOS["benchmark_4"])
    aligned_keys = [key for key, script in bench_scripts.items() if script in ALIGNED]
    misaligned_keys = [key for key, script in bench_scripts.items() if script == MISALIGNED]
    margin = min(bench[key] for key in aligned_keys) - max(bench[key] for key in misaligned_keys)
    _check(checks, "Aligned strategy/objective portfolios beat the misaligned cost leader by >= 0.05",
           margin >= 0.05,
           f"alignment margin {margin:.4f}; scores={ {bench_scripts[k]: round(v, 4) for k, v in bench.items()} }")

    # --- ordering vs median and negligent and focus matrix reporting ------
    weak_checks = [
        ("cost_vs_weak", "competent_cost_leadership", True),
        ("diff_vs_weak", "competent_differentiation", False),
        ("intimacy_vs_cost", "competent_intimacy", False),
        ("focus_vs_cost", "competent_focus_strategy", False),
    ]
    for label, aligned_name, strict_weak_chain in weak_checks:
        scores = _final_scores(runs[label])
        scripts = _roster_scripts(SCENARIOS[label])
        by_script = {scripts[key]: value for key, value in scores.items()}
        aligned_score = by_script[aligned_name]
        median_score = scores["median"]
        negligent_score = scores["negligent"]
        if strict_weak_chain:
            ordered = aligned_score > scores["misaligned"] > median_score > negligent_score
        else:
            ordered = aligned_score > median_score + 0.10 and median_score > negligent_score + 0.08
        _check(checks, f"{label}: aligned team beats median and negligent",
               ordered,
               f"{aligned_name}={aligned_score:.4f}, median={median_score:.4f}, negligent={negligent_score:.4f}")

    # Focus Strategy reporting: score, last-4 margin and emergency debt next to the others.
    focus_section = runs["focus_vs_cost"]
    focus_team = next(team for team in focus_section.teams if team.key == "focus")
    focus_last4 = [float(r["kpis"]["op_margin"]) for r in focus_team.records[-4:]]
    focus_margin = sum(focus_last4) / len(focus_last4)
    focus_debt = max(float(r["balance_sheet"]["emergency_debt"]) for r in focus_team.records)
    focus_scores = {key: round(value, 4) for key, value in _final_scores(focus_section).items()}
    _check(checks, "Focus Strategy is in the scenario matrix with reported score, margin and debt",
           focus_scores["focus"] > focus_scores["median"] + 0.10 and focus_margin > 0 and focus_debt <= 1e-6,
           f"focus_vs_cost scores={focus_scores}; focus last4 op margin={focus_margin:.1%}; "
           f"focus max emergency debt=${focus_debt:.4f}M; focus_vs_aligned scores="
           f"{ {k: round(v, 4) for k, v in _final_scores(runs['focus_vs_aligned']).items()} }")

    # --- no strategy dominance --------------------------------------------
    winners_keys = {label: _winner(section) for label, section in runs.items()}
    winners_scripts = {
        label: _roster_scripts(SCENARIOS[label])[key]
        for label, key in winners_keys.items()
    }
    segment_edges: dict[str, list[dict[str, Any]]] = {}
    for label, section in runs.items():
        scripts = _roster_scripts(SCENARIOS[label])
        for row in _segment_leaders(section):
            script = scripts[row["key"]]
            if script in ALIGNED:
                segment_edges.setdefault(script, []).append({
                    "scenario": label, "segment": row["segment"], "key": row["key"], "share": round(row["share"], 4),
                })
    winning_scripts = set(winners_scripts.values())
    dominance_ok = (winning_scripts <= set(ALIGNED)
                    and len(winning_scripts) >= 2
                    and all(script in winning_scripts or segment_edges.get(script) for script in ALIGNED))
    _check(checks, "No single strategy dominates: each aligned strategy wins a scenario or leads a segment",
           dominance_ok,
           f"winners={winners_scripts}; segment edges="
           f"{ {script: sorted({edge['scenario'] + ':' + edge['segment'] for edge in edges}) for script, edges in segment_edges.items()} }")
    _check(checks, "No script wins every scenario and no weak/negligent script wins any",
           len(winning_scripts) >= 2 and winning_scripts <= set(ALIGNED),
           f"unique winning strategies={sorted(winning_scripts)}")

    # --- viability with explicit emergency-debt reporting -----------------
    viability: list[dict[str, Any]] = []
    for label, section in runs.items():
        scripts = _roster_scripts(SCENARIOS[label])
        for team in section.teams:
            script = scripts[team.key]
            if script not in ALIGNED:
                continue
            baseline_margin = float(team.baseline_kpis.get("op_margin", 0.0))
            last4 = [float(record["kpis"]["op_margin"]) for record in team.records[-4:]]
            avg_last = sum(last4) / len(last4) if last4 else -1.0
            max_debt = max(float(record["balance_sheet"]["emergency_debt"]) for record in team.records)
            survival_rounds = [int(record["round"]) for record in team.records if record.get("survival_warning")]
            viability.append({
                "scenario": label, "key": team.key, "script": script,
                "baseline_op_margin": baseline_margin, "last4_op_margin": avg_last,
                "emergency_debt_max": max_debt, "survival_rounds": survival_rounds,
                "survival_warning_any": bool(survival_rounds),
            })
    viable = all(
        row["baseline_op_margin"] > 0 and row["last4_op_margin"] > 0
        and row["emergency_debt_max"] <= 1e-6 and not row["survival_warning_any"]
        for row in viability
    )
    failures = [row for row in viability if not (
        row["baseline_op_margin"] > 0 and row["last4_op_margin"] > 0
        and row["emergency_debt_max"] <= 1e-6 and not row["survival_warning_any"]
    )]
    mixed_viability = [row for row in viability if row["scenario"] == "mixed_6"]
    _check(checks, "Competent aligned profiles keep viable operating margins without emergency debt",
           viable,
           f"checked {len(viability)} competent firm-runs (including {len(mixed_viability)} in mixed_6); "
           f"failures={failures}")
    _check(checks, "6-team gate reports emergency debt and survival for every competent firm",
           len(mixed_viability) == 4 and all(
               row["emergency_debt_max"] <= 1e-6 and not row["survival_warning_any"]
               and row["last4_op_margin"] > 0 for row in mixed_viability
           ),
           "; ".join(
               f"{row['key']}({row['script']}): last4={row['last4_op_margin']:.1%}, "
               f"debt={row['emergency_debt_max']:.4f}, survival_rounds={row['survival_rounds']}"
               for row in mixed_viability
           ))

    # --- KPI discrimination ------------------------------------------------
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
        "winners": winners_scripts,
        "viability": viability,
        "dominance": {"winners": winners_scripts, "segment_edges": segment_edges},
        "focus": {"scenario": "focus_vs_cost", "scores": focus_scores,
                  "last4_op_margin": focus_margin, "emergency_debt_max": focus_debt},
        "settings": calibration_settings(content),
    }
