"""P2 S1: write the transformation model's content (design/10) into the Quellis packs.

Every constant of design/10-battery-case/market_model.py (the reviewed P1 calibration model)
becomes pack content in `<pack>/transformation.yaml` (GOVERNANCE §4.6: constants are pack
content, not engine code). Values are read from the model module itself, so the pack cannot
drift from the reference; the engine (app/transformation) re-implements the formulas and the
golden test (tests/test_transformation_golden.py) proves both give the same numbers.

Unit names are the pack's unit keys (people.units), not the model's short names.

Run:  python3 scripts/build_transformation_content.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT.parent / "design" / "10-battery-case" / "market_model.py"
PACKS = (ROOT / "packs" / "quellis_transformation",)

UNIT_KEYS = {"inbound": "inbound_logistics", "operations": "operations", "outbound": "outbound_logistics",
             "sales": "sales_marketing", "service": "service", "firm": "finance", "hr": "human_resources",
             "tech": "technology", "procurement": "procurement"}

# The model's unlock rules are code (unlock_ok); here they are data: every group must have at
# least one live option, and listed data entities must be at or below the error ceiling.
UNLOCKS = {
    "bi_olap": {"requires": [["warehouse"], ["integration"]], "max_error": {},
                "why": "needs a warehouse and integration live"},
    "ml_forecast": {"requires": [["warehouse", "lake"], ["integration"]], "max_error": {"item": 0.05, "customer": 0.05},
                    "why": "needs a data store, integration, and item/customer error <= 5%"},
    "ai_vision": {"requires": [["hybrid_mes", "siemens_mes"]], "max_error": {"production": 0.05},
                  "why": "needs MES live and production records error <= 5%"},
    "ai_churn": {"requires": [["salesforce", "hubspot"]], "max_error": {"customer": 0.05},
                 "why": "needs CRM live and customer error <= 5%"},
    "ai_invoice": {"requires": [["sap", "netsuite", "kingdee", "custom_erp", "hybrid_erp"]], "max_error": {},
                   "why": "needs ERP accounts payable live"},
}


def _model():
    spec = importlib.util.spec_from_file_location("market_model", MODEL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _float(value):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value


def content() -> dict:
    m = _model()
    unit = lambda u: UNIT_KEYS[u]  # noqa: E731
    options = {}
    for key, o in m.O.items():
        options[key] = {
            "capex": o["capex"], "opex": o["opex"], "lead": o["lead"], "fit": o["fit"], "kind": o["kind"],
            "risk": o["risk"], "caps": dict(o["caps"]), "units": [unit(u) for u in o["units"]],
            "platform": o.get("platform"), "store": o.get("store"), "need": m.NEED[key],
        }
    cap_entity = {cap: (list(dep) if isinstance(dep, tuple) else [dep]) for cap, dep in m.CAP_ENTITY.items()}
    scripts = {name: [{"round": r, **{k: _float(v) for k, v in d.items()}} for r, d in rows]
               for name, rows in m.SCRIPTS.items() if not name.startswith("_")}
    return {
        "version": 1,
        "source": "design/10-battery-case/market_model.py v2 (P1 calibration model, reviewed 2026-12-08)",
        "rounds": m.ROUNDS,
        "budget_per_round": m.BUDGET,
        "market": {
            "price0": m.PRICE0, "price_decline": m.PRICE_DECLINE, "volume_growth": m.VOLUME_GROWTH,
            "season": list(m.SEASON), "team_base_mwh": m.TEAM_BASE_MWH,
            "incumbent_slots": m.INCUMBENT_SLOTS, "incumbent_gain": m.INCUMBENT_GAIN, "share_k": m.SHARE_K,
            "churn_base": m.CHURN_BASE,
            "attractiveness": {"quality_kpi": "K11_yield", "quality_floor": 0.80, "quality_span": 0.18, "quality": 0.30,
                               "place_kpi": "K8_on_time", "place": 0.30, "order_ease": 0.15, "service": 0.25},
        },
        "plant": {"capacity0": m.PLANT_CAP0, "material_cost0": m.MATERIAL_COST0, "material_decline": m.MATERIAL_DECLINE,
                  "conversion_fixed": m.CONVERSION_FIXED, "downtime_cost": m.DOWNTIME_COST, "carry_rate": m.CARRY_RATE},
        "unit_costs": {"base": m.UNIT_RUN_COST, "savings": [
            # unit running cost = base - sum(coefficient x (kpi - reference)); from run() step 7
            {"kpi": "K15_ap_match", "coefficient": 0.005 * 100, "reference": 0.70},
            {"kpi": "K16_close_days", "coefficient": -0.015, "reference": 12.0},
            {"kpi": "K12_inv_acc", "coefficient": 0.02 * 100, "reference": 0.85},
            {"kpi": "K10_warranty", "coefficient": -0.01, "reference": 21.0},
            {"kpi": "K20_turnover", "coefficient": -0.008 * 614, "reference": 0.045},
        ]},
        "suppliers": {
            "base_per_team": m.SUPPLY_BASE_PER_TEAM, "growth": m.SUPPLY_GROWTH, "commit": m.SUPPLY_COMMIT, "k": m.SUPPLY_K,
            "payment": {"kpi": "K15_ap_match", "floor": 0.6, "span": 0.4},
            "list": [{"name": name, "share": share, "weights": {"visibility": w[0], "payment": w[1], "stability": w[2]}}
                     for name, (share, w) in m.SUPPLIERS.items()],
        },
        "units": {unit(u): {"pool": m.POOL[u], "w4p": list(m.W4P[u])} for u in m.POOL},
        "place": {("_default" if u == "_default" else unit(u)): dict(v) for u, v in m.PLACE.items()},
        "cutover": {k: {"price_score": v, "capex_multiplier": 1.10 if k == "phased" else 1.0} for k, v in m.PRICE_SCORE.items()},
        "rollout": {k: {"promotion": v[0], "bass_p": v[1], "bass_q": v[2], "training_per_user": v[3]} for k, v in m.PROMO.items()},
        "no_fit_product": m.NO_FIT_PRODUCT,
        "options": options,
        "unlocks": UNLOCKS,
        "delivery_risk": {"slip_rounds": 1, "developer_hire": "developer", "integration_hire": "integration"},
        "data": {
            "entities": dict(m.ENTITY_ERR0), "cap_entity": cap_entity,
            "audit_cost": m.AUDIT_COST, "cleanse_cost": m.CLEANSE_COST,
            "cleanse_factor": 0.60, "cleanse_floor": 0.02, "cleanse_stop": 0.02,
            "ungoverned_drift": 0.005, "error_ceiling": 0.30, "dq_floor": 0.3, "dq_slope": 2.0,
            "source_writers": [{"entity": "production", "options": ["hybrid_mes", "siemens_mes"], "min_adoption": 0.5, "cap": 0.03}],
        },
        "hires": {k: {"cost": v} for k, v in m.HIRE_COST.items()},
        "use": {"support_hours_base": 2000, "support_hours_per_hire": {"support": 400, "integration": 400},
                "support_need_new": 1.0, "support_need_settled": 0.3, "settle_rounds": 2,
                "legacy_platform": "legacy", "legacy_throughput": 0.6,
                "initial_adoption": 0.5, "on_the_job": 0.5, "additive_caps": ["supplier_collaboration"], "fit_default": 0.45},
        "scoring": {
            "perspectives": {"financial": 0.25, "customer": 0.25, "internal": 0.25, "learning": 0.25},
            "needs": len(set(m.NEED.values())),
            "users": sum(m.POOL.values()),
            # scale gap: between start and best. fraction: the value is already 0-1.
            # ratio_to_start: no best, so the opening level is the top of the index.
            # ratio_to_start_lower: no best, and lower is better. omit: reported only (K4).
            "kpis": {
                "revenue": {"perspective": "financial", "weight": 0.35, "start": 15.0, "best": None, "scale": "ratio_to_start"},
                "op_margin": {"perspective": "financial", "weight": 0.25, "start": 0.052, "best": None, "scale": "ratio_to_start"},
                "K3_cost_kwh": {"perspective": "financial", "weight": 0.20, "start": 74.7, "best": None, "scale": "ratio_to_start_lower"},
                "K4_value": {"perspective": "financial", "weight": 0.20, "start": 0.0, "best": None, "scale": "omit"},
                "K5_share": {"perspective": "customer", "weight": 0.20, "start": None, "best": None, "scale": "fraction"},
                "K6_churn": {"perspective": "customer", "weight": 0.15, "start": 0.06, "best": 0.02, "scale": "gap"},
                "NPS": {"perspective": "customer", "weight": 0.25, "start": 12.0, "best": 48.0, "scale": "gap"},
                "K8_on_time": {"perspective": "customer", "weight": 0.20, "start": 0.82, "best": 0.98, "scale": "gap"},
                "K9_fill": {"perspective": "customer", "weight": 0.20, "start": 1.0, "best": 1.0, "scale": "fraction"},
                "K10_warranty": {"perspective": "internal", "weight": 0.10, "start": 21.0, "best": 5.0, "scale": "gap"},
                "K11_yield": {"perspective": "internal", "weight": 0.15, "start": 0.88, "best": 0.96, "scale": "gap"},
                "K12_inv_acc": {"perspective": "internal", "weight": 0.10, "start": 0.85, "best": 0.99, "scale": "gap"},
                "K13_recv_err": {"perspective": "internal", "weight": 0.05, "start": 0.06, "best": 0.01, "scale": "gap"},
                "K14_supply_fill": {"perspective": "internal", "weight": 0.10, "start": 1.0, "best": 1.0, "scale": "fraction"},
                "K15_ap_match": {"perspective": "internal", "weight": 0.10, "start": 0.70, "best": 0.97, "scale": "gap"},
                "K16_close_days": {"perspective": "internal", "weight": 0.10, "start": 12.0, "best": 4.0, "scale": "gap"},
                "K17_fc_acc": {"perspective": "internal", "weight": 0.15, "start": None, "best": 1.0, "scale": "fraction"},
                "K18_uptime": {"perspective": "internal", "weight": 0.15, "start": 0.93, "best": 0.995, "scale": "gap"},
                "K19_trained": {"perspective": "learning", "weight": 0.30, "start": 0.0, "best": 1.0, "scale": "gap"},
                "K20_turnover": {"perspective": "learning", "weight": 0.25, "start": 0.045, "best": 0.02, "scale": "gap"},
                "K21_hire_days": {"perspective": "learning", "weight": 0.10, "start": 60.0, "best": 30.0, "scale": "gap"},
                "K22_on_time": {"perspective": "learning", "weight": 0.15, "start": 0.0, "best": 1.0, "scale": "gap"},
                "DQ_index": {"perspective": "learning", "weight": 0.20, "start": 0.72, "best": 1.0, "scale": "gap"},
            },
        },
        "kpis": {
            "rules": {k: {"base": b, "best": best, "weights": dict(w)} for k, (b, best, w) in m.KPI_RULES.items()},
            "order": list(m.KPI_ORDER),
            "drift": {k: {"per_round": v, "stopped_by": m.DRIFT_STOPPED_BY[k]} for k, v in m.DRIFT.items()},
            "drift_stop_level": 0.3,
            "fit_link": {"floor": 0.45, "span": 0.5},
            "ai_risk": [{"kpi": "K15_ap_match", "cap": "ai_invoice_matching", "entity": "vendor", "threshold": 0.05,
                         "factor": 2.0, "adoption_option": "ai_invoice"}],
            "nps": {"from": "service", "scale": 80, "offset": -24},
        },
        "scripts": scripts,
    }


def write(pack: Path) -> dict:
    """Write transformation.yaml into one pack directory (also called by build_quellis_pack)."""
    data = content()
    text = ("# GENERATED by backend/scripts/build_transformation_content.py from design/10-battery-case/market_model.py.\n"
            "# P2 transformation model content (design/14). Do not edit by hand.\n"
            + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120))
    (pack / "transformation.yaml").write_text(text, encoding="utf-8")
    return data


def main() -> None:
    for pack in PACKS:
        data = write(pack)
        print(f"wrote {pack.name}/transformation.yaml: {len(data['options'])} options, {len(data['kpis']['rules'])} KPI rules")


if __name__ == "__main__":
    main()
