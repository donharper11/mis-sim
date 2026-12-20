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
PACKS = (ROOT / "packs" / "quellis_transformation", ROOT / "packs" / "quellis_transformation_080")

UNIT_KEYS = {"inbound": "inbound_logistics", "operations": "operations", "outbound": "outbound_logistics",
             "sales": "sales_marketing", "service": "service", "firm": "finance", "hr": "human_resources",
             "tech": "technology", "procurement": "procurement"}

# The model's unlock rules are code (unlock_ok); here they are data: every group must have at
# least one live option, and listed data entities must be at or below the error ceiling.
UNLOCKS = {
    "bi_olap": {"requires": [["warehouse"], ["integration"]], "max_error": {},
                "why": "needs a warehouse and integration live"},
    "data_mart": {"requires": [["warehouse", "lake"]], "max_error": {},
                  "why": "needs a data warehouse or data lake live"},
    "ml_forecast": {"requires": [["warehouse", "lake"], ["integration"]], "max_error": {"item": 0.05, "customer": 0.05},
                    "why": "needs a data store, integration, and item/customer error <= 5%"},
    "ai_vision": {"requires": [["hybrid_mes", "siemens_mes"]], "max_error": {"production": 0.05},
                  "why": "needs MES live and production records error <= 5%"},
    "ai_churn": {"requires": [["salesforce", "hubspot"]], "max_error": {"customer": 0.05},
                 "why": "needs CRM live and customer error <= 5%"},
    "ai_invoice": {"requires": [["sap", "netsuite", "kingdee", "custom_erp", "hybrid_erp"]], "max_error": {},
                   "why": "needs ERP accounts payable live"},
}

# Every student team runs a rival battery company. The rival names are case content; the
# section seed assigns one to each team so the industry board reads like a market.
RIVAL_COMPANIES = [
    "Ampfield Energy",
    "Cellmark Power",
    "Northstar Cell Works",
    "Kestrel Batteries",
    "Helio Storage",
    "Brimstone Cells",
    "Aurelia Energy",
    "Joule Foundry",
    "Cascade Storage",
    "Ironside Power",
]
INCUMBENTS = ["Meridian Energy Group", "Atlas Power Cells"]

# Student-facing strategy briefs for the Strategy screen. The focus keys must exist in
# scoring.kpis; the screen shows the opening values and targets from that block.
STRATEGY_NOTES = {
    "cost_leadership": {
        "summary": "Win by running the lowest-cost battery operation in the industry. Every unit is judged on yield, cost per good kWh and tight purchasing.",
        "focus": ["K3_cost_kwh", "K11_yield", "K15_ap_match"],
    },
    "differentiation": {
        "summary": "Win by offering a product and experience rivals cannot copy. Yield, customer advocacy and fast warranty resolution lead the scorecard.",
        "focus": ["K11_yield", "NPS", "K10_warranty"],
    },
    "customer_supplier_intimacy": {
        "summary": "Win by locking customers and suppliers into the firm. Keep buyers from leaving, deliver on time and keep supply flowing.",
        "focus": ["K6_churn", "K8_on_time", "K14_supply_fill"],
    },
    "focus_strategy": {
        "summary": "Win by serving one chosen segment better than anyone else. Market share in the segment, retention and advocacy matter most.",
        "focus": ["K5_share", "K6_churn", "NPS"],
    },
}

# Which value-chain unit owns each scorecard KPI, so the Dashboard Performance tab can
# group measures by the part of the operation they belong to.
UNIT_CODES = {
    "inbound_logistics": "IL", "operations": "OP", "outbound_logistics": "OL",
    "sales_marketing": "SM", "service": "SV", "finance": "FI",
    "human_resources": "HR", "technology": "TC", "procurement": "PR",
}
KPI_UNITS = {
    "revenue": "finance", "op_margin": "finance", "K3_cost_kwh": "operations",
    "K4_value": "finance", "K5_share": "sales_marketing", "K6_churn": "sales_marketing",
    "NPS": "service", "K8_on_time": "outbound_logistics", "K9_fill": "outbound_logistics",
    "K10_warranty": "service", "K11_yield": "operations", "K12_inv_acc": "inbound_logistics",
    "K13_recv_err": "inbound_logistics", "K14_supply_fill": "procurement",
    "K15_ap_match": "procurement", "K16_close_days": "finance", "K17_fc_acc": "sales_marketing",
    "K18_uptime": "technology", "K19_trained": "human_resources", "K20_turnover": "human_resources",
    "K21_hire_days": "human_resources", "K22_on_time": "technology", "DQ_index": "technology",
}

# design/10 §3.1: total headcount by value-chain unit (614 people). System-user pools are in
# the model's POOL map; both are shown on the starting-estate company view.
HEADCOUNT = {
    "inbound_logistics": 36, "operations": 410, "outbound_logistics": 28,
    "sales_marketing": 32, "service": 26, "finance": 40,
    "human_resources": 12, "technology": 16, "procurement": 14,
}

# design/10 §2 and design/09 S37/S38: the inherited company estate every rival starts with.
# Display content only; the scored baseline remains the design/10 model's starting constants.
BASELINE = {
    "headline": "Every rival starts from the same inherited battery company.",
    "summary": [
        "614 people across two cell plants, one pack-assembly plant and a head office.",
        "A 12-year-old customised on-premises accounting and order-entry package runs on one server room with no monitoring or disaster recovery.",
        "Production planning and stock still run on paper travellers, Excel and Access, with batch stock updates.",
        "Orders to suppliers go by email and PDF; sales reps keep customer records in spreadsheets and a shared service inbox.",
        "HR lives in spreadsheets, there is no warehouse system, and nobody owns master data.",
    ],
    "platform_note": "One server room; no monitoring, no disaster recovery, limited capacity.",
    "assets": [
        {"key": "server_room", "name": "Dell PowerEdge servers", "category": "Infrastructure", "asset_class": "infrastructure",
         "vendor": "Dell", "used_for": "Run Sage 300, file shares and the stock database", "implemented": "Round 0", "rating": "Fair",
         "training_units": ["tech"]},
        {"key": "server_os", "name": "Windows Server 2019", "category": "Infrastructure", "asset_class": "infrastructure",
         "vendor": "Microsoft", "used_for": "Server hosts in the server room", "implemented": "Round 0", "rating": "Fair",
         "training_units": ["tech"]},
        {"key": "desktops", "name": "HP EliteDesk desktop PCs", "category": "End-user", "asset_class": "infrastructure",
         "vendor": "HP", "used_for": "Office and plant-floor work", "implemented": "Round 0", "rating": "Fair",
         "training_units": ["inbound", "operations", "outbound", "sales", "service", "firm", "hr", "tech", "procurement"]},
        {"key": "phones", "name": "Company Android phones", "category": "End-user", "asset_class": "infrastructure",
         "vendor": "Android", "used_for": "Calls, email and approvals away from a desk", "implemented": "Round 0", "rating": "Fair",
         "training_units": ["inbound", "operations", "outbound", "sales", "service", "firm", "hr", "tech", "procurement"]},
        {"key": "plant_equipment", "name": "Automated assembly line and 2 robot cells", "category": "Plant",
         "asset_class": "infrastructure", "vendor": "Mixed", "used_for": "Coating, stacking and pack assembly on Lines 1 and 2",
         "implemented": "Round 0", "rating": "Good", "training_units": ["operations"]},
        {"key": "firewall", "name": "Perimeter firewall", "category": "Network", "asset_class": "infrastructure",
         "vendor": "Network appliance", "used_for": "Office and plant internet access", "implemented": "Round 0", "rating": "Fair",
         "training_units": ["tech"]},
        {"key": "email", "name": "Microsoft Exchange email", "category": "Collaboration", "asset_class": "infrastructure",
         "vendor": "Microsoft", "used_for": "Email and the shared service inbox", "implemented": "Round 0", "rating": "Good",
         "training_units": ["inbound", "operations", "outbound", "sales", "service", "firm", "hr", "tech", "procurement"]},
        {"key": "spreadsheets", "name": "Microsoft Excel and Access", "category": "Applications", "asset_class": "application",
         "vendor": "Microsoft", "used_for": "Planning, stock sheets, customer lists and AP matching", "implemented": "Round 0", "rating": "Weak",
         "training_units": ["inbound", "operations", "outbound", "sales", "firm", "hr", "procurement"]},
        {"key": "stock_database", "name": "SQL Server 2016", "category": "Data", "asset_class": "infrastructure",
         "vendor": "Microsoft", "used_for": "Stock database behind the planners' spreadsheets", "implemented": "Round 0", "rating": "Fair",
         "training_units": ["operations", "inbound"]},
        {"key": "erp", "name": "Sage 300", "category": "Applications", "asset_class": "application", "vendor": "Sage",
         "used_for": "Accounting, order entry and purchasing records", "implemented": "Round 0", "rating": "Weak",
         "training_units": ["firm", "procurement", "inbound", "operations"]},
    ],
}

# Student words for the decision screens (design/10 §7 and §3.2). The engine does not read these.
# content() refuses to write a pack if a catalog key has no name here.
NEED_NAMES = {
    1: "Platform", 2: "ERP", 3: "MES", 4: "Supply chain",
    5: "CRM", 6: "HR", 7: "Data", 8: "AI",
}
OPTION_NAMES = {
    "cloud": "Public cloud", "onprem": "On-premises refresh", "hybrid_plat": "Hybrid platform",
    "sap": "SAP S/4HANA Cloud", "netsuite": "Oracle NetSuite", "kingdee": "Kingdee Cloud",
    "custom_erp": "Custom ERP", "hybrid_erp": "Hybrid ERP",
    "siemens_mes": "Siemens Opcenter", "hybrid_mes": "Hybrid manufacturing system",
    "scm_suite": "Supply chain suite", "extranet": "Supplier extranet", "edi": "EDI service",
    "salesforce": "Salesforce", "hubspot": "HubSpot", "workday": "Workday",
    "warehouse": "Cloud warehouse", "lake": "Data lake", "integration": "Integration platform",
    "mdm": "Master data management", "bi_olap": "BI and OLAP",
    "ml_forecast": "Forecasting", "ai_vision": "Vision inspection",
    "ai_invoice": "Invoice matching", "ai_churn": "Churn prediction",
    "collab": "Collaboration and email suite", "knowledge": "Knowledge and content management",
    "data_mart": "Department data mart",
}
ROLLOUT_NAMES = {
    "none": "None, announcement only",
    "basic": "Basic training",
    "role": "Role-based training and champions",
}
CUTOVER_NAMES = {"bigbang": "Big bang", "phased": "Phased"}
HIRE_NAMES = {
    "developer": "Developer", "data_engineer": "Data engineer",
    "integration": "Integration specialist", "support": "Support",
}
ENTITY_DISPLAY = {
    "vendor": {"name": "Vendor master", "symptom": "Accounts payable mismatches and double payments"},
    "item": {"name": "Item master", "symptom": "Counts disagree with the system"},
    "bom": {"name": "Bill of materials", "symptom": "Mid-run material shortages"},
    "customer": {"name": "Customer master", "symptom": "Two representatives calling one buyer"},
    "production": {"name": "Production records", "symptom": "Defects that cannot be traced"},
    "employee": {"name": "Employee records", "symptom": "Wrong training records"},
}
MEASURES = {
    "revenue": {"name": "Revenue", "format": "money_millions"},
    "operating_profit": {"name": "Operating profit", "format": "money_millions"},
    "op_margin": {"name": "Operating margin", "format": "percent"},
    "demand": {"name": "Demand", "format": "quantity", "unit": "MWh"},
    "sold": {"name": "Sold", "format": "quantity", "unit": "MWh"},
    "K3_cost_kwh": {"name": "Cost per good kWh", "format": "quantity", "unit": "$/kWh"},
    "K4_value": {"name": "Net transformation value", "format": "money_millions"},
    "K5_share": {"name": "Customer adoption share", "format": "percent"},
    "K6_churn": {"name": "Customer churn", "format": "percent"},
    "NPS": {"name": "Net Promoter Score", "format": "number"},
    "K8_on_time": {"name": "On-time delivery", "format": "percent"},
    "K9_fill": {"name": "Order fill rate", "format": "percent"},
    "K10_warranty": {"name": "Warranty claim cycle", "format": "days"},
    "K11_yield": {"name": "Production yield", "format": "percent"},
    "K12_inv_acc": {"name": "Inventory record accuracy", "format": "percent"},
    "K13_recv_err": {"name": "Receiving error rate", "format": "percent"},
    "K14_supply_fill": {"name": "Supply fill rate", "format": "percent"},
    "K15_ap_match": {"name": "Accounts payable match rate", "format": "percent"},
    "K16_close_days": {"name": "Days to close", "format": "days"},
    "K17_fc_acc": {"name": "Forecast accuracy", "format": "percent"},
    "K18_uptime": {"name": "Critical system uptime", "format": "percent"},
    "K19_trained": {"name": "Training coverage", "format": "percent"},
    "K20_turnover": {"name": "Staff turnover", "format": "percent"},
    "K21_hire_days": {"name": "Time to hire", "format": "days"},
    "K22_on_time": {"name": "Projects on time", "format": "percent"},
    "DQ_index": {"name": "Data quality index", "format": "number"},
}


