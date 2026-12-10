"""P1 paper calibration model for the battery-maker case (design/10-battery-case.md), v2.

NOT engine code. A deterministic, dependency-free model of the whole chain in design/10:

    decision script (buy option, rollout, audits, cleansing, governance, hires)
      -> go-live (lead + slip)              section 7, 8.4
      -> unit fit, Bass adoption            section 8.1, 8.5
      -> usable-capacity ratio              section 8.6
      -> data-quality factor                section 9
      -> effective use E per capability     section 8.2
      -> unit KPIs (gap closure + drift)    section 8.2, 8.3
      -> customer adoption share, demand    section 4.1
      -> forecast, plan, orders             section 4.2
      -> supplier allocation                section 4.3
      -> production, sales, P&L, budget     section 4.3, 5, 10

v1 took each archetype's E(t) as given; the independent review (REVIEW-2026-12-08.md, B1)
showed those curves could not be produced by the document's own rules. In v2 nothing about
a team is given except its decision script.

Run:  python3 -I design/10-battery-case/market_model.py        (checks; exit 1 on a miss)
      python3 -I design/10-battery-case/market_model.py -v     (round-by-round detail)
"""
from __future__ import annotations

import sys

ROUNDS = 10

# ======================================================================================
# Section 4: market and supply constants (all AUTHORED)
# ======================================================================================
PRICE0 = 0.100            # $M per MWh (= $100 per kWh)
PRICE_DECLINE = 0.015     # per round
VOLUME_GROWTH = 0.025     # per round
SEASON = [1.00, 1.03, 1.07, 0.90]   # round 1 = Q2; repeats; mean 1.0
TEAM_BASE_MWH = 150.0     # each team's equal-share demand in round 1
INCUMBENT_SLOTS = 2.0     # incumbents weigh as 2 slots per team
INCUMBENT_GAIN = 0.015    # incumbents' attractiveness rises per round
SHARE_K = 1.6
CHURN_BASE = 0.06         # accounts lost per round at start
PLANT_CAP0 = 230.0        # MWh good output per round at 100% uptime
MATERIAL_COST0 = 0.050    # $M per MWh of material input, round 1
MATERIAL_DECLINE = 0.015  # material cost falls with the market price
CONVERSION_FIXED = 2.40   # $M per round
DOWNTIME_COST = 4.0       # $M per round per 100% downtime (overtime, restart scrap)
CARRY_RATE = 0.03         # per round, of stock valued at material cost
UNIT_RUN_COST = 3.02     # $M per round, section 3.1 (sum of unit running costs)
BUDGET = 1.50             # $M per round, unspent budget carries over (section 10)

# Suppliers of cathode material (the binding input). Each has its own capacity share and its
# own preferences (S25). Base capacity per team slot = 172 MWh of material in round 1.
SUPPLY_BASE_PER_TEAM = 172.0
SUPPLY_GROWTH = 0.0       # base capacity is flat; growth only via commitments (below)
SUPPLY_COMMIT = 0.35      # suppliers add dedicated capacity = visibility x last order x this
SUPPLIERS = {             # share of base capacity; weights: visibility, payment, stability
    "Northfield Cathode": (0.40, (0.60, 0.20, 0.20)),
    "Baylin Materials":   (0.35, (0.20, 0.60, 0.20)),
    "Corrow Chemicals":   (0.25, (0.20, 0.20, 0.60)),
}
SUPPLY_K = 2.0

# ======================================================================================
# Section 3: units (pools = system users)
# ======================================================================================
POOL = {"inbound": 30, "operations": 90, "outbound": 22, "sales": 30, "service": 24,
        "firm": 35, "hr": 12, "tech": 16, "procurement": 14}
TOTAL_POOL = sum(POOL.values())   # 273

# Section 8.1: 4P weights per unit (Product, Price, Place, Promotion)
W4P = {"inbound": (.35, .20, .30, .15), "operations": (.35, .25, .25, .15),
       "outbound": (.35, .20, .30, .15), "sales": (.40, .20, .15, .25),
       "service": (.40, .20, .20, .20), "firm": (.45, .15, .15, .25),
       "hr": (.40, .25, .15, .20), "tech": (.40, .15, .30, .15),
       "procurement": (.40, .20, .15, .25)}
# Place score by platform choice: operations needs line systems to survive internet loss
PLACE = {"operations": {"legacy": .5, "cloud": .5, "onprem": 1.0, "hybrid": .95},
         "_default":   {"legacy": .5, "cloud": 1.0, "onprem": .75, "hybrid": .95}}
PRICE_SCORE = {"bigbang": .45, "phased": .90}    # cut-over approach (phased costs +10% capex)
PROMO = {  # rollout approach -> (Promotion score, Bass p, Bass q, training $M per user)
    "none":  (.20, .03, .30, 0.0),
    "basic": (.60, .08, .35, 0.0002),
    "role":  (.95, .15, .55, 0.0006),
}

