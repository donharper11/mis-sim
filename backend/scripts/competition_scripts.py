"""Authored 0.9.0 rival scripts for calibration and AI rival teams.

Each script is a list of flat engine decisions with an explicit `round` key (the shape
stored in transformation.yaml `scripts`). Decisions use the competitive engine's op
vocabulary (`buy`, `data`, `objectives`, `strategy`, `train_existing`, `program`, `hire`).
"""
from __future__ import annotations

from typing import Any

ENTITIES = ["vendor", "item", "bom", "customer", "production", "employee"]


def _buy(rnd: int, option: str, *, rollout: str = "basic", train: float = 1.0,
         cutover: str = "bigbang", redesign: int = 0, rights: int = 0, sponsor: int = 0,
         power_users: int = 0, incentives: int = 0, project_team: int = 0,
         addons: dict | None = None, tier: str = "standard") -> dict[str, Any]:
    item: dict[str, Any] = {
        "round": rnd, "op": "buy", "option": option, "rollout": rollout, "train": train,
        "licences": 1.0, "cutover": cutover, "redesign": redesign, "rights": rights,
        "sponsor": sponsor, "power_users": power_users, "incentives": incentives,
        "project_team": project_team, "tier": tier,
    }
    if addons:
        item["addons"] = addons
    return item


def _data(rnd: int, action: str, entity: str) -> dict[str, Any]:
    return {"round": rnd, "op": "data", "action": action, "entity": entity}


def _rich(rnd: int, option: str, **kwargs) -> dict[str, Any]:
    """Competent rollout: role-based training, redesigned work, rights, sponsorship."""
    base = {"rollout": "role", "train": 1.0, "cutover": "bigbang", "redesign": 40,
            "rights": 100, "sponsor": 50, "power_users": 50, "incentives": 30}
    base.update(kwargs)
    return _buy(rnd, option, **base)


def _lean(rnd: int, option: str, **kwargs) -> dict[str, Any]:
    """Median rollout: basic training, no organisational investment."""
    base = {"rollout": "basic", "train": 0.6, "cutover": "bigbang"}
    base.update(kwargs)
    return _buy(rnd, option, **base)


def _govern_all(rnd: int) -> list[dict[str, Any]]:
    return [_data(rnd, "govern", entity) for entity in ENTITIES]


def _technical_college(rnd: int) -> dict[str, Any]:
    return {"round": rnd, "op": "program", "program": "technical_college_partnership"}


def _change_sprint(rnd: int) -> dict[str, Any]:
    return {"round": rnd, "op": "program", "program": "change_sprint"}