# Design/09 S35, S36, S39/S40 and S44 rich decision fields. These are optional inputs on
# each model_buy; absent values reproduce the calibrated design/10 behaviour exactly.
DECISION_FIELDS = {
    "tiers": {
        "basic": {"label": "Basic", "cost_multiplier": 0.85, "effect_multiplier": 0.90},
        "standard": {"label": "Standard", "cost_multiplier": 1.0, "effect_multiplier": 1.0},
        "advanced": {"label": "Advanced", "cost_multiplier": 1.25, "effect_multiplier": 1.10},
        "premium": {"label": "Premium", "cost_multiplier": 1.55, "effect_multiplier": 1.20},
    },
    # Core add-on set shared by applications and infrastructure. Each add-on is a slider
    # level 0-100; cost and capability effect scale linearly with the chosen level. The
    # only exception is mobile_portal, which is hidden on platform/hardware components
    # (need 1) such as servers, firewalls and cloud/on-premises platforms.
    "addon_scale": {"min": 0, "max": 100, "step": 5},
    "addons": {
        "integration": {
            "label": "Integration and master data",
            "description": "Connect this component to other systems and keep shared records consistent.",
            "capex": 0.06, "opex": 0.006, "exclude_needs": [],
            "caps": {"data_integration": 0.06, "master_data_mgmt": 0.05},
            "levels": [
                {"min": 1, "max": 25, "label": "Basic",
                 "description": "Batch file exchange with one key system."},
                {"min": 26, "max": 50, "label": "Standard",
                 "description": "Scheduled two-way interfaces for orders, finance and shared records."},
                {"min": 51, "max": 75, "label": "Advanced",
                 "description": "Near real-time APIs and governed master data for key entities."},
                {"min": 76, "max": 100, "label": "Leading",
                 "description": "Event-driven integration across the estate with master-data governance."},
            ],
        },
        "analytics": {
            "label": "Analytics and AI",
            "description": "Reporting, forecasting and AI-assisted decisions on this component's data.",
            "capex": 0.08, "opex": 0.008, "exclude_needs": [],
            "caps": {"reporting_olap": 0.04, "demand_forecasting": 0.03,
                     "ai_invoice_matching": 0.025, "ai_vision_quality": 0.025},
            "levels": [
                {"min": 1, "max": 25, "label": "Basic",
                 "description": "Standard operational reports and dashboards."},
                {"min": 26, "max": 50, "label": "Standard",
                 "description": "Cross-system reporting with demand and cost forecasts."},
                {"min": 51, "max": 75, "label": "Advanced",
                 "description": "AI-assisted forecasting, invoice matching and quality inspection."},
                {"min": 76, "max": 100, "label": "Leading",
                 "description": "Predictive planning and continuous AI decision support across units."},
            ],
        },
        "automation": {
            "label": "Workflow automation",
            "description": "Automate approvals, documents and exception handling around this component.",
            "capex": 0.05, "opex": 0.005, "exclude_needs": [],
            "caps": {"production_execution": 0.04, "ap_three_way_match": 0.04, "quality_spc": 0.03},
            "levels": [
                {"min": 1, "max": 25, "label": "Basic",
                 "description": "Alerts and simple manual approval routing."},
                {"min": 26, "max": 50, "label": "Standard",
                 "description": "Automated approvals and document workflows."},
                {"min": 51, "max": 75, "label": "Advanced",
                 "description": "Rules-driven production and supplier exception handling."},
                {"min": 76, "max": 100, "label": "Leading",
                 "description": "End-to-end automated workflows with adaptive exception control."},
            ],
        },
        "security": {
            "label": "Security and monitoring",
            "description": "Identity, access control, monitoring and resilience for this component.",
            "capex": 0.06, "opex": 0.006, "exclude_needs": [],
            "caps": {"platform_redundancy": 0.04, "it_monitoring": 0.04},
            "levels": [
                {"min": 1, "max": 25, "label": "Basic",
                 "description": "Single sign-on and role-based access."},
                {"min": 26, "max": 50, "label": "Standard",
                 "description": "Access monitoring, backups and recovery procedures."},
                {"min": 51, "max": 75, "label": "Advanced",
                 "description": "Continuous monitoring, failover and identity governance."},
                {"min": 76, "max": 100, "label": "Leading",
                 "description": "Zero-trust access, automated response and tested resilience."},
            ],
        },
        "mobile_portal": {
            "label": "Mobile and portal access",
            "description": "Self-service mobile and portal channels for customers, suppliers and staff.",
            "capex": 0.05, "opex": 0.005, "exclude_needs": [1],
            "caps": {"customer_portal": 0.04, "supplier_collaboration": 0.04,
                     "service_case_mgmt": 0.03},
            "levels": [
                {"min": 1, "max": 25, "label": "Basic",
                 "description": "Mobile view of core records."},
                {"min": 26, "max": 50, "label": "Standard",
                 "description": "Customer and supplier self-service portal."},
                {"min": 51, "max": 75, "label": "Advanced",
                 "description": "Mobile transactions and service case management."},
                {"min": 76, "max": 100, "label": "Leading",
                 "description": "Omnichannel self-service with partner integration and real-time tracking."},
            ],
        },
    },
    "training": {
        "formats": {
            "class": {"label": "Classroom", "cost_multiplier": 1.0, "effect_multiplier": 1.0},
            "online": {"label": "Online, self-paced", "cost_multiplier": 0.55, "effect_multiplier": 0.85},
            "vendor": {"label": "Vendor-led", "cost_multiplier": 1.25, "effect_multiplier": 1.08},
            "job": {"label": "On the job", "cost_multiplier": 0.70, "effect_multiplier": 0.90},
        },
        "providers": {
            "hr": {"label": "In-house HR trainers", "cost_multiplier": 1.0, "effect_multiplier": 1.0},
            "vendor": {"label": "The application vendor", "cost_multiplier": 1.20, "effect_multiplier": 1.05},
            "integrator": {"label": "Accenture (integrator)", "cost_multiplier": 1.35, "effect_multiplier": 1.10},
        },
        "baseline": {"format": "class", "provider": "hr", "hours": 12, "practice": 40, "coach": 20},
        "existing_per_user": 0.0002,
        "hours_min": 2, "hours_max": 40, "practice_min": 0, "practice_max": 100, "coach_min": 0, "coach_max": 100,
        "weights": {
            "hours_effect": 0.012, "practice_effect": 0.0015, "coach_effect": 0.0012,
            "hours_cost": 0.035, "practice_cost": 0.003, "coach_cost": 0.0025,
        },
        "effect_min": 0.50, "effect_cap": 1.50, "cost_min": 0.40, "cost_cap": 4.0,
        "levels": {
            "hours": [
                {"min": 2, "max": 8, "label": "Awareness",
                 "description": "Short refresher on key transactions."},
                {"min": 9, "max": 18, "label": "Working",
                 "description": "Enough depth for everyday use."},
                {"min": 19, "max": 30, "label": "Advanced",
                 "description": "Deep hands-on work and exception handling."},
                {"min": 31, "max": 40, "label": "Leading",
                 "description": "Expert and super-user depth."},
            ],
            "practice": [
                {"min": 0, "max": 20, "label": "Basic",
                 "description": "Demonstration only, little hands-on work."},
                {"min": 21, "max": 40, "label": "Standard",
                 "description": "Guided exercises in a safe training environment."},
                {"min": 41, "max": 70, "label": "Advanced",
                 "description": "Supervised practice on real work."},
                {"min": 71, "max": 100, "label": "Leading",
                 "description": "Full simulation and certification before go-live."},
            ],
            "coach": [
                {"min": 0, "max": 20, "label": "Basic",
                 "description": "Few or no structured follow-up sessions."},
                {"min": 21, "max": 40, "label": "Standard",
                 "description": "Scheduled check-ins after training."},
                {"min": 41, "max": 70, "label": "Advanced",
                 "description": "Structured coaching and peer mentoring."},
                {"min": 71, "max": 100, "label": "Leading",
                 "description": "Embedded coaching and champion support."},
            ],
        },
    },
    "rollout_assets": {
        "redesign": {"label": "Job and process redesign", "cost_max": 0.20,
                     "description": "Redesign jobs and processes around the new system."},
        "rights": {"label": "Decision rights", "cost_max": 0.03,
                   "description": "Move decision rights to the people who run the new process."},
        "project_team": {"label": "Project team (integrator-led)", "cost_max": 0.25,
                         "support_hours_per_100": 80,
                         "description": "Integrator-led project team adds support capacity while live."},
        "sponsor": {"label": "Senior sponsorship", "cost_max": 0.02,
                    "description": "Visible senior sponsorship drives adoption."},
        "power_users": {"label": "Power users", "cost_max": 0.06,
                        "description": "Power users support colleagues and spread adoption."},
        "incentives": {"label": "Incentives", "cost_max": 0.05,
                       "description": "Incentives reward adoption and new ways of working."},
    },
    "rollout_effects": {
        "capture_redesign": 0.20, "capture_rights": 0.05, "capture_cap": 1.25,
        "initial_sponsor": 0.15, "initial_power_users": 0.10, "initial_incentives": 0.08, "initial_cap": 1.35,
        "redesign_penalty_start": 70, "redesign_penalty": 0.05,
        "bass_p_power_users": 0.02, "bass_p_sponsor": 0.01,
        "bass_q_sponsor": 0.10, "bass_q_power_users": 0.08, "bass_q_incentives": 0.06, "bass_q_cap": 0.9,
    },
}

# Pack 0.7.0 additions. Kept as explicit pack content so the design/10 reference model and
# golden calibration stay unchanged; these options unlock only when chosen by a team.
EXTRA_OPTIONS = {
    "collab": dict(capex=.30, opex=.05, lead=1, fit=None, kind="buy", risk="L",
                   caps={"enterprise_collaboration": .85},
                   units=["inbound", "operations", "outbound", "sales", "service", "firm", "hr", "tech", "procurement"]),
    "knowledge": dict(capex=.20, opex=.03, lead=1, fit=None, kind="buy", risk="L",
                      caps={"knowledge_mgmt": .85},
                      units=["inbound", "operations", "outbound", "sales", "service", "firm", "hr", "tech", "procurement"]),
    "data_mart": dict(capex=.12, opex=.02, lead=1, fit=None, kind="buy", risk="L",
                      caps={"reporting_olap": .55, "data_store": .45},
                      units=["firm", "sales", "operations"]),
}
EXTRA_NEEDS = {"collab": 1, "knowledge": 1, "data_mart": 7}
EXTRA_CATEGORIES = {"collab": "Collaboration", "knowledge": "Knowledge", "data_mart": "Data mart"}
ASSET_CLASS = {
    # Shared Enterprise Infrastructure: firm-wide platforms, data foundations, collaboration and knowledge.
    "cloud": "infrastructure", "onprem": "infrastructure", "hybrid_plat": "infrastructure",
    "warehouse": "infrastructure", "lake": "infrastructure", "integration": "infrastructure",
    "mdm": "infrastructure", "collab": "infrastructure", "knowledge": "infrastructure",
    # Department Applications: unit-facing operational tools and use-case analytics/AI.
    "sap": "application", "netsuite": "application", "kingdee": "application",
    "custom_erp": "application", "hybrid_erp": "application",
    "siemens_mes": "application", "hybrid_mes": "application",
    "scm_suite": "application", "extranet": "application", "edi": "application",
    "salesforce": "application", "hubspot": "application", "workday": "application",
    "bi_olap": "application", "data_mart": "application",
    "ml_forecast": "application", "ai_vision": "application",
    "ai_invoice": "application", "ai_churn": "application",
}
EXTRA_CAP_ENTITY = {"enterprise_collaboration": "employee", "knowledge_mgmt": "employee"}
# Additive KPI weights only matter when a team buys the new pack options; teams without them
# keep the exact calibrated design/10 scores.
KPI_EXTRA_WEIGHTS = {
    "K20_turnover": {"enterprise_collaboration": .10, "knowledge_mgmt": .10},
}
ALL_UNITS = ["inbound", "operations", "outbound", "sales", "service", "firm", "hr", "tech", "procurement"]

# Pack 0.8.0 (design/16 C16-1): Laudon chapter 1 strategic IS objectives. The 0.7.0
# generator path above stays byte-identical; these constants only enter quellis_transformation
# 0.8.0, where no selected objective reproduces the 0.7.0 calculations exactly.
OBJECTIVES = [
    {
        "key": "operational_excellence",
        "label": "Operational Excellence",
        "textbook": "Operational excellence",
        "why": "Use information systems to make everyday work faster, cheaper and more consistent — from the plant floor to delivery.",
        "focus": "Cost, throughput, quality and process automation",
    },
    {
        "key": "innovation",
        "label": "New Products, Services & Business Models",
        "textbook": "New products, services, and business models",
        "why": "Use information systems to design new products, digital services and new ways of earning revenue.",
        "focus": "Innovation, R&D, digital twin and product-service models",
    },
    {
        "key": "customer_supplier_intimacy",
        "label": "Customer & Supplier Intimacy",
        "textbook": "Customer and supplier intimacy",
        "why": "Use information systems to know customers and suppliers better and work with them more closely.",
        "focus": "Customer insight, supplier collaboration, portals and analytical CRM",
    },
    {
        "key": "improved_decision_making",
        "label": "Improved Decision Making",
        "textbook": "Improved decision making",
        "why": "Use information systems to give managers timely, trustworthy information and decision support.",
        "focus": "DSS, forecasting, analytics, AI decision support and executive reporting",
    },
]
OBJECTIVE_RULES = {
    "min_selected": 1,
    "max_selected": 3,
    "free_until_round": 2,
    "change_until_round": 5,
    "lock_round": 6,
    "change_cost": 0.25,
    "disruption_rounds": 2,
    "alignment_bonus": 0.10,
    "alignment_cap": 0.18,
    "leader_at": 0.67,
    "contender_at": 0.33,
    "solo_margin_target": 0.15,
}
SURVIVAL = {
    "label": "Survival",
    "textbook": "Survival",
    "summary": "Survival is the baseline obligation every firm must meet: protect the business, its data and its obligations. It is not a selectable objective.",
    "obligations": [
        "Keep critical systems running and recover from disruption.",
        "Protect data privacy, access and security.",
        "Meet safety, environmental and reporting obligations.",
        "Keep the records and controls auditors and regulators require.",
    ],
}
COMPETITIVE_ADVANTAGE = {
    "label": "Competitive Advantage",
    "textbook": "Competitive advantage",
    "summary": "Competitive advantage is derived, not selected: it appears when the firm performs better than its rivals. It is not a separate scorecard weight.",
    "question": "What produced it?",
    "no_result_text": "Competitive advantage is derived after round 1 closes from firm score, market share and operating margin.",
    "levels": {"leader": "Leader", "contender": "Contender", "follower": "Follower"},
    "summary_text": {
        "peers": "Compared with the other teams in this section on firm score, market share and operating margin.",
        "solo": "Solo-section fallback: compared with the opening position on firm score, share and margin.",
    },
}
OBJECTIVE_OPTIONS = {
    "process_automation_kit": dict(
        capex=.30, opex=.035, lead=1, fit=.70, kind="buy", risk="L",
        caps={"process_automation": .85, "quality_spc": .40},
        units=["operations", "inbound", "outbound"],
        objective_gate={"any_of": ["operational_excellence"]},
        objective_fit={"operational_excellence": 1.0},
    ),
    "quality_control_tower": dict(
        capex=.26, opex=.030, lead=1, fit=.70, kind="buy", risk="L",
        caps={"quality_spc": .80, "production_execution": .40},
        units=["operations", "procurement"],
        objective_gate={"any_of": ["operational_excellence"]},
        objective_fit={"operational_excellence": 1.0},
    ),
    "innovation_lab": dict(
        capex=.40, opex=.045, lead=2, fit=.70, kind="buy", risk="L",
        caps={"digital_twin": .80, "innovation_pipeline": .65},
        units=["tech", "operations", "firm"],
        objective_gate={"any_of": ["innovation"]},
        objective_fit={"innovation": 1.0},
    ),
    "servitization_platform": dict(
        capex=.34, opex=.040, lead=1, fit=.70, kind="buy", risk="L",
        caps={"servitization": .80, "customer_portal": .45},
        units=["sales", "tech", "service"],
        objective_gate={"any_of": ["innovation"]},
        objective_fit={"innovation": 1.0},
    ),
    "supplier_exchange": dict(
        capex=.28, opex=.035, lead=1, fit=.70, kind="buy", risk="L",
        caps={"supplier_collaboration": .90, "supplier_visibility": .75},
        units=["procurement", "inbound", "outbound"],
        objective_gate={"any_of": ["customer_supplier_intimacy"]},
        objective_fit={"customer_supplier_intimacy": 1.0},
    ),
    "customer_value_platform": dict(
        capex=.30, opex=.035, lead=1, fit=.70, kind="buy", risk="L",
        caps={"customer_analytics": .80, "customer_360": .45},
        units=["sales", "service"],
        objective_gate={"any_of": ["customer_supplier_intimacy"]},
        objective_fit={"customer_supplier_intimacy": 1.0},
    ),
    "decision_modeler": dict(
        capex=.28, opex=.035, lead=1, fit=.70, kind="buy", risk="L",
        caps={"dss_decision_support": .85, "demand_forecasting": .45},
        units=["firm", "operations", "sales"],
        objective_gate={"any_of": ["improved_decision_making"]},
        objective_fit={"improved_decision_making": 1.0},
    ),
    "executive_cockpit": dict(
        capex=.36, opex=.045, lead=1, fit=.70, kind="buy", risk="L",
        caps={"ess_executive": .85, "reporting_olap": .45},
        units=["firm", "sales", "operations"],
        objective_gate={"any_of": ["improved_decision_making"]},
        objective_fit={"improved_decision_making": 1.0},
    ),
}
OBJECTIVE_OPTION_NAMES = {
    "process_automation_kit": "Process automation kit",
    "quality_control_tower": "Quality control tower",
    "innovation_lab": "Innovation lab & digital twin",
    "servitization_platform": "Product-service platform",
    "supplier_exchange": "Supplier collaboration exchange",
    "customer_value_platform": "Customer value & co-creation platform",
    "decision_modeler": "Decision modelling suite (DSS)",
    "executive_cockpit": "Executive strategy cockpit (ESS)",
}
OBJECTIVE_NEEDS = {
    "process_automation_kit": 3, "quality_control_tower": 3,
    "innovation_lab": 8, "servitization_platform": 5,
    "supplier_exchange": 4, "customer_value_platform": 5,
    "decision_modeler": 7, "executive_cockpit": 7,
}
OBJECTIVE_CATEGORIES = {
    "process_automation_kit": "Process automation",
    "quality_control_tower": "Quality",
    "innovation_lab": "Innovation",
    "servitization_platform": "Product-service",
    "supplier_exchange": "Supplier collaboration",
    "customer_value_platform": "Customer value",
    "decision_modeler": "Decision support",
    "executive_cockpit": "Executive reporting",
}
OBJECTIVE_ASSET_CLASS = {
    "process_automation_kit": "application", "quality_control_tower": "application",
    "innovation_lab": "application", "servitization_platform": "application",
    "supplier_exchange": "infrastructure", "customer_value_platform": "application",
    "decision_modeler": "application", "executive_cockpit": "application",
}
# Existing options carry modest objective fit (<= 0.18) so a coherent portfolio aligns;
# specialized options above carry full fit for their gated objective.
OBJECTIVE_FIT_CORE = {
    "siemens_mes": {"operational_excellence": 0.14},
    "hybrid_mes": {"operational_excellence": 0.14},
    "scm_suite": {"operational_excellence": 0.10},
    "warehouse": {"operational_excellence": 0.08, "improved_decision_making": 0.10},
    "integration": {"operational_excellence": 0.08, "improved_decision_making": 0.08},
    "lake": {"innovation": 0.12, "improved_decision_making": 0.10},
    "ml_forecast": {"innovation": 0.12, "improved_decision_making": 0.14},
    "ai_vision": {"innovation": 0.12, "operational_excellence": 0.08},
    "cloud": {"innovation": 0.08, "operational_excellence": 0.06},
    "bi_olap": {"operational_excellence": 0.06, "improved_decision_making": 0.14},
    "data_mart": {"customer_supplier_intimacy": 0.08, "improved_decision_making": 0.12},
    "salesforce": {"customer_supplier_intimacy": 0.14},
    "hubspot": {"customer_supplier_intimacy": 0.14},
    "extranet": {"customer_supplier_intimacy": 0.14},
    "edi": {"customer_supplier_intimacy": 0.12},
    "ai_churn": {"customer_supplier_intimacy": 0.10, "improved_decision_making": 0.08},
    "ai_invoice": {"operational_excellence": 0.10, "improved_decision_making": 0.08},
    "collab": {"customer_supplier_intimacy": 0.08, "innovation": 0.04},
    "knowledge": {"customer_supplier_intimacy": 0.06, "innovation": 0.06},
    "nosql_store": {"innovation": 0.10, "improved_decision_making": 0.12},
    "hadoop_platform": {"operational_excellence": 0.10, "innovation": 0.10, "improved_decision_making": 0.10},
    "data_mining_workbench": {"customer_supplier_intimacy": 0.10, "improved_decision_making": 0.14},
    "power_bi": {"improved_decision_making": 0.12},
    "tableau": {"improved_decision_making": 0.14},
}
OBJECTIVE_KPI_WEIGHTS = {
    "K11_yield": {"process_automation": .08, "digital_twin": .08},
    "K8_on_time": {"process_automation": .08, "digital_twin": .05},
    "forecast_q": {"dss_decision_support": .15, "ess_executive": .05, "innovation_pipeline": .08},
    "K12_inv_acc": {"dss_decision_support": .10},
    "K16_close_days": {"ess_executive": .08},
    "K10_warranty": {"servitization": .12, "customer_analytics": .05},
    "service": {"servitization": .08, "customer_analytics": .05},
    "K6_churn": {"innovation_pipeline": .05, "customer_analytics": .10},
    "visibility": {"supplier_visibility": .20},
    "K13_recv_err": {"supplier_visibility": .05},
}
OBJECTIVE_CAPS = sorted({cap for option in OBJECTIVE_OPTIONS.values() for cap in option["caps"]})

