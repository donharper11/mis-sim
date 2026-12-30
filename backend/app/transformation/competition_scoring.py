"""BSC normalization, peer standing and capability value accounting."""
from __future__ import annotations

from typing import Any


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def kpi_index(pack: dict[str, Any], key: str, raw: float, firm_start: dict[str, float]) -> float:
    spec = pack["kpis"][key]
    value = float(raw)
    relative = spec.get("relative")
    if relative == "revenue":
        value = value / firm_start["revenue"] if firm_start.get("revenue") else 0.0
    elif relative == "share":
        value = value / firm_start["share"] if firm_start.get("share") else 0.0
    low, high = float(spec["low"]), float(spec["high"])
    higher = bool(spec.get("higher_is_better", True))
    if higher:
        return _clamp((value - low) / (high - low)) if high != low else 0.0
    return _clamp((low - value) / (low - high)) if high != low else 0.0


def score_record(pack: dict[str, Any], kpis: dict[str, float],
                 firm_start: dict[str, float]) -> dict[str, Any]:
    indices: dict[str, float] = {}
    grouped: dict[str, list[tuple[float, float]]] = {}
    for key, spec in pack["kpis"].items():
        if key not in kpis:
            continue
        idx = kpi_index(pack, key, kpis[key], firm_start)
        indices[key] = idx
        grouped.setdefault(spec["perspective"], []).append((float(spec["weight"]), idx))
    perspectives: dict[str, float] = {}
    for name in pack["perspectives"]:
        items = grouped.get(name, [])
        total_w = sum(weight for weight, _ in items)
        perspectives[name] = sum(weight * idx for weight, idx in items) / total_w if total_w else 0.0
    firm_score = sum(float(pack["perspectives"][name]) * perspectives[name]
                     for name in pack["perspectives"])
    return {"kpi_indices": indices, "perspectives": perspectives, "firm_score": firm_score}


def score_from_indices(pack: dict[str, Any], indices: dict[str, float]) -> dict[str, Any]:
    """Recompute perspective scores and firm score from already-normalized KPI indices."""
    grouped: dict[str, list[tuple[float, float]]] = {}
    for key, spec in pack["kpis"].items():
        if key in indices:
            grouped.setdefault(spec["perspective"], []).append((float(spec["weight"]), float(indices[key])))
    perspectives: dict[str, float] = {}
    for name in pack["perspectives"]:
        items = grouped.get(name, [])
        total_w = sum(weight for weight, _ in items)
        perspectives[name] = sum(weight * idx for weight, idx in items) / total_w if total_w else 0.0
    firm_score = sum(float(pack["perspectives"][name]) * perspectives[name]
                     for name in pack["perspectives"])
    return {"kpi_indices": dict(indices), "perspectives": perspectives, "firm_score": firm_score}


def _percentile(values: list[float], index: int) -> float:
    n = len(values)
    if n <= 1:
        return 0.5
    lower = sum(1 for value in values if value < values[index])
    equal = sum(1 for value in values if value == values[index]) - 1
    return _clamp((lower + 0.5 * equal) / (n - 1))


def standings(histories: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, Any]]:
    """Equal weight per course round. The caller supplies only competitive records."""
    active = {key: rows for key, rows in histories.items() if rows}
    scores = {key: sum(r["firm_score"] for r in rows) / len(rows) for key, rows in active.items()}

    def ranks(values):
        order = sorted(active, key=lambda k: (-values[k], -active[k][-1].get("share", 0), k))
        return {key: i for i, key in enumerate(order, 1)}

    current = ranks({key: rows[-1]["firm_score"] for key, rows in active.items()})
    overall = ranks(scores)
    return {
        key: dict(cumulative_score=scores[key], rank=overall[key], round_rank=current[key])
        for key in active
    }


def rank_teams(pack: dict[str, Any], records: list[dict[str, Any]]) -> None:
    """Set rank, peer percentiles and competitive advantage on team records."""
    if not records:
        return
    order = sorted(range(len(records)), key=lambda i: (-records[i]["firm_score"], -records[i]["share"]))
    for rank, idx in enumerate(order, start=1):
        records[idx]["rank"] = rank
    scores = [record["firm_score"] for record in records]
    shares = [record["share"] for record in records]
    margins = [record["kpis"]["op_margin"] for record in records]
    leader_at = 0.67
    contender_at = 0.33
    for index, record in enumerate(records):
        components = []
        for key, label, value, values in (
            ("firm_score", "Firm score", record["firm_score"], scores),
            ("market_share", "Market share", record["share"], shares),
            ("operating_margin", "Operating margin", record["kpis"]["op_margin"], margins),
        ):
            rank = _percentile(values, index)
            components.append({"key": key, "label": label, "value": value,
                               "percentile": round(rank, 4)})
        score = _clamp(sum(item["percentile"] for item in components) / len(components))
        level = "leader" if score >= leader_at else "contender" if score >= contender_at else "follower"
        record["competitive_advantage"] = {
            "key": level, "label": level.title(), "score": round(score, 4),
            "components": components,
        }
        record["perspective_ranks"] = {
            name: sorted((r.get("perspectives", {}).get(name, 0.0) for r in records), reverse=True).index(
                record.get("perspectives", {}).get(name, 0.0)) + 1
            for name in pack["perspectives"]
        }


def capability_value_ledger(pack: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    """Direct KPI contribution value per live option (managerial shadow values).

    Direct contributions come from the KPI formulas. Market share, supply allocation and
    cash effects are captured in the competitive/ops bridges, not double-counted here.
    """
    by_option: dict[str, dict[str, Any]] = {}
    sources = record.get("cap_sources", {})
    contribs = record.get("kpi_contributions", {})
    for kpi, cap_map in contribs.items():
        spec = pack["kpis"].get(kpi)
        if not spec:
            continue
        step = float(spec.get("step", 1.0))
        shadow = float(spec.get("shadow_value", 0.0))
        for cap, raw_delta in cap_map.items():
            option = sources.get(cap)
            if not option:
                continue
            value = abs(float(raw_delta)) / step * shadow
            row = by_option.setdefault(option, {"option": option, "direct_value": 0.0,
                                                "kpi_contributions": {}})
            row["direct_value"] += value
            row["kpi_contributions"][kpi] = row["kpi_contributions"].get(kpi, 0.0) + float(raw_delta)
    # Attach round cost of each live option (depreciation + opex + training rolled in elsewhere).
    for option_key, state in record.get("live_option_costs", {}).items():
        row = by_option.setdefault(option_key, {"option": option_key, "direct_value": 0.0,
                                                "kpi_contributions": {}})
        row["round_cost"] = state.get("depreciation", 0.0) + state.get("opex", 0.0)
        row["net_direct_value"] = row["direct_value"] - row["round_cost"]
    return by_option
