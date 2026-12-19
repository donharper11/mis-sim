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
    features = version == "0.8.0"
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
        names.update(OBJECTIVE_OPTION_NAMES)
        names.update(DATA_OPTION_NAMES)
        names.update(CH2_OPTION_NAMES)
        asset_classes.update(OBJECTIVE_ASSET_CLASS)
        asset_classes.update(DATA_ASSET_CLASS)
        asset_classes.update(CH2_ASSET_CLASS)
        needs_map.update(OBJECTIVE_NEEDS)
        needs_map.update(DATA_NEEDS)
        needs_map.update(CH2_NEEDS)
        categories.update(OBJECTIVE_CATEGORIES)
        categories.update(DATA_CATEGORIES)
        categories.update(CH2_CATEGORIES)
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
        }, "governance": GOVERNANCE, "bullwhip": BULLWHIP, "crm": CRM, "system_types": SYSTEM_TYPES} if features else {}),
        "scripts": scripts,
    }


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