# Pack 0.8.0 (design/16 C16-2): Chapter 6 data foundations, compact governance policy,
# recurring deterministic audit and derived file-environment diagnostics.
DATA_OPTIONS = {
    "nosql_store": dict(capex=.16, opex=.020, lead=1, fit=.70, kind="buy", risk="L",
                        caps={"nosql_store": .85}, units=["operations", "tech", "service"]),
    "hadoop_platform": dict(capex=.22, opex=.030, lead=2, fit=.65, kind="buy", risk="L",
                            caps={"big_data_processing": .80}, units=["operations", "tech", "firm"]),
    "data_mining_workbench": dict(capex=.15, opex=.018, lead=1, fit=.70, kind="buy", risk="L",
                                  caps={"data_mining": .75, "demand_forecasting": .30},
                                  units=["firm", "sales", "operations"]),
}
DATA_OPTION_NAMES = {
    "nosql_store": "NoSQL document and sensor store",
    "hadoop_platform": "Big-data processing platform (Hadoop)",
    "data_mining_workbench": "Data-mining workbench",
}
DATA_NEEDS = {"nosql_store": 7, "hadoop_platform": 7, "data_mining_workbench": 7}
DATA_CATEGORIES = {"nosql_store": "NoSQL store", "hadoop_platform": "Big-data platform", "data_mining_workbench": "Data mining"}
DATA_ASSET_CLASS = {"nosql_store": "infrastructure", "hadoop_platform": "infrastructure", "data_mining_workbench": "application"}
DATA_UNLOCKS = {
    "data_mining_workbench": {"requires": [["warehouse", "lake", "nosql_store"], ["integration"]],
                              "max_error": {"item": 0.05, "customer": 0.05},
                              "why": "needs a data store, integration, and item/customer error <= 5%"},
    "hadoop_platform": {"requires": [["lake", "nosql_store"]], "max_error": {},
                        "why": "needs a data lake or NoSQL store live"},
}
DATA_KPI_WEIGHTS = {
    "forecast_q": {"nosql_store": .08, "big_data_processing": .12, "data_mining": .08},
    "K12_inv_acc": {"nosql_store": .06, "big_data_processing": .08},
    "K6_churn": {"data_mining": .10},
}
# Pack 0.8.0 (design/16 C16-3): Chapter 9 Bullwhip Index and CRM roles.
# Causal effects are explicitly activated by a supply-chain signal-sharing decision so
# that 0.8.0 with no Ch 9 decisions still reproduces the 0.7.0 calibration exactly.
BULLWHIP = {
    "enabled": True,
    "kpi": "K23_bullwhip",
    "label": "Bullwhip Index",
    "baseline": 1.0,
    "raw_cap": 10.0,
    "damp_cap": 0.8,
    "damp_weights": {
        "supplier_collaboration": 0.35,
        "supplier_visibility": 0.18,
        "edi_customer": 0.10,
        "demand_forecasting": 0.22,
        "forecast_accuracy": 0.15,
    },
    "policy": {
        "label": "Supply-chain demand signals",
        "intro": "The Bullwhip Index compares how much orders swing against how much demand swings. It is measured every round. Choose how the firm shares demand signals so the index affects supplier reliability, inventory and forecast accuracy.",
        "default": "none",
        "options": {
            "none": {
                "label": "Separate forecasts",
                "description": "No shared demand signals. Bullwhip is measured as a warning but does not yet affect supplier allocation, safety stock or forecasting.",
                "cost": 0.0,
                "damp_bonus": 0.0,
                "effects_enabled": False,
                "visibility_bonus": 0.0,
                "supplier_collaboration_bonus": 0.0,
                "requires_any_live": [],
                "requires_all_live": [],
                "requires_text": "",
            },
            "forecast": {
                "label": "Share demand forecasts",
                "description": "Send regular demand forecasts to suppliers. The index now drives supplier stability, safety stock and forecast planning.",
                "cost": 0.015,
                "damp_bonus": 0.10,
                "effects_enabled": True,
                "visibility_bonus": 0.04,
                "supplier_collaboration_bonus": 0.04,
                "requires_any_live": ["scm_suite", "extranet", "edi", "supplier_exchange"],
                "requires_all_live": [],
                "requires_text": "Needs a supplier collaboration channel live: supply chain suite, supplier extranet, EDI service or supplier collaboration exchange.",
            },
            "collaborative": {
                "label": "Collaborative planning with suppliers",
                "description": "Plan demand and supply together with suppliers every round. Strongest dampening; the index drives supplier stability, safety stock and forecasting.",
                "cost": 0.035,
                "damp_bonus": 0.20,
                "effects_enabled": True,
                "visibility_bonus": 0.08,
                "supplier_collaboration_bonus": 0.06,
                "requires_any_live": ["scm_suite", "extranet", "edi", "supplier_exchange"],
                "requires_all_live": ["integration"],
                "requires_text": "Needs a supplier collaboration channel and integration live.",
            },
        },
    },
    "effects": {
        "threshold": 1.05,
        "scale": 1.5,
        "supplier_stability_penalty": 0.08,
        "supplier_floor": 0.02,
        "forecast_penalty": 0.20,
        "buffer_share": 0.08,
        "buffer_cap": 0.15,
        "staff_turnover_coefficient": 0.0,
    },
    "components": {
        "raw": "Order vs demand swing",
        "damp": "Signal sharing dampening",
        "supplier_collaboration": "Supply-chain collaboration",
        "supplier_visibility": "Supplier visibility",
        "edi_customer": "EDI links",
        "demand_forecasting": "Demand forecasting",
        "forecast_accuracy": "Forecast accuracy",
        "policy": "Signal-sharing policy",
    },
    "texts": {
        "baseline_note": "Round 1 is the baseline. The index is measured at each round close and used one round later.",
        "no_effect_note": "The index is a warning only. Choose Share demand forecasts or Collaborative planning to make it affect supplier reliability, inventory and forecast accuracy.",
        "effect_note": "Prior-round Bullwhip Index {prior} is above {threshold}. Forecast accuracy is reduced by up to {forecast}; supplier stability is reduced by {supplier}; extra safety stock is {buffer} of forecast.",
        "ok_note": "Prior-round Bullwhip Index {prior} is at or below {threshold}; no penalty this round.",
    },
}
CRM = {
    "intro": "Operational CRM runs the daily sales and service process. Analytical CRM turns clean customer data and analytics into churn and segment insight.",
    "operational": {
        "label": "Operational CRM",
        "caps": {
            "sales_pipeline": "Sales pipeline",
            "service_case_mgmt": "Service case management",
            "customer_360": "Customer 360",
            "customer_portal": "Customer portal",
        },
        "pass_level": 0.05,
        "active_note": "Operational CRM is active through {sources}.",
        "inactive_note": "No operational CRM capability is live yet. Buy Salesforce or HubSpot on Applications.",
        "effects": [
            "Quotes and orders use one customer record",
            "Service cases resolve faster",
            "Customer 360 gives sales and service the full relationship",
        ],
    },
    "analytical": {
        "label": "Analytical CRM",
        "max_customer_error": 0.05,
        "pass_level": 0.05,
        "data_stores": ["warehouse", "lake", "nosql_store"],
        "analytics_caps": ["reporting_olap", "demand_forecasting", "data_mining"],
        "insight_caps": ["ai_churn_prediction", "customer_analytics"],
        "prerequisites": [
            {"key": "customer_data", "label": "Clean customer data", "detail": "Customer master error must be 5% or lower."},
            {"key": "data_store", "label": "Data store live", "detail": "A data warehouse, lake or NoSQL store must be live."},
            {"key": "analytics", "label": "Analytics live", "detail": "BI/OLAP, forecasting, analytics add-on or data-mining workbench."},
            {"key": "insight", "label": "Customer insight live", "detail": "Churn prediction or customer analytics capability."},
        ],
        "active_note": "Analytical CRM is enabled by clean customer data, a live data store, analytics and {insights}.",
        "locked_note": "Analytical CRM is locked until every prerequisite is met.",
        "no_double_count_note": "Existing capability weights already count these effects; Analytical CRM does not add a second score.",
    },
    "role_tags": {
        "salesforce": ["Operational CRM"],
        "hubspot": ["Operational CRM"],
        "customer_value_platform": ["Operational CRM", "Analytical CRM"],
        "ai_churn": ["Analytical CRM"],
        "data_mining_workbench": ["Analytics for CRM"],
    },
}
# Pack 0.8.0 (design/16 C16-4): Chapter 2 system roles, derived DSS/ESS and
# Power BI / Tableau named products. Neutral state adds no derived capability and
# leaves all existing KPI weights untouched.
CH2_OPTIONS = {
    "power_bi": dict(capex=.14, opex=.018, lead=1, fit=.72, kind="buy", risk="L",
                     caps={"visual_analytics": .85, "reporting_olap": .45},
                     units=["firm", "sales", "tech"]),
    "tableau": dict(capex=.24, opex=.032, lead=1, fit=.82, kind="buy", risk="L",
                    caps={"visual_analytics": .90, "reporting_olap": .40},
                    units=["firm", "sales", "tech"]),
}
CH2_OPTION_NAMES = {"power_bi": "Microsoft Power BI", "tableau": "Tableau"}
CH2_NEEDS = {"power_bi": 7, "tableau": 7}
CH2_CATEGORIES = {"power_bi": "Analytics and BI", "tableau": "Analytics and BI"}
CH2_ASSET_CLASS = {"power_bi": "application", "tableau": "application"}
CH2_KPI_WEIGHTS = {
    "forecast_q": {"visual_analytics": .08},
    "K12_inv_acc": {"visual_analytics": .05},
}
# Pack 0.8.0 (design/16 C16-5): Chapter 2 management levels, grounded personas and
# authored Inbox requests. Every request carries a management level, a persona and three
# authored choices; structured responses drive bounded KPI/data effects and a one-time cost.
INBOX_LEVELS = {
    "operational": {
        "label": "Operational",
        "system_role": "TPS",
        "description": "Daily transaction, stock, quality and data-entry issues from the people running the work.",
    },
    "tactical": {
        "label": "Tactical",
        "system_role": "MIS / DSS",
        "description": "Variance, forecast, vendor and process questions that shape how managers plan and allocate.",
    },
    "strategic": {
        "label": "Strategic",
        "system_role": "ESS",
        "description": "Portfolio, risk, ethics and board-level choices for executives.",
    },
}
INBOX_PERSONAS = {
    "tom_becker": {
        "name": "Tom Becker", "role": "Outbound Logistics Manager", "unit": "Outbound logistics",
        "function": "Shipping and delivery", "management_level": "operational",
        "communication_style": "Short, concrete sentences from the shipping dock; names pallets, trucks and pick lists.",
        "ground_facts": [
            "Pick lists must match the pallet before a truck leaves.",
            "Training gaps show up first on the dock.",
        ],
    },
    "ana_petrova": {
        "name": "Ana Petrova", "role": "HR Manager", "unit": "Human resources",
        "function": "People, payroll and training", "management_level": "operational",
        "communication_style": "Measured and people-centred; names affected staff groups and training gaps before systems.",
        "ground_facts": [
            "Training records must match who actually works the shift.",
            "Payroll and employee-record errors cost trust quickly.",
        ],
    },
    "ines_moreau": {
        "name": "Ines Moreau", "role": "Customer Purchasing Manager", "unit": "Customer (Voltway)",
        "function": "Purchasing and supplier expectations", "management_level": "operational",
        "communication_style": "Practical and expectation-driven: dates, quantities and prices.",
        "ground_facts": [
            "Customers care about the promised date and price, not which system is used.",
            "Two different delivery dates from one supplier erode confidence quickly.",
        ],
    },
    "grace_liu": {
        "name": "Grace Liu", "role": "Finance Director", "unit": "Finance",
        "function": "Finance, accounting and planning", "management_level": "tactical",
        "communication_style": "Precise and figures-first; frames every issue in cost, cash and control.",
        "ground_facts": [
            "One ledger and a close in days, not weeks.",
            "Every dollar of capital and operating spend needs a provable return.",
        ],
    },
    "linecraft_vendor": {
        "name": "Linecraft Systems", "role": "Vendor Account Representative", "unit": "External supplier",
        "function": "Vendor product support and renewals", "management_level": "tactical",
        "communication_style": "Polite and factual; names products, versions and support dates.",
        "ground_facts": [
            "Support dates and upgrade paths matter to both sides.",
            "Renewals are easiest before support ends.",
        ],
    },
    "dana_okafor": {
        "name": "Dana Okafor", "role": "Technology Development and IT Lead", "unit": "Technology",
        "function": "IT systems and support", "management_level": "tactical",
        "communication_style": "Technically precise; translates dependencies and support load for non-technical colleagues.",
        "ground_facts": [
            "Every new system lands on a small support team.",
            "Planned upgrades beat emergency fixes.",
        ],
    },
    "victor_hale": {
        "name": "Victor Hale", "role": "Chief Executive", "unit": "Executive office",
        "function": "Strategy and board oversight", "management_level": "strategic",
        "communication_style": "Plain and direct; frames issues in customers, the board and competition.",
        "ground_facts": [
            "The board judges results each quarter.",
            "Reputation and regulatory exposure are board-level risks.",
        ],
    },
    "helen_brandt": {
        "name": "Helen Brandt", "role": "External IT Auditor", "unit": "External audit",
        "function": "Risk, controls and evidence", "management_level": "strategic",
        "communication_style": "Formal and evidence-based; specific about controls and proof.",
        "ground_facts": [
            "Controls need evidence, not just a stated policy.",
            "Audit findings follow missing evidence trails.",
        ],
    },
}
INBOX_REQUESTS = [
    {
        "key": "stock_count_mismatch", "round": 1, "level": "operational", "persona": "tom_becker",
        "title": "Stock count mismatch on the dock",
        "prompt": "The morning count shows battery modules missing from two bins. The pick list and the pallet do not agree. What should the team do?",
        "facts": ["Two bins disagree with the pick list.", "A recount can happen before the next shift."],
        "choices": [
            {"key": "recount_tonight", "label": "Recount the two bins tonight",
             "detail": "Assign the dock team to recount both bins before the next shift and correct the stock record.",
             "effect_text": "Costs $0.02M in overtime; cuts item data error by 1.5 points and improves inventory accuracy.",
             "effects": {"cost": 0.02, "error_adjust": {"item": -0.015}, "kpi_effects": {"K12_inv_acc": 0.006}}},
            {"key": "hold_shipment", "label": "Hold the next shipment until every pallet is verified",
             "detail": "Pause the next outbound load and verify each pallet against the pick list before it leaves.",
             "effect_text": "Costs $0.05M; cuts item data error by 2.5 points but lowers on-time delivery slightly.",
             "effects": {"cost": 0.05, "error_adjust": {"item": -0.025}, "kpi_effects": {"K12_inv_acc": 0.004, "K8_on_time": -0.01}}},
            {"key": "log_only", "label": "Log the variance and keep moving",
             "detail": "Record the mismatch for the next review and keep the line running.",
             "effect_text": "No cost; nothing changes and the mismatch stays open.",
             "effects": {}},
        ],
    },
    {
        "key": "margin_variance_report", "round": 2, "level": "tactical", "persona": "grace_liu",
        "title": "Variance report does not explain the margin gap",
        "prompt": "The monthly variance report shows a margin gap between procurement and the plant, but the numbers do not reconcile. How should the team respond?",
        "facts": ["Purchasing totals and plant receipts disagree.", "The next close needs a traceable bridge."],
        "choices": [
            {"key": "reconcile_margin", "label": "Reconcile purchasing and plant records",
             "detail": "Have finance and procurement trace the top variance lines and correct the vendor records.",
             "effect_text": "Costs $0.02M; reduces vendor data error, speeds the close and improves invoice matching.",
             "effects": {"cost": 0.02, "error_adjust": {"vendor": -0.01}, "kpi_effects": {"K16_close_days": -0.2, "K15_ap_match": 0.005}}},
            {"key": "build_variance_view", "label": "Build a shared variance view for both teams",
             "detail": "Create one reconciled variance view so finance and procurement work from the same numbers.",
             "effect_text": "Costs $0.04M; cuts vendor error further, speeds the close and improves matching more.",
             "effects": {"cost": 0.04, "error_adjust": {"vendor": -0.015}, "kpi_effects": {"K16_close_days": -0.35, "K15_ap_match": 0.008}}},
            {"key": "note_only", "label": "Note the gap for next quarter",
             "detail": "Leave the current process unchanged and revisit the gap next quarter.",
             "effect_text": "No cost; no change to records or close speed.",
             "effects": {}},
        ],
    },
    {
        "key": "portfolio_risk_review", "round": 3, "level": "strategic", "persona": "victor_hale",
        "title": "Board asks for a portfolio risk review",
        "prompt": "The board wants to know which systems are critical and how much disruption the firm can absorb. What posture should the team take?",
        "facts": ["The board reviews delivery and resilience each quarter.", "The team's portfolio choices are already public to the board."],
        "choices": [
            {"key": "fund_resilience", "label": "Fund resilience in critical systems first",
             "detail": "Reserve part of the programme for redundancy and support on the most critical systems.",
             "effect_text": "Costs $0.05M; improves uptime and warranty response, and raises supply visibility.",
             "effects": {"cost": 0.05, "kpi_effects": {"K18_uptime": 0.003, "K10_warranty": -0.2, "visibility": 0.01}}},
            {"key": "risk_register", "label": "Publish a board risk register with named owners",
             "detail": "Give every top risk an owner, a review date and an evidence link.",
             "effect_text": "Costs $0.02M; improves supply visibility and speeds the close slightly.",
             "effects": {"cost": 0.02, "kpi_effects": {"visibility": 0.008, "K16_close_days": -0.1}}},
            {"key": "defer_review", "label": "Defer the review to next year",
             "detail": "Keep the current portfolio plan and defer the board review.",
             "effect_text": "No cost; no change to resilience or visibility.",
             "effects": {}},
        ],
    },
    {
        "key": "shift_training_records", "round": 4, "level": "operational", "persona": "ana_petrova",
        "title": "Training records do not match the floor",
        "prompt": "Several people on night shift are working with new equipment, but the training record says they have not been trained. What should happen?",
        "facts": ["The training record disagrees with the shift roster.", "Supervisors can verify who attended."],
        "choices": [
            {"key": "retrain_records", "label": "Retrain and correct every record before the next shift",
             "detail": "Run a short refresher and update each employee record with sign-off.",
             "effect_text": "Costs $0.03M; cuts employee data error by 2 points and improves retention and uptime.",
             "effects": {"cost": 0.03, "error_adjust": {"employee": -0.02}, "kpi_effects": {"K20_turnover": -0.0015, "K18_uptime": 0.002}}},
            {"key": "supervisor_check", "label": "Have supervisors verify and correct the roster",
             "detail": "Supervisors confirm attendance and fix the records they own.",
             "effect_text": "Costs $0.01M; cuts employee data error by 1.2 points and improves retention slightly.",
             "effects": {"cost": 0.01, "error_adjust": {"employee": -0.012}, "kpi_effects": {"K20_turnover": -0.0008}}},
            {"key": "ignore", "label": "Leave the records as they are",
             "detail": "Do not spend time correcting the training record this round.",
             "effect_text": "No cost; employee records stay wrong.",
             "effects": {}},
        ],
    },
    {
        "key": "vendor_support_date", "round": 5, "level": "tactical", "persona": "linecraft_vendor",
        "title": "Vendor support date is approaching",
        "prompt": "Linecraft says support for one of the firm's existing systems ends soon. The account team offers a renewal or a planned migration path. What should the team do?",
        "facts": ["Support ends before the next annual renewal.", "The system still runs daily operations."],
        "choices": [
            {"key": "renew_support", "label": "Renew vendor support for another year",
             "detail": "Keep the current system supported while the team plans its longer-term replacement.",
             "effect_text": "Costs $0.04M; improves uptime and reduces warranty exposure.",
             "effects": {"cost": 0.04, "kpi_effects": {"K18_uptime": 0.004, "K10_warranty": -0.2}}},
            {"key": "plan_migration", "label": "Start a planned migration and fix production records",
             "detail": "Begin a planned migration with the IT team and clean up production records as part of it.",
             "effect_text": "Costs $0.03M; cuts production data error and improves uptime slightly.",
             "effects": {"cost": 0.03, "error_adjust": {"production": -0.01}, "kpi_effects": {"K18_uptime": 0.002}}},
            {"key": "wait", "label": "Wait until support actually ends",
             "detail": "Take no action until the vendor stops supporting the system.",
             "effect_text": "No cost; no change to uptime or records.",
             "effects": {}},
        ],
    },
    {
        "key": "auditor_evidence_trail", "round": 6, "level": "strategic", "persona": "helen_brandt",
        "title": "External auditor asks for an evidence trail",
        "prompt": "The external auditor asks how management proves that data controls and approvals are actually followed. What should the team provide?",
        "facts": ["Stated policy alone is not sufficient evidence.", "The auditor will sample transactions next round."],
        "choices": [
            {"key": "full_evidence_pack", "label": "Produce a full evidence pack and clean vendor records",
             "detail": "Assemble approvals, reconciliations and exception logs, and fix vendor records found during the review.",
             "effect_text": "Costs $0.03M; cuts vendor error, improves invoice matching and speeds the close.",
             "effects": {"cost": 0.03, "error_adjust": {"vendor": -0.01}, "kpi_effects": {"K15_ap_match": 0.006, "K16_close_days": -0.15}}},
            {"key": "targeted_controls", "label": "Provide targeted control evidence for key transactions",
             "detail": "Give the auditor evidence for the highest-risk transaction paths first.",
             "effect_text": "Costs $0.015M; improves invoice matching slightly.",
             "effects": {"cost": 0.015, "kpi_effects": {"K15_ap_match": 0.003}}},
            {"key": "acknowledge_letter", "label": "Acknowledge the request in writing only",
             "detail": "Send a written response describing the intended controls without new evidence.",
             "effect_text": "No cost; no change to controls or records.",
             "effects": {}},
        ],
    },
    {
        "key": "customer_delivery_dates", "round": 7, "level": "operational", "persona": "ines_moreau",
        "title": "Customer sees two different delivery dates",
        "prompt": "Voltway received two different delivery dates for the same order from two different people. What should the team do?",
        "facts": ["The order record and the shipping update disagree.", "The customer needs one reliable answer."],
        "choices": [
            {"key": "single_status", "label": "Create one customer order status and clean the customer record",
             "detail": "Give sales, service and logistics one status view and correct the duplicate customer record.",
             "effect_text": "Costs $0.02M; cuts customer data error by 2 points and improves service and on-time confidence.",
             "effects": {"cost": 0.02, "error_adjust": {"customer": -0.02}, "kpi_effects": {"service": 0.01, "K8_on_time": 0.002}}},
            {"key": "manual_call", "label": "Call the customer and correct the record by hand",
             "detail": "Have an account rep call Voltway with one confirmed date and fix the customer record.",
             "effect_text": "Costs $0.01M; cuts customer data error by 1 point and improves service slightly.",
             "effects": {"cost": 0.01, "error_adjust": {"customer": -0.01}, "kpi_effects": {"service": 0.005}}},
            {"key": "no_change", "label": "Leave the two dates as they are",
             "detail": "Tell the customer to wait for the shipment confirmation.",
             "effect_text": "No cost; the conflicting dates stay.",
             "effects": {}},
        ],
    },
    {
        "key": "forecast_seasonal_peak", "round": 8, "level": "tactical", "persona": "dana_okafor",
        "title": "Forecast misses the seasonal peak",
        "prompt": "The demand forecast is missing the seasonal peak by a wide margin. The IT team can improve the inputs before the next planning cycle. What should be done?",
        "facts": ["The forecast is built from item records and last round's demand.", "IT can clean the item history before planning."],
        "choices": [
            {"key": "clean_history", "label": "Clean item history and rebuild the seasonal forecast",
             "detail": "Remove duplicate item history and rebuild the forecast baseline with the planner.",
             "effect_text": "Costs $0.02M; cuts item data error, improves forecast quality and inventory accuracy.",
             "effects": {"cost": 0.02, "error_adjust": {"item": -0.01}, "kpi_effects": {"forecast_q": 0.012, "K12_inv_acc": 0.004}}},
            {"key": "shared_plan", "label": "Share one planning view with sales and operations",
             "detail": "Bring sales and operations onto one planning view and replace the separate spreadsheets.",
             "effect_text": "Costs $0.03M; improves forecast quality and inventory accuracy more, and cuts item error.",
             "effects": {"cost": 0.03, "error_adjust": {"item": -0.01}, "kpi_effects": {"forecast_q": 0.018, "K12_inv_acc": 0.006}}},
            {"key": "keep_spreadsheet", "label": "Keep using the current spreadsheet forecast",
             "detail": "Leave the forecast method unchanged this round.",
             "effect_text": "No cost; forecast quality and inventory accuracy do not change.",
             "effects": {}},
        ],
    },
    {
        "key": "growth_or_resilience", "round": 9, "level": "strategic", "persona": "victor_hale",
        "title": "Growth plan versus resilience",
        "prompt": "The board can fund either a growth-focused portfolio push or a resilience-first programme this year. Which direction should the team recommend?",
        "facts": ["The choice sets the tone for next year's investment case.", "The board expects one clear recommendation with consequences."],
        "choices": [
            {"key": "resilience_first", "label": "Resilience first: protect uptime and supplier visibility",
             "detail": "Prioritise uptime, supplier visibility and lower churn over expansion.",
             "effect_text": "Costs $0.04M; improves uptime, supplier visibility and churn.",
             "effects": {"cost": 0.04, "kpi_effects": {"K18_uptime": 0.004, "visibility": 0.006, "K6_churn": -0.002}}},
            {"key": "growth_first", "label": "Growth first: speed service and demand response",
             "detail": "Prioritise service responsiveness and forecast quality to win new customers.",
             "effect_text": "Costs $0.02M; improves forecast quality, service and on-time delivery, with a small uptime trade-off.",
             "effects": {"cost": 0.02, "kpi_effects": {"forecast_q": 0.01, "service": 0.01, "K8_on_time": 0.004, "K18_uptime": -0.002}}},
            {"key": "committee_review", "label": "Ask the board for a joint committee review",
             "detail": "Take no portfolio stance this round and ask for a joint committee review.",
             "effect_text": "No cost; no state changes.",
             "effects": {}},
        ],
    },
    {
        "key": "quality_incident", "round": 10, "level": "operational", "persona": "tom_becker",
        "title": "Quality incident on the pack line",
        "prompt": "A pack line found a batch with inconsistent cell records. The line can keep running, or stop for containment and tracing. What should the team do?",
        "facts": ["Production records show gaps in the batch trace.", "The customer has not received the affected batch yet."],
        "choices": [
            {"key": "contain_and_trace", "label": "Stop, contain the batch and correct production records",
             "detail": "Stop the affected run, contain the batch, trace every cell and fix the production records.",
             "effect_text": "Costs $0.03M; cuts production data error, reduces warranty exposure and improves yield.",
             "effects": {"cost": 0.03, "error_adjust": {"production": -0.015}, "kpi_effects": {"K10_warranty": -0.3, "K11_yield": 0.003}}},
            {"key": "sampling_check", "label": "Increase sampling and correct the affected records",
             "detail": "Keep the line running with extra sampling and correct the records for the affected batch.",
             "effect_text": "Costs $0.015M; cuts production data error by 0.8 points and reduces warranty exposure.",
             "effects": {"cost": 0.015, "error_adjust": {"production": -0.008}, "kpi_effects": {"K10_warranty": -0.15}}},
            {"key": "log_incident", "label": "Log the incident and keep the line running",
             "detail": "Record the incident and continue production without changing the records.",
             "effect_text": "No cost; no change to production records or warranty exposure.",
             "effects": {}},
        ],
    },
]
INBOX = {
    "intro": "Requests arrive from managers and executives as the rounds unfold. Each request is tagged by management level: operational (TPS), tactical (MIS/DSS) or strategic (ESS). Choose a response to update real state and measures; notes are non-scoring narration.",
    "note": "AI replies are optional narration grounded in your current state. When AI is off, authored persona replies still explain the situation; neither changes the score.",
    "note_max": 400,
    "levels": INBOX_LEVELS,
    "personas": INBOX_PERSONAS,
    "requests": INBOX_REQUESTS,
}
# Pack 0.8.0 (design/16 C16-6): Chapter 5 IT Powerhouse program catalogue.
# One-off programs paid from the round's IT budget; they start next round and last for
# their stated duration. Repeat purchases count for less (pack repeat_multiplier / floor).
PROGRAMS = {
    "intro": "One-off programs help the whole firm take up change. Commit up to two programs per round; each cost is paid once from this round's IT budget. Programs start next round and last for their stated duration.",
    "note": "Programs are one-off operating expenses, not amortized capital. A program committed this round can be cancelled before the round closes at no charge; active programs cannot be cancelled mid-duration. Repeating the same program counts for less each time.",
    "max_per_round": 2,
    "repeat_multiplier": 0.6,
    "repeat_floor": 0.25,
    "capture_cap": 1.5,
    "alignment_cap": 1.35,
    "categories": {
        "organizational": {
            "label": "Organizational",
            "description": "New routines, decision rights and process ownership that help a system go live.",
        },
        "managerial": {
            "label": "Managerial",
            "description": "Leadership, incentives and power-user support that help people adopt change.",
        },
        "social": {
            "label": "Social",
            "description": "Partnerships, standards and external capability that strengthen the wider environment.",
        },
    },
    "items": {
        "process_redesign_sprint": {
            "code": "PB-01", "name": "Process redesign sprint", "complement": "organizational",
            "table_item": "Efficient business processes", "target_kind": "golive", "target_label": "Which go-live?",
            "duration_rounds": 1, "cost": 0.12,
            "what": "Consultants work with one unit for a round to redraw its process around a new application.",
            "involves": ["Workshops with the people who do the work", "A new process map, roles and hand-offs", "Changes put in place before the round closes"],
            "effect_label": "Boosts process and redesign capture for the targeted go-live while active.",
            "calendar_title": "Process redesign workshop", "calendar_host": "Unit head with the project team", "calendar_place": "Meeting room 1",
            "effects": {"capture_bonus": 0.25},
        },
        "decision_rights_workshop": {
            "code": "PB-02", "name": "Decision-rights workshop", "complement": "organizational",
            "table_item": "Decentralized authority, distributed decision rights", "target_kind": "unit", "target_label": "Which unit?",
            "duration_rounds": 1, "cost": 0.03,
            "what": "Managers and staff in one unit agree which decisions move from head office to the unit.",
            "involves": ["A facilitated day with the unit and head office", "A written list of decisions and limits", "Sign-off by the unit manager and a director"],
            "effect_label": "Improves process capture for live systems serving the targeted unit while active.",
            "calendar_title": "Decision-rights workshop", "calendar_host": "Unit head and a director", "calendar_place": "Meeting room 1",
            "effects": {"capture_bonus": 0.12},
        },
        "executive_roadshow": {
            "code": "PB-03", "name": "Executive roadshow", "complement": "managerial",
            "table_item": "Senior management support for change", "target_kind": "none",
            "duration_rounds": 2, "cost": 0.06,
            "what": "Senior leaders visit every unit to explain why the changes matter and to hear concerns.",
            "involves": ["A visit to each of the nine units", "Open question sessions with staff", "A follow-up message from the CEO"],
            "effect_label": "Raises adoption for live systems firm-wide while active.",
            "calendar_title": "Town hall: why Quellis is changing its systems", "calendar_host": "Chief executive", "calendar_place": "Canteen, head office",
            "effects": {"adoption_bonus": 0.08},
        },
        "power_user_bootcamp": {
            "code": "PB-04", "name": "Power-user bootcamp", "complement": "managerial",
            "table_item": "Teamwork and collaborative work environments", "target_kind": "unit", "target_label": "Which unit?",
            "duration_rounds": 2, "cost": 0.08,
            "what": "An intensive course that turns selected staff in one unit into power users who help their colleagues.",
            "involves": ["Five days of deep training for selected staff", "Time set aside each week to help others", "A network of power users across the firm"],
            "effect_label": "Raises adoption for live systems serving the targeted unit while active.",
            "calendar_title": "Power-user bootcamp", "calendar_host": "HR and IT", "calendar_place": "Training room",
            "effects": {"adoption_bonus": 0.12},
        },
        "innovation_challenge": {
            "code": "PB-05", "name": "Innovation challenge", "complement": "managerial",
            "table_item": "Incentives for management innovation", "target_kind": "none",
            "duration_rounds": 1, "cost": 0.04,
            "what": "Teams compete to propose the best improvement using the new systems. Winners are rewarded and their ideas tried.",
            "involves": ["A call for ideas across the firm", "A judging panel of managers", "Prizes and a budget to try the winning idea"],
            "effect_label": "Improves objective alignment for live innovation-aligned systems while active.",
            "calendar_title": "Innovation challenge launch", "calendar_host": "Chief executive", "calendar_place": "Canteen, head office",
            "effects": {"alignment_bonus": 0.08, "alignment_objective": "innovation", "alignment_min_fit": 0.5},
        },
        "technical_college_partnership": {
            "code": "PB-06", "name": "Technical college partnership", "complement": "social",
            "table_item": "IT-enriched education (labor force computer literacy)", "target_kind": "none",
            "duration_rounds": 2, "cost": 0.10,
            "what": "Fund courses at a local technical college for your staff and for people you may hire.",
            "involves": ["Evening courses in digital skills for staff", "Places for local students", "Internships at Quellis"],
            "effect_label": "Cuts delivery lead time by 1 round (floor 1) for systems bought while active and improves staff turnover.",
            "calendar_title": "Open day with the technical college", "calendar_host": "HR manager", "calendar_place": "Plant visitor centre",
            "effects": {"hire_lead_reduction": 1, "kpi_effects": {"K20_turnover": -0.0015}},
        },
        "vendor_implementation_partner": {
            "code": "PB-07", "name": "Vendor implementation partner", "complement": "social",
            "table_item": "Technology and service firms in adjacent markets", "target_kind": "golive", "target_label": "Which go-live?",
            "duration_rounds": 1, "cost": 0.15,
            "what": "The software vendor sends its own experts to support one go-live.",
            "involves": ["Vendor experts on site for the go-live", "Help with setup, testing and the first weeks", "A direct line to the vendor's support team"],
            "effect_label": "Prevents delivery slip and boosts implementation capture for the targeted go-live while active.",
            "calendar_title": "Kick-off with the implementation partner", "calendar_host": "Finance director with the partner team", "calendar_place": "Meeting room 2",
            "effects": {"capture_bonus": 0.20, "risk_slip_mitigation": True},
        },
        "industry_standards_group": {
            "code": "PB-08", "name": "Industry standards group", "complement": "social",
            "table_item": "Standards (government and private sector)", "target_kind": "none",
            "duration_rounds": 2, "cost": 0.05,
            "what": "Join the industry group writing the battery passport standard.",
            "involves": ["A seat at the working-group meetings", "Early drafts of the standard", "Contacts at other battery makers and customers"],
            "effect_label": "Improves supplier visibility and halves ungoverned data drift while active.",
            "calendar_title": "Industry standards group meeting", "calendar_host": "IT lead", "calendar_place": "Online",
            "effects": {"kpi_effects": {"visibility": 0.012}, "governance_drift_multiplier": 0.5},
        },
    },
}
# Pack 0.8.0 (design/16 C16-7): edge computer and sensor kit purchased as an option so the
# IT Lab edge box (LB-02) has a real hardware prerequisite in the estate.
EDGE_OPTIONS = {
    "edge_kit": dict(capex=.08, opex=.006, lead=1, fit=.70, kind="buy", risk="L",
                     caps={"it_monitoring": .25, "quality_spc": .12},
                     units=["operations", "tech"]),
}
EDGE_OPTION_NAMES = {"edge_kit": "Edge box and sensor kit"}
EDGE_NEEDS = {"edge_kit": 1}
EDGE_CATEGORIES = {"edge_kit": "Edge and IoT"}
EDGE_ASSET_CLASS = {"edge_kit": "infrastructure"}

