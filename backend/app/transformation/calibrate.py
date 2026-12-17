"""Pack-level calibration for the 10-round transformation model.

The reviewable settings live in ``transformation.yaml``. This module runs the pack's
archetype scripts through the real engine, checks design/10's target bands and ordering,
and prints the settings that produced them. It never edits a pack and never changes a
student-visible value; use ``scripts/build_transformation_content.py`` to regenerate the
pack after changing the reference constants.
"""

from __future__ import annotations

from typing import Any

from app.transformation.model import (
    DecisionError,
    apply_decisions,
    effective_use,
    new_team,
    run_scripts,
    update_data_quality,
)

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
        "decision_fields": {
            "tiers": {key: row["label"] for key, row in content["decision_fields"]["tiers"].items()},
            "training_baseline": dict(content["decision_fields"]["training"]["baseline"]),
            "rollout_asset_costs": {key: row["cost_max"] for key, row in content["decision_fields"]["rollout_assets"].items()},
        },
    }


def _late(team: Any, key: str, rounds: slice = slice(5, 10)) -> float:
    values = [row[key] for row in team.kpi_hist[rounds]]
    return sum(values) / len(values) if values else 0.0


def _check(checks: list[dict[str, Any]], label: str, passed: bool, detail: str = "") -> None:
    checks.append({"label": label, "passed": bool(passed), "detail": detail})


def _decision_field_checks(content: dict[str, Any], checks: list[dict[str, Any]]) -> None:
    """Neutral rich fields must not move the calibrated model; chosen fields must move it safely."""
    base = {"buy": "hubspot", "rollout": "basic", "train": 0.8, "licences": 1.0, "cutover": "phased"}
    fields = content["decision_fields"]
    baseline = fields["training"]["baseline"]
    neutral = {
        **base, "tier": "standard", "addons": {},
        "training_format": baseline["format"], "training_provider": baseline["provider"],
        "training_hours": baseline["hours"], "training_practice": baseline["practice"], "training_coach": baseline["coach"],
        "rollout_redesign": 0, "rollout_rights": 0, "rollout_project_team": 0,
        "rollout_sponsor": 0, "rollout_power_users": 0, "rollout_incentives": 0,
    }

    def probe(decision: dict[str, Any]):
        team = new_team(content, "calibration")
        apply_decisions(content, team, 1, [decision])
        update_data_quality(content, team, 2)
        E, _fit = effective_use(content, team, 2)
        return team, E

    base_team, base_E = probe(base)
    neutral_team, neutral_E = probe(neutral)
    _check(checks, "neutral rich decision fields reproduce the calibrated model",
           base_team.spend == neutral_team.spend and base_E == neutral_E,
           f"spend {base_team.spend:.4f} vs {neutral_team.spend:.4f}")

    rich = {
        **neutral, "tier": "advanced",
        "addons": {"integration": 60, "analytics": 60, "automation": 50, "security": 60, "mobile_portal": 50},
        "training_format": "vendor", "training_provider": "integrator",
        "training_hours": 24, "training_practice": 70, "training_coach": 50,
        "rollout_redesign": 40, "rollout_rights": 40, "rollout_sponsor": 60,
        "rollout_power_users": 60, "rollout_incentives": 40,
    }
    rich_team, rich_E = probe(rich)
    _check(checks, "rich decision fields cost more and lift adoption and capability use",
           rich_team.spend > neutral_team.spend and rich_team.adopt["hubspot"] > neutral_team.adopt["hubspot"]
           and sum(rich_E.values()) > sum(neutral_E.values()) and rich_team.budget_left >= 0,
           f"spend +${rich_team.spend - neutral_team.spend:.3f}M, adoption {neutral_team.adopt['hubspot']:.3f}->{rich_team.adopt['hubspot']:.3f}")

    maxed = {
        **rich, "tier": "premium",
        "addons": {"integration": 100, "analytics": 100, "automation": 100, "security": 100, "mobile_portal": 100},
        "training_format": "vendor", "training_provider": "integrator",
        "training_hours": 40, "training_practice": 100, "training_coach": 100,
        "rollout_redesign": 100, "rollout_rights": 100, "rollout_project_team": 100,
        "rollout_sponsor": 100, "rollout_power_users": 100, "rollout_incentives": 100,
    }
    max_team, max_E = probe(maxed)
    _check(checks, "extreme rich-field choices stay bounded",
           all(0.0 <= value <= 1.0 for value in max_E.values()) and 0.0 <= max_team.adopt["hubspot"] <= 1.0
           and max_team.budget_left >= 0,
           f"adoption {max_team.adopt['hubspot']:.3f}, budget left ${max_team.budget_left:.2f}M")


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
    _decision_field_checks(content, checks)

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
