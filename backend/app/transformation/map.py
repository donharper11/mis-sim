"""Student-facing enterprise map: live estate, plan, dependencies and flows.

All nodes and edges are derived from the pack content and the team's model state.
No synthetic event counts: flow labels use real model quantities (MWh per round,
system-user pools, master entities, KPI measures) and blockers come from unlock rules.
"""

from __future__ import annotations

from typing import Any

from app.api.words import humanize
from app.transformation.objectives import gate_ok, gate_why, option_gate

SHORT_ASSET_LABELS = {
    "server_room": "PowerEdge servers",
    "server_os": "Server 2019",
    "desktops": "EliteDesk PCs",
    "phones": "Android phones",
    "plant_equipment": "Assembly robots",
    "firewall": "Firewall",
    "email": "Exchange email",
    "spreadsheets": "Excel / Access",
    "stock_database": "SQL Server",
    "erp": "Sage 300",
}

INFRA_CORE = ("integration", "mdm", "warehouse", "lake", "collab", "knowledge", "nosql_store", "sql_server", "oracle_db", "mysql", "hadoop_platform")
PLATFORM_KEYS = ("cloud", "onprem", "hybrid_plat")
ANALYTICS_KEYS = ("bi_olap", "data_mart", "ml_forecast", "ai_vision", "ai_invoice", "ai_churn",
                  "data_mining_workbench", "power_bi", "tableau", "decision_modeler", "executive_cockpit")


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _mwh(value: float) -> str:
    return f"{round(value):,} MWh / round"


def _node_tile(key: str, label: str) -> str:
    parts = [part for part in str(key).replace("-", "_").split("_") if part]
    if len(parts) > 1:
        return (parts[0][:1] + parts[1][:1]).upper()
    text = "".join(part[:1] for part in str(label).split() if part)
    return (text[:3] or str(key)[:3]).upper()


def _option_cluster(content: dict[str, Any], key: str) -> str:
    raw = content["options"][key]
    if key in PLATFORM_KEYS:
        return "platform"
    if key in INFRA_CORE:
        return "data_core"
    if raw.get("need") in (7, 8):
        return "analytics"
    return "operations"


def _option_status(content: dict[str, Any], key: str, team: Any, round_number: int,
                   current_buys: set[str], unlock_ok) -> tuple[str, str, str]:
    raw = content["options"][key]
    golive = team.golive.get(key)
    if key in current_buys:
        when = golive if golive is not None else round_number + int(raw["lead"])
        return "planned", f"Planned · goes live round {when}", ""
    if golive is not None:
        if golive <= round_number - 1:
            return "live", f"Live since round {golive}", ""
        return "planned", f"On order · goes live round {golive}", ""
    gate = option_gate(content, key)
    gate_blocked = gate is not None and not gate_ok(gate, getattr(team, "objectives", []) or [])
    ok, why = unlock_ok(content, key, team, round_number)
    if ok:
        return "available", "Available", ""
    if gate_blocked:
        return "locked", "Blocked", (gate_why(content, gate) + ". Choose it in Strategy.")
    return "locked", "Blocked", why or "Not available yet"


def _entity_names(content: dict[str, Any], key: str) -> list[str]:
    raw = content["options"][key]
    names: set[str] = set()
    entities = list(content["data"]["entities"])
    if key in {"integration", "mdm", "warehouse", "lake", "data_mart", "nosql_store", "sql_server", "oracle_db", "mysql", "hadoop_platform"}:
        names.update(entities)
    for cap in (raw.get("caps") or {}):
        dep = content["data"]["cap_entity"].get(cap)
        if dep is None:
            continue
        if dep == ["ALL"]:
            names.update(entities)
        else:
            names.update(dep)
    display = content["display"]["entities"]
    return [display[name]["name"] for name in entities if name in names]