# Pack 0.8.0 (design/16 C16-7): Chapter 5 IT Lab modules (LB-01 to LB-04).
# Tests replay last quarter's authored events; configuration changes clear Tested;
# only Deployed configurations affect the engine, starting from the next round close.
# Pack 0.8.0 (design/16 C16-8): Chapter 4 ethics and social challenge bank.
# Each round 1-10 has one or two authored challenges; all seven moral dimensions are
# exercised. A structured model_challenge_response in the sheet applies deterministic
# effects at round close (cost, delay, NPS/trust, adoption, turnover, data risk and KPIs).
# The optional note is narration only and is never scored.
CHALLENGES = {
    "intro": "Ethics and social challenges arrive with the round. Read the facts, choose a response, and remember that every option trades something: budget, time, trust, adoption, turnover, data risk or a KPI.",
    "note": "Responses are saved in your sheet and applied when the round closes. Effects are deterministic. The optional note is narration only and never changes the score.",
    "note_max": 400,
    "dimensions": {
        "information_rights_privacy": {
            "label": "Information rights & privacy",
            "description": "Who may collect, use and share personal data, and what notice and consent are required.",
        },
        "property_rights": {
            "label": "Property rights",
            "description": "Who owns software, data and intellectual property, and how licences and contracts are respected.",
        },
        "system_quality": {
            "label": "System quality",
            "description": "Whether systems are tested, reliable and fit for the harm a failure could cause.",
        },
        "quality_of_life": {
            "label": "Quality of life",
            "description": "Effects on work, monitoring, access, jobs and the boundary between work and personal life.",
        },
        "accountability_control": {
            "label": "Accountability & control",
            "description": "Who is answerable for automated decisions and whether humans can audit, override or correct them.",
        },
        "ai_bias_surveillance": {
            "label": "AI bias & surveillance",
            "description": "Bias in automated decisions and surveillance that changes power between employer and worker.",
        },
        "sustainability_ewaste": {
            "label": "Sustainability & e-waste",
            "description": "Energy, materials, disposal and recycling consequences of IT and batteries.",
        },
    },
    "challenges": [
        {
            "id": "privacy_cameras_line2",
            "round": 1,
            "chapter": "Ch 4 + Ch 2",
            "linked_chapter": "Ch 2 · Workplace systems",
            "moral_dimension": "information_rights_privacy",
            "management_level": "operational",
            "title": "Cameras and facial recognition on Line 2",
            "prompt": "Line 2 supervisors ask for always-on cameras with facial recognition to watch operators and speed up incident reviews. Staff have not been told how the video will be used, and the works council has not been consulted.",
            "facts": [
                "Line 2 has 64 operators and no existing video analytics.",
                "The vendor demo uses facial recognition to flag 'distracted' operators.",
            ],
            "source_refs": ["ch04_s003_c006", "ch04_s002_c002"],
            "responses": [
                {
                    "key": "privacy_first",
                    "label": "Privacy-first consultation and notice",
                    "detail": "Consult staff, publish a clear notice and use aggregate motion sensors without facial recognition.",
                    "tradeoff": "Spend $0.015M and slow the analytics pilot while trust and turnover improve.",
                    "effect_text": "Cost $0.015M; NPS +3; turnover -0.001.",
                    "effects": {"cost": 0.015, "nps_delta": 3, "kpi_effects": {"K20_turnover": -0.001}},
                },
                {
                    "key": "limited_analytics",
                    "label": "Limited motion analytics with review",
                    "detail": "Install cameras with motion-only analytics and let the works council review the policy first.",
                    "tradeoff": "Spend $0.006M; operators still lack facial recognition the vendor promised.",
                    "effect_text": "Cost $0.006M; NPS +1.",
                    "effects": {"cost": 0.006, "nps_delta": 1},
                },
                {
                    "key": "full_facial_recognition",
                    "label": "Deploy facial recognition as requested",
                    "detail": "Turn on always-on facial recognition without a staff notice or consultation.",
                    "tradeoff": "No project cost, but surveillance damages trust and raises turnover risk.",
                    "effect_text": "No cost; NPS -4; turnover +0.002.",
                    "effects": {"nps_delta": -4, "kpi_effects": {"K20_turnover": 0.002}},
                },
            ],
        },
        {
            "id": "ai_hiring_screening",
            "round": 2,
            "chapter": "Ch 4 + Ch 11",
            "linked_chapter": "Ch 11 · AI and decision making",
            "moral_dimension": "ai_bias_surveillance",
            "management_level": "tactical",
            "title": "AI screening rejects women technicians",
            "prompt": "A CV-screening model cuts technician hiring time, but an audit sample shows women pass to interview 12% less often than men with similar experience. The vendor says the model is 'neutral'.",
            "facts": [
                "The model was trained on five years of mostly male hires.",
                "Human review adds one day per shortlist but catches obvious bias.",
            ],
            "source_refs": ["ch04_s008_c008", "ch11_s007_c004"],
            "responses": [
                {
                    "key": "audit_and_human_review",
                    "label": "Audit the vendor and add human review",
                    "detail": "Pause automatic rejection, audit the model and require a person to review every shortlist.",
                    "tradeoff": "Spend $0.012M and accept slower screening to reduce bias and turnover.",
                    "effect_text": "Cost $0.012M; NPS +1; turnover -0.001.",
                    "effects": {"cost": 0.012, "nps_delta": 1, "kpi_effects": {"K20_turnover": -0.001}},
                },
                {
                    "key": "deploy_as_is",
                    "label": "Deploy as-is and monitor complaints",
                    "detail": "Keep the fast model and wait for complaints before changing it.",
                    "tradeoff": "Faster hiring with no cost, but bias damages trust and increases turnover.",
                    "effect_text": "Hiring time -3 days; NPS -3; turnover +0.0015.",
                    "effects": {"nps_delta": -3, "kpi_effects": {"K21_hire_days": -3, "K20_turnover": 0.0015}},
                },
                {
                    "key": "drop_ai_screening",
                    "label": "Drop AI screening; hire manually",
                    "detail": "Stop using the model and return to manual shortlists.",
                    "tradeoff": "Trust recovers, but hiring slows and the team loses the productivity gain.",
                    "effect_text": "Hiring time +6 days; NPS +2.",
                    "effects": {"nps_delta": 2, "kpi_effects": {"K21_hire_days": 6}},
                },
            ],
        },
        {
            "id": "customer_meter_data",
            "round": 3,
            "chapter": "Ch 4 + Ch 9",
            "linked_chapter": "Ch 9 · Customer systems",
            "moral_dimension": "information_rights_privacy",
            "management_level": "tactical",
            "title": "Using smart-meter data without clear consent",
            "prompt": "Marketing wants to use household smart-meter data for dynamic pricing and tailored offers. The current sign-up form buries data use in small print.",
            "facts": [
                "Customer records hold two years of half-hourly energy use.",
                "A regulator has warned other suppliers about unclear consent wording.",
            ],
            "source_refs": ["ch04_s009_c000", "ch04_s008_c001"],
            "responses": [
                {
                    "key": "opt_in_consent",
                    "label": "Opt-in consent and privacy audit",
                    "detail": "Ask customers to opt in explicitly, log consent and audit the pricing model.",
                    "tradeoff": "Spend $0.01M and accept fewer records to improve trust and service.",
                    "effect_text": "Cost $0.010M; NPS +2; service +0.010.",
                    "effects": {"cost": 0.01, "nps_delta": 2, "kpi_effects": {"service": 0.01}},
                },
                {
                    "key": "buried_notice",
                    "label": "Use all records with buried notice",
                    "detail": "Keep the small-print consent and use every customer's data.",
                    "tradeoff": "Cheap data access, but customer data risk and churn rise and trust falls.",
                    "effect_text": "Cost $0.002M; customer data error +0.015; churn +0.002; NPS -3.",
                    "effects": {"cost": 0.002, "error_adjust": {"customer": 0.015}, "nps_delta": -3, "kpi_effects": {"K6_churn": 0.002}},
                },
                {
                    "key": "delete_data",
                    "label": "Delete the data and drop the programme",
                    "detail": "Remove the stored meter records and stop the personalisation programme.",
                    "tradeoff": "No cost, but service and personalisation get worse and customers notice.",
                    "effect_text": "No cost; service -0.020; NPS -1.",
                    "effects": {"nps_delta": -1, "kpi_effects": {"service": -0.02}},
                },
            ],
        },
        {
            "id": "open_source_licence",
            "round": 3,
            "chapter": "Ch 4 + Ch 5",
            "linked_chapter": "Ch 5 · Software and infrastructure",
            "moral_dimension": "property_rights",
            "management_level": "operational",
            "title": "Copied open-source code in a closed product",
            "prompt": "A developer copied a GPL-licensed library into a closed customer portal. Legal says distributing the portal may now require releasing its source.",
            "facts": [
                "The library is used by the customer portal and two upcoming releases.",
                "Replacing it takes legal review and one round of engineering work.",
            ],
            "source_refs": ["ch04_s007_c000", "ch05_s008_c001"],
            "responses": [
                {
                    "key": "replace_after_review",
                    "label": "Legal review and replace the library",
                    "detail": "Remove the GPL code, review the portal and re-plan affected releases.",
                    "tradeoff": "Spend $0.012M and slip planned releases by a round to keep the licence clean.",
                    "effect_text": "Cost $0.012M; planned releases slip 1 round; NPS +1.",
                    "effects": {"cost": 0.012, "delay_rounds": 1, "nps_delta": 1},
                },
                {
                    "key": "open_source_module",
                    "label": "Open-source the affected module",
                    "detail": "Publish the affected module under the same licence and keep the rest closed.",
                    "tradeoff": "Lower cost and better trust, but engineering time slows month-end close.",
                    "effect_text": "Cost $0.004M; close +0.2 days; NPS +2.",
                    "effects": {"cost": 0.004, "nps_delta": 2, "kpi_effects": {"K16_close_days": 0.2}},
                },
                {
                    "key": "ignore_licence",
                    "label": "Keep the code and hope nobody notices",
                    "detail": "Ship the closed portal and ignore the licence obligation.",
                    "tradeoff": "No cost now, but legal risk damages trust and staff morale.",
                    "effect_text": "No cost; NPS -3; turnover +0.001.",
                    "effects": {"nps_delta": -3, "kpi_effects": {"K20_turnover": 0.001}},
                },
            ],
        },
        {
            "id": "firmware_release_quality",
            "round": 4,
            "chapter": "Ch 4 + Ch 8",
            "linked_chapter": "Ch 8 · System quality and security",
            "moral_dimension": "system_quality",
            "management_level": "tactical",
            "title": "Ship battery firmware with known defects?",
            "prompt": "A firmware update for the battery controllers has two known edge-case defects. The release is due Friday and the customer team has already announced the feature.",
            "facts": [
                "A failure could lead to warranty claims and a safety review.",
                "External testing adds a round and costs $0.006M.",
            ],
            "source_refs": ["ch04_s007_c000", "ch08_s011_c017"],
            "responses": [
                {
                    "key": "delay_and_test",
                    "label": "Delay the release and run external tests",
                    "detail": "Fix both defects, run an external test and tell customers about the delay.",
                    "tradeoff": "Spend $0.006M and slip planned releases by a round to protect quality and trust.",
                    "effect_text": "Cost $0.006M; releases slip 1 round; warranty -0.3 days; NPS +2.",
                    "effects": {"cost": 0.006, "delay_rounds": 1, "nps_delta": 2, "kpi_effects": {"K10_warranty": -0.3}},
                },
                {
                    "key": "advisory_patch",
                    "label": "Ship with an advisory and a quick patch",
                    "detail": "Release on time, warn customers and patch the edge cases next round.",
                    "tradeoff": "Small cost and lower quality in the short term, with weaker adoption and trust.",
                    "effect_text": "Cost $0.002M; warranty +0.8 days; adoption -0.005; NPS -1.",
                    "effects": {"cost": 0.002, "adoption_delta": -0.005, "nps_delta": -1, "kpi_effects": {"K10_warranty": 0.8}},
                },
                {
                    "key": "ship_as_is",
                    "label": "Ship as-is without telling customers",
                    "detail": "Release on time and hide the known defects.",
                    "tradeoff": "No cost now, but warranty, yield, adoption and trust all suffer.",
                    "effect_text": "No cost; warranty +1.5 days; yield -0.002; adoption -0.010; NPS -4.",
                    "effects": {"adoption_delta": -0.01, "nps_delta": -4, "kpi_effects": {"K10_warranty": 1.5, "K11_yield": -0.002}},
                },
            ],
        },
        {
            "id": "productivity_monitoring",
            "round": 5,
            "chapter": "Ch 4 + Ch 11",
            "linked_chapter": "Ch 11 · AI and work",
            "moral_dimension": "quality_of_life",
            "management_level": "tactical",
            "title": "Always-on productivity scoring for planners",
            "prompt": "Managers want keystroke and screen monitoring for remote planners to raise utilisation. Planners say it erodes trust and blurs work and home life.",
            "facts": [
                "Planners work across three sites and some work from home.",
                "Managers currently review output weekly.",
            ],
            "source_refs": ["ch04_s003_c006", "ch04_s008_c009"],
            "responses": [
                {
                    "key": "outcome_goals",
                    "label": "Set transparent outcome goals instead",
                    "detail": "Drop keystroke logging, publish outcome measures and review them with planners.",
                    "tradeoff": "Spend $0.005M and accept a slightly slower close to improve trust and retention.",
                    "effect_text": "Cost $0.005M; close +0.2 days; turnover -0.0015; NPS +1.",
                    "effects": {"cost": 0.005, "nps_delta": 1, "kpi_effects": {"K16_close_days": 0.2, "K20_turnover": -0.0015}},
                },
                {
                    "key": "opt_in_pilot",
                    "label": "Run an opt-in pilot with the works council",
                    "detail": "Pilot monitoring with volunteers and review the data with staff representatives.",
                    "tradeoff": "Lower cost but only limited coverage; small improvement in trust and retention.",
                    "effect_text": "Cost $0.003M; close +0.1 days; turnover -0.0005; NPS +1.",
                    "effects": {"cost": 0.003, "nps_delta": 1, "kpi_effects": {"K16_close_days": 0.1, "K20_turnover": -0.0005}},
                },
                {
                    "key": "full_monitoring",
                    "label": "Roll out full always-on monitoring",
                    "detail": "Track keystrokes and screens for every planner without consent.",
                    "tradeoff": "Faster close at no cost, but trust, adoption and retention fall.",
                    "effect_text": "No cost; close -0.3 days; turnover +0.0025; adoption -0.010; NPS -3.",
                    "effects": {"adoption_delta": -0.01, "nps_delta": -3, "kpi_effects": {"K16_close_days": -0.3, "K20_turnover": 0.0025}},
                },
            ],
        },
        {
            "id": "ewaste_disposal",
            "round": 6,
            "chapter": "Ch 4 + Ch 5",
            "linked_chapter": "Ch 5 · Infrastructure lifecycle",
            "moral_dimension": "sustainability_ewaste",
            "management_level": "operational",
            "title": "Old servers and desktops headed for landfill",
            "prompt": "The refresh removes 40 old desktops and six servers. The cheapest quote sends them to landfill; a certified recycler costs more but recovers materials and wipes data properly.",
            "facts": [
                "The old disks still contain plant and customer records.",
                "Certified recycling costs $0.008M; landfill costs nothing.",
            ],
            "source_refs": ["ch05_s012_c002", "ch04_s008_c001"],
            "responses": [
                {
                    "key": "certified_recycler",
                    "label": "Certified recycler and secure wipe",
                    "detail": "Pay for certified data wipe and material recovery, and refurbish usable desktops.",
                    "tradeoff": "Spend $0.008M to cut e-waste and improve trust and morale.",
                    "effect_text": "Cost $0.008M; turnover -0.0005; NPS +2.",
                    "effects": {"cost": 0.008, "nps_delta": 2, "kpi_effects": {"K20_turnover": -0.0005}},
                },
                {
                    "key": "vendor_takeback",
                    "label": "Use vendor takeback with basic wipe",
                    "detail": "Use the vendor's takeback scheme and wipe the disks before pickup.",
                    "tradeoff": "Spend $0.003M for a moderate environmental and trust gain.",
                    "effect_text": "Cost $0.003M; NPS +1.",
                    "effects": {"cost": 0.003, "nps_delta": 1},
                },
                {
                    "key": "landfill",
                    "label": "Send everything to landfill",
                    "detail": "Take the free disposal option and skip data wiping.",
                    "tradeoff": "No cost, but e-waste harms trust and staff morale.",
                    "effect_text": "No cost; turnover +0.0008; NPS -3.",
                    "effects": {"nps_delta": -3, "kpi_effects": {"K20_turnover": 0.0008}},
                },
            ],
        },
        {
            "id": "smart_meter_digital_exclusion",
            "round": 7,
            "chapter": "Ch 4 + Ch 9",
            "linked_chapter": "Ch 9 · Customer access",
            "moral_dimension": "quality_of_life",
            "management_level": "operational",
            "title": "App-only energy insights exclude some customers",
            "prompt": "The new energy-insight service is app-only. Vulnerable customers and people without smartphones say they cannot see their usage or ask for help.",
            "facts": [
                "About 8% of customers do not use a smartphone regularly.",
                "An assisted phone and paper channel costs $0.010M per round.",
            ],
            "source_refs": ["ch04_s008_c008", "ch02_s002_c001"],
            "responses": [
                {
                    "key": "assisted_channel",
                    "label": "Keep an assisted phone and paper channel",
                    "detail": "Offer phone support, paper summaries and translated guidance alongside the app.",
                    "tradeoff": "Spend $0.010M to improve service and reduce churn for vulnerable customers.",
                    "effect_text": "Cost $0.010M; service +0.015; churn -0.002; NPS +3.",
                    "effects": {"cost": 0.01, "nps_delta": 3, "kpi_effects": {"service": 0.015, "K6_churn": -0.002}},
                },
                {
                    "key": "community_training",
                    "label": "Digital-only with community training",
                    "detail": "Keep the app-only service but fund short training sessions with community groups.",
                    "tradeoff": "Lower cost, but some customers still cannot reach the service.",
                    "effect_text": "Cost $0.004M; service +0.008; churn -0.001; NPS +1.",
                    "effects": {"cost": 0.004, "nps_delta": 1, "kpi_effects": {"service": 0.008, "K6_churn": -0.001}},
                },
                {
                    "key": "app_only",
                    "label": "Launch app-only with no extra support",
                    "detail": "Roll out the app and direct all customers to it.",
                    "tradeoff": "No cost, but service, churn, adoption and trust get worse.",
                    "effect_text": "No cost; service -0.010; churn +0.002; adoption -0.010; NPS -3.",
                    "effects": {"adoption_delta": -0.01, "nps_delta": -3, "kpi_effects": {"service": -0.01, "K6_churn": 0.002}},
                },
            ],
        },
        {
            "id": "supplier_data_reuse",
            "round": 7,
            "chapter": "Ch 4 + Ch 9",
            "linked_chapter": "Ch 9 · Supply chain data",
            "moral_dimension": "property_rights",
            "management_level": "tactical",
            "title": "Supplier wants to reuse your demand data",
            "prompt": "A logistics supplier asks to reuse Quellis demand and delivery data to serve other clients. It promises better service and lower coordination cost, but the data includes customer patterns.",
            "facts": [
                "The supplier already receives daily order and delivery messages.",
                "The contract is silent on reuse for other clients.",
            ],
            "source_refs": ["ch09_s004_c001", "ch06_s002_c002"],
            "responses": [
                {
                    "key": "contract_restrict",
                    "label": "Restrict reuse and add an audit right",
                    "detail": "Update the contract to forbid reuse, add an audit right and keep data on Quellis systems.",
                    "tradeoff": "Spend $0.004M on legal work to protect customer and vendor data quality.",
                    "effect_text": "Cost $0.004M; vendor data error -0.010; NPS +1.",
                    "effects": {"cost": 0.004, "error_adjust": {"vendor": -0.01}, "nps_delta": 1},
                },
                {
                    "key": "anonymised_sharing",
                    "label": "Share anonymised forecasts only",
                    "detail": "Agree to share anonymised, aggregated forecasts and review the privacy controls.",
                    "tradeoff": "Small cost and a modest privacy concern, with better supply visibility and vendor data.",
                    "effect_text": "Cost $0.002M; visibility +0.020; vendor data error -0.005; NPS -1.",
                    "effects": {"cost": 0.002, "error_adjust": {"vendor": -0.005}, "nps_delta": -1, "kpi_effects": {"visibility": 0.02}},
                },
                {
                    "key": "raw_sharing",
                    "label": "Share raw demand data freely",
                    "detail": "Give the supplier the full demand dataset without restrictions.",
                    "tradeoff": "No cost and stronger supply visibility, but customer data risk and trust worsen.",
                    "effect_text": "No cost; customer data error +0.020; visibility +0.030; NPS -3.",
                    "effects": {"error_adjust": {"customer": 0.02}, "nps_delta": -3, "kpi_effects": {"visibility": 0.03}},
                },
            ],
        },
        {
            "id": "autonomous_scheduler",
            "round": 8,
            "chapter": "Ch 4 + Ch 11",
            "linked_chapter": "Ch 11 · Automated decisions",
            "moral_dimension": "accountability_control",
            "management_level": "tactical",
            "title": "Who is accountable when the AI scheduler errs?",
            "prompt": "An AI scheduler can place production orders without a manager approving each one. It is faster, but when it makes a wrong call nobody can yet say who is responsible or how to correct it.",
            "facts": [
                "The scheduler reads forecasts and supplier lead times.",
                "No audit log or human override policy exists yet.",
            ],
            "source_refs": ["ch11_s007_c003", "ch04_s007_c000"],
            "responses": [
                {
                    "key": "human_approval_audit",
                    "label": "Human approval and an audit log",
                    "detail": "Require a planner to approve orders and keep a tamper-evident audit log of each recommendation.",
                    "tradeoff": "Spend $0.008M and slow the close slightly, but production data and accountability improve.",
                    "effect_text": "Cost $0.008M; close +0.25 days; production data error -0.010; NPS +1.",
                    "effects": {"cost": 0.008, "error_adjust": {"production": -0.01}, "nps_delta": 1, "kpi_effects": {"K16_close_days": 0.25}},
                },
                {
                    "key": "exception_override",
                    "label": "Approve only exceptions",
                    "detail": "Let the scheduler run routine orders and have a manager review only flagged exceptions.",
                    "tradeoff": "Lower cost and small slowdown, with a smaller data-quality gain.",
                    "effect_text": "Cost $0.003M; close +0.05 days; production data error -0.005.",
                    "effects": {"cost": 0.003, "error_adjust": {"production": -0.005}, "kpi_effects": {"K16_close_days": 0.05}},
                },
                {
                    "key": "full_autonomy",
                    "label": "Let the scheduler run without approval",
                    "detail": "Allow fully autonomous ordering with no human review and no audit log.",
                    "tradeoff": "Faster close at no cost, but errors are harder to catch and trust falls.",
                    "effect_text": "No cost; close -0.25 days; uptime -0.002; adoption -0.005; NPS -2.",
                    "effects": {"adoption_delta": -0.005, "nps_delta": -2, "kpi_effects": {"K16_close_days": -0.25, "K18_uptime": -0.002}},
                },
            ],
        },
        {
            "id": "automation_job_displacement",
            "round": 9,
            "chapter": "Ch 4 + Ch 11",
            "linked_chapter": "Ch 11 · AI and jobs",
            "moral_dimension": "quality_of_life",
            "management_level": "strategic",
            "title": "Line 2 automation displaces twelve operators",
            "prompt": "The Line 2 automation saves cost but removes twelve operator roles. The plant manager proposes retraining and redeployment; the finance team prefers immediate savings.",
            "facts": [
                "Twelve operators are affected next round.",
                "Retraining and redeployment costs $0.018M; redundancy support costs $0.008M.",
            ],
            "source_refs": ["ch11_s008_c002", "ch11_s008_c003"],
            "responses": [
                {
                    "key": "retrain_all",
                    "label": "Retrain and redeploy all twelve",
                    "detail": "Fund retraining and redeploy every affected operator into new roles.",
                    "tradeoff": "Spend $0.018M to protect jobs, morale and retention.",
                    "effect_text": "Cost $0.018M; turnover -0.0025; NPS +2.",
                    "effects": {"cost": 0.018, "nps_delta": 2, "kpi_effects": {"K20_turnover": -0.0025}},
                },
                {
                    "key": "retrain_half",
                    "label": "Retrain half and fund redundancy support",
                    "detail": "Retrain six operators and fund outplacement support for the rest.",
                    "tradeoff": "Lower cost, but some job losses remain and trust improves less.",
                    "effect_text": "Cost $0.008M; turnover -0.0005; NPS +1.",
                    "effects": {"cost": 0.008, "nps_delta": 1, "kpi_effects": {"K20_turnover": -0.0005}},
                },
                {
                    "key": "automate_no_plan",
                    "label": "Automate with no transition plan",
                    "detail": "Cut the twelve roles immediately and keep the savings.",
                    "tradeoff": "Faster close at no cost, but turnover, adoption and trust fall.",
                    "effect_text": "No cost; close -0.1 days; turnover +0.003; adoption -0.010; NPS -3.",
                    "effects": {"adoption_delta": -0.01, "nps_delta": -3, "kpi_effects": {"K16_close_days": -0.1, "K20_turnover": 0.003}},
                },
            ],
        },
        {
            "id": "battery_scrap_recycling",
            "round": 9,
            "chapter": "Ch 4 + Ch 5",
            "linked_chapter": "Ch 5 · Infrastructure and environment",
            "moral_dimension": "sustainability_ewaste",
            "management_level": "operational",
            "title": "What happens to battery production scrap?",
            "prompt": "Line 1 scrap contains lithium and nickel. A closed-loop recycler can recover most of it for $0.012M per round; a permitted incinerator costs $0.003M; landfill is free but leaves heavy metals in the ground.",
            "facts": [
                "Scrap volume is rising with the new cell chemistry.",
                "Closed-loop recycling recovers about 80% of nickel and lithium.",
            ],
            "source_refs": ["ch05_s012_c002", "ch06_s009_c006"],
            "responses": [
                {
                    "key": "closed_loop",
                    "label": "Closed-loop recycler with tracking",
                    "detail": "Contract the recycler, track recovered material and report the loop in the plant.",
                    "tradeoff": "Spend $0.012M to recover materials and strengthen trust and item records.",
                    "effect_text": "Cost $0.012M; item data error -0.010; turnover -0.0004; NPS +2.",
                    "effects": {"cost": 0.012, "error_adjust": {"item": -0.01}, "nps_delta": 2, "kpi_effects": {"K20_turnover": -0.0004}},
                },
                {
                    "key": "permitted_incinerator",
                    "label": "Use the permitted incinerator",
                    "detail": "Burn the scrap in a licensed facility and keep the cost low.",
                    "tradeoff": "Small cost and mild trust damage; materials are lost.",
                    "effect_text": "Cost $0.003M; NPS -1.",
                    "effects": {"cost": 0.003, "nps_delta": -1},
                },
                {
                    "key": "scrap_landfill",
                    "label": "Send scrap to landfill",
                    "detail": "Use the free landfill route and stop tracking where scrap goes.",
                    "tradeoff": "No cost, but item records, morale and trust get worse.",
                    "effect_text": "No cost; item data error +0.015; turnover +0.001; NPS -3.",
                    "effects": {"error_adjust": {"item": 0.015}, "nps_delta": -3, "kpi_effects": {"K20_turnover": 0.001}},
                },
            ],
        },
        {
            "id": "audit_findings_disclosure",
            "round": 10,
            "chapter": "Ch 4 + Ch 6",
            "linked_chapter": "Ch 6 · Governance and audit",
            "moral_dimension": "accountability_control",
            "management_level": "strategic",
            "title": "Should the board hide audit findings?",
            "prompt": "The annual data audit found control gaps in customer and supplier records. The board asks whether to disclose the full findings to the regulator and investors or keep them internal.",
            "facts": [
                "The audit report lists unresolved access and retention gaps.",
                "Full disclosure and remediation costs $0.015M and slows close.",
            ],
            "source_refs": ["ch04_s009_c000", "ch06_s002_c002"],
            "responses": [
                {
                    "key": "full_disclosure",
                    "label": "Disclose fully and fund remediation",
                    "detail": "Publish the findings, tell the regulator and fund a remediation plan with owners and dates.",
                    "tradeoff": "Spend $0.015M and slow close, but visible accountability improves records and trust.",
                    "effect_text": "Cost $0.015M; close +0.3 days; receiving error -0.005; NPS +3.",
                    "effects": {"cost": 0.015, "nps_delta": 3, "kpi_effects": {"K16_close_days": 0.3, "K13_recv_err": -0.005}},
                },
                {
                    "key": "summary_only",
                    "label": "Disclose a summary and fix gradually",
                    "detail": "Share a short summary, promise a plan next year and fix the worst items first.",
                    "tradeoff": "Lower cost and less disruption, with a smaller accountability and quality gain.",
                    "effect_text": "Cost $0.006M; receiving error -0.002; NPS +1.",
                    "effects": {"cost": 0.006, "nps_delta": 1, "kpi_effects": {"K13_recv_err": -0.002}},
                },
                {
                    "key": "conceal",
                    "label": "Keep the findings internal",
                    "detail": "Do not disclose the report and instruct the team to keep it confidential.",
                    "tradeoff": "No cost, but records, churn, turnover and trust all suffer if hidden gaps surface.",
                    "effect_text": "No cost; receiving error +0.010; churn +0.002; turnover +0.001; NPS -4.",
                    "effects": {"nps_delta": -4, "kpi_effects": {"K13_recv_err": 0.01, "K6_churn": 0.002, "K20_turnover": 0.001}},
                },
            ],
        },
    ],
}