# ======================================================================================
# Section 7: catalog (subset used by the scripts). capex, opex/round at full licences,
# lead, catalog fit (Product score), type, risk, capabilities {key: level}, units served,
# data entities each capability depends on are in CAP_ENTITY below.
# ======================================================================================
O = {
 "cloud":        dict(capex=.30, opex=.10, lead=1, fit=None, kind="buy",    risk="L", caps={"it_monitoring": .7, "platform_redundancy": .8}, units=["tech"], platform="cloud"),
 "onprem":       dict(capex=.90, opex=.04, lead=2, fit=None, kind="build",  risk="M", caps={"it_monitoring": .5, "platform_redundancy": .4}, units=["tech"], platform="onprem"),
 "hybrid_plat":  dict(capex=.60, opex=.07, lead=2, fit=None, kind="hybrid", risk="M", caps={"it_monitoring": .8, "platform_redundancy": .9}, units=["tech"], platform="hybrid"),
 "sap":          dict(capex=1.80, opex=.12, lead=2, fit=.75, kind="buy",    risk="M", caps={"gl_consolidation": .9, "ap_three_way_match": .8, "mrp_planning": .8, "inventory_tracking": .6, "budgeting_planning": .7}, units=["firm", "procurement", "inbound", "operations"]),
 "netsuite":     dict(capex=1.20, opex=.10, lead=2, fit=.70, kind="buy",    risk="L", caps={"gl_consolidation": .8, "ap_three_way_match": .7, "mrp_planning": .6, "inventory_tracking": .6, "budgeting_planning": .7}, units=["firm", "procurement", "inbound", "operations"]),
 "kingdee":      dict(capex=.90, opex=.08, lead=2, fit=.68, kind="buy",    risk="L", caps={"gl_consolidation": .8, "ap_three_way_match": .7, "mrp_planning": .6, "inventory_tracking": .5, "budgeting_planning": .6}, units=["firm", "procurement", "inbound", "operations"]),
 "custom_erp":   dict(capex=2.60, opex=.06, lead=4, fit=.95, kind="build",  risk="H", caps={"gl_consolidation": .75, "ap_three_way_match": .75, "mrp_planning": .8, "inventory_tracking": .7, "budgeting_planning": .7}, units=["firm", "procurement", "inbound", "operations"]),
 "hybrid_erp":   dict(capex=2.10, opex=.13, lead=2, fit=.88, kind="hybrid", risk="M", caps={"gl_consolidation": .9, "ap_three_way_match": .9, "mrp_planning": .9, "inventory_tracking": .6, "budgeting_planning": .7}, units=["firm", "procurement", "inbound", "operations"]),
 "siemens_mes":  dict(capex=.90, opex=.06, lead=2, fit=.72, kind="buy",    risk="M", caps={"production_execution": .8, "quality_spc": .8}, units=["operations"]),
 "hybrid_mes":   dict(capex=1.10, opex=.06, lead=2, fit=.85, kind="hybrid", risk="M", caps={"production_execution": .9, "quality_spc": .8}, units=["operations"]),
 "scm_suite":    dict(capex=.70, opex=.07, lead=2, fit=.72, kind="buy",    risk="M", caps={"supplier_collaboration": .7, "transport_management": .7, "demand_forecasting": .4}, units=["procurement", "inbound", "outbound"]),
 "extranet":     dict(capex=.40, opex=.02, lead=2, fit=.90, kind="build",  risk="M", caps={"supplier_collaboration": .6}, units=["procurement", "inbound"]),
 "edi":          dict(capex=.15, opex=.02, lead=1, fit=None, kind="buy",    risk="L", caps={"edi_customer": .8, "supplier_collaboration": .2}, units=["sales", "outbound", "procurement"]),
 "salesforce":   dict(capex=.40, opex=.06, lead=1, fit=.78, kind="buy",    risk="L", caps={"customer_360": .9, "sales_pipeline": .9, "service_case_mgmt": .8, "customer_portal": .7}, units=["sales", "service"]),
 "hubspot":      dict(capex=.15, opex=.03, lead=1, fit=.65, kind="buy",    risk="L", caps={"customer_360": .7, "sales_pipeline": .8, "service_case_mgmt": .4, "customer_portal": .4}, units=["sales", "service"]),
 "workday":      dict(capex=.35, opex=.04, lead=2, fit=.80, kind="buy",    risk="L", caps={"hr_core": .9, "recruiting": .8, "learning_mgmt": .8}, units=["hr"]),
 "warehouse":    dict(capex=.25, opex=.05, lead=1, fit=None, kind="buy",    risk="L", caps={"data_store": .8}, units=["tech"], store="warehouse"),
 "lake":         dict(capex=.20, opex=.03, lead=2, fit=None, kind="build",  risk="M", caps={"data_store": .6}, units=["tech"], store="lake"),
 "integration":  dict(capex=.20, opex=.04, lead=1, fit=None, kind="buy",    risk="L", caps={"data_integration": .8}, units=["tech"]),
 "mdm":          dict(capex=.25, opex=.03, lead=2, fit=None, kind="buy",    risk="M", caps={"master_data_mgmt": .8}, units=["tech"]),
 "bi_olap":      dict(capex=.10, opex=.03, lead=1, fit=None, kind="buy",    risk="L", caps={"reporting_olap": .8}, units=["firm", "sales"]),
 "ml_forecast":  dict(capex=.30, opex=.04, lead=1, fit=None, kind="buy",    risk="M", caps={"demand_forecasting": .9}, units=["firm", "sales"]),
 "ai_vision":    dict(capex=.50, opex=.04, lead=2, fit=None, kind="buy",    risk="M", caps={"ai_vision_quality": .9}, units=["operations"]),
 "ai_invoice":   dict(capex=.15, opex=.02, lead=1, fit=None, kind="buy",    risk="M", caps={"ai_invoice_matching": .9}, units=["procurement"]),
 "ai_churn":     dict(capex=.20, opex=.01, lead=1, fit=None, kind="build",  risk="M", caps={"ai_churn_prediction": .8}, units=["sales"]),
}
NEED = {
    "cloud": 1, "onprem": 1, "hybrid_plat": 1,
    "sap": 2, "netsuite": 2, "kingdee": 2, "custom_erp": 2, "hybrid_erp": 2,
    "siemens_mes": 3, "hybrid_mes": 3,
    "scm_suite": 4, "extranet": 4, "edi": 4,
    "salesforce": 5, "hubspot": 5,
    "workday": 6,
    "warehouse": 7, "lake": 7, "integration": 7, "mdm": 7, "bi_olap": 7,
    "ml_forecast": 8, "ai_vision": 8, "ai_invoice": 8, "ai_churn": 8,
}