def build_enterprise_map(
    content: dict[str, Any],
    *,
    team: Any,
    round_number: int,
    options: list[dict[str, Any]],
    history: list[tuple[int, dict[str, Any]]],
    unit_labels: dict[str, str],
    commands: list[dict[str, Any]],
    unlock_ok,
) -> dict[str, Any]:
    option_present = {row["key"]: row for row in options}
    raw_options = content["options"]
    current_buys = {str(c.get("option")) for c in commands if c.get("op") == "model_buy" and c.get("option")}
    latest = history[-1][1] if history else {}
    entities_all = [content["display"]["entities"][key]["name"] for key in content["data"]["entities"]]
    kpi_measures = len(content["scoring"]["kpis"])
    demand = float(latest.get("demand", team.last_demand or content["market"]["team_base_mwh"]))
    sold = float(latest.get("sold", demand))
    received = float(latest.get("received", team.last_order or demand))
    ordered = float(latest.get("ordered", received))

    nodes: list[dict[str, Any]] = []
    nodes_by_id: dict[str, dict[str, Any]] = {}

    def add_node(node: dict[str, Any]) -> None:
        nodes.append(node)
        nodes_by_id[node["id"]] = node

    # External world.
    for key, label, summary in (
        ("suppliers", "Suppliers", "Raw-material and component suppliers feeding inbound and production."),
        ("customers", "Customers", "Battery buyers and service customers consuming delivered product."),
        ("bank", "Bank", "Treasury, payments and working-capital flows."),
        ("regulators", "Regulators", "Safety, environmental and reporting obligations."),
    ):
        add_node({
            "id": f"external:{key}", "key": key, "label": label, "kind": "external",
            "cluster": "external", "status": "live", "status_label": "External world",
            "summary": summary, "metrics": [],
            "tile": _node_tile(key, label), "action": None, "blocker": "",
        })

    # Value-chain units.
    for unit_key, row in content["units"].items():
        label = unit_labels.get(unit_key) or humanize(unit_key)
        kpis = [content["display"]["measures"][k]["name"] for k, owner in content["display"].get("kpi_units", {}).items()
                if owner == unit_key and k in content["display"]["measures"]]
        add_node({
            "id": f"unit:{unit_key}", "key": unit_key, "label": label,
            "short_label": label.split(" (")[0], "kind": "unit",
            "cluster": "unit", "status": "live", "status_label": "Operating unit",
            "summary": f"Value-chain unit with {int(row['headcount'])} people and {int(row['pool'])} system users.",
            "metrics": [
                {"label": "People", "value": str(int(row["headcount"]))},
                {"label": "System users", "value": str(int(row["pool"]))},
                {"label": "KPIs owned", "value": str(len(kpis))},
            ],
            "entities": kpis[:4],
            "tile": _node_tile(unit_key, label), "action": None, "blocker": "",
        })

    # System nodes: inherited estate, planned/live options, shared core and locked blockers.
    selected_option_keys: list[str] = []
    for key, raw in raw_options.items():
        present = option_present.get(key, {})
        status, status_label, blocker = _option_status(content, key, team, round_number, current_buys, unlock_ok)
        include = (
            raw.get("asset_class") == "infrastructure"
            or key in current_buys
            or team.golive.get(key) is not None
            or status == "locked"
        )
        if not include:
            continue
        selected_option_keys.append(key)
        units = [unit_labels.get(unit) or humanize(unit) for unit in raw.get("units", [])]
        pool = sum(int(content["units"][unit]["pool"]) for unit in raw.get("units", []) if unit in content["units"])
        lead = int(raw["lead"])
        golive_round = round_number + lead if (key in current_buys or key not in team.golive) else team.golive.get(key)
        cap_labels = [cap["label"] + " · " + cap["level_text"] for cap in present.get("capabilities", [])]
        gate = option_gate(content, key)
        gate_blocked = gate is not None and not gate_ok(gate, getattr(team, "objectives", []) or [])
        if gate_blocked:
            action_route = "/strategy"
            action_label = "Choose IS objective in Strategy"
        else:
            action_route = "/infrastructure" if raw.get("asset_class") == "infrastructure" else "/applications"
            action_label = "Open in IT infrastructure" if raw.get("asset_class") == "infrastructure" else "Open in Applications"
        add_node({
            "id": f"opt:{key}", "key": key, "label": raw["name"], "kind": "option",
            "cluster": _option_cluster(content, key),
            "status": status, "status_label": status_label,
            "summary": present.get("what") or f"{raw['name']} — {raw.get('category') or content['display']['needs'][raw['need'] - 1]['name']}.",
            "asset_class": raw.get("asset_class"),
            "asset_class_label": present.get("asset_class_label") or ("Infrastructure" if raw.get("asset_class") == "infrastructure" else "Application"),
            "category": present.get("category_name") or content["display"]["needs"][raw["need"] - 1]["name"],
            "need_name": present.get("need_name") or content["display"]["needs"][raw["need"] - 1]["name"],
            "kind_label": present.get("kind_label") or content["display"]["kinds"][raw["kind"]],
            "capex_text": present.get("capex_text") or f"${raw['capex'] * 1_000_000:,.0f}",
            "capex_note": present.get("capex_note") or f"capital cost, paid in equal parts over {lead} round{'s' if lead != 1 else ''}",
            "opex_text": present.get("opex_text") or f"${raw['opex'] * 1_000_000:,.0f} operating cost per round from go-live",
            "opex_note": present.get("opex_note") or f"starts at go-live (round {round_number + lead}); charged every round while live",
            "golive_round": golive_round,
            "metrics": [
                {"label": "Capital cost", "value": present.get("capex_text") or f"${raw['capex'] * 1_000_000:,.0f}"},
                {"label": "Operating/round", "value": present.get("opex_text") or f"${raw['opex'] * 1_000_000:,.0f} operating per round from go-live"},
                {"label": "Lead time", "value": present.get("lead_text") or (f"{lead} round" if lead == 1 else f"{lead} rounds")},
                {"label": "System users", "value": f"{pool:,}"},
            ],
            "feeds": [], "depends_on": [],
            "entities": _entity_names(content, key) or entities_all[:0],
            "capabilities": cap_labels,
            "units": units,
            "tile": _node_tile(key, raw["name"]),
            "action": {"label": action_label, "route": action_route},
            "blocker": blocker,
            "objective_gate": gate_why(content, gate) if gate else "",
            "gate_blocked": gate_blocked,
        })

    # Inherited estate assets (always present in the map, compact legacy lane).
    for asset in (content.get("baseline") or {}).get("assets") or []:
        key = asset["key"]
        asset_class = asset.get("asset_class") or ("application" if asset.get("category") == "Applications" else "infrastructure")
        label = asset["name"]
        route = "/applications" if asset_class == "application" else "/infrastructure"
        add_node({
            "id": f"asset:{key}", "key": key, "label": label,
            "short_label": SHORT_ASSET_LABELS.get(key, label), "kind": "inherited",
            "cluster": "inherited", "status": "inherited", "status_label": "Inherited · Round 0",
            "summary": asset.get("used_for") or "Inherited system still in service.",
            "asset_class": asset_class,
            "asset_class_label": "Application" if asset_class == "application" else "Infrastructure",
            "category": asset.get("category") or "Inherited",
            "vendor": asset.get("vendor") or "—",
            "rating": asset.get("rating") or "—",
            "metrics": [
                {"label": "Category", "value": asset.get("category") or "Inherited"},
                {"label": "Vendor", "value": asset.get("vendor") or "—"},
                {"label": "Rating", "value": asset.get("rating") or "—"},
                {"label": "Training audience", "value": f"{len(asset.get('training_units') or [])} units"},
            ],
            "feeds": [], "depends_on": [], "entities": [],
            "tile": _node_tile(key, label),
            "action": {"label": "Open in Applications" if asset_class == "application" else "Open in IT infrastructure", "route": route},
            "blocker": "",
        })

    # Decision hub.
    latest = history[-1][1] if history else {}
    decision_metrics = [
        {"label": "Round", "value": f"{round_number} of {content['rounds']}"},
        {"label": "Closed rounds", "value": str(len(history))},
    ]
    if latest:
        decision_metrics.insert(0, {"label": "Firm score", "value": _pct(float(latest.get("firm_score", 0.0)))})
        persp = latest.get("perspectives") or {}
        for key, label in content["display"]["perspectives"].items():
            if key in persp:
                decision_metrics.append({"label": label, "value": _pct(float(persp[key]))})
    else:
        decision_metrics.append({"label": "Opening", "value": "No closed rounds yet"})
    add_node({
        "id": "decision:hub", "key": "hub", "label": "Decision makers & scorecard", "kind": "decision",
        "cluster": "decision", "status": "live", "status_label": "Decision layer",
        "summary": "KPIs, scorecard and round decisions. Data and AI feed this hub; decisions loop back into the plan.",
        "metrics": decision_metrics, "feeds": [], "depends_on": [], "entities": [],
        "tile": "DM", "action": {"label": "Open Dashboard", "route": "/"}, "blocker": "",
    })

    edges: list[dict[str, Any]] = []
    edge_keys: set[tuple[str, str, str, str]] = set()

    def node_status(node_id: str) -> str:
        return nodes_by_id.get(node_id, {}).get("status", "available")

    def edge_state(src: str, tgt: str, override: str | None = None) -> str:
        if override:
            return override
        a, b = node_status(src), node_status(tgt)
        live = {"live", "inherited"}
        planned = {"planned"}
        if a in live and b in live:
            return "active"
        if a in (live | planned) and b in (live | planned):
            return "planned"
        return "blocked"

    def add_edge(src: str, tgt: str, *, lens: str, label: str, volume_label: str = "",
                 state: str | None = None, bend: float = 0.0) -> None:
        if src not in nodes_by_id or tgt not in nodes_by_id:
            return
        key = (src, tgt, lens, label)
        if key in edge_keys:
            return
        edge_keys.add(key)
        edges.append({
            "id": f"edge:{len(edges) + 1}", "from": src, "to": tgt, "lens": lens,
            "label": label, "volume_label": volume_label,
            "state": edge_state(src, tgt, state), "bend": bend,
        })

    # Material flow through the value chain (live operating baseline).
    material_edges = (
        ("external:suppliers", "unit:inbound_logistics", "Suppliers → inbound", ordered, -0.08),
        ("unit:inbound_logistics", "unit:operations", "Inbound → operations", received, -0.05),
        ("unit:operations", "unit:outbound_logistics", "Operations → outbound", sold, -0.05),
        ("unit:outbound_logistics", "external:customers", "Outbound → customers", sold, -0.08),
    )
    for src, tgt, label, qty, bend in material_edges:
        add_edge(src, tgt, lens="material", label=label, volume_label=_mwh(qty), state="active", bend=bend)

    # Legacy inherited manual links (the starting estate).
    legacy = (
        ("asset:erp", "asset:spreadsheets", "Manual export", "manual flow", 0.18),
        ("asset:erp", "asset:email", "POs by email / PDF", "manual flow", -0.18),
        ("asset:email", "asset:spreadsheets", "Shared inbox lists", "manual flow", 0.16),
        ("asset:spreadsheets", "asset:stock_database", "Stock sheets", "batch updates", -0.16),
        ("asset:stock_database", "asset:spreadsheets", "Batch stock data", "batch updates", 0.16),
    )
    for src, tgt, label, volume, bend in legacy:
        add_edge(src, tgt, lens="data" if "spreadsheets" not in tgt or src != "asset:spreadsheets" else "master",
                 label=label, volume_label=volume, state="legacy", bend=bend)

    # Core data spine edges.
    master_count = len(content["data"]["entities"])
    for target_key in ("warehouse", "lake", "nosql_store", "sql_server", "oracle_db", "mysql"):
        add_edge("opt:integration", f"opt:{target_key}", lens="data", label="Cleansed feed",
                 volume_label=f"{master_count} data entities", bend=0.12)
        add_edge("opt:mdm", f"opt:{target_key}", lens="master", label="Governed master data",
                 volume_label=f"{master_count} master entities", bend=-0.12)
    add_edge("opt:integration", "opt:mdm", lens="master", label="Master data services",
             volume_label=f"{master_count} master entities", bend=0.10)

    # Data feeds into the visual analytics / BI tools (Power BI, Tableau).
    for bi_key in ("power_bi", "tableau"):
        if f"opt:{bi_key}" not in nodes_by_id:
            continue
        for store_key in ("warehouse", "lake", "nosql_store", "sql_server", "oracle_db", "mysql"):
            if f"opt:{store_key}" in nodes_by_id:
                add_edge(f"opt:{store_key}", f"opt:{bi_key}", lens="data", label="Cleansed data feed",
                         volume_label=f"{master_count} data entities", bend=0.10)

    # Unlock/dependency edges from the pack rules.
    for key in selected_option_keys:
        rule = content["unlocks"].get(key)
        if not rule:
            continue
        target = f"opt:{key}"
        for group in rule.get("requires", []):
            present = [req for req in group if f"opt:{req}" in nodes_by_id]
            if not present:
                continue
            chosen = next((req for req in present if node_status(f"opt:{req}") in {"live", "planned", "inherited"}), present[0])
            target_label = raw_options[key]["name"]
            add_edge(f"opt:{chosen}", target, lens="decisions" if key in ANALYTICS_KEYS else "data",
                     label=f"enables {target_label}", volume_label="", bend=0.22 if key != "ai_invoice" else -0.18)

    # Planned/live systems into integration & master data.
    for key in selected_option_keys:
        if key in INFRA_CORE or key in PLATFORM_KEYS:
            continue
        node = nodes_by_id[f"opt:{key}"]
        if node["status"] not in {"live", "planned"}:
            continue
        pool = next((m["value"] for m in node["metrics"] if m["label"] == "System users"), "")
        if "opt:integration" in nodes_by_id:
            add_edge(f"opt:{key}", "opt:integration", lens="data", label="Interface",
                     volume_label=f"{pool} users" if pool else "interface", bend=-0.16)
        if "opt:mdm" in nodes_by_id and raw_options[key].get("need") in (2, 3, 4, 5, 6):
            add_edge(f"opt:{key}", "opt:mdm", lens="master", label="Master records",
                     volume_label=f"{master_count} entities", bend=0.16)

    # Platform hosting edges only when a platform option is actually planned/live.
    for key in PLATFORM_KEYS:
        pid = f"opt:{key}"
        if pid in nodes_by_id and nodes_by_id[pid]["status"] in {"live", "planned"}:
            for core_key in ("integration", "warehouse"):
                add_edge(pid, f"opt:{core_key}", lens="platform", label="Hosts",
                         volume_label="platform", bend=-0.24)

    # Analytics and AI into the decision hub.
    for key in ANALYTICS_KEYS:
        pid = f"opt:{key}"
        if pid not in nodes_by_id:
            continue
        volume = f"{kpi_measures} KPI measures" if key in {"bi_olap", "data_mart"} else "decision input"
        add_edge(pid, "decision:hub", lens="decisions", label="Decision input",
                 volume_label=volume, bend=0.20 if key in {"bi_olap", "data_mart"} else -0.12)

    # Fill drawer relationship lists from edges.
    for edge in edges:
        src, tgt = nodes_by_id.get(edge["from"]), nodes_by_id.get(edge["to"])
        if not src or not tgt:
            continue
        if tgt["kind"] not in {"unit", "external"} and tgt["label"] not in src.get("feeds", []):
            src.setdefault("feeds", []).append(tgt["label"])
        if src["kind"] not in {"unit", "external"} and src["label"] not in tgt.get("depends_on", []):
            tgt.setdefault("depends_on", []).append(src["label"])

    return {
        "engine": "enterprise-map",
        "version": 1,
        "round": round_number,
        "total_rounds": content["rounds"],
        "strategy_label": "",
        "company": "",
        "meta": {
            "material_volume_mwh": round(demand, 1),
            "material_volume_text": _mwh(demand),
            "ordered_mwh": round(ordered, 1),
            "received_mwh": round(received, 1),
            "sold_mwh": round(sold, 1),
            "kpi_measures": kpi_measures,
            "entity_count": master_count,
            "entities": entities_all,
            "node_count": len(nodes),
            "edge_count": len(edges),
            "history_rounds": len(history),
        },
        "nodes": nodes,
        "edges": edges,
    }