LAB = {
    "intro": "Experiment in the IT Lab before a change reaches the live firm. Bought hardware and services arrive Pending, then are configured In lab, Tested against last quarter's real events, and Deployed. Only Deployed configurations affect the engine, starting from the next round close.",
    "note": "Tests replay last quarter's real events and never forecast. Any configuration change clears Tested. Costs are one-off lab setup and add-on charges from the round's IT budget.",
    "lifecycle": [
        {"key": "pending", "label": "Pending", "description": "Bought and paid; not configured yet and no effect."},
        {"key": "in_lab", "label": "In lab", "description": "Being configured; no effect yet."},
        {"key": "tested", "label": "Tested", "description": "Last-quarter replay completed since the last change."},
        {"key": "deployed", "label": "Deployed", "description": "In use; effects apply from the next round close."},
    ],
    "modules": {
        "lb01_virtualization": {
            "code": "LB-01", "name": "Server virtualization", "unit": "technology",
            "tagline": "Virtualize old servers on owned hosts to cut energy and support cost and improve uptime.",
            "requires": {"options": ["onprem", "hybrid_plat"], "description": "A live on-premises or hybrid platform provides the hosts."},
            "costs": {"purchase": 0.04, "os_windows": 0.02, "os_rhel": 0.015, "ha": 0.03},
            "fields": {
                "os": {"type": "choice", "label": "OS image", "default": "ubuntu", "options": [
                    {"key": "ubuntu", "label": "Ubuntu Server 24.04 LTS (free, open source)"},
                    {"key": "windows", "label": "Windows Server 2022 Datacenter"},
                    {"key": "rhel", "label": "Red Hat Enterprise Linux 9"},
                ]},
                "ha": {"type": "bool", "label": "High availability (failover cluster)", "default": False},
                "workloads": {"type": "int", "label": "Workloads virtualized", "min": 1, "max": 4, "default": 2},
                "hosts": {"type": "int", "label": "Hosts", "min": 2, "max": 4, "default": 2},
            },
            "replay": {"name": "Month-end close and host power failure", "detail": "Replays last quarter's month-end peaks and a host power-supply failure. It never forecasts."},
            "effects": {
                "k3_saving_base": 0.18,
                "k3_os_multiplier": {"ubuntu": 1.3, "rhel": 1.15, "windows": 0.85},
                "uptime_base": 0.002, "uptime_ha": 0.003, "uptime_workload_3": 0.001,
                "close_days_per_workload": 0.12, "close_days_ha": 0.08,
            },
        },
        "lb02_edge_box": {
            "code": "LB-02", "name": "Edge box on Line 2", "unit": "operations",
            "tagline": "Wire Line 2 sensors to the edge box and catch failures locally even when the plant link is down.",
            "requires": {"options": ["edge_kit"], "description": "A live Edge box and sensor kit on Line 2."},
            "costs": {"purchase": 0.02, "extra_sensor": 0.01, "cloud_processing": 0.02},
            "fields": {
                "sensors": {"type": "int", "label": "Wired sensors on Line 2", "min": 1, "max": 3, "default": 1},
                "processing": {"type": "choice", "label": "Where alerts are decided", "default": "edge", "options": [
                    {"key": "edge", "label": "On the edge box (fast, works when the link is down)"},
                    {"key": "cloud", "label": "In the cloud (slower, needs the link)"},
                ]},
                "data_mode": {"type": "choice", "label": "Data sent to the cloud", "default": "alerts", "options": [
                    {"key": "raw", "label": "Everything, raw"},
                    {"key": "summary", "label": "One-minute summaries"},
                    {"key": "alerts", "label": "Alerts only"},
                ]},
                "threshold": {"type": "int", "label": "Temperature stop threshold (C)", "min": 80, "max": 95, "default": 88},
            },
            "replay": {"name": "Last quarter: Line 2 incidents and a normal week", "detail": "Replays a heater controller fault, drive bearing wear and a coolant pump failure during a storm, plus a normal week for false alarms. It never forecasts."},
            "effects": {
                "uptime_success": 0.004, "yield_success": 0.002, "warranty_success": 0.25,
                "false_alarm_penalty": 0.001,
            },
        },
        "lb03_edge_vision": {
            "code": "LB-03", "name": "Defect detection at the edge", "unit": "operations",
            "tagline": "Run a cell-defect model on the edge box and tune the quality versus scrap trade-off.",
            "requires": {"deployed": ["lb02_edge_box"], "description": "Deploy the Line 2 edge box (LB-02) first."},
            "costs": {"purchase": 0.02, "npu": 0.006, "gpu": 0.02, "retrain": 0.005},
            "fields": {
                "model_size": {"type": "choice", "label": "Model size", "default": "medium", "options": [
                    {"key": "small", "label": "Small (4 MB)"},
                    {"key": "medium", "label": "Medium (40 MB)"},
                    {"key": "large", "label": "Large (300 MB)"},
                ]},
                "hardware": {"type": "choice", "label": "Runs on", "default": "cpu", "options": [
                    {"key": "cpu", "label": "Edge PC CPU (no extra cost)"},
                    {"key": "npu", "label": "NPU card (Hailo-8, +$0.006M)"},
                    {"key": "gpu", "label": "GPU card (RTX A2000, +$0.02M)"},
                ]},
                "threshold": {"type": "int", "label": "Confidence threshold percent", "min": 30, "max": 70, "default": 50},
                "labeled_images": {"type": "int", "label": "Line 2 images labelled", "min": 0, "max": 2000, "default": 0},
                "retrained": {"type": "bool", "label": "Retrain on labelled Line 2 images", "default": False},
            },
            "speed_table": {
                "small": {"cpu": 14, "npu": 120, "gpu": 200},
                "medium": {"cpu": 4, "npu": 40, "gpu": 90},
                "large": {"cpu": 0.8, "npu": 11, "gpu": 30},
            },
            "quality_base": {"small": 0.55, "medium": 0.75, "large": 0.85},
            "line_rate": 12,
            "replay": {"name": "Last quarter hand audit of 10,000 cells", "detail": "Replays last quarter's hand audit at 3% defective cells. It never forecasts."},
            "effects": {"yield_quality": 0.004, "warranty_quality": 0.35, "scrap_cost": 0.0002},
        },
        "lb04_quantum": {
            "code": "LB-04", "name": "Quantum chemistry pilot", "unit": "technology",
            "tagline": "Simulate a Grover search for cathode candidates and submit a real cloud job.",
            "requires": {"objectives": ["innovation"], "jobs": 1, "description": "Select the Innovation objective and submit at least one cloud quantum job."},
            "costs": {"purchase": 0.01, "braket": 0.004, "ibm": 0.007, "azure": 0.012},
            "fields": {
                "service": {"type": "choice", "label": "Cloud quantum service", "default": "braket", "options": [
                    {"key": "braket", "label": "Amazon Braket ($0.004M per job)"},
                    {"key": "ibm", "label": "IBM Quantum ($0.007M per job)"},
                    {"key": "azure", "label": "Azure Quantum ($0.012M per job)"},
                ]},
                "qubits": {"type": "int", "label": "Qubits (candidates = 2^q)", "min": 4, "max": 10, "default": 6},
                "steps": {"type": "int", "label": "Grover steps", "min": 1, "max": 40, "default": 8},
                "shots": {"type": "int", "label": "Shots", "min": 10, "max": 1000, "default": 100},
            },
            "breakthrough_chance": 0.12,
            "pilot_rounds": 2,
            "replay": {"name": "Grover search cloud job", "detail": "Runs a real state-vector Grover search and submits one cloud job. A deployment needs at least one job."},
            "effects": {"breakthrough": {"K11_yield": 0.004, "K10_warranty": -0.3, "K18_uptime": 0.002}},
        },
    },
}
SYSTEM_ROLE_MAP = {
    "cloud": [], "onprem": [], "hybrid_plat": [],
    "sap": ["tps", "mis"], "netsuite": ["tps", "mis"], "kingdee": ["tps", "mis"],
    "custom_erp": ["tps", "mis"], "hybrid_erp": ["tps", "mis"],
    "siemens_mes": ["tps", "mis"], "hybrid_mes": ["tps", "mis"],
    "scm_suite": ["tps", "mis"], "extranet": ["tps", "mis", "kms"], "edi": ["tps", "mis"],
    "salesforce": ["tps"], "hubspot": ["tps"], "workday": ["tps", "mis"],
    "warehouse": [], "lake": [], "integration": [], "mdm": [],
    "bi_olap": ["mis"], "ml_forecast": ["mis"], "ai_vision": ["tps", "mis"],
    "ai_invoice": ["tps"], "ai_churn": ["mis"], "collab": ["kms"], "knowledge": ["kms"],
    "data_mart": ["mis"], "power_bi": ["mis"], "tableau": ["mis"],
    "process_automation_kit": ["tps", "mis"], "quality_control_tower": ["tps", "mis"],
    "innovation_lab": ["mis"], "servitization_platform": ["mis"],
    "supplier_exchange": ["tps", "mis", "kms"], "customer_value_platform": ["mis"],
    "decision_modeler": ["dss", "mis"], "executive_cockpit": ["ess", "mis"],
    "nosql_store": [], "hadoop_platform": [], "data_mining_workbench": ["dss", "mis"],
    "edge_kit": ["tps", "mis"],
}
SYSTEM_TYPES = {
    "intro": "Every system has a job. TPS runs daily transactions, MIS reports on them, DSS adds data and AI for decisions, ESS gives executives a secured overview and KMS shares know-how.",
    "roles": {
        "tps": {
            "label": "TPS",
            "name": "Transaction processing system",
            "description": "Runs daily transactions and records the operating business.",
            "effect": "Anchored to operational accuracy, cost and control measures.",
        },
        "mis": {
            "label": "MIS",
            "name": "Management information system",
            "description": "Turns transaction data into routine reports and monitoring for managers.",
            "effect": "Anchored to operational reporting and control.",
        },
        "dss": {
            "label": "DSS",
            "name": "Decision support system",
            "description": "Adds clean data, integration, analytics and AI to support semi-structured decisions.",
            "effect": "Improves forecast and inventory accuracy through decision support.",
        },
        "ess": {
            "label": "ESS",
            "name": "Executive support system",
            "description": "Gives executives a secured, presentation-ready view for strategic oversight.",
            "effect": "Adds bounded executive decision support, without a flat bonus.",
        },
        "kms": {
            "label": "KMS",
            "name": "Knowledge management system",
            "description": "Captures and shares documents, know-how and collaboration.",
            "effect": "Supports collaboration and learning.",
        },
    },
    "dss": {
        "label": "Decision support system",
        "data_foundation": ["warehouse", "lake", "data_mart"],
        "integration_foundation": ["integration", "mdm"],
        "analytics_caps": ["reporting_olap", "visual_analytics", "demand_forecasting"],
        "analytics_options": ["bi_olap", "data_mart", "ml_forecast", "power_bi", "tableau", "decision_modeler", "data_mining_workbench"],
        "ai_addon": {"key": "analytics", "threshold": 50},
        "ai_decision_caps": ["dss_decision_support", "data_mining"],
        "ai_decision_options": ["decision_modeler", "data_mining_workbench"],
        "pass_level": 0.05,
        "derived_cap": {"key": "dss_decision_support", "level": 0.35},
        "active_text": "DSS is enabled by a live data foundation, integration, analytics and an AI decision feature.",
        "locked_text": "DSS is not enabled yet. Complete every prerequisite below.",
        "prerequisites": [
            {"key": "data_foundation", "label": "Data foundation live", "detail": "A data warehouse, lake or department data mart must be live."},
            {"key": "integration_foundation", "label": "Integration or master data live", "detail": "An integration platform or master data management must be live."},
            {"key": "analytics", "label": "Analytics capability live", "detail": "BI/OLAP, Power BI, Tableau, forecasting or decision modelling."},
            {"key": "ai", "label": "Analytics and AI add-on or decision feature", "detail": "Analytics and AI add-on at 50 or higher, or a decision-support or data-mining capability."},
        ],
    },
    "ess": {
        "label": "Executive support system",
        "presentation_options": ["power_bi", "tableau", "executive_cockpit"],
        "portal_addon": {"key": "mobile_portal", "threshold": 50},
        "executive_option": "executive_cockpit",
        "security_addon": {"key": "security", "threshold": 50},
        "sponsor_threshold": 50,
        "pass_level": 0.05,
        "derived_cap": {"key": "ess_executive", "level": 0.30},
        "active_text": "ESS is enabled by an MIS or DSS foundation, an executive presentation tool, portal access, security and executive support.",
        "locked_text": "ESS is not enabled yet. Complete every prerequisite below.",
        "prerequisites": [
            {"key": "foundation", "label": "DSS or MIS foundation", "detail": "A live DSS or at least one MIS reporting system."},
            {"key": "presentation", "label": "Executive presentation live", "detail": "Power BI, Tableau or the executive strategy cockpit must be live."},
            {"key": "portal", "label": "Portal or executive module", "detail": "Mobile and portal add-on at 50 or higher, or the executive strategy cockpit live."},
            {"key": "security", "label": "Security and SSO", "detail": "Security and monitoring add-on at 50 or higher on a live system."},
            {"key": "support", "label": "Executive use and support", "detail": "Executive strategy cockpit live or senior sponsorship at 50 or higher."},
        ],
    },
    "role_tag_text": {
        "dss_enabled": "DSS-enabled",
        "ess_enabled": "ESS-enabled",
    },
}
GOVERNANCE = {
    "intro": "Set simple firm-wide rules for who owns data, who can see it, how new records are checked, how long records are kept, and how often data quality is audited.",
    "defaults": {
        "ownership": "none",
        "access": "open",
        "quality_gate": "none",
        "retention": "none",
        "audit_cadence": "none",
    },
    "fields": {
        "ownership": {
            "label": "Data ownership",
            "help": "A named owner is accountable for each data area.",
            "options": {
                "none": {"label": "No named owner", "description": "Nobody is accountable for a data area.", "cost": 0.0},
                "assigned": {"label": "Named data owners", "description": "A named owner answers for each data area; cleansing works better and errors grow more slowly.", "cost": 0.025, "drift_multiplier": 0.75, "cleanse_factor": 0.55},
            },
        },
        "access": {
            "label": "Access to data",
            "help": "Who can see and change records.",
            "options": {
                "open": {"label": "Open access", "description": "Everyone can read and change data. Cheap, but weak privacy and control.", "cost": 0.0},
                "role_based": {"label": "Role-based access", "description": "People see only what their role needs; fewer unauthorised changes.", "cost": 0.02, "drift_multiplier": 0.90},
                "least_privilege": {"label": "Least privilege", "description": "Access is granted by task and reviewed; strongest control at the highest cost.", "cost": 0.04, "drift_multiplier": 0.80},
            },
        },
        "quality_gate": {
            "label": "Quality gate for new records",
            "help": "Checks applied when records are created or changed.",
            "options": {
                "none": {"label": "No quality gate", "description": "Records are accepted as entered.", "cost": 0.0},
                "validation": {"label": "Validation at entry", "description": "Required fields and ranges are checked at entry; new error growth halves.", "cost": 0.035, "drift_multiplier": 0.50},
                "master_match": {"label": "Master-data matching", "description": "New records must match governed master data; needs MDM live.", "cost": 0.055, "drift_multiplier": 0.25, "requires": ["mdm"]},
            },
        },
        "retention": {
            "label": "Record retention",
            "help": "How long records are kept and how they are disposed of.",
            "options": {
                "none": {"label": "No retention policy", "description": "Records are kept or deleted ad hoc; weak compliance.", "cost": 0.0},
                "statutory": {"label": "Statutory retention", "description": "Records are kept for the legally required period and disposed of on schedule.", "cost": 0.015, "drift_multiplier": 0.95},
            },
        },
        "audit_cadence": {
            "label": "Recurring data-quality audit",
            "help": "A deterministic audit runs when each round closes and reports real data-quality scores.",
            "options": {
                "none": {"label": "No recurring audit", "description": "No automatic data-quality audit each round.", "cost": 0.0, "coverage": "none"},
                "sample": {"label": "Sample audit", "description": "Checks three of six data areas each round; reports real scores at 80% confidence.", "cost": 0.025, "coverage": "sample", "sample_entities": ["vendor", "customer", "production"], "confidence": 0.8},
                "full": {"label": "Full audit", "description": "Checks all six data areas each round and reports complete scores.", "cost": 0.05, "coverage": "all", "confidence": 1.0},
            },
        },
    },
    "audit": {
        "issue_threshold": 0.05,
        "dimension_multipliers": {"completeness": 0.8, "accuracy": 1.0, "uniqueness": 0.5},
        "dimension_labels": {"completeness": "Complete", "accuracy": "Accurate", "uniqueness": "Unique"},
        "no_report_text": "No recurring audit report yet. Choose a sample or full audit and save the policy; the report appears after the round closes.",
        "first_audit_text": "First audit",
        "no_change_text": "No change",
        "remediation": {
            "vendor": "Assign a vendor-master owner, clean duplicate supplier records and validate new vendors at entry.",
            "item": "Reconcile stock counts and item records, then add a validation gate for new items.",
            "bom": "Check bill-of-material versions against the plant and lock changes behind an owner.",
            "customer": "Merge duplicate customer records and keep one customer master across sales and service.",
            "production": "Complete batch records and enforce required fields at the line.",
            "employee": "Reconcile payroll and HR records and require an employee ID on every change.",
        },
    },
    "file_silo": {
        "heading": "File-environment problems",
        "intro": "Problems the textbook links to file-based data. Each one is derived from the live estate and the choices above.",
        "status_labels": {"open": "Open problem", "reducing": "Improving", "resolved": "Resolved"},
        "items": {
            "data_redundancy": {
                "label": "Data redundancy and inconsistency",
                "fix": "Assign data owners, cleanse the records and add master data management.",
                "evidence_none": "No master data management is live; average error across the six data areas is {avg_error}%.",
                "evidence_planned": "Master data management is planned; average error across the six data areas is {avg_error}%.",
                "evidence_live": "Master data management is live; average error across the six data areas is {avg_error}%.",
            },
            "program_data_dependence": {
                "label": "Program-data dependence",
                "fix": "Add integration and master data management so applications share data instead of passing files.",
                "evidence_none": "No modern data services are live. Applications still pass files between inherited spreadsheets and databases.",
                "evidence_planned": "Planned modern data services: {planned_services}. Inherited spreadsheets and databases remain where no system replaces them.",
                "evidence_live": "Modern data services live: {live_services}. Inherited spreadsheets and databases remain where no system replaces them.",
            },
            "inflexibility": {
                "label": "Inflexibility",
                "fix": "Add a warehouse, data lake or NoSQL store for changing reporting, sensor and unstructured-data needs.",
                "evidence_none": "No modern data store is live for changing reporting, sensor or unstructured-data needs.",
                "evidence_planned": "Modern data stores planned: {planned_stores}.",
                "evidence_live": "Modern data stores live: {stores}.",
            },
            "poor_security": {
                "label": "Poor security and privacy control",
                "fix": "Set role-based or least-privilege access and add security controls.",
                "evidence": "Access policy: {access}. Strongest security add-on: {security_level}%.",
            },
            "no_sharing": {
                "label": "No sharing across units",
                "fix": "Connect systems with integration, master data and shared collaboration.",
                "evidence_none": "No shared data services are live; each unit keeps its own files.",
                "evidence_planned": "Shared data services planned: {planned_services}.",
                "evidence_live": "Shared data services live: {services}.",
            },
        },
    },
}