NO_FIT_PRODUCT = 0.80   # Product score for infrastructure/data/AI rows that have no catalog fit

# Section 9: entity each capability depends on (None = no master-data dependency)
CAP_ENTITY = {"ap_three_way_match": "vendor", "ai_invoice_matching": "vendor",
              "supplier_collaboration": "vendor", "mrp_planning": "bom",
              "inventory_tracking": "item", "production_execution": "production",
              "quality_spc": "production", "ai_vision_quality": "production",
              "customer_360": "customer", "sales_pipeline": "customer",
              "ai_churn_prediction": "customer", "customer_portal": "customer",
              "demand_forecasting": ("item", "customer"), "reporting_olap": "ALL",
              "hr_core": "employee", "learning_mgmt": "employee", "recruiting": "employee"}
ENTITY_ERR0 = {"vendor": .14, "item": .09, "bom": .08, "customer": .11,
               "production": .15, "employee": .07}
AUDIT_COST, CLEANSE_COST = 0.03, 0.04
HIRE_COST = {"developer": .03, "data_engineer": .035, "integration": .035, "support": .02}

# ======================================================================================
# Section 8.2: KPI rules (base, best, {capability or KPI-link: weight}); KPI links ("@K12")
# use the fraction of that KPI's gap already closed THIS round (evaluated earlier, §4.0).
# ======================================================================================
KPI_RULES = {
    "K11_yield":      (0.88, 0.96, {"production_execution": .40, "quality_spc": .35, "ai_vision_quality": .25}),
    "K12_inv_acc":    (0.85, 0.99, {"inventory_tracking": .60, "master_data_mgmt": .25, "mrp_planning": .15}),
    "K13_recv_err":   (0.06, 0.01, {"inventory_tracking": .50, "supplier_collaboration": .30, "master_data_mgmt": .20}),
    "K8_on_time":     (0.82, 0.98, {"mrp_planning": .35, "transport_management": .25, "inventory_tracking": .20, "@K12_inv_acc": .20}),
    "forecast_q":     (0.20, 0.90, {"demand_forecasting": .60, "sales_pipeline": .25, "reporting_olap": .15}),
    "K15_ap_match":   (0.70, 0.97, {"ap_three_way_match": .60, "supplier_collaboration": .20, "ai_invoice_matching": .20}),
    "visibility":     (0.10, 0.95, {"supplier_collaboration": .60, "edi_customer": .10, "demand_forecasting": .30}),
    "service":        (0.45, 0.90, {"service_case_mgmt": .40, "customer_360": .35, "customer_portal": .25}),
    "order_ease":     (0.40, 0.90, {"customer_portal": .60, "edi_customer": .40}),
    "K18_uptime":     (0.93, 0.995, {"it_monitoring": .50, "platform_redundancy": .50}),
    "K16_close_days": (12.0, 4.0, {"gl_consolidation": .55, "data_integration": .20, "reporting_olap": .25}),
    "K10_warranty":   (21.0, 5.0, {"service_case_mgmt": .60, "customer_portal": .20, "customer_360": .20}),
    "K6_churn":       (0.06, 0.02, {"ai_churn_prediction": .40, "customer_360": .30, "@service": .30}),
    "K20_turnover":   (0.045, 0.020, {"learning_mgmt": .40, "hr_core": .30, "@fit_avg": .30}),
    "K21_hire_days":  (60.0, 30.0, {"recruiting": .70, "hr_core": .30}),
}
KPI_ORDER = ["K12_inv_acc", "K13_recv_err", "K11_yield", "K8_on_time", "forecast_q",
             "K15_ap_match", "visibility", "service", "order_ease", "K18_uptime",
             "K16_close_days", "K10_warranty", "K6_churn", "K20_turnover", "K21_hire_days"]
