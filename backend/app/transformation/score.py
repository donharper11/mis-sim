"""Firm score for the transformation model (P2 S4).

Each perspective is the T6-weighted mean of its KPI indexes. The four perspectives
then count equally (one quarter each). That headline rule was set on 2026-12-11
because design/10 §3.2 leaves the combination open.

An index is the position between the T6 start and best when both exist. A KPI that
is already a fraction uses that fraction. A KPI with a start and no best is measured
against its start, and it cannot score above 1. K4 has a zero start and no best, so
it is reported and left out of the index; its weight is spread across the other
KPIs in its perspective.
"""

from __future__ import annotations

from typing import Any


def kpi_index(spec: dict[str, Any], value: float) -> float | None:
    scale = spec["scale"]
    if scale == "omit":
        return None
    if scale == "fraction":
        return min(1.0, max(0.0, float(value)))
    start = spec["start"]
    if scale == "gap":
        span = spec["best"] - start
        if span == 0:
            return None
        return min(1.0, max(0.0, (float(value) - start) / span))
    if scale == "ratio_to_start":
        if not start:
            return None
        return min(1.0, max(0.0, float(value) / start))
    if scale == "ratio_to_start_lower":
        if not value:
            return 0.0
        return min(1.0, max(0.0, start / float(value)))
    raise ValueError(f"unknown KPI scale {scale}")


def score_record(content: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    """Perspective indexes and the equal-weight firm score for one round record."""
    scoring = content["scoring"]
    grouped: dict[str, list[tuple[float, float]]] = {name: [] for name in scoring["perspectives"]}
    for key, spec in scoring["kpis"].items():
        if key not in record:
            continue
        point = kpi_index(spec, record[key])
        if point is None:
            continue
        grouped[spec["perspective"]].append((spec["weight"], point))
    perspectives = {}
    for name, items in grouped.items():
        weight = sum(item[0] for item in items)
        perspectives[name] = sum(item[0] * item[1] for item in items) / weight if weight else 0.0
    firm = sum(scoring["perspectives"][name] * perspectives[name] for name in scoring["perspectives"])
    return {"perspectives": perspectives, "firm": firm}
