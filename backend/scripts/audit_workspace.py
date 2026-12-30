"""Rebuild the Workspace scope matrix from the student-facing Quellis pack."""
import os
from pathlib import Path

os.environ.setdefault("SECRET_KEY", "offline-workspace-audit-only")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")

from app.simulation.content import load_runtime_pack
from app.transformation import catalogue, operations as ops, workspace as ws, portfolio

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs/workspace-catalogue.md"


def render():
    pack = load_runtime_pack(ROOT / "backend/packs/quellis_transformation_090")
    full = catalogue.student_catalogue(pack)
    current = ops.configure(full, ops.CONTROL_PROFILE)
    items = full["options"]
    future = {key: screen for screen, keys in ws.FUTURE.items() for key in keys}
    if len(future) != sum(map(len, ws.FUTURE.values())) or future.keys() & ws.CORE.keys():
        raise ValueError("Duplicate Workspace role")
    if not (items.keys() == catalogue.CATALOGUE.keys() == full["competition"]["options"].keys()
            == future.keys() | ws.CORE.keys()):
        raise ValueError("Review the Workspace catalogue for unmapped products")
    if not (ws.CORE.keys() == current["options"].keys() == ops.PEOPLE_PRODUCTS.keys()):
        raise ValueError("Review v9 scope")
    assets = {a["key"]: a["name"] for a in full["baseline"]["assets"]}
    if assets.keys() != ws.INHERITED.keys():
        raise ValueError("Review inherited assets")
    lines = [
        "# Quellis 0.9 Workspace catalogue",
        "",
        "Generated with `cd backend && PYTHONPATH=. python3 scripts/audit_workspace.py`.",
        "See [delivery status](../design/23-workspace-implementation.md) for what students can inspect.",
        "",
        "## Operating company with enterprise catalogue",
        "",
        "These are simulated products. Capabilities are inputs to the operating model. Tables are company "
        "reports. New enterprise sections support transfers of supplier invoices, orders, customer invoices, inventory and employees. Each group in parentheses requires "
        "one live system. Additional objectives and data quality thresholds apply where listed.",
        "",
        "Product | Class | Workspace | Capabilities | Company tables | Requirements",
        "---|---|---|---|---|---",
    ]
    enterprise = ops.configure(full, ops.CONTROL_PROFILE, enterprise=True)
    systems = enterprise["options"]
    for key, spec in portfolio.MODULES.items():
        option = systems[key]
        rule = enterprise["competition"]["options"][key]
        required = ["(" + " or ".join(systems[k]["name"] for k in group) + ")"
                    for group in rule["requires_live"]]
        required.extend(f"{k} error ≤ {v:.0%}" for k, v in rule["max_error"].items())
        required.extend((rule.get("objective_gate") or {}).get("any_of", []))
        lines.append(" | ".join([option["name"], option["asset_class"], spec.area,
                                ", ".join(rule["caps"]), ", ".join(spec.tables),
                                " and ".join(required) or "—"]))
    lines.extend([
        "",
        "## Focused invoice controls exercise (v9)",
        "",
        "An alternative prerequisite needs only one live product. Record types describe process scope. "
        "Only the ERP selected by the supplier invoice register can take ownership.",
        "",
        "Product | Role | Main screen | Evidence | Requires (any) | Add-ons | Record types",
        "---|---|---|---|---|---|---",
    ])
    for key, role in ws.CORE.items():
        product = ops.PEOPLE_PRODUCTS[key]
        deps = [items[k]["name"] for k in product.requires]
        addons = [current["decision_fields"]["addons"][k]["label"] for k in product.addons]
        lines.append(" | ".join([items[key]["name"], role.kind, role.screen, role.evidence,
                                " or ".join(deps) or "—", ", ".join(addons) or "—",
                                ", ".join(product.records) or "—"]))
    lines += ["", "## Inherited at handover", "", "Asset | Role | Screen | Evidence", "---|---|---|---"]
    for key, role in ws.INHERITED.items():
        lines.append(" | ".join([assets[key], role.kind, role.screen, role.evidence]))
    lines += ["", "## Classic catalogue only", "",
              "These products remain in the broader case. Each needs a data source, permissions, "
              "operational rules and evidence before it can appear in the operating company.",
              "", "Product | ID | Class | Candidate screen", "---|---|---|---"]
    for key in sorted(future.keys() - systems.keys()):
        lines.append(" | ".join([items[key]["name"], key, items[key]["asset_class"], future[key]]))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(render())