# Section 8.3: legacy drift per round while the area's legacy system is still in place
DRIFT = {"K8_on_time": -0.012, "K18_uptime": -0.004, "service": -0.012, "K11_yield": -0.003,
         "K16_close_days": +0.3, "K12_inv_acc": -0.005}
DRIFT_STOPPED_BY = {"K8_on_time": "mrp_planning", "K18_uptime": "platform_redundancy",
                    "service": "service_case_mgmt", "K11_yield": "production_execution",
                    "K16_close_days": "gl_consolidation", "K12_inv_acc": "inventory_tracking"}


# ======================================================================================
# Decision scripts (section 11). Each entry: round decided and what is decided.
#   buy: option key; rollout: none/basic/role; train: share of pool trained before go-live;
#        licences: share of pool licensed; cutover: bigbang/phased
#   audit / cleanse / govern: entity; hire: kind (count)
# ======================================================================================
SCRIPTS = {
  "competent": [
    (1, dict(audit="vendor")), (1, dict(audit="item")), (1, dict(audit="customer")),
    (1, dict(hire="integration")), (1, dict(buy="hybrid_plat", rollout="role", train=1, licences=1, cutover="phased")),
    (2, dict(buy="hybrid_erp", rollout="role", train=1, licences=1, cutover="phased")),
    (2, dict(cleanse="vendor")), (2, dict(cleanse="item")), (2, dict(cleanse="bom")),
    (3, dict(buy="salesforce", rollout="role", train=1, licences=1, cutover="phased")),
    (3, dict(govern="vendor")), (3, dict(govern="item")), (3, dict(cleanse="customer")),
    (4, dict(buy="hybrid_mes", rollout="role", train=1, licences=1, cutover="phased")),
    (4, dict(buy="edi", rollout="basic", train=1, licences=1, cutover="phased")),
    (4, dict(hire="developer")), (4, dict(cleanse="production")), (5, dict(govern="production")),
    (5, dict(buy="scm_suite", rollout="role", train=1, licences=1, cutover="phased")),
    (5, dict(buy="warehouse", rollout="role", train=1, licences=1, cutover="phased")),
    (5, dict(buy="integration", rollout="role", train=1, licences=1, cutover="phased")),
    (5, dict(govern="customer")), (5, dict(govern="bom")),
    (6, dict(buy="bi_olap", rollout="role", train=1, licences=1, cutover="phased")),
    (6, dict(buy="mdm", rollout="role", train=1, licences=1, cutover="phased")),
    (6, dict(buy="workday", rollout="role", train=1, licences=1, cutover="phased")),
    (7, dict(buy="ml_forecast", rollout="role", train=1, licences=1, cutover="phased")),
    (7, dict(buy="ai_invoice", rollout="role", train=1, licences=1, cutover="phased")),
    (8, dict(buy="ai_vision", rollout="role", train=1, licences=1, cutover="phased")),
    (9, dict(buy="ai_churn", rollout="role", train=1, licences=1, cutover="phased")),
  ],
  "median": [
    (2, dict(buy="cloud", rollout="basic", train=.8, licences=1, cutover="bigbang")),
    (3, dict(audit="vendor")),
    (3, dict(buy="netsuite", rollout="basic", train=.8, licences=1, cutover="phased")),
    (4, dict(cleanse="vendor")),
    (4, dict(buy="hubspot", rollout="basic", train=.8, licences=1, cutover="bigbang")),
    (5, dict(buy="siemens_mes", rollout="basic", train=.8, licences=1, cutover="bigbang")),
    (6, dict(buy="scm_suite", rollout="basic", train=.8, licences=1, cutover="bigbang")),
    (7, dict(buy="warehouse", rollout="basic", train=.8, licences=1, cutover="bigbang")),
    (7, dict(buy="integration", rollout="basic", train=.8, licences=1, cutover="bigbang")),
    (8, dict(buy="bi_olap", rollout="basic", train=.8, licences=1, cutover="bigbang")),
  ],
  "negligent": [
    (3, dict(buy="custom_erp", rollout="none", train=0, licences=1, cutover="bigbang")),
    (6, dict(buy="hubspot", rollout="none", train=0, licences=1, cutover="bigbang")),
    (8, dict(buy="ai_invoice", rollout="basic", train=.5, licences=1, cutover="bigbang")),
  ],
}


class ScriptError(Exception):
    pass


