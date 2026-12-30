"""Explanation bridges and text reports for the competitive prototype."""
from __future__ import annotations

from typing import Any


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _signed(value: float, digits: int = 4) -> str:
    return f"{value:+.{digits}f}"


def _option_name(pack: dict[str, Any], key: str) -> str:
    options = pack.get("options") or {}
    if isinstance(options, dict):
        row = options.get(key) or {}
        return str(row.get("name") or key.replace("_", " ").title())
    for row in options:
        if row.get("key") == key:
            return str(row.get("name") or key.replace("_", " ").title())
    return key.replace("_", " ").title()


def _kpi_name(pack: dict[str, Any], key: str) -> str:
    return str((pack.get("kpis") or {}).get(key, {}).get("name") or key.replace("_", " ").capitalize())


def _unit_name(pack: dict[str, Any], key: str) -> str:
    return str((pack.get("unit_groups") or {}).get(key, {}).get("name") or key.replace("_", " ").title())


def _supplier_name(pack: dict[str, Any], key: str) -> str:
    for row in (pack.get("suppliers") or {}).get("list") or []:
        if row.get("key") == key:
            return str(row.get("name") or key)
    return key.replace("_", " ").title()


def diagnostics(pack: dict[str, Any], record: dict[str, Any]) -> list[str]:
    """Human-readable reasons a decision may not have moved a KPI (or moved unexpectedly)."""
    notes: list[str] = []
    score = record["bridges"]["score"]
    if record.get("in_flight"):
        items = ", ".join(f"{_option_name(pack, x['option'])} (go-live round {x['go_live']})" for x in record["in_flight"])
        notes.append(f"Lag: purchase(s) in flight, not live yet — {items}.")
    coherence = record.get("coherence", {})
    if coherence.get("objective_coherence", 1.0) < 0.65:
        notes.append(
            f"Strategy coherence: objectives fit is {coherence['objective_coherence']:.2f}; "
            "selected objectives/portfolio do not fit the declared strategy, suppressing capability use."
        )
    for opt_key, meta in record.get("option_meta", {}).items():
        if meta.get("strategy_fit", 1.0) < 0.45:
            notes.append(
                f"Low strategy fit: {_option_name(pack, opt_key)} has fit {meta['strategy_fit']:.2f} with "
                f"{(pack.get('strategies', {}).get(record['strategy'], {}) or {}).get('name', record['strategy'])}; "
                "spend yields weak capability."
            )
    # Unit constraints
    for unit_key, row in record["units"].items():
        if row.get("fatigue", 0.0) > 1e-6:
            notes.append(
                f"Change overload: {_unit_name(pack, unit_key)} load {row['change_load']:.0f} vs capacity "
                f"{row['change_capacity']:.0f} (fatigue {row['fatigue']:.2f}); adoption/trust reduced."
            )
        if row.get("stalled", 0.0) > 1e-4:
            notes.append(
                f"Adoption stalled: {_unit_name(pack, unit_key)} potential adoption {_pct(row['potential'])} "
                f"but available capacity {_pct(row['available'])}; check support hours/training/licences."
            )
        if row.get("unused", 0.0) > 0.05:
            notes.append(
                f"Unused capability capacity: {_unit_name(pack, unit_key)} available {_pct(row['available'])} "
                f"vs demand {_pct(row['potential'])} — paid capacity not consumed."
            )
    if record.get("support_ratio", 1.0) < 0.999:
        notes.append(
            f"Support constraint: support ratio {record['support_ratio']:.2f} "
            f"({record['support_need']:.0f} hours needed vs {record['support_hours']:.0f} available)."
        )
    ops = record["ops"]
    if ops["lost"] > 1e-6:
        notes.append(
            f"Stockout: potential sales {ops['demand_potential']:.1f} MWh, sold {ops['sold']:.1f}, "
            f"lost {ops['lost']:.1f} (fill {_pct(ops['fill'])}); customer disappointment hit."
        )
    if ops["end_inventory"] > max(5.0, 0.10 * max(1.0, ops["sold"])):
        notes.append(
            f"Excess inventory: {ops['end_inventory']:.1f} MWh after flex down "
            f"({ops['flex_down']:.1f}); turns {ops['inventory_turns']:.1f}, carry "
            f"${ops['carry_cost']:.2f}M."
        )
    if ops["supply_fill"] < 0.999:
        notes.append(
            f"Supplier constraint: fill {_pct(ops['supply_fill'])}; materials received "
            "limited production and on-time/delivery."
        )
    for skey, sup in record["suppliers"].items():
        if sup["tight"]:
            notes.append(
                f"Supplier market tight: {_supplier_name(pack, skey)} capacity {sup['capacity']:.0f} vs total want "
                f"{sup['total_want']:.0f}; allocation share {_pct(sup['allocation_share'])}."
            )
    # Competitive outpace
    share_bridge = record["bridges"]["share"]
    total = share_bridge["total"]
    if total["own"] > 1e-5 and total["actual_delta"] < -1e-5:
        notes.append(
            f"Outgunned: own move added {_signed(total['own'])} share points, but rivals "
            f"({_signed(total['rival_teams'])}) and incumbents ({_signed(total['incumbents'])}) "
            f"moved more; net share {_signed(total['actual_delta'])}."
        )
    elif total["rival_teams"] + total["incumbents"] < -1e-4 and abs(total["own"]) < 1e-4:
        notes.append("Rival/incumbent moves reduced your share even though your own offer was unchanged.")
    # Floor/ceiling clipping and small weights
    clipped = []
    for kpi_key, idx in record["kpi_indices"].items():
        if idx <= 1e-6 or idx >= 1 - 1e-6:
            spec = pack["kpis"].get(kpi_key, {})
            clipped.append(f"{_kpi_name(pack, kpi_key)} at its scale limit ({record['kpis'][kpi_key]:.3g})")
    if clipped:
        notes.append("Floor/ceiling: " + "; ".join(clipped[:5]) + ".")
    # Lowest contributors to score
    negative = [row for row in score["kpi_contributions"] if row["contribution"] < -0.001][:4]
    if negative:
        notes.append("Largest score drags: " + "; ".join(
            f"{_kpi_name(pack, row['kpi'])} {_signed(row['contribution'])}" for row in negative) + ".")
    return notes


