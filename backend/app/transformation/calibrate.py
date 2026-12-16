"""Pack-level calibration for the 10-round transformation model.

The reviewable settings live in ``transformation.yaml``. This module runs the pack's
archetype scripts through the real engine, checks design/10's target bands and ordering,
and prints the settings that produced them. It never edits a pack and never changes a
student-visible value; use ``scripts/build_transformation_content.py`` to regenerate the
pack after changing the reference constants.
"""

from __future__ import annotations

from typing import Any

from app.transformation.model import DecisionError, run_scripts

MIXES = {
    "N=2 demo": ["competent", "median"],
    "N=6 mixed": ["competent", "competent", "median", "median", "negligent", "negligent"],
    "N=10 mixed": ["competent", "competent", "competent", "median", "median", "median", "median",
                   "negligent", "negligent", "negligent"],
    "N=10 all competent": ["competent"] * 10,
    "N=10 all median": ["median"] * 10,
}


def calibration_settings(content: dict[str, Any]) -> dict[str, Any]:
    """The authored settings a pack-level calibration changes, in one read-only view."""
    return {
        "budget_per_round": content["budget_per_round"],
        "market": dict(content["market"]),
        "plant": dict(content["plant"]),
        "unit_run_cost": content["unit_costs"]["base"],
        "supplier_base_per_team": content["suppliers"]["base_per_team"],
        "data_errors": dict(content["data"]["entities"]),
        "data_actions": {key: content["data"][key] for key in (
            "audit_cost", "cleanse_cost", "cleanse_factor", "cleanse_floor", "cleanse_stop",
            "ungoverned_drift", "error_ceiling", "dq_floor", "dq_slope",
        )},
        "starting_kpis": {
            key: {"start": spec["start"], "best": spec["best"], "scale": spec["scale"]}
            for key, spec in content["scoring"]["kpis"].items()
        },
        "kpi_rules": {
            key: {"base": rule["base"], "best": rule["best"]}
            for key, rule in content["kpis"]["rules"].items()
        },
        "perspective_weights": dict(content["scoring"]["perspectives"]),
    }


def _late(team: Any, key: str, rounds: slice = slice(5, 10)) -> float:
    values = [row[key] for row in team.kpi_hist[rounds]]
    return sum(values) / len(values) if values else 0.0


def _check(checks: list[dict[str, Any]], label: str, passed: bool, detail: str = "") -> None:
    checks.append({"label": label, "passed": bool(passed), "detail": detail})