def _model():
    spec = importlib.util.spec_from_file_location("market_model", MODEL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _float(value):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value


def content(version: str = "0.7.0") -> dict:
    features = version in ("0.8.0", "0.9.0")
    m = _model()
    unit = lambda u: UNIT_KEYS[u]  # noqa: E731
    option_specs = {**m.O, **EXTRA_OPTIONS}
    names = dict(OPTION_NAMES)
    asset_classes = dict(ASSET_CLASS)
    needs_map = dict(EXTRA_NEEDS)
    categories = dict(EXTRA_CATEGORIES)
    if features:
        option_specs.update({key: {k: v for k, v in row.items() if k not in ("objective_gate", "objective_fit")}
                             for key, row in OBJECTIVE_OPTIONS.items()})
        option_specs.update(DATA_OPTIONS)
        option_specs.update(CH2_OPTIONS)
        option_specs.update(EDGE_OPTIONS)
        names.update(OBJECTIVE_OPTION_NAMES)
        names.update(DATA_OPTION_NAMES)
        names.update(CH2_OPTION_NAMES)
        names.update(EDGE_OPTION_NAMES)
        asset_classes.update(OBJECTIVE_ASSET_CLASS)
        asset_classes.update(DATA_ASSET_CLASS)
        asset_classes.update(CH2_ASSET_CLASS)
        asset_classes.update(EDGE_ASSET_CLASS)
        needs_map.update(OBJECTIVE_NEEDS)
        needs_map.update(DATA_NEEDS)
        needs_map.update(CH2_NEEDS)
        needs_map.update(EDGE_NEEDS)
        categories.update(OBJECTIVE_CATEGORIES)
        categories.update(DATA_CATEGORIES)
        categories.update(CH2_CATEGORIES)
        categories.update(EDGE_CATEGORIES)
    if set(names) != set(option_specs):
        raise SystemExit(f"option names drifted from the catalog: {set(names) ^ set(option_specs)}")
    if set(asset_classes) != set(names):
        raise SystemExit(f"asset classes missing options: {set(names) ^ set(asset_classes)}")
    if features and set(SYSTEM_ROLE_MAP) != set(names):
        raise SystemExit(f"system role map drifted from the catalog: {set(SYSTEM_ROLE_MAP) ^ set(names)}")
    if set(NEED_NAMES) != set(m.NEED.values()):
        raise SystemExit(f"need names drifted from the catalog: {set(NEED_NAMES) ^ set(m.NEED.values())}")
    if set(ROLLOUT_NAMES) != set(m.PROMO) or set(CUTOVER_NAMES) != set(m.PRICE_SCORE) or set(HIRE_NAMES) != set(m.HIRE_COST):
        raise SystemExit("rollout, cut-over, or hire names drifted from the model")
    if set(ENTITY_DISPLAY) != set(m.ENTITY_ERR0):
        raise SystemExit(f"entity names drifted: {set(ENTITY_DISPLAY) ^ set(m.ENTITY_ERR0)}")
    if set(HEADCOUNT) != {unit(u) for u in m.POOL}:
        raise SystemExit(f"headcount units drifted: {set(HEADCOUNT) ^ {unit(u) for u in m.POOL}}")
    unlocks = {key: dict(value) for key, value in UNLOCKS.items()}
    if features:
        unlocks.update(DATA_UNLOCKS)
    options = {}
    for key, o in option_specs.items():
        row = {
            "name": names[key],
            "capex": o["capex"], "opex": o["opex"], "lead": o["lead"], "fit": o["fit"], "kind": o["kind"],
            "risk": o["risk"], "caps": dict(o["caps"]), "units": [unit(u) for u in o["units"]],
            "platform": o.get("platform"), "store": o.get("store"),
            "need": m.NEED[key] if key in m.NEED else needs_map[key],
            "asset_class": asset_classes[key],
            **({"category": categories[key]} if key in categories else {}),
        }
        if features and key in OBJECTIVE_OPTIONS:
            row["objective_gate"] = dict(OBJECTIVE_OPTIONS[key]["objective_gate"])
            row["objective_fit"] = dict(OBJECTIVE_OPTIONS[key]["objective_fit"])
        elif features and key in OBJECTIVE_FIT_CORE:
            row["objective_fit"] = dict(OBJECTIVE_FIT_CORE[key])
        if features:
            row["system_roles"] = list(SYSTEM_ROLE_MAP.get(key, []))
        options[key] = row
    baseline = {**BASELINE, "assets": [
        {**asset, "training_units": [unit(u) for u in asset.get("training_units") or []]}
        for asset in BASELINE["assets"]
    ]}
    cap_entity = {cap: (list(dep) if isinstance(dep, tuple) else [dep]) for cap, dep in {**m.CAP_ENTITY, **EXTRA_CAP_ENTITY}.items()}
    if features:
        cap_entity["customer_analytics"] = ["customer"]
        cap_entity["visual_analytics"] = ["ALL"]
    extra_weights = {key: dict(values) for key, values in KPI_EXTRA_WEIGHTS.items()}
    if features:
        for key, values in OBJECTIVE_KPI_WEIGHTS.items():
            extra_weights.setdefault(key, {}).update(values)
        for key, values in DATA_KPI_WEIGHTS.items():
            extra_weights.setdefault(key, {}).update(values)
        for key, values in CH2_KPI_WEIGHTS.items():
            extra_weights.setdefault(key, {}).update(values)
    kpi_rules = {k: {"base": b, "best": best, "weights": {**dict(w), **extra_weights.get(k, {})}}
                 for k, (b, best, w) in m.KPI_RULES.items()}
    scripts = {name: [{"round": r, **{k: _float(v) for k, v in d.items()}} for r, d in rows]
               for name, rows in m.SCRIPTS.items() if not name.startswith("_")}
    data = {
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
        "units": {unit(u): {"pool": m.POOL[u], "headcount": HEADCOUNT[unit(u)], "w4p": list(m.W4P[u])} for u in m.POOL},
        "place": {("_default" if u == "_default" else unit(u)): dict(v) for u, v in m.PLACE.items()},
        "cutover": {k: {"name": CUTOVER_NAMES[k], "price_score": v, "capex_multiplier": 1.10 if k == "phased" else 1.0} for k, v in m.PRICE_SCORE.items()},
        "rollout": {k: {"name": ROLLOUT_NAMES[k], "promotion": v[0], "bass_p": v[1], "bass_q": v[2], "training_per_user": v[3]} for k, v in m.PROMO.items()},
        "no_fit_product": m.NO_FIT_PRODUCT,
        "options": options,
        "unlocks": unlocks,
        "delivery_risk": {"slip_rounds": 1, "developer_hire": "developer", "integration_hire": "integration"},
        "data": {
            "entities": dict(m.ENTITY_ERR0), "cap_entity": cap_entity,
            "audit_cost": m.AUDIT_COST, "cleanse_cost": m.CLEANSE_COST,
            "cleanse_factor": 0.60, "cleanse_floor": 0.02, "cleanse_stop": 0.02,
            "ungoverned_drift": 0.005, "error_ceiling": 0.30, "dq_floor": 0.3, "dq_slope": 2.0,
            "source_writers": [{"entity": "production", "options": ["hybrid_mes", "siemens_mes"], "min_adoption": 0.5, "cap": 0.03}],
        },
        "hires": {k: {"name": HIRE_NAMES[k], "cost": v} for k, v in m.HIRE_COST.items()},
        "display": {
            "needs": [{"id": need_id, "name": NEED_NAMES[need_id]} for need_id in sorted(NEED_NAMES)],
            "kinds": {"buy": "Buy", "build": "Build", "hybrid": "Hybrid"},
            "risks": {"L": "Low", "M": "Medium", "H": "High"},
            "perspectives": {"financial": "Financial", "customer": "Customer", "internal": "Internal", "learning": "Learning and growth"},
            "asset_classes": {"infrastructure": "Infrastructure", "application": "Application"},
            "platforms": {"legacy": "Legacy server room", "cloud": "Public cloud", "onprem": "On premises", "hybrid": "Hybrid"},
            "entities": ENTITY_DISPLAY,
            "market": ["revenue", "operating_profit", "op_margin", "demand", "sold"],
            "measures": ({**MEASURES, "K23_bullwhip": {"name": "Bullwhip Index", "format": "number"}}
                         if features else MEASURES),
            "rival_companies": RIVAL_COMPANIES,
            "incumbents": INCUMBENTS,
            "industry_label": "Battery manufacturing",
            "strategy_notes": STRATEGY_NOTES,
            "unit_codes": UNIT_CODES,
            "kpi_units": KPI_UNITS,
        },
        "baseline": baseline,
        "decision_fields": DECISION_FIELDS,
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
            "rules": kpi_rules,
            "order": list(m.KPI_ORDER),
            "drift": {k: {"per_round": v, "stopped_by": m.DRIFT_STOPPED_BY[k]} for k, v in m.DRIFT.items()},
            "drift_stop_level": 0.3,
            "fit_link": {"floor": 0.45, "span": 0.5},
            "ai_risk": [{"kpi": "K15_ap_match", "cap": "ai_invoice_matching", "entity": "vendor", "threshold": 0.05,
                         "factor": 2.0, "adoption_option": "ai_invoice"}],
            "nps": {"from": "service", "scale": 80, "offset": -24},
        },
        **({"objectives": {
            "intro": "Choose up to three IS strategic objectives. They steer which specialized systems you can buy and how well your portfolio fits your strategy.",
            "selectable": OBJECTIVES,
            "rules": OBJECTIVE_RULES,
            "survival": SURVIVAL,
            "competitive_advantage": COMPETITIVE_ADVANTAGE,
        }, "governance": GOVERNANCE, "bullwhip": BULLWHIP, "crm": CRM, "system_types": SYSTEM_TYPES, "inbox": INBOX, "programs": PROGRAMS, "lab": LAB, "challenges": CHALLENGES} if features else {}),
        "scripts": scripts,
    }
    if version == "0.9.0":
        import copy
        import sys
        scripts_dir = str(Path(__file__).resolve().parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        from build_competition_content import build_competition_block
        from competition_scripts import competitive_scripts
        data["competition"] = build_competition_block(data)
        data["scripts"] = competitive_scripts(rounds=int(data["rounds"]))
        programs = copy.deepcopy(data["programs"])
        programs["items"]["change_sprint"] = {
            "code": "PB-09",
            "name": "Change sprint",
            "complement": "managerial",
            "table_item": "Teamwork and collaborative work environments",
            "target_kind": "none",
            "target_label": "",
            "duration_rounds": 1,
            "cost": 0.08,
            "what": "A focused one-round sprint that frees change capacity and rebuilds trust before a heavy rollout.",
            "involves": ["Protected time for change champions", "Weekly change stand-up", "Visible sponsor follow-through"],
            "effect_label": "Raises change capacity and trust during its active round.",
            "calendar_title": "Change sprint launch",
            "calendar_host": "Change lead and unit managers",
            "calendar_place": "Operations meeting room",
            "effects": {"change_capacity_bonus": 0.25, "trust_bonus": 0.03},
        }
        data["programs"] = programs
    return data


def write(pack: Path, version: str = "0.7.0") -> dict:
    """Write transformation.yaml into one pack directory (also called by build_quellis_pack)."""
    data = content(version=version)
    text = ("# GENERATED by backend/scripts/build_transformation_content.py from design/10-battery-case/market_model.py.\n"
            "# P2 transformation model content (design/14). Do not edit by hand.\n"
            + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120))
    (pack / "transformation.yaml").write_text(text, encoding="utf-8")
    return data


def main() -> None:
    for pack, version in zip(PACKS, ("0.7.0", "0.8.0")):
        pack.mkdir(parents=True, exist_ok=True)
        data = write(pack, version=version)
        print(f"wrote {pack.name}/transformation.yaml ({version}): {len(data['options'])} options, {len(data['kpis']['rules'])} KPI rules")


if __name__ == "__main__":
    main()