def explain_score(record: dict[str, Any]) -> str:
    bridge = record["bridges"]["score"]
    lines = [
        f"Score bridge R{record['round']}: {bridge['previous_score']:.4f} -> "
        f"{bridge['current_score']:.4f} (delta {_signed(bridge['delta'])}), check={bridge['check']:.2e}",
        "  Perspective contributions: " + ", ".join(
            f"{name} {_signed(value)}" for name, value in bridge["perspective_contributions"].items()),
        "  Top KPI drivers:",
    ]
    for row in bridge["kpi_contributions"][:6]:
        lines.append(
            f"    {row['perspective']:9s} {row['kpi']:20s} raw={row['raw']:.3f} "
            f"index {row['previous_index']:.3f}->{row['index']:.3f} contrib {_signed(row['contribution'])}"
        )
    return "\n".join(lines)


def explain_share(record: dict[str, Any]) -> str:
    bridge = record["bridges"]["share"]
    lines = [f"Share bridge R{record['round']} (per segment, exact):"]
    for seg, row in bridge["segments"].items():
        lines.append(
            f"  {seg:18s} share {row['share_prev']:.4f}->{row['share']:.4f} "
            f"({_signed(row['actual_delta'])}) = own {_signed(row['own'])} "
            f"+ rival {_signed(row['rival_teams'])} + incumbent {_signed(row['incumbents'])} "
            f"+ inertia {_signed(row['inertia'])} (resid {row['residual']:.1e})"
        )
    total = bridge["total"]
    lines.append(
        f"  TOTAL share delta {_signed(total['actual_delta'])} = own {_signed(total['own'])} "
        f"+ rival {_signed(total['rival_teams'])} + incumbent {_signed(total['incumbents'])} "
        f"+ inertia {_signed(total['inertia'])} + pool/mix {_signed(total['mix_residual'])} "
        f"(check {total['check']:.1e})"
    )
    return "\n".join(lines)


