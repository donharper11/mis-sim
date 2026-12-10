"""Build unit-briefs.json: one brief per Quellis business unit (PORT-01 wave 1, "unit brief").

Order of teaching (user, 2026-12-09): unit brief -> process map -> walk -> interview. A brief
says what the unit does, who runs it, how many people it has, which systems it uses, what it
is judged on, and where it acts in the four end-to-end processes.

Sources, nothing invented here:
- the four process walks (../processes/*.json): head, role, inputs, outputs, systems,
  "judged on", and the steps each unit performs;
- design/10-battery-case.md §3.1: headcount, system users, the unit's work;
- design/10-battery-case.md §3.2: the KPIs each unit owns, with starting and best values.

Run:  python3 design/11-layered-flow/units/build_briefs.py   (writes unit-briefs.json here)
Also realigns the walks' "staff" figures to design/10 headcounts (the case of record).
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROCESSES = HERE.parent / "processes"
WALKS = ("p2p", "ptp", "o2c", "i2r")

# design/10 §3.1, in value-chain order (primary, then support).
UNITS = [
    # code, pack unit key, name, headcount, system users, work
    ("IL", "inbound_logistics", "Inbound logistics", 36, 30, "Receive, store and issue materials"),
    ("OP", "operations", "Operations", 410, 90, "Cells, packs, quality"),
    ("OL", "outbound_logistics", "Outbound logistics", 28, 22, "Pick, ship, track"),
    ("SM", "sales_marketing", "Sales and marketing", 32, 30, "Accounts, quotes, campaigns"),
    ("SV", "service", "Service", 26, 24, "Claims, field service, support"),
    ("PR", "procurement", "Procurement", 14, 14, "Suppliers, purchase orders"),
    ("TC", "technology", "Technology", 16, 16, "IT operations and projects"),
    ("HR", "human_resources", "Human resources", 12, 12, "Hiring, records, training"),
    ("FI", "finance", "Firm infrastructure (finance)", 40, 35, "Finance, accounts payable, management"),
]
# Systems a unit uses that no walk shows (design/10 §2: "HR in spreadsheets").
EXTRA_SYSTEMS = {"HR": ["Excel staff and training spreadsheets"]}
CHAIN = {"IL": "primary", "OP": "primary", "OL": "primary", "SM": "primary", "SV": "primary",
         "PR": "support", "TC": "support", "HR": "support", "FI": "support"}

# design/10 §3.2: (id, KPI, home unit code, start, best, perspective)
KPIS = [
    ("K1", "Revenue per round", "SM", "$15.0M", "—", "Financial"),
    ("K2", "Operating margin", "FI", "5.2%", "—", "Financial"),
    ("K3", "Cost per good kWh", "OP", "$74.7", "—", "Financial"),
    ("K4", "Net transformation value (cumulative)", "FI", "$0", "—", "Financial"),
    ("K5", "Customer adoption share", "SM", "1 in 3 per competitor", "—", "Customer"),
    ("K6", "Customer churn per round", "SM", "6%", "2%", "Customer"),
    ("K7", "Net Promoter Score", "SV", "+12", "+48", "Customer"),
    ("K8", "On-time delivery", "OL", "82%", "98%", "Customer"),
    ("K9", "Order fill rate", "OL", "100%", "100%", "Customer"),
    ("K10", "Warranty claim cycle", "SV", "21 days", "5 days", "Internal process"),
    ("K11", "Production yield", "OP", "88%", "96%", "Internal process"),
    ("K12", "Inventory record accuracy", "IL", "85%", "99%", "Internal process"),
    ("K13", "Receiving error rate", "IL", "6%", "1%", "Internal process"),
    ("K14", "Supply fill rate", "PR", "100%", "100%", "Internal process"),
    ("K15", "AP three-way match rate", "PR", "70%", "97%", "Internal process"),
    ("K16", "Days to close", "FI", "12", "4", "Internal process"),
    ("K17", "Forecast accuracy", "FI", "about 99%, falling with the seasons", "100%", "Internal process"),
    ("K18", "Critical system uptime", "TC", "93%", "99.5%", "Internal process"),
    ("K19", "Training coverage (trained ÷ all 273 system users)", "HR", "0%", "100%", "Learning and growth"),
    ("K20", "Staff turnover per round", "HR", "4.5%", "2.0%", "Learning and growth"),
    ("K21", "Time to hire", "HR", "60 days", "30 days", "Learning and growth"),
    ("K22", "Projects live on time (of 8 needs)", "TC", "0", "8", "Learning and growth"),
    ("K23", "Data quality index", "TC", "0.72", "1.0", "Learning and growth"),
]


def main() -> None:
    walks = {name: json.loads((PROCESSES / f"{name}.json").read_text(encoding="utf-8")) for name in WALKS}
    headcount = {code: count for code, _, _, count, _, _ in UNITS}

    # Realign the walks' staff figures to the case of record.
    for name, walk in walks.items():
        changed = False
        for unit in walk["units"]:
            if unit["code"] in headcount and unit.get("staff") != headcount[unit["code"]]:
                unit["staff"] = headcount[unit["code"]]
                changed = True
        if changed:
            path = PROCESSES / f"{name}.json"
            original = path.read_text(encoding="utf-8")
            indent = 2 if original.startswith("{\n  \"") else 1  # keep each file's own layout
            path.write_text(json.dumps(walk, indent=indent, ensure_ascii=False) + ("\n" if original.endswith("\n") else ""), encoding="utf-8")

    briefs = []
    for code, key, name, count, users, work in UNITS:
        head = None
        systems: list[str] = []
        judged: list[str] = []
        processes = []
        for walk_name in WALKS:
            walk = walks[walk_name]
            unit = next((u for u in walk["units"] if u["code"] == code), None)
            if unit is None:
                continue
            head = head or unit.get("head")
            for system in unit.get("systems", []):
                if system not in systems:
                    systems.append(system)
            for measure in unit.get("judged", []):
                if measure not in judged:
                    judged.append(measure)
            steps = [{"n": s["n"], "label": s["label"], "who": s.get("who")} for s in walk["steps"] if s.get("unit") == code]
            processes.append({"id": walk["id"], "name": walk["name"], "walk": walk_name, "role": unit.get("role", ""),
                              "in": unit.get("in", []), "out": unit.get("out", []), "steps": steps})
        for system in EXTRA_SYSTEMS.get(code, []):
            if system not in systems:
                systems.append(system)
        briefs.append({
            "code": code, "unit": key, "name": name, "chain": CHAIN[code], "head": head,
            "headcount": count, "system_users": users, "work": work,
            "systems": systems, "judged": judged, "processes": processes,
            "kpis": [{"id": k, "name": n, "start": s, "best": b, "perspective": p} for k, n, unit, s, b, p in KPIS if unit == code],
        })

    out = {
        "lede": ("Quellis has nine business units. Start here: what each unit does, who runs it, how many "
                 "people use its systems, what it is judged on, and where it acts in the four processes. "
                 "Then walk the processes."),
        "source": "Figures from the Quellis case file. Measures show starting values and the best case, not your team's results.",
        "units": briefs,
    }
    (HERE / "unit-briefs.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {len(briefs)} briefs; HR has no walk: {[b['code'] for b in briefs if not b['processes']]}")


if __name__ == "__main__":
    main()