def unlock_ok(key: str, team: dict, t: int) -> tuple[bool, str]:
    live = lambda k: team["golive"].get(k, 99) <= t
    err = team["err"]
    if key == "bi_olap":
        return (live("warehouse") and live("integration"), "needs a warehouse and integration live")
    if key == "ml_forecast":
        store = live("warehouse") or live("lake")
        return (store and live("integration") and err["item"] <= .05 and err["customer"] <= .05,
                "needs a data store, integration, and item/customer error <= 5%")
    if key == "ai_vision":
        mes = live("hybrid_mes") or live("siemens_mes")
        return (mes and (err["production"] <= .05), "needs MES live and production records error <= 5%")
    if key == "ai_churn":
        crm = live("salesforce") or live("hubspot")
        return (crm and err["customer"] <= .05, "needs CRM live and customer error <= 5%")
    if key == "ai_invoice":
        erp = any(live(k) for k in ("sap", "netsuite", "kingdee", "custom_erp", "hybrid_erp"))
        return (erp, "needs ERP accounts payable live")  # vendor quality advised, not required
    return (True, "")


def new_team(arch: str) -> dict:
    return {"arch": arch, "script": SCRIPTS[arch], "golive": {}, "buy": {}, "adopt": {},
            "trained": {}, "err": dict(ENTITY_ERR0), "governed": set(), "cleansing": set(),
            "audited": set(), "hires": {}, "platform": "legacy", "budget_left": 0.0,
            "spend": 0.0, "spend_lines": {}, "pending_capex": [], "inv": 0.0,
            "last_demand": TEAM_BASE_MWH, "fill": 1.0, "rev": 0.0, "gm": 0.0, "op": 0.0,
            "churn_prev": CHURN_BASE, "last_order": TEAM_BASE_MWH / 0.88, "rows": [],
            "kpi_hist": []}


def spend(team: dict, line: str, amount: float) -> None:
    team["spend"] += amount
    team["budget_left"] -= amount
    team["spend_lines"][line] = team["spend_lines"].get(line, 0.0) + amount


def apply_decisions(team: dict, t: int) -> None:
    team["budget_left"] += BUDGET
    # capex instalments due this round (spread evenly across the lead rounds, section 10)
    for item in list(team["pending_capex"]):
        key, amount, left = item
        spend(team, f"capex {key}", amount)
        if left - 1 == 0:
            team["pending_capex"].remove(item)
        else:
            item[2] = left - 1
    for r, d in team["script"]:
        if r != t:
            continue
        if "audit" in d:
            team["audited"].add(d["audit"]); spend(team, "audits", AUDIT_COST)
        if "cleanse" in d:
            team["cleansing"].add(d["cleanse"])
        if "govern" in d:
            team["governed"].add(d["govern"])
        if "hire" in d:
            team["hires"][d["hire"]] = team["hires"].get(d["hire"], 0) + d.get("n", 1)
        if "buy" in d:
            key = d["buy"]; o = O[key]
            ok, why = unlock_ok(key, team, t)
            if not ok:
                raise ScriptError(f"{team['arch']} R{t}: {key} not available yet: {why}")
            lead = o["lead"]
            # section 8.4: a risky option (risk H, or risk M and Build) slips one round when a
            # required skill is missing at decision: Build/Hybrid need >= 1 developer;
            # Hybrid or risk H need >= 1 integration specialist.
            risky = o["risk"] == "H" or (o["risk"] == "M" and o["kind"] == "build")
            dev_ok = o["kind"] == "buy" or team["hires"].get("developer", 0) >= 1
            int_ok = not (o["kind"] == "hybrid" or o["risk"] == "H") or team["hires"].get("integration", 0) >= 1
            if risky and not (dev_ok and int_ok):
                lead += 1
            capex = o["capex"] * (1.10 if d.get("cutover") == "phased" else 1.0)
            n = max(1, o["lead"])
            team["pending_capex"].append([key, capex / n, n])
            # first instalment now
            item = team["pending_capex"][-1]
            spend(team, f"capex {key}", item[1]); item[2] -= 1
            if item[2] == 0:
                team["pending_capex"].remove(item)
            team["golive"][key] = t + lead
            team["buy"][key] = d
            if "platform" in o:
                team["platform_pending"] = (o["platform"], t + lead)
            pool = sum(POOL[u] for u in o["units"])
            train_cost = PROMO[d["rollout"]][3] * pool * d["train"]
            spend(team, "training", train_cost)
    # hires, cleansing, opex are per round
    for kind, n in team["hires"].items():
        spend(team, f"staff {kind}", HIRE_COST[kind] * n)
    for e in team["cleansing"]:
        if team["err"][e] > 0.02:
            spend(team, "cleansing", CLEANSE_COST)
    for key, g in team["golive"].items():
        if g <= t:
            spend(team, f"opex {key}", O[key]["opex"] * team["buy"][key]["licences"])
    if team["budget_left"] < -1e-9:
        raise ScriptError(f"{team['arch']} R{t}: over budget by ${-team['budget_left']:.2f}M")
    pp = team.get("platform_pending")
    if pp and pp[1] <= t:
        team["platform"] = pp[0]


def update_data_quality(team: dict, t: int) -> None:
    for e in team["err"]:
        if e in team["cleansing"]:
            team["err"][e] = max(0.02, team["err"][e] * 0.60)
        elif e not in team["governed"]:
            team["err"][e] = min(0.30, team["err"][e] + 0.005 * (t > 1))
    # MES writes production records at source
    mes = [k for k in ("hybrid_mes", "siemens_mes") if team["golive"].get(k, 99) <= t]
    if mes and team["adopt"].get(mes[0], 0) > 0.5:
        team["err"]["production"] = min(team["err"]["production"], 0.03)