def explain_ops(record: dict[str, Any]) -> str:
    ops = record["ops"]
    lines = [
        f"Operations R{record['round']}: forecast {ops['forecast']:.1f} MWh; "
        f"plan {ops['p0_planned']:.1f}; supply-limited {ops['p0_limited']:.1f}; "
        f"flex band {_pct(ops['flex_band'])} (+{ops['flex_up']:.1f}/-{ops['flex_down']:.1f}); "
        f"production {ops['production']:.1f}; demand {ops['demand_potential']:.1f}; "
        f"sold {ops['sold']:.1f}; lost {ops['lost']:.1f}; end inventory {ops['end_inventory']:.1f}; "
        f"turns {ops['inventory_turns']:.1f}; supply fill {_pct(ops['supply_fill'])}",
        f"  Price ${ops['price']:.4f}M/MWh -> revenue ${ops['revenue']:.2f}M; COGS ${ops['cogs']:.2f}M; "
        f"fixed conversion ${ops['fixed_conversion']:.2f}M; unit run ${ops['unit_run_cost']:.2f}M; "
        f"carry ${ops['carry_cost']:.2f}M; flex ${ops['flex_cost']:.2f}M",
    ]
    return "\n".join(lines)


def explain_pl(record: dict[str, Any]) -> str:
    bridge = record["bridges"]["pl"]
    lines = [f"P&L bridge R{record['round']} (delta vs previous round):"]
    for line, value in bridge.items():
        if line in ("check",):
            continue
        lines.append(f"  {line:22s} {_signed(value, 3)}")
    lines.append(f"  check={bridge['check']:.2e}")
    return "\n".join(lines)


def explain_units(record: dict[str, Any]) -> str:
    lines = [f"Internal market R{record['round']}:"]
    for unit, row in record["units"].items():
        lines.append(
            f"  {unit:16s} adoption {_pct(row['realized'] if 'realized' in row else row['adoption'])} "
            f"(potential {_pct(row['potential'])}, available {_pct(row['available'])}, "
            f"workaround {_pct(row['workaround_share'])}); appeal {row['appeal']:.2f}, "
            f"fit {row['fit']:.2f}, ease {row['ease']:.2f}, trust {row['trust']:.2f}; "
            f"change load {row['change_load']:.0f}/{row['change_capacity']:.0f} "
            f"fatigue {row['fatigue']:.2f}; stalled {_pct(row['stalled'])}, unused {_pct(row['unused'])}"
        )
    return "\n".join(lines)


def explain_suppliers(record: dict[str, Any]) -> str:
    lines = [f"Supplier clearing R{record['round']}:"]
    for skey, row in record["suppliers"].items():
        lines.append(
            f"  {skey:10s} cap {row['capacity']:.0f} total want {row['total_want']:.0f} "
            f"{'TIGHT' if row['tight'] else 'slack'}; yours {row['want']:.1f} -> "
            f"{row['allocation']:.1f} (share {_pct(row['allocation_share'])}); "
            f"standing {row['standing']:.2f}; price x{row['price_multiplier']:.3f} "
            f"(scarcity premium {row['scarcity_premium']:.2f})"
        )
    return "\n".join(lines)


def explain_attributes(record: dict[str, Any]) -> str:
    attrs = record["customer_attributes"]
    supply = record["supplier_evidence"]
    return (
        f"Evidence R{record['round']}: customer " + ", ".join(f"{k}={v:.2f}" for k, v in attrs.items())
        + " | supplier " + ", ".join(f"{k}={v:.2f}" for k, v in supply.items())
    )


def firm_report(pack: dict[str, Any], record: dict[str, Any]) -> str:
    standing = (
        f"Cumulative index {record['cumulative_score']:.4f} overall rank {record['rank']}"
        if "cumulative_score" in record else f"Rank {record.get('rank')}"
    )
    sections = [
        f"=== {record['firm_name']} R{record['round']} ({record['strategy']}; "
        f"objectives {', '.join(record['objectives'])}) ===",
        f"Firm score {record['firm_score']:.4f} {standing} "
        f"competitive {record.get('competitive_advantage', {}).get('label')} "
        f"share {_pct(record['share'])} revenue ${record['kpis']['revenue_growth']:.2f}M "
        f"op margin {_pct(record['kpis']['op_margin'])}",
        explain_attributes(record),
        explain_score(record),
        explain_share(record),
        explain_ops(record),
        explain_pl(record),
        explain_units(record),
        explain_suppliers(record),
    ]
    notes = diagnostics(pack, record)
    if notes:
        sections.append("Why the needle moved / did not move:")
        sections.extend(f"  - {note}" for note in notes)
    return "\n".join(sections)