def competent_cost_leadership() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [
        {"round": 1, "op": "strategy", "strategy": "cost_leadership"},
        {"round": 1, "op": "objectives", "objectives": ["operational_excellence", "improved_decision_making"]},
        *_govern_all(1),
        _data(1, "cleanse", "item"), _data(1, "cleanse", "customer"), _data(1, "cleanse", "production"),
        {"round": 1, "op": "train_existing", "target": "email", "train": 1.0},
        _technical_college(1),
        _rich(1, "siemens_mes", redesign=30, sponsor=40, power_users=40, incentives=20),
        _buy(1, "integration", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(1, "warehouse", rollout="basic", train=1.0, cutover="bigbang"),
        _rich(2, "hybrid_plat", cutover="phased", redesign=30, sponsor=50, power_users=50, incentives=30),
        _change_sprint(2),
        _rich(3, "hybrid_erp", redesign=30, sponsor=40, power_users=40, incentives=20),
        _rich(5, "process_automation_kit", redesign=20, sponsor=40, power_users=40, incentives=20),
        _rich(5, "quality_control_tower", redesign=20, sponsor=40, power_users=40, incentives=20),
        _buy(5, "bi_olap", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(6, "ai_vision", rollout="role", train=1.0, cutover="bigbang", redesign=20,
             sponsor=40, power_users=40, incentives=20),
        _buy(6, "ai_invoice", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(6, "mdm", rollout="basic", train=1.0, cutover="bigbang"),
        _change_sprint(6),
        _buy(7, "ml_forecast", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _buy(7, "scm_suite", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(8, "power_bi", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(8, "data_mining_workbench", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(8, "workday", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(9, "executive_cockpit", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(9, "nosql_store", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(10, "tableau", rollout="basic", train=1.0, cutover="bigbang"),
    ]
    return rows


def competent_differentiation() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [
        {"round": 1, "op": "strategy", "strategy": "differentiation"},
        {"round": 1, "op": "objectives", "objectives": ["innovation", "customer_supplier_intimacy", "improved_decision_making"]},
        *_govern_all(1),
        _data(1, "cleanse", "item"), _data(1, "cleanse", "customer"), _data(1, "cleanse", "production"),
        {"round": 1, "op": "train_existing", "target": "email", "train": 1.0},
        _technical_college(1),
        _rich(1, "cloud", redesign=20, sponsor=60, power_users=60, incentives=40),
        _rich(1, "salesforce", redesign=30, sponsor=60, power_users=60, incentives=40),
        _rich(2, "customer_value_platform", redesign=30, sponsor=50, power_users=50, incentives=30),
        _rich(2, "servitization_platform", redesign=30, sponsor=50, power_users=50, incentives=30),
        _change_sprint(2),
        _rich(3, "innovation_lab", redesign=30, sponsor=50, power_users=50, incentives=30),
        _buy(3, "integration", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _buy(3, "warehouse", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _rich(4, "ai_churn", redesign=20, sponsor=40, power_users=40, incentives=20),
        _buy(4, "bi_olap", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _buy(4, "tableau", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _change_sprint(4),
        _rich(5, "ml_forecast", redesign=20, sponsor=40, power_users=40, incentives=20),
        _buy(5, "data_mining_workbench", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _change_sprint(5),
        _rich(5, "knowledge", rollout="basic", train=1.0, redesign=0, sponsor=40, power_users=40, incentives=20),
        _buy(6, "collab", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(6, "mdm", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(7, "decision_modeler", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _buy(8, "nosql_store", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(9, "data_mart", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(9, "executive_cockpit", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(10, "workday", rollout="basic", train=1.0, cutover="bigbang"),
    ]
    return rows


def competent_intimacy() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [
        {"round": 1, "op": "strategy", "strategy": "customer_supplier_intimacy"},
        {"round": 1, "op": "objectives", "objectives": ["customer_supplier_intimacy", "operational_excellence", "improved_decision_making"]},
        *_govern_all(1),
        _data(1, "cleanse", "item"), _data(1, "cleanse", "customer"), _data(1, "cleanse", "production"),
        _data(1, "cleanse", "vendor"),
        {"round": 1, "op": "train_existing", "target": "email", "train": 1.0},
        _technical_college(1),
        _rich(1, "cloud", redesign=20, sponsor=50, power_users=50, incentives=30),
        _rich(1, "supplier_exchange", redesign=30, sponsor=50, power_users=50, incentives=30),
        _rich(2, "salesforce", redesign=30, sponsor=50, power_users=50, incentives=30),
        _buy(2, "edi", rollout="role", train=1.0, cutover="bigbang", redesign=20, rights=100,
             sponsor=40, power_users=40, incentives=20),
        _change_sprint(2),
        _rich(3, "scm_suite", redesign=30, sponsor=50, power_users=50, incentives=30),
        _buy(3, "integration", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _buy(3, "warehouse", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _change_sprint(3),
        _rich(4, "customer_value_platform", redesign=30, sponsor=50, power_users=50, incentives=30),
        _change_sprint(4),
        _rich(5, "ml_forecast", redesign=20, sponsor=40, power_users=40, incentives=20),
        _rich(5, "ai_churn", redesign=20, sponsor=40, power_users=40, incentives=20),
        _buy(5, "mdm", rollout="basic", train=1.0, cutover="bigbang"),
        _change_sprint(5),
        _buy(6, "data_mart", rollout="basic", train=1.0, cutover="bigbang"),
        _rich(6, "knowledge", rollout="basic", train=1.0, redesign=0, sponsor=40, power_users=40, incentives=20),
        _buy(6, "power_bi", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(7, "collab", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(7, "data_mining_workbench", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(8, "decision_modeler", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _buy(8, "executive_cockpit", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(9, "workday", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(9, "nosql_store", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(10, "tableau", rollout="basic", train=1.0, cutover="bigbang"),
    ]
    return rows


def competent_focus_strategy() -> list[dict[str, Any]]:
    """Focus Strategy: premium ESS and service/industrial niches, customer + data depth."""
    rows: list[dict[str, Any]] = [
        {"round": 1, "op": "strategy", "strategy": "focus_strategy"},
        {"round": 1, "op": "objectives", "objectives": ["customer_supplier_intimacy", "improved_decision_making"]},
        *_govern_all(1),
        _data(1, "cleanse", "item"), _data(1, "cleanse", "customer"), _data(1, "cleanse", "production"),
        {"round": 1, "op": "train_existing", "target": "email", "train": 1.0},
        _technical_college(1),
        _rich(1, "cloud", redesign=20, sponsor=50, power_users=50, incentives=30),
        _rich(1, "salesforce", redesign=30, sponsor=50, power_users=40, incentives=20),
        _rich(2, "customer_value_platform", redesign=30, sponsor=50, power_users=50, incentives=30),
        _rich(2, "supplier_exchange", redesign=30, sponsor=50, power_users=50, incentives=30),
        _change_sprint(2),
        _buy(3, "integration", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _buy(3, "warehouse", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _change_sprint(3),
        _buy(4, "bi_olap", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(4, "tableau", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _buy(4, "ai_churn", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(4, "data_mining_workbench", rollout="basic", train=1.0, cutover="bigbang"),
        _change_sprint(4),
        _buy(5, "ml_forecast", rollout="role", train=1.0, cutover="bigbang", redesign=20),
        _buy(5, "knowledge", rollout="basic", train=1.0, cutover="bigbang"),
        _change_sprint(5),
        _buy(6, "power_bi", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(6, "collab", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(6, "decision_modeler", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(7, "executive_cockpit", rollout="basic", train=1.0, cutover="bigbang"),
        _buy(7, "mdm", rollout="basic", train=1.0, cutover="bigbang"),
        _change_sprint(7),
    ]
    return rows


def misaligned_cost_leader() -> list[dict[str, Any]]:
    """Cost Leadership declared, but objectives and spending chase innovation/customer systems."""
    rows: list[dict[str, Any]] = [
        {"round": 1, "op": "strategy", "strategy": "cost_leadership"},
        {"round": 1, "op": "objectives", "objectives": ["innovation", "customer_supplier_intimacy"]},
        *_govern_all(1),
        _data(1, "cleanse", "customer"), _data(1, "cleanse", "item"),
        {"round": 1, "op": "train_existing", "target": "email", "train": 1.0},
        _rich(1, "cloud", redesign=20, sponsor=50, power_users=50, incentives=30),
        _rich(1, "innovation_lab", redesign=30, sponsor=50, power_users=50, incentives=30),
        _rich(2, "servitization_platform", redesign=30, sponsor=50, power_users=50, incentives=30),
        _rich(2, "customer_value_platform", redesign=30, sponsor=50, power_users=50, incentives=30),
        _rich(3, "salesforce", redesign=30, sponsor=50, power_users=50, incentives=30),
        _buy(3, "integration", rollout="basic", train=0.8, cutover="bigbang"),
        _buy(3, "warehouse", rollout="basic", train=0.8, cutover="bigbang"),
        _buy(4, "ai_churn", rollout="basic", train=0.8, cutover="bigbang"),
        _buy(4, "bi_olap", rollout="basic", train=0.8, cutover="bigbang"),
        _buy(5, "collab", rollout="basic", train=0.8, cutover="bigbang"),
        _buy(5, "ml_forecast", rollout="basic", train=0.8, cutover="bigbang"),
        _buy(6, "knowledge", rollout="basic", train=0.8, cutover="bigbang"),
        _buy(7, "tableau", rollout="basic", train=0.8, cutover="bigbang"),
        _buy(8, "data_mining_workbench", rollout="basic", train=0.8, cutover="bigbang"),
    ]
    return rows


def median() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [
        {"round": 1, "op": "strategy", "strategy": "cost_leadership"},
        {"round": 1, "op": "objectives", "objectives": ["operational_excellence"]},
        *_govern_all(1),
        _data(1, "cleanse", "item"), _data(1, "cleanse", "customer"),
        _lean(1, "hybrid_plat"),
        _lean(2, "siemens_mes"),
        _lean(3, "integration"),
        _lean(3, "warehouse"),
        _lean(4, "bi_olap"),
        _lean(5, "process_automation_kit"),
        _lean(6, "ml_forecast"),
        _lean(7, "quality_control_tower"),
        _lean(8, "mdm"),
        _lean(9, "data_mart"),
    ]
    return rows


def negligent() -> list[dict[str, Any]]:
    """No real transformation: leaves the inherited estate and budget untouched."""
    return []


def competitive_scripts(rounds: int = 10) -> dict[str, list[dict[str, Any]]]:
    scripts = {
        "competent_cost_leadership": competent_cost_leadership(),
        "competent_differentiation": competent_differentiation(),
        "competent_intimacy": competent_intimacy(),
        "competent_focus_strategy": competent_focus_strategy(),
        "misaligned_cost_leader": misaligned_cost_leader(),
        "median": median(),
        "negligent": negligent(),
    }
    return {name: [row for row in rows if int(row["round"]) <= rounds] for name, rows in scripts.items()}
