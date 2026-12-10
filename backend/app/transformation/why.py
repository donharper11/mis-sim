"""Causal why for the transformation model's KPIs (P2 S4, design/14).

Each step-4 KPI names the capabilities, prior KPIs, fit, drift and data quality that
produced it. Market outcomes name the quantities the round already computed. This does
not score the firm: design/10 §3.2 leaves the four-perspective headline as open work.
"""

from __future__ import annotations

from typing import Any

from app.transformation.model import dq_factor


def explain_step4(c: dict[str, Any], team: Any, t: int, E: dict[str, float], fit_avg: float) -> dict[str, dict]:
    """The same values as kpis(), plus the inputs that produced them."""
    K = c["kpis"]
    closed: dict[str, float] = {}
    out: dict[str, dict] = {}
    for name in K["order"]:
        rule = K["rules"][name]
        base, best = rule["base"], rule["best"]
        drift = K["drift"].get(name)
        drift_info = None
        if drift:
            use = E.get(drift["stopped_by"], 0.0)
            applied = use < K["drift_stop_level"]
            if applied:
                base += drift["per_round"] * (t - 1)
            drift_info = {"per_round": drift["per_round"], "stopped_by": drift["stopped_by"], "use": use, "applied": applied}
        inputs = []
        frac = 0.0
        for ref, weight in rule["weights"].items():
            if ref == "@fit_avg":
                level = max(0.0, (fit_avg - K["fit_link"]["floor"]) / K["fit_link"]["span"])
                inputs.append({"name": "fit_avg", "weight": weight, "level": level})
            elif ref.startswith("@"):
                level = closed[ref[1:]]
                inputs.append({"name": ref[1:], "weight": weight, "level": level})
            else:
                level = E.get(ref, 0.0)
                inputs.append({
                    "name": ref,
                    "weight": weight,
                    "level": level,
                    "data_quality": dq_factor(c, team, ref),
                    "entities": c["data"]["cap_entity"].get(ref),
                })
            frac += weight * level
        frac = min(1.0, frac)
        closed[name] = frac
        out[name] = {"value": base + (best - base) * frac, "inputs": inputs, "drift": drift_info}
    for risk in K["ai_risk"]:
        error = team.err[risk["entity"]]
        applied = E.get(risk["cap"], 0) > 0 and error > risk["threshold"]
        entry = out[risk["kpi"]]
        entry["ai_risk"] = {"capability": risk["cap"], "entity": risk["entity"], "error": error, "applied": applied}
        if applied:
            entry["value"] -= risk["factor"] * error * team.adopt.get(risk["adoption_option"], 0)
    nps = K["nps"]
    source = out[nps["from"]]["value"]
    out["NPS"] = {"value": round(nps["scale"] * source + nps["offset"]), "inputs": [{"name": nps["from"], "weight": 1.0, "level": source}]}
    data = c["data"]
    errors = list(team.err.values())
    out["DQ_index"] = {
        "value": sum(max(data["dq_floor"], 1 - data["dq_slope"] * err) for err in errors) / len(errors),
        "inputs": [{"name": entity, "error": err} for entity, err in team.err.items()],
    }
    return out


def explain_outcomes(
    *,
    revenue: float,
    sold: float,
    price: float,
    operating_profit: float,
    materials: float,
    conversion: float,
    demand: float,
    forecast: float,
    ordered: float,
    received: float,
    op_margin: float,
    k3: float,
    k9: float,
    k14: float,
    k17: float,
) -> dict[str, dict]:
    """Name the quantities behind the market KPIs written onto the round record."""
    def inputs(*pairs: tuple[str, float]) -> list[dict[str, float | str]]:
        return [{"name": name, "level": level} for name, level in pairs]

    return {
        "revenue": {"value": revenue, "inputs": inputs(("sold", sold), ("price", price))},
        "op_margin": {"value": op_margin, "inputs": inputs(("operating_profit", operating_profit), ("revenue", revenue))},
        "K3_cost_kwh": {"value": k3, "inputs": inputs(("materials", materials), ("conversion", conversion), ("sold", sold))},
        "K9_fill": {"value": k9, "inputs": inputs(("sold", sold), ("demand", demand))},
        "K14_supply_fill": {"value": k14, "inputs": inputs(("received", received), ("ordered", ordered))},
        "K17_fc_acc": {"value": k17, "inputs": inputs(("forecast", forecast), ("demand", demand))},
    }