def dq_factor(team: dict, cap: str) -> float:
    dep = CAP_ENTITY.get(cap)
    if dep is None:
        return 1.0
    if dep == "ALL":
        errs = list(team["err"].values())
    elif isinstance(dep, tuple):
        errs = [team["err"][e] for e in dep]
    else:
        errs = [team["err"][dep]]
    return max(0.3, 1 - 2 * sum(errs) / len(errs))


def unit_fit(team: dict, key: str, unit: str) -> float:
    o, d = O[key], team["buy"][key]
    w = W4P[unit]
    product = o["fit"] if o["fit"] is not None else NO_FIT_PRODUCT
    price = PRICE_SCORE[d["cutover"]]
    place = PLACE.get(unit, PLACE["_default"])[team["platform"]]
    promo = PROMO[d["rollout"]][0]
    return w[0] * product + w[1] * price + w[2] * place + w[3] * promo


def effective_use(team: dict, t: int) -> tuple[dict, float]:
    """E per capability (max over options providing it), and average unit fit."""
    E, fits = {}, []
    support_hours = 2000 + 400 * team["hires"].get("support", 0) + 400 * team["hires"].get("integration", 0)
    support_need = 0.0
    live = [k for k, g in team["golive"].items() if g <= t]
    # Bass adoption, per option, pooled across its units (pool-weighted fit)
    for key in live:
        d = team["buy"][key]
        units = O[key]["units"]
        pool = sum(POOL[u] for u in units)
        fit = sum(unit_fit(team, key, u) * POOL[u] for u in units) / pool
        fits.append(fit)
        _, p, q, _ = PROMO[d["rollout"]]
        if key not in team["adopt"]:
            team["adopt"][key] = 0.5 * d["train"] * fit          # trained users start at go-live
        else:
            A = team["adopt"][key]
            team["adopt"][key] = A + fit * (p + q * A) * (1 - A)
        rounds_live = t - team["golive"][key]
        support_need += pool * team["adopt"][key] * (1.0 if rounds_live < 2 else 0.3)
    support_ratio = min(1.0, support_hours / support_need) if support_need else 1.0
    throughput = 0.6 if team["platform"] == "legacy" else 1.0
    for key in live:
        d = team["buy"][key]
        A = team["adopt"][key]
        trained = d["train"] + (1 - d["train"]) * 0.5 * (PROMO[d["rollout"]][0])  # on-the-job
        cap_ratio = min(1.0, d["licences"] / max(A, 1e-9), trained / max(A, 1e-9),
                        support_ratio, throughput)
        for cap, level in O[key]["caps"].items():
            e = level * A * cap_ratio * dq_factor(team, cap)
            E[cap] = min(1.0, max(E.get(cap, 0.0), e) if cap != "supplier_collaboration"
                         else E.get(cap, 0.0) + e)
    fit_avg = sum(fits) / len(fits) if fits else 0.45
    return E, fit_avg


def kpis(team: dict, t: int, E: dict, fit_avg: float) -> dict:
    k, closed = {}, {}
    for name in KPI_ORDER:
        base, best, w = KPI_RULES[name]
        if name in DRIFT and E.get(DRIFT_STOPPED_BY[name], 0.0) < 0.3:
            base += DRIFT[name] * (t - 1)
        frac = 0.0
        for c, wt in w.items():
            if c == "@fit_avg":
                frac += wt * max(0.0, (fit_avg - 0.45) / 0.5)
            elif c.startswith("@"):
                frac += wt * closed[c[1:]]
            else:
                frac += wt * E.get(c, 0.0)
        frac = min(1.0, frac)
        closed[name] = frac
        k[name] = base + (best - base) * frac
    # AI-risk event (section 9.3): invoice ML on dirty vendor data amplifies bad matches
    if E.get("ai_invoice_matching", 0) > 0 and team["err"]["vendor"] > 0.05:
        k["K15_ap_match"] -= 2 * team["err"]["vendor"] * team["adopt"].get("ai_invoice", 0)
    k["NPS"] = round(80 * k["service"] - 24)
    k["DQ_index"] = sum(max(0.3, 1 - 2 * e) for e in team["err"].values()) / len(team["err"])
    return k