def check_calibration(content: dict[str, Any]) -> dict[str, Any]:
    """Run the pack through the engine and return results plus the target checks."""
    runs = {label: run_scripts(content, scripts) for label, scripts in MIXES.items()}
    checks: list[dict[str, Any]] = []

    m6 = runs["N=6 mixed"]
    c, md, g = (m6.teams[i] for i in (0, 2, 4))
    _check(checks, "N=6 revenue bands: competent $175-225M, median $130-170M, negligent $85-125M",
           175 <= c.rev <= 225 and 130 <= md.rev <= 170 and 85 <= g.rev <= 125,
           f"competent {c.rev:.1f}, median {md.rev:.1f}, negligent {g.rev:.1f}")

    c10 = runs["N=10 mixed"].teams[0].rev
    _check(checks, "N=10 scaling: competent revenue within 2% of N=6",
           abs(c.rev - c10) / c.rev < 0.02, f"N=6 {c.rev:.2f}, N=10 {c10:.2f}")

    allc = runs["N=10 all competent"].teams[0].rev
    _check(checks, "all-competent section: every team at or above $130M", allc >= 130, f"${allc:.1f}M")

    for key, higher in (
        ("K11_yield", True), ("K8_on_time", True), ("K15_ap_match", True),
        ("NPS", True), ("DQ_index", True), ("K18_uptime", True),
        ("K16_close_days", False), ("K6_churn", False), ("op_margin", True),
    ):
        values = [_late(m6.teams[i], key) for i in (0, 2, 4)]
        passed = values[0] > values[1] > values[2] if higher else values[0] < values[1] < values[2]
        _check(checks, f"R6-R10 ordering competent > median > negligent: {key}", passed,
               ", ".join(f"{value:.3f}" for value in values))

    _check(checks, "negligent revenue declines at least 15% from R1 to R10",
           g.rows[-1][7] < g.rows[0][7] * 0.85, f"R1 ${g.rows[0][7]:.2f}M -> R10 ${g.rows[-1][7]:.2f}M")
    _check(checks, "supplier squeeze hits negligent in some round R6-R10",
           any(row[4] < row[3] - 0.5 for row in g.rows[5:]))
    lost = sum(row[1] - row[5] for row in c.rows[3:7]) / sum(row[1] for row in c.rows[3:7])
    _check(checks, "positive disappointment: competent loses >=5% of demand in R4-R7 to under-planning",
           lost >= 0.05, f"{lost:.1%}")
    perfect = run_scripts(content, MIXES["N=6 mixed"], perfect_forecast=True).teams[0]
    _check(checks, "planning matters: perfect forecasting lifts competent revenue by >=3%",
           perfect.rev >= 1.03 * c.rev, f"{perfect.rev / c.rev - 1:.1%}")
    ap = [row["K15_ap_match"] for row in g.kpi_hist]
    _check(checks, "AI-on-dirty-data risk: negligent AP match falls after invoice ML (R10 < R8)",
           ap[9] < ap[7], f"R8 {ap[7]:.3f} -> R10 {ap[9]:.3f}")

    overspend = [{"round": 1, "buy": key, "rollout": "none", "train": 0.0, "licences": 1.0, "cutover": "bigbang"}
                 for key in ("sap", "hybrid_erp", "custom_erp")]
    trial = {**content, "scripts": {**content["scripts"], "_overspend": overspend}}
    try:
        run_scripts(trial, ["_overspend", "median"])
        rejected = False
    except DecisionError as exc:
        rejected = "over budget" in str(exc)
    _check(checks, "over-budget script is refused", rejected)

    results = {}
    for label, section in runs.items():
        rows = []
        for team, script in zip(section.teams, MIXES[label]):
            rows.append({
                "script": script,
                "revenue": round(team.rev, 3),
                "operating_profit": round(team.op, 3),
                "firm_score": round(float(team.kpi_hist[-1]["firm_score"]), 4),
            })
        results[label] = rows
    return {"settings": calibration_settings(content), "results": results,
            "checks": checks, "passed": all(item["passed"] for item in checks)}


def format_report(report: dict[str, Any]) -> str:
    settings = report["settings"]
    m, p = settings["market"], settings["plant"]
    lines = [
        "Transformation pack calibration",
        f"  budget per round: ${settings['budget_per_round']:.2f}M",
        f"  market: price ${m['price0']:.3f}M/MWh, decline {m['price_decline']:.1%}/round, "
        f"growth {m['volume_growth']:.1%}/round, team base {m['team_base_mwh']:.0f} MWh, "
        f"incumbents {m['incumbent_slots']:g} slots/team",
        f"  plant: capacity {p['capacity0']:.0f} MWh, material ${p['material_cost0']:.3f}M/MWh, "
        f"conversion ${p['conversion_fixed']:.2f}M, unit run cost ${settings['unit_run_cost']:.2f}M/round",
        "  starting data errors: " + ", ".join(f"{key} {value:.0%}" for key, value in settings["data_errors"].items()),
        "  perspective weights: " + ", ".join(f"{key} {value:.2f}" for key, value in settings["perspective_weights"].items()),
        "",
        "Archetype results",
    ]
    for label, rows in report["results"].items():
        lines.append(f"  {label}:")
        for row in rows:
            lines.append(
                f"    {row['script']:10s} cumulative revenue ${row['revenue']:6.1f}M  "
                f"operating profit ${row['operating_profit']:5.1f}M  final firm score {row['firm_score']:.3f}"
            )
    lines.append("")
    lines.append("Target checks")
    for check in report["checks"]:
        detail = f"  ({check['detail']})" if check["detail"] else ""
        lines.append(f"  [{'pass' if check['passed'] else 'FAIL'}] {check['label']}{detail}")
    lines.append("")
    lines.append("CALIBRATION TARGETS MET" if report["passed"] else "CALIBRATION TARGETS MISSED")
    return "\n".join(lines)
