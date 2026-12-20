"""Runnable 10-round demo for the competitive causal prototype.

Run from repo root:
    PYTHONPATH=backend/prototype python3 backend/prototype/competitive_model/demo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from competitive_model import load_pack, new_section, run_round  # noqa: E402
from competitive_model import explain  # noqa: E402

ENTITIES = ["vendor", "item", "bom", "customer", "production", "employee"]
CLEANSE_R1 = ["vendor", "item", "customer", "production"]


def data(action: str, entity: str) -> dict:
    return {"op": "data", "action": action, "entity": entity}


def buy(option: str, *, train: float = 1.0, rollout: str = "role", cutover: str = "phased",
        redesign: int = 30, rights: int = 80, sponsor: int = 40, power_users: int = 40,
        incentives: int = 20, addons: dict | None = None) -> dict:
    out = {"op": "buy", "option": option, "train": train, "rollout": rollout,
           "cutover": cutover, "redesign": redesign, "rights": rights, "sponsor": sponsor,
           "power_users": power_users, "incentives": incentives}
    if addons:
        out["addons"] = addons
    return out


def common_r1(*, tech_college: bool = True) -> list[dict]:
    cmds = [data("govern", e) for e in ENTITIES]
    cmds += [data("cleanse", e) for e in CLEANSE_R1]
    cmds.append({"op": "train_existing", "target": "email", "train": 1.0})
    if tech_college:
        cmds.append({"op": "program", "program": "technical_college_partnership"})
    return cmds


def build_script() -> dict[int, dict[str, list[dict]]]:
    script: dict[int, dict[str, list[dict]]] = {r: {} for r in range(1, 11)}

    # Ampfield Energy — Cost Leadership aligned: platform, supplier visibility, CRM, ERP, MES,
    # data stack, forecasting, process automation, AI invoice, decision support.
    script[1]["ampfield"] = common_r1() + [
        buy("hybrid_plat", redesign=30, sponsor=50, power_users=50, incentives=30),
        buy("supplier_exchange", redesign=30, sponsor=50, power_users=50, incentives=30),
    ]
    script[2]["ampfield"] = [
        buy("salesforce", redesign=30),
        {"op": "program", "program": "change_sprint"},
    ]
    script[3]["ampfield"] = [
        buy("erp_core", redesign=40, addons={"automation": 100, "analytics": 100}),
    ]
    script[4]["ampfield"] = [
        buy("siemens_mes", redesign=0, rights=0, sponsor=20, power_users=0, incentives=0,
            addons={"automation": 100}),
    ]
    script[5]["ampfield"] = [
        buy("warehouse", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        buy("integration", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    script[6]["ampfield"] = [
        buy("ml_forecast", redesign=30),
        buy("process_kit", redesign=30, addons={"automation": 100}),
    ]
    script[7]["ampfield"] = [
        buy("bi_olap", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        buy("ai_invoice", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    script[8]["ampfield"] = [
        buy("decision_modeler", redesign=30),
        buy("ai_churn", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    script[9]["ampfield"] = [
        buy("ai_vision", redesign=30),
    ]
    script[10]["ampfield"] = [
        buy("mdm", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]

    # Northstar Cell Works — Differentiation aligned: cloud + CRM early, customer value,
    # servitization, innovation lab, analytics/forecast.
    script[1]["northstar"] = common_r1() + [
        buy("cloud", redesign=20, sponsor=60, power_users=60, incentives=40),
        buy("salesforce", redesign=40),
    ]
    script[2]["northstar"] = [
        buy("customer_value", redesign=20, rights=60, addons={"analytics": 100}),
        buy("servitization", redesign=20, rights=60),
        {"op": "program", "program": "change_sprint"},
    ]
    script[3]["northstar"] = [
        buy("innovation_lab", redesign=30),
    ]
    script[4]["northstar"] = [
        buy("warehouse", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        buy("integration", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        {"op": "program", "program": "change_sprint"},
    ]
    script[5]["northstar"] = [
        buy("bi_olap", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        buy("ml_forecast", redesign=30),
    ]
    script[6]["northstar"] = [
        buy("ai_churn", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        buy("exec_cockpit", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    script[7]["northstar"] = [
        buy("mdm", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    script[8]["northstar"] = [
        buy("decision_modeler", redesign=20),
    ]

    # Cellmark Power — Customer & Supplier Intimacy aligned: cloud, supplier exchange, CRM,
    # EDI, SCM suite, customer value, forecasting.
    script[1]["cellmark"] = common_r1() + [
        buy("cloud", redesign=20, sponsor=50, power_users=50, incentives=30),
        buy("supplier_exchange", redesign=30),
    ]
    script[2]["cellmark"] = [
        buy("salesforce", redesign=30),
        buy("edi", redesign=20),
    ]
    script[3]["cellmark"] = [
        buy("scm_suite", redesign=30, addons={"analytics": 100}),
        {"op": "program", "program": "change_sprint"},
    ]
    script[4]["cellmark"] = [
        buy("customer_value", redesign=30),
        buy("warehouse", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        buy("integration", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    script[5]["cellmark"] = [
        buy("ml_forecast", redesign=30),
        buy("bi_olap", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    script[6]["cellmark"] = [
        buy("ai_churn", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        buy("erp_core", redesign=30),
    ]
    script[7]["cellmark"] = [
        buy("mdm", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    script[8]["cellmark"] = [
        buy("ai_invoice", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        buy("decision_modeler", redesign=20),
    ]

    # Helio Storage — Cost Leadership but misaligned portfolio: innovation/customer systems
    # instead of operations. Objectives are innovation/customer intimacy (low fit with strategy).
    script[1]["helio"] = common_r1() + [
        buy("cloud", redesign=20),
        buy("innovation_lab", redesign=30),
    ]
    script[2]["helio"] = [
        buy("servitization", redesign=30),
        buy("customer_value", redesign=30),
    ]
    script[3]["helio"] = [
        buy("salesforce", redesign=30),
        {"op": "program", "program": "change_sprint"},
    ]
    script[4]["helio"] = [
        buy("warehouse", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
        buy("integration", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    script[5]["helio"] = [
        buy("ml_forecast", redesign=20),
        buy("bi_olap", redesign=0, rights=0, sponsor=0, power_users=0, incentives=0),
    ]
    return script


DEMO_TEAMS = [
    {"key": "ampfield", "name": "Ampfield Energy", "strategy": "cost_leadership",
     "objectives": ["operational_excellence", "improved_decision_making"]},
    {"key": "northstar", "name": "Northstar Cell Works", "strategy": "differentiation",
     "objectives": ["innovation", "customer_supplier_intimacy", "improved_decision_making"]},
    {"key": "cellmark", "name": "Cellmark Power", "strategy": "customer_supplier_intimacy",
     "objectives": ["customer_supplier_intimacy", "operational_excellence", "improved_decision_making"]},
    {"key": "helio", "name": "Helio Storage", "strategy": "cost_leadership",
     "objectives": ["innovation", "customer_supplier_intimacy"]},
]


def run_demo(rounds: int = 10) -> None:
    pack = load_pack()
    section = new_section(pack, DEMO_TEAMS)
    script = build_script()
    print("BASE: teams start with the same normalized BSC index:")
    for team in section.teams:
        print(f"  {team.key:10s} start share {team.start_share:.4f} start revenue ${team.start_revenue:.2f}M "
              f"baseline score {team.baseline_score['firm_score']:.4f} "
              f"persp { {k: round(v, 3) for k, v in team.baseline_score['perspectives'].items()} }")
    print("\nIncumbent baseline shares (by segment):")
    for inc in section.incumbents:
        print(f"  {inc.key:10s}", {sk: round(inc.share_history[sk][-1], 3) for sk in inc.share_history})

    failures = []
    for t in range(1, rounds + 1):
        try:
            recs = run_round(section, script.get(t, {}))
        except Exception as exc:  # report budget/gate failures clearly for script tuning
            print(f"\nROUND {t} FAILED: {exc}")
            failures.append((t, str(exc)))
            break
        print(f"\n--- Round {t} ---")
        for team in section.teams:
            rec = recs[team.key]
            print(f"  {team.key:10s} score {rec['firm_score']:.4f} rank {rec['rank']} "
                  f"comp {rec['competitive_advantage']['label']:9s} share {rec['share']*100:5.2f}% "
                  f"rev ${rec['kpis']['revenue_growth']:5.2f}M op {rec['kpis']['op_margin']*100:5.1f}% "
                  f"cash ${rec['balance_sheet']['cash']:5.2f}M fill {rec['kpis']['fill']*100:5.1f}% "
                  f"yield {rec['kpis']['yield']*100:4.1f}% ontime {rec['kpis']['on_time']*100:4.1f}% "
                  f"BS {rec['balance_sheet']['balanced']} CF {rec['cash_flow']['reconciles']} "
                  f"score-chk {rec['bridges']['score']['check']:.1e}")
        if t in (1, 5, 10):
            weakest = min(section.teams, key=lambda tm: recs[tm.key]["firm_score"])
            print(f"\n[Detailed report R{t}: {weakest.name}]")
            print(explain.firm_report(pack, recs[weakest.key]))
            leader = max(section.teams, key=lambda tm: recs[tm.key]["firm_score"])
            print(f"\n[Leader R{t}: {leader.name}]")
            print(explain.firm_report(pack, recs[leader.key]))

    if failures:
        print("\nFAILURES:", failures)
    else:
        print("\nFINAL 10-ROUND SUMMARY")
        for team in section.teams:
            last = team.records[-1]
            print(f"  {team.key:10s} score {last['firm_score']:.4f} rank {last['rank']} "
                  f"share {last['share']*100:5.2f}% cum revenue "
                  f"${sum(r['income_statement']['revenue'] for r in team.records):.1f}M "
                  f"cash ${last['balance_sheet']['cash']:.2f}M equity ${last['balance_sheet']['equity']:.2f}M")
        # Invariant checks summary
        for team in section.teams:
            for rec in team.records:
                assert rec["balance_sheet"]["balanced"], (team.key, rec["round"], "BS")
                assert rec["cash_flow"]["reconciles"], (team.key, rec["round"], "CF")
                assert rec["bridges"]["score"]["check"] < 1e-6, (team.key, rec["round"], "score")
                assert rec["bridges"]["share"]["total"]["check"] < 1e-6, (team.key, rec["round"], "share")
                assert rec["bridges"]["demand"]["check"] < 1e-6, (team.key, rec["round"], "demand")
                assert rec["bridges"]["pl"]["check"] < 1e-6, (team.key, rec["round"], "pl")
        print("All statement and bridge invariants passed for every team-round.")


if __name__ == "__main__":
    run_demo()