def run(teams: list[str], perfect_forecast: bool = False) -> list[dict]:
    n = len(teams)
    st = [new_team(a) for a in teams]
    a0 = None
    for t in range(1, ROUNDS + 1):
        price = PRICE0 * (1 - PRICE_DECLINE) ** (t - 1)
        mat_cost = MATERIAL_COST0 * (1 - MATERIAL_DECLINE) ** (t - 1)
        season = SEASON[(t - 1) % 4]
        market = n * TEAM_BASE_MWH * (1 + INCUMBENT_SLOTS) * (1 + VOLUME_GROWTH) ** (t - 1) * season
        # 1-3: decisions, data quality, effective use, KPIs
        ks = []
        for s in st:
            apply_decisions(s, t)
            update_data_quality(s, t)
            E, fit_avg = effective_use(s, t)
            s["E"] = E
            ks.append(kpis(s, t, E, fit_avg))
        # 4: customer attractiveness (uses last round's fill rate and churn: lagged)
        A = []
        for s, m in zip(st, ks):
            quality = (m["K11_yield"] - 0.80) / 0.18
            place = m["K8_on_time"] * s["fill"]
            A.append(0.30 * quality + 0.30 * place + 0.15 * m["order_ease"] + 0.25 * m["service"])
        if a0 is None:
            a0 = A[0]      # round-1 attractiveness, identical for every team
        a_inc = a0 * (1 + INCUMBENT_GAIN) ** (t - 1)
        denom = sum(a ** SHARE_K for a in A) + INCUMBENT_SLOTS * n * a_inc ** SHARE_K
        demand = [market * a ** SHARE_K / denom * (1 + CHURN_BASE - s["churn_prev"])
                  for a, s in zip(A, st)]
        # 5: forecast and plan (forecast before netting stock = K17's basis)
        forecast = [d if perfect_forecast else m["forecast_q"] * d + (1 - m["forecast_q"]) * s["last_demand"]
                    for s, m, d in zip(st, ks, demand)]
        plan = [max(0.0, f - s["inv"]) for f, s in zip(forecast, st)]
        order = [p / m["K11_yield"] for p, m in zip(plan, ks)]
        # 6: supplier allocation, supplier by supplier (S25)
        got = [0.0] * n
        for sname, (cap_share, (wv, wp, ws)) in SUPPLIERS.items():
            base_cap = n * SUPPLY_BASE_PER_TEAM * (1 + SUPPLY_GROWTH) ** (t - 1) * cap_share
            B = [wv * m["visibility"] + wp * (m["K15_ap_match"] - 0.6) / 0.4 + ws * m["forecast_q"]
                 for m in ks]
            bsum = sum(b ** SUPPLY_K for b in B)
            want = [o * cap_share for o in order]
            dedicated = [SUPPLY_COMMIT * m["visibility"] * s["last_order"] * cap_share
                         for s, m in zip(st, ks)]
            alloc = [base_cap * b ** SUPPLY_K / bsum + dd for b, dd in zip(B, dedicated)]
            g = [min(w_, a) for w_, a in zip(want, alloc)]
            spare = base_cap + sum(dedicated) - sum(g)
            short = [w_ - x for w_, x in zip(want, g)]
            if spare > 0 and sum(short) > 0:
                tot = sum(short)
                g = [x + min(sh, spare * sh / tot) for x, sh in zip(g, short)]
            got = [a + b for a, b in zip(got, g)]
        # 7: production, sales, P&L
        for i, s in enumerate(st):
            m = ks[i]
            cap = PLANT_CAP0 * (1 + VOLUME_GROWTH) ** (t - 1) * m["K18_uptime"]
            made = min(got[i] * m["K11_yield"], cap)
            avail = made + s["inv"]
            sold = min(demand[i], avail)
            s["inv"] = avail - sold
            fill = sold / demand[i] if demand[i] else 1.0
            rev = sold * price
            materials = sold * mat_cost / m["K11_yield"]
            conversion = CONVERSION_FIXED + DOWNTIME_COST * (1 - m["K18_uptime"])
            unit_costs = UNIT_RUN_COST \
                - 0.005 * 100 * (m["K15_ap_match"] - 0.70) \
                - 0.015 * (12.0 - m["K16_close_days"]) \
                - 0.02 * 100 * (m["K12_inv_acc"] - 0.85) \
                - 0.01 * (21.0 - m["K10_warranty"]) \
                - 0.008 * 614 * (0.045 - m["K20_turnover"])
            carry = s["inv"] * mat_cost * CARRY_RATE
            gm = rev - materials - conversion
            op = gm - unit_costs - carry
            m["K17_fc_acc"] = 1 - abs(forecast[i] - demand[i]) / demand[i]
            m["K3_cost_kwh"] = (materials + conversion) / sold * 1000 if sold else 0.0
            m["K9_fill"] = fill
            m["K14_supply_fill"] = got[i] / order[i] if order[i] else 1.0
            m["op_margin"] = op / rev if rev else 0.0
            s["rev"] += rev; s["gm"] += gm; s["op"] += op
            s["fill"] = fill
            s["churn_prev"] = m["K6_churn"]
            s["last_demand"] = demand[i]
            s["last_order"] = order[i]
            s["kpi_hist"].append(m)
            s["rows"].append((t, round(demand[i], 1), round(forecast[i], 1), round(order[i], 1),
                              round(got[i], 1), round(sold, 1), round(s["inv"], 1), round(rev, 2),
                              round(m["K11_yield"], 3), round(m["K8_on_time"], 3),
                              round(m["forecast_q"], 2), round(m["K15_ap_match"], 3),
                              round(m["K17_fc_acc"], 3), round(s["budget_left"], 2)))
    return st


def main() -> int:
    ok = True
    def check(label: str, cond: bool) -> None:
        nonlocal ok
        ok &= cond
        print(f"  [{'pass' if cond else 'FAIL'}] {label}")

    mixes = {"N=6 mixed": ["competent"] * 2 + ["median"] * 2 + ["negligent"] * 2,
             "N=10 mixed": ["competent"] * 3 + ["median"] * 4 + ["negligent"] * 3}
    res = {}
    for label, teams in mixes.items():
        r = run(teams)
        res[label] = {s["arch"]: s for s in r}
        print(f"\n=== {label} ===")
        for a, s in res[label].items():
            print(f"{a:10s} cumulative revenue ${s['rev']:6.1f}M  R1 ${s['rows'][0][7]:5.2f}M  "
                  f"R10 ${s['rows'][-1][7]:5.2f}M  gross margin {100 * s['gm'] / s['rev']:4.1f}%  "
                  f"operating profit ${s['op']:5.1f}M  transformation spend ${s['spend']:5.2f}M")
    allc = run(["competent"] * 10)
    allm = run(["median"] * 10)
    print(f"\n=== N=10 all competent === each ${allc[0]['rev']:.1f}M")
    print(f"=== N=10 all median    === each ${allm[0]['rev']:.1f}M")
    pf = {s["arch"]: s for s in run(mixes["N=6 mixed"], perfect_forecast=True)}

    print("\nChecks")
    m6 = res["N=6 mixed"]
    c, md, g = (m6[a]["rev"] for a in ("competent", "median", "negligent"))
    check("revenue bands, N=6: competent 175-225, median 130-170, negligent 85-125",
          175 <= c <= 225 and 130 <= md <= 170 and 85 <= g <= 125)
    c10 = res["N=10 mixed"]["competent"]["rev"]
    check("S27 scaling: competent at N=6 vs N=10 within 2%", abs(c - c10) / c < 0.02)
    check("all-competent section: every team at or above the median band floor ($130M)",
          allc[0]["rev"] >= 130)
    late = lambda s, key: sum(h[key] for h in s["kpi_hist"][5:]) / 5   # rounds 6-10
    for key, better_high in (("K11_yield", True), ("K8_on_time", True), ("K15_ap_match", True),
                             ("K17_fc_acc", True), ("NPS", True), ("DQ_index", True),
                             ("K18_uptime", True), ("K16_close_days", False), ("K6_churn", False),
                             ("K13_recv_err", False), ("op_margin", True)):
        v = [late(m6[a], key) for a in ("competent", "median", "negligent")]
        if key == "K17_fc_acc":   # only forecasting tools separate teams; naive methods tie
            cond = v[0] > max(v[1], v[2])
        else:
            cond = v[0] > v[1] > v[2] if better_high else v[0] < v[1] < v[2]
        check(f"ordering competent > median > negligent on {key} (rounds 6-10 mean: "
              f"{', '.join(f'{x:.3f}' for x in v)})", cond)
    neg = m6["negligent"]
    check("negligent revenue declines R1 -> R10", neg["rows"][-1][7] < neg["rows"][0][7] * 0.85)
    check("supplier squeeze: negligent receives less than it orders in some round R6-R10",
          any(r[4] < r[3] - 0.5 for r in neg["rows"][5:]))
    comp = m6["competent"]
    lost = sum(r[1] - r[5] for r in comp["rows"][3:7]) / sum(r[1] for r in comp["rows"][3:7])
    check(f"positive disappointment: competent loses >= 5% of demand in R4-R7 to under-planning ({lost:.1%})",
          lost >= 0.05)
    check(f"planning matters: perfect forecasting lifts competent revenue by >= 3% "
          f"({pf['competent']['rev'] / comp['rev'] - 1:.1%})", pf["competent"]["rev"] >= 1.03 * comp["rev"])
    ap = [h["K15_ap_match"] for h in neg["kpi_hist"]]
    check(f"AI-risk event: negligent AP match after invoice ML (R10 {ap[9]:.3f}) is below R8 ({ap[7]:.3f})",
          ap[9] < ap[7])
    SCRIPTS["_overspend"] = [(1, dict(buy=k, rollout="none", train=0, licences=1, cutover="bigbang"))
                             for k in ("sap", "hybrid_erp", "custom_erp")]
    try:
        run(["_overspend", "median"])
        rejected = False
    except ScriptError:
        rejected = True
    del SCRIPTS["_overspend"]
    check("budget enforced: a script that overspends is rejected (the three archetypes ran within it)", rejected)
    print("\nTARGETS MET" if ok else "\nTARGETS MISSED")

    if "-v" in sys.argv:
        for a, s in m6.items():
            print(f"\n{a}: (t, demand, forecast, ordered, received, sold, stock, revenue, yield,"
                  f" on_time, q, ap_match, fc_acc, budget_left)")
            for row in s["rows"]:
                print("  ", row)
            print("  go-live:", dict(sorted(s["golive"].items(), key=lambda kv: kv[1])))
            print("  spend lines:", {k: round(v, 3) for k, v in sorted(s["spend_lines"].items())})
            print("  end errors:", {k: round(v, 3) for k, v in s["err"].items()})
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
