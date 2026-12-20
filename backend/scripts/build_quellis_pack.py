"""Build the Quellis Energy Systems case pack (Q1–Q2 of design/13).

Quellis replaces Riverside as the live case. The engine's numbers for Riverside were
validated and calibrated over many reviews, so Quellis starts from that numeric skeleton:
this script reads `packs/riverside_grocery`, renames every case concept (processes,
applications, data, units, people, events) to its Quellis counterpart with a context-aware
walk, overrides the wording and the Quellis facts (company, people, products with catalogue
IDs), and writes `packs/quellis_energy`. Calibration to Quellis (design/10) is Q5.

Run from backend/:  python3 scripts/build_quellis_pack.py   (then the validator runs)
The output is generated: edit this script, not the YAML in packs/quellis_energy.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "packs" / "riverside_grocery"
OUT = ROOT / "packs" / "quellis_energy"
# Section B of the demo cohort binds a twin: the same case under another pack key, so the
# platform's two-section isolation checks still compare two different registered packs.
TWIN = ROOT / "packs" / "quellis_isolation_fixture"
TWIN_IDENTITY = {"pack_key": "quellis_isolation_fixture", "display_name": "Quellis Energy Systems (isolation twin)"}
# P2 (design/14): the same case running the design/10 transformation model over 10 rounds. A
# separate pack so live sections on quellis_energy never switch engines by accident (S6 swaps).
MODEL = ROOT / "packs" / "quellis_transformation"
MODEL_PACK_VERSION = "0.7.0"  # 0.7.0: explicit asset classes, collaboration/knowledge/data mart, existing-system training
MODEL_IDENTITY = {"pack_key": "quellis_transformation", "pack_version": MODEL_PACK_VERSION,
                  "display_name": "Quellis Energy Systems (10-round model)"}
# Pack 0.8.0 is a separate directory so live 0.7.0 sections keep resolving their pinned pack.
MODEL_080 = ROOT / "packs" / "quellis_transformation_080"
MODEL_PACK_VERSION_080 = "0.8.0"
MODEL_IDENTITY_080 = {"pack_key": "quellis_transformation", "pack_version": MODEL_PACK_VERSION_080,
                      "display_name": "Quellis Energy Systems (10-round model, IS objectives)"}
# Pack 0.9.0 adds the competitive causal model (design/17). Separate directory so bound 0.7/0.8
# sections keep resolving their pinned packs.
MODEL_090 = ROOT / "packs" / "quellis_transformation_090"
MODEL_PACK_VERSION_090 = "0.9.0"
MODEL_IDENTITY_090 = {"pack_key": "quellis_transformation", "pack_version": MODEL_PACK_VERSION_090,
                      "display_name": "Quellis Energy Systems (10-round competitive model)"}
MODEL_ROUNDS = 10
# Q6: the two process walks are authored in design/11. They are copied into the pack
# and are not part of the scored YAML, so they do not change the pack digest.
LEARNING_SRC = ROOT.parent / "design" / "11-layered-flow" / "processes"
LEARNING_FILES = ("p2p.json", "o2c.json", "ptp.json", "i2r.json", "p2p-scene.svg", "o2c-scene.svg", "ptp-scene.svg", "i2r-scene.svg", "movers.json")
# PORT-01: the three vendor demos. Same rule as the walks: teaching files, not scored YAML.
DEMO_SRC = ROOT.parent / "design" / "11-layered-flow" / "demos" / "vendor-demos.json"
LESSON_SRC = ROOT.parent / "design" / "11-layered-flow" / "lessons" / "lesson.json"
DATA_SRC = ROOT.parent / "design" / "11-layered-flow" / "data" / "data-hub.json"
BRIEFS_SRC = ROOT.parent / "design" / "11-layered-flow" / "units" / "unit-briefs.json"

# ---------------------------------------------------------------- rename maps
CAPABILITIES = {  # Riverside capability -> Quellis end-to-end process
    "order_fulfilment": "order_to_cash",
    "store_operations": "plan_to_produce",
    "financial_reporting": "record_to_report",
    "marketing_sales": "procure_to_pay",
    # customer_insight, service, firm_infrastructure keep their keys
}
UNITS = {  # Riverside org unit -> Quellis value-chain unit
    "store_operations": "operations", "warehouse": "inbound_logistics", "finance": "finance",
    "firm": "all_staff", "marketing_sales": "sales_marketing", "service": "service", "it": "technology",
}
CATALOG = {
    "pos_system_2011": "line_terminals_2014",
    "order_mgmt_v42": "sage_300_orders",
    "centraline_im7": "blue_yonder_wms",
    "accounting_package": "sage_300_ledger",
    "store_spreadsheets": "plant_spreadsheets",
    "next_gen_firewall": "perimeter_firewall",
    "customer_database": "salesforce_crm",
    "analytics_workspace": "bi_workspace",
    "ecommerce_site": "supplier_portal",
    "service_desk": "service_cloud",
    "order_db_cluster": "sql_server_2016",
    "store_back_office_pc": "plant_floor_pcs",
    "nosql_database": "cloud_database",
    "erp_suite": "oracle_fusion",
}
ROLES = {
    "pos_app": "line_app", "wms_integration": "warehouse_link", "ecommerce_app": "supplier_portal_app",
    "content_management": "document_management", "customer_data_store": "master_data_store",
    "customer_history": "account_history", "service_desk_app": "claims_app",
}
ENTITIES = {"order": "sales_order", "inventory": "stock", "product": "part", "sale": "production_record", "service_ticket": "warranty_claim"}
LEVELS = {
    "daily_store_total": "daily_total", "store_total": "plant_total", "sku": "part_number",
    "sku_location": "part_location", "individual_transaction": "serial_record",
    "transaction_summary": "batch_summary", "household": "account", "individual_profile": "buyer_contact",
    "ticket_count": "claim_count", "ticket": "claim",
}
DRIVERS_AND_UNITS = {  # sizing drivers and demand units (also "<x>/round" units)
    "transactions": "line_events", "sku_count": "part_count", "customer_records": "account_records",
    "visits": "supplier_logins", "orders": "order_lines", "stores": "work_cells", "tickets": "warranty_claims",
    "store_day": "work_orders", "campaigns": "purchase_orders",
}
EVENTS = {
    "inventory_audit_question": "stock_figures_challenged", "warehouse_rollout_gap": "wms_rollout_gap",
    "pos_support_ending": "line_terminal_support_ending", "checkout_queues_lengthen": "line_stoppages_grow",
    "service_backlog_builds": "claims_backlog_builds",
}
LABEL_KEYS = {
    "event_inventory_numbers": "event_stock_figures", "event_tablets_arrived": "event_scanners_arrived",
    "event_pos_support_ending": "event_line_terminal_support_ending", "event_checkout_queues": "event_line_stoppages",
    "event_service_backlog": "event_claims_backlog", "role_marketing_sales_department": "role_sales_marketing_department",
}
WATCH = {"ord_cap_01": "otc_cap_01", "wh_rollout_01": "wms_rollout_01", "store_cap_01": "plant_cap_01",
         "mkt_channel_01": "supplier_channel_01", "svc_backlog_01": "claims_backlog_01"}
PERSONAS = {"tom_beckett": "tom_becker", "dana_ruiz": "grace_liu", "centraline_vendor": "linecraft_vendor",
            "maya_oduya": "dana_okafor", "lena_hart": "ana_petrova", "rob_alderman": "victor_hale",
            "priya_shah": "helen_brandt", "sam_okoro": "ines_moreau"}

OBLIGATIONS = {"sale_detail_open_to_all_staff": "production_detail_open_to_all_staff"}  # same sort position

TOKENS: dict[str, str] = {}
for m in (CAPABILITIES, CATALOG, ROLES, ENTITIES, LEVELS, DRIVERS_AND_UNITS, EVENTS, LABEL_KEYS, WATCH, PERSONAS, OBLIGATIONS):
    for a, b in m.items():
        assert TOKENS.get(a, b) == b, a
        TOKENS[a] = b
SUBSTRING = {**CATALOG, **PERSONAS}  # inside composite ids: initial_<catalog>, persona_<name>, role_<name>
NO_RENAME = {"value_chain_coverage", "chain_position", "contributing", "provenance"}


def token(s: str) -> str:
    if s in TOKENS:
        return TOKENS[s]
    if s.endswith("/round") and s[:-6] in DRIVERS_AND_UNITS:
        return DRIVERS_AND_UNITS[s[:-6]] + "/round"
    if s.startswith("/"):  # JSON pointer: rename each segment; org units after /people/units/
        parts = s.split("/")
        out = []
        for i, p in enumerate(parts):
            if i >= 3 and parts[i - 2] == "people" and parts[i - 1] == "units":
                out.append(UNITS.get(p, p))
            else:
                out.append(token(p) if p else p)
        return "/".join(out)
    for a, b in sorted(SUBSTRING.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"(^|_){a}($|_)", s):
            s = re.sub(rf"(^|_){a}($|_)", lambda m: m.group(1) + b + m.group(2), s)
    return s


def walk(o, parent: str = "", grand: str = ""):
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            # Item provenance ({source, note}) and Porter chain positions keep Riverside's words;
            # the runtime's top-level provenance registry is keyed by pointers and is renamed.
            if k in NO_RENAME and not (k == "provenance" and parent == "" and isinstance(v, dict) and "source" not in v):
                out[k] = v
                continue
            if parent == "units" and grand == "people":
                nk = UNITS.get(k, k)
            else:
                nk = token(k) if isinstance(k, str) else k
            if k in ("org_unit", "unit") and isinstance(v, str):
                out[nk] = UNITS.get(v, v)
            else:
                out[nk] = walk(v, k, parent)
        return out
    if isinstance(o, list):
        return [walk(v, parent, grand) for v in o]
    if isinstance(o, str):
        return token(o)
    return o


# ---------------------------------------------------------------- Quellis wording and facts
LABELS = {
    "capabilities": {
        "order_to_cash": "Order to Cash", "plan_to_produce": "Plan to Produce", "record_to_report": "Record to Report",
        "customer_insight": "Customer Insight", "procure_to_pay": "Procure to Pay", "service": "Issue to Resolve (Service)",
        "firm_infrastructure": "Firm Infrastructure",
    },
    "roles": {
        "line_app": "Line control application", "warehouse_link": "Warehouse system connection", "client_access": "Plant and office access",
        "spreadsheet_workaround": "Spreadsheets on the side", "accounting_app": "Accounting system", "crm_app": "Customer records",
        "master_data_store": "Master data store", "supplier_portal_app": "Supplier portal", "document_management": "Document management",
        "claims_app": "Claims and service desk", "account_history": "Account history", "order_app": "Order application",
        "inventory_app": "Stock application",
    },
    "catalog": {
        "line_terminals_2014": "Line data terminals (2014)", "sage_300_orders": "Sage 300 order entry (SW-100)",
        "blue_yonder_wms": "Blue Yonder WMS (SW-121)", "sage_300_ledger": "Sage 300 accounting (SW-100)",
        "plant_spreadsheets": "Excel planning and stock sheets (SW-040)", "perimeter_firewall": "Perimeter firewall",
        "salesforce_crm": "Salesforce Sales and Service Cloud (SW-126)", "bi_workspace": "BI workspace (Power BI / Tableau)",
        "supplier_portal": "Supplier portal (Salesforce Experience Cloud, SW-073)", "service_cloud": "ServiceNow Customer Service (SW-129)",
        "sql_server_2016": "SQL Server 2016 stock database (SW-042)", "plant_floor_pcs": "Plant floor PCs (Windows 10, SW-010)",
        "cloud_database": "Cloud database (SQL Server 2022, SW-043)", "oracle_fusion": "Oracle Fusion Cloud ERP (SW-111)",
    },
    "entities": {"sales_order": "Sales orders", "stock": "Stock", "part": "Parts and materials", "production_record": "Production records",
                 "customer": "Customers", "ledger": "Accounts", "user_account": "User accounts", "warranty_claim": "Warranty claims",
                 "supplier": "Suppliers"},
    "event_names": {
        "stock_figures_challenged": "Stock Figures Challenged", "wms_rollout_gap": "Warehouse System Rollout Gap",
        "line_terminal_support_ending": "Line Terminal Support Ending", "ransomware_on_finance": "Ransomware on Finance",
        "crm_data_exposed": "Customer Records Exposed", "phishing_on_staff_accounts": "Staff Accounts Phished",
        "privacy_regulator_letter": "Privacy Regulator Letter", "financial_audit_deadline_missed": "Audit Deadline Missed",
        "unlogged_system_change": "Unlogged System Change", "line_stoppages_grow": "Line Stoppages Grow",
        "claims_backlog_builds": "Warranty Claims Pile Up", "supplier_portal_request": "Supplier Portal Request",
        "analytics_request_from_board": "Board Wants Numbers",
        "dangerous_goods_hold": "Truck Held at the Carrier", "cash_in_suspense": "Cash in Suspense", "two_quotes_one_order": "Two Quotes, One Order",
    },
    "events": {  # each message fits its sender and, where it can, a problem from the process walks
        "event_stock_figures": "Luis picked the Voltway order from a list that said 400 packs. He found 388 and wrote it in pencil. Sage 300 still says 400 left the building.",
        "event_scanners_arrived": "We paid for the new warehouse system in January. I still cannot value our stock: pickers were never trained, so shipments are keyed into it the next morning, by hand.",
        "event_line_terminal_support_ending": "Support for the 2014 line data terminals ends in one round. We will not patch them after that.",
        "event_ransomware_demand": "Someone has locked the Sage 300 server and is asking to be paid. Finance is running the close on paper.",
        "event_customer_records_exposed": "Two sales reps left last month and could still open the customer quote files. One of them now works for a competitor.",
        "event_staff_accounts_phished": "Fourteen of our people clicked the same fake supplier invoice this week. Two of them typed their password in.",
        "event_privacy_regulator_letter": "The regulator has written asking how long we keep customer and employee contact records and who can read them. We have fourteen days.",
        "event_audit_deadline_missed": "Every invoice is keyed twice, into Sage 300 and into Oracle Fusion, and the two ledgers no longer agree. The audit deadline is in ten days and the close takes twelve.",
        "event_unlogged_change": "Something changed in the Line 2 recipe settings on Tuesday night and nobody can tell me who did it.",
        "event_line_stoppages": "In testing I found Line 2 dates promised from a shared sheet anyone can edit, with no record of who changed what. Four customer dates were missed last month.",
        "event_claims_backlog": "Our warranty claim on twelve packs is nineteen days old. Nobody at Quellis can tell me where it is.",
        "event_supplier_portal_request": "Payables has 212 supplier invoices waiting to be matched by hand. Lithium Andes and two others want to see their orders and payments themselves instead of emailing us every day.",
        "event_board_wants_numbers": "The board asked me which customers we ship late to, and why. I can tell them about yesterday's truck, not the last six months.",
        "event_dangerous_goods_hold": "The carrier held the Voltway truck for two days. The UN3480 dangerous-goods form was incomplete, and nobody on the dock knew which fields it needs.",
        "event_cash_in_suspense": "Voltway paid $105,633 against our invoice of $118,400. The $12,767 gap has sat in suspense for three weeks while sales, shipping and finance email each other about it.",
        "event_two_quotes": "I received two quotes from Quellis for the same 400 packs on the same morning, at different prices. Which one is real?",
    },
    "watch_rules": {
        "otc_cap_01": "Order-to-cash capacity", "wms_rollout_01": "Warehouse system without support", "sec_identity_01": "Nobody manages who can sign in",
        "plant_cap_01": "Plant planning capacity", "fin_close_01": "Close availability", "cust_data_01": "Customers we cannot see",
        "supplier_channel_01": "Supplier channel capacity", "claims_backlog_01": "Warranty claims backlog",
    },
    "questions": {
        "inventory_accuracy": "Do we know our stock figures are right?",
        "customer_order_detail": "Can we see what an individual customer ordered?",
        "transaction_cost": "What does one battery pack cost us to build and ship?",
    },
    "stakeholders": {
        "persona_tom_becker": "Tom Becker", "persona_grace_liu": "Grace Liu", "persona_linecraft_vendor": "Linecraft Systems",
        "persona_dana_okafor": "Dana Okafor", "persona_ana_petrova": "Ana Petrova", "persona_victor_hale": "Victor Hale",
        "persona_helen_brandt": "Helen Brandt", "persona_ines_moreau": "Ines Moreau",
    },
    "policies": {"data_collection": "What customer and supplier information we collect"},
    "misc": {
        "role_tom_becker": "Outbound Logistics Manager", "role_grace_liu": "Finance Director",
        "role_linecraft_vendor": "Linecraft Systems (line terminal vendor)", "role_dana_okafor": "Technology Development Manager (IT)",
        "role_ana_petrova": "HR Manager", "role_victor_hale": "CEO", "role_helen_brandt": "External IT Auditor",
        "role_ines_moreau": "Purchasing Manager, Voltway (customer)", "role_sales_marketing_department": "Sales and Marketing Department",
        "redesign_picking": "Change how the warehouse picks and ships orders", "redesign_checkout": "Change how the line records each batch",
        "redesign_close": "Change how finance closes the period", "redesign_reporting": "Change how the business gets its numbers",
        "redesign_customer_followup": "Change how we follow up with customers", "redesign_online_fulfilment": "Change how purchase orders reach suppliers",
        "redesign_service_queue": "Change how warranty claims are picked up", "redesign_order_to_cash": "Change how an order becomes an invoice",
    },
}

PERSONA_TEXT = {
    "tom_becker": ("Tom speaks in short, concrete sentences drawn from the shipping dock. He names pallets, trucks and pick lists rather than strategy frameworks. When uncertain he says so plainly.",
                   "Tom cares about shipping the right packs on time and whether his team has the tools they need. He distrusts technology promises that arrive without training, and he measures success by whether the pick list matches what is on the pallet.",
                   "Tom Becker is not available right now. He is the Outbound Logistics Manager and is usually on the dock between shipments."),
    "grace_liu": ("Grace speaks precisely, quoting figures from the current state when available. She frames every issue in terms of cost, cash and control.",
                  "Grace cares about run-rate control, capital discipline and provable return on every dollar spent. She wants one ledger and a close in days, not weeks.",
                  "Grace Liu is not available right now. She is the Finance Director and is usually reviewing this quarter's numbers."),
    "linecraft_vendor": ("Linecraft speaks as a professional vendor account representative. The tone is polite and factual, naming products, versions and support dates.",
                         "Linecraft cares about continued use of its products and timely renewals. It will present facts about support end dates and upgrade paths.",
                         "Linecraft Systems is not available right now. Your account representative can be reached during business hours."),
    "dana_okafor": ("Dana speaks with technical precision but translates jargon for non-technical colleagues. She names systems, dependencies and risks.",
                    "Dana cares about system reliability, security and a workload her small IT team can sustain. She pushes for planned upgrades over emergency fixes.",
                    "Dana Okafor is not available right now. She leads technology development and IT and is usually reachable through the IT desk."),
    "ana_petrova": ("Ana speaks in measured, people-centred language. She names affected staff groups and training gaps before naming systems.",
                    "Ana cares about staff wellbeing, training on every shift and the cost of mishandling employee data. She sees a rollout through the eyes of the people who must change how they work.",
                    "Ana Petrova is not available right now. She is the HR Manager and is usually in the head office."),
    "victor_hale": ("Victor speaks from the top of the organisation in plain, direct language. He frames every issue in terms of customers, the board and the competition.",
                    "Victor cares about reputation, regulatory exposure and whether Quellis can keep up with the two market leaders. He wants results the board can see.",
                    "Victor Hale is not available right now. He is the CEO and is usually reachable through his executive assistant."),
    "helen_brandt": ("Helen speaks as an external professional conducting an engagement. Her language is formal, evidence-based and specific about controls.",
                     "Helen cares about control adequacy, evidence trails and whether Quellis can show that its stated policies are followed.",
                     "Helen Brandt is not available right now. She is the External IT Auditor and is on site during the scheduled engagement."),
    "ines_moreau": ("Ines speaks as a customer's purchasing manager dealing with a supplier. Her language is practical and expectation-driven: dates, quantities, prices.",
                    "Ines cares about getting the packs Voltway ordered, on the date promised, at the price quoted. She does not know or care which system Quellis uses.",
                    "Ines Moreau is not available right now. She is Purchasing Manager at Voltway and can be reached through her usual account contact."),
}

COMPANY = {"employees": 614, "sites": 4, "revenue_musd": 60, "founded": 2009,
           "narrative": "Quellis Energy Systems makes lithium-ion cells and battery packs for energy storage and light electric vehicles, from two cell plants, a pack-assembly plant and a head office. It runs on Sage 300, Excel and email, and is starting to modernise how orders, production, suppliers and the books are handled."}

# Q5: which value-chain unit uses each product, and its system users (design/10 §3.1),
# placed by the process walks: order entry is Sales and marketing (o2c step 3), the stock
# database is Inbound logistics (p2p step 6), picking and shipping are Outbound logistics
# (o2c steps 6-7), purchase orders are Procurement (p2p step 2). Human resources has no
# product in this catalog yet, so it has no unit (an HR system is a catalog addition).
UNIT_OF = {
    "line_terminals_2014": ("operations", 90), "plant_spreadsheets": ("operations", 90), "plant_floor_pcs": ("operations", 8),
    "sage_300_orders": ("sales_marketing", 30), "salesforce_crm": ("sales_marketing", 30), "bi_workspace": ("sales_marketing", 30),
    "sql_server_2016": ("inbound_logistics", 30), "blue_yonder_wms": ("outbound_logistics", 22),
    "supplier_portal": ("procurement", 14), "service_cloud": ("service", 24),
    "sage_300_ledger": ("finance", 35), "oracle_fusion": ("finance", 35),
    "cloud_database": ("technology", 16), "perimeter_firewall": ("all_staff", 614),
    "workday_hcm": ("human_resources", 12), "sap_successfactors": ("human_resources", 12),
}
UNIT_LABELS = {
    "inbound_logistics": "Inbound logistics", "operations": "Operations", "outbound_logistics": "Outbound logistics",
    "sales_marketing": "Sales and marketing", "service": "Service", "finance": "Firm infrastructure (finance)",
    "procurement": "Procurement", "technology": "Technology", "all_staff": "All staff",
    "human_resources": "Human resources",
}
PACK_VERSION = "0.3.1"  # 0.1.0: Q1-Q4; 0.1.1: Q5 units; 0.2.0: Q5 calibration (economics, scoring, money); 0.3.0: HR unit and systems; 0.3.1: UX-03 clean-up

PEOPLE_COUNTS = {  # catalog people_affected counts: Quellis system users per unit (design/10 §3.1)
    "line_terminals_2014": 90, "sage_300_orders": 90, "blue_yonder_wms": 30, "sage_300_ledger": 35, "plant_spreadsheets": 90,
    "perimeter_firewall": 614, "salesforce_crm": 30, "bi_workspace": 30, "supplier_portal": 30, "service_cloud": 24,
    "sql_server_2016": 2, "plant_floor_pcs": 8, "cloud_database": 2, "oracle_fusion": 35,
}

ERP_TEXT = ("Oracle Fusion Cloud ERP: one ledger for finance, purchasing, order management and inventory across the plants. "
            "Replaces Sage 300 and the spreadsheets around it.",
            "Oracle Fusion Cloud ERP (SW-111) / SAP S/4HANA (SW-110) / Microsoft Dynamics 365 (SW-112) / Kingdee Cloud (SW-113)")


# Responses the scripted teams add for the Quellis-only events (Q3). The plans do not change
# with strategy, but the events land in different rounds: cash in suspense in round 1, the held
# truck in round 2 (cost leadership) or round 3 (the others), so the truck is funded in both.
QUELLIS_RESPONSES = {
    1: [{"event": "cash_in_suspense", "key": "prevent_suspense", "op": "respond", "option": "fund", "rationale_tag": "strategic_priority"}],
    2: [{"event": "dangerous_goods_hold", "key": "prevent_dg_hold", "op": "respond", "option": "fund", "rationale_tag": "compliance"}],
    3: [{"event": "dangerous_goods_hold", "key": "prevent_dg_hold", "op": "respond", "option": "fund", "rationale_tag": "compliance"}],
}
RESPONDING_ARCHETYPES = ("balanced", "all_tech_no_org")  # the two that already fund events in Riverside's plans

# Q5: a competent team names an owner and a sponsor for every process in round 1 (Riverside's
# plan governed only order fulfilment, then customer insight in round 4). Owners and sponsors
# are stakeholder keys; sponsors must be c_suite or finance archetypes.
COMPETENT_GOVERNANCE = [
    {"capability": "plan_to_produce", "key": "owner_produce", "op": "assign", "owner": "operations", "sponsor": "senior_management"},
    {"capability": "record_to_report", "key": "owner_report", "op": "assign", "owner": "finance", "sponsor": "finance"},
    {"capability": "procure_to_pay", "key": "owner_procure", "op": "assign", "owner": "operations", "sponsor": "finance"},
    {"capability": "service", "key": "owner_service", "op": "assign", "owner": "marketing", "sponsor": "senior_management"},
    {"capability": "firm_infrastructure", "key": "owner_firm", "op": "assign", "owner": "it_department", "sponsor": "senior_management"},
]

# Q5 economics (design/10 §2 and §5). A round is a quarter: $60M a year is $15M a round at a
# 5.2% starting margin. Benefit per round at full realisation, from design/10's savings rules:
# close 12 -> 5 days (-$0.015M/day), AP match 70 -> 95% (-$0.005M/point), inventory accuracy
# 85 -> 99% (-$0.02M/point) plus uptime +4 points on $4M downtime cost, warranty cycle 21 -> 10
# days (-$0.01M/day); order to cash and customer insight are authored (fewer billing gaps and
# held trucks; better retention). The financial perspective reaches 1 at a 10% margin.
ECONOMICS = {
    "rounds_per_year": 4, "operating_margin_pct": 5.2, "target_margin_pct": 10.0,
    "capability_benefits": {"order_to_cash": 250000, "plan_to_produce": 440000, "record_to_report": 105000,
                            "procure_to_pay": 125000, "service": 110000, "customer_insight": 200000,
                            "firm_infrastructure": 170000},  # 50k authored + 120k HR turnover (K20: 15 leavers x $8k)
    # Measured on 0.2.0: a do-nothing team's round-1 IT run-rate and benefit, i.e. what the
    # starting estate costs and delivers inside the 5.2% starting margin. Guarded by
    # test_quellis_starting_margin_is_the_case_margin.
    "baseline_it_runrate": 159200, "baseline_benefit": 161321,
}
# Q5 scoring: an unowned process still runs at 30% of its management quality, and the three
# terms combine as a geometric mean (any zero still zeroes the process).
SCORING = {"ungoverned_management_factor": 0.3, "realised_exponent": 0.5}
# Q5 money: Riverside's prices are a sixth of the case's budget ($1.5M a round, design/10 §10).
# Every amount is x6 except wages, which already match design/10 ($30k a round per developer),
# and the $12,767 suspense gap, which is the o2c walk's own number.
MONEY_FACTOR = 6
MONEY_KEYS = {"capex", "opex", "cost", "revenue_loss", "capex_per_round", "opening_opex", "capital", "capital_available",
              "capital_committed", "capital_remaining", "run_rate", "run_rate_after", "run_rate_before", "run_rate_effect",
              "reopen_cost"}
WAGE_POINTERS = {"/people/starting_wage_per_fte", "/people/hiring_options/it_generalist/wage_per_round"}


# HR (design/10 §2: 12 people, "HR in spreadsheets"; §6 option 6). HR is a support activity, so
# its systems serve firm infrastructure: the HR system of record holds every named user, which
# is what joiner/mover/leaver sign-in control needs. Firm infrastructure therefore also requires
# an employee-records role, which Quellis does not fill at the start. Amounts are design/10's
# own (already case scale), so they are added after the x6 money scaling.
HR_ROLE = ("employee_records", "Employee records")
HR_PRODUCTS = {
    "workday_hcm": {"label": "Workday HCM (SW-132)", "capex": 350000, "opex": 40000, "availability": 0.995,
                    "description": "Workday Human Capital Management: one record per employee for hiring, moves, leavers and training. Replaces the HR spreadsheets.",
                    "vendor_examples": "Workday HCM (SW-132)"},
    "sap_successfactors": {"label": "SAP SuccessFactors (SW-133)", "capex": 300000, "opex": 40000, "availability": 0.99,
                           "description": "SAP SuccessFactors Employee Central: employee records, recruiting and learning. Replaces the HR spreadsheets.",
                           "vendor_examples": "SAP SuccessFactors (SW-133)"},
}
HR_PROCESS_LABEL = ("redesign_hr_records", "Change how HR records joiners, moves and leavers")


def _add_hr(data: dict) -> None:
    role, role_label = HR_ROLE
    for c in data["capabilities.yaml"]:
        if c["key"] == "firm_infrastructure":
            c["required_roles"] = c["required_roles"] + [role]
    data["labels.yaml"]["roles"][role] = role_label
    data["labels.yaml"]["misc"][HR_PROCESS_LABEL[0]] = HR_PROCESS_LABEL[1]
    runtime = data["runtime.yaml"]
    for key, p in HR_PRODUCTS.items():
        unit, people = UNIT_OF[key]
        data["catalog.yaml"].append({
            "key": key, "roles_filled": [role], "serves": ["firm_infrastructure"],
            "deployment_modes": {"saas": {"capex": p["capex"], "opex": p["opex"], "lead_time_rounds": 2, "bypasses_platform": True}},
            "sizing": {"driver": "sites", "base": {"compute": 0, "storage_gb": 0}, "per_unit": {"compute": 0, "storage_gb": 0, "per": 1}},
            "availability": p["availability"], "service_life_rounds": 6, "staff_load": 0.2,
            "owns_entities": [{"entity": "user_account", "level_of_detail": "named_user"}],
            "people_affected": {"org_unit": unit, "count": people},
            "training_options": {"none": {"cost": 0, "coverage": 0.0}, "basic": {"cost": 24000, "coverage": 0.6},
                                 "full": {"cost": 48000, "coverage": 1.0}},
            "process_option": {"cost": 30000, "label_key": HR_PROCESS_LABEL[0]},
            "rgt_tag": "run", "true_cost_categories": ["integration", "training"], "decoy_cost_categories": ["capacity"],
            "config_tiers": {"core": {"capex_multiplier": 1.0, "compute_multiplier": 1.0}},
            "vendor_examples": p["vendor_examples"], "description": p["description"],
            "provenance": {"source": "AUTHORED", "note": "Quellis HR: design/10 §6 option 6 (capex, opex per round, 2-round lead); catalogue.md IDs"},
        })
        runtime["catalog"][key] = {"purchasable_placements": ["saas"], "capacity_by_capability": {"firm_infrastructure": None},
                                   "capacity_multiplier_by_config": {"core": 1.0}, "opex_multiplier_by_config": {"core": 1.0}}
        data["labels.yaml"]["catalog"][key] = p["label"]
        for section in ("units", "provenance"):
            for field in ("capacity_multiplier_by_config", "opex_multiplier_by_config"):
                runtime[section][f"/catalog/{key}/{field}/core"] = runtime[section][f"/catalog/supplier_portal/{field}/core"]


# UX-03 clean-up (2026-12-10). The security panel lists catalog items the pack files under the
# "security" infrastructure category (it used to match words in product keys). And Riverside's
# online-shop "loyalty" configuration tier on the supplier portal becomes an EDI link to suppliers.
SECURITY_ITEMS = ("perimeter_firewall",)
TIER_RENAMES = {"supplier_portal": {"loyalty": "supplier_edi"}}


def _tidy_catalog(data: dict) -> None:
    runtime = data["runtime.yaml"]
    for item in data["catalog.yaml"]:
        if item["key"] in SECURITY_ITEMS:
            item["infrastructure_category"] = "security"
        for old, new in TIER_RENAMES.get(item["key"], {}).items():
            item["config_tiers"] = {new if k == old else k: v for k, v in item["config_tiers"].items()}
            entry = runtime["catalog"][item["key"]]
            for field in ("capacity_multiplier_by_config", "opex_multiplier_by_config"):
                entry[field] = {new if k == old else k: v for k, v in entry[field].items()}
            for section in ("units", "provenance"):
                registry = runtime[section]
                for pointer in [p for p in registry if p.startswith(f"/catalog/{item['key']}/") and p.endswith(f"/{old}")]:
                    registry[pointer[: -len(old)] + new] = registry.pop(pointer)


def _scale_money(data: dict) -> None:
    def scaled(o, key=None):
        if isinstance(o, dict):
            if o.get("key") == "cash_in_suspense":
                return {k: (v if k == "outcomes" else scaled(v, k)) for k, v in o.items()}
            return {k: scaled(v, k) for k, v in o.items()}
        if isinstance(o, list):
            return [scaled(v, key) for v in o]
        if key in MONEY_KEYS and isinstance(o, (int, float)) and not isinstance(o, bool):
            return type(o)(o * MONEY_FACTOR)
        return o
    for name in list(data):
        if name != "runtime.yaml":
            data[name] = scaled(data[name])
    runtime = data["runtime.yaml"]
    for pointer, unit in runtime["units"].items():
        if unit != "dollars" or pointer in WAGE_POINTERS:
            continue
        parts = pointer.strip("/").split("/")
        node = runtime
        for part in parts[:-1]:
            node = node[int(part)] if isinstance(node, list) else node[part]
        last = int(parts[-1]) if isinstance(node, list) else parts[-1]
        node[last] = type(node[last])(node[last] * MONEY_FACTOR)


def quellis_decisions(riverside_decisions: list) -> list:
    """Riverside's six-round plans under Quellis names, plus responses to the Quellis events."""
    rows = walk(riverside_decisions)
    for row in rows:
        if row["archetype"] == "balanced":
            row["rounds"][0]["accepted"]["replace_categories"].setdefault("governance", []).extend(COMPETENT_GOVERNANCE)
        if row["archetype"] in RESPONDING_ARCHETYPES:
            for number, responses in QUELLIS_RESPONSES.items():
                row["rounds"][number - 1]["accepted"]["replace_categories"].setdefault("event_response", []).extend(responses)
    return rows


def _extend_rounds(data: dict, rounds: int) -> None:
    """Stretch every per-round list to `rounds` entries. Growth series continue their last
    step; flat series repeat. Registry entries for new elements copy the last element's."""
    def grow(values: list) -> list:
        out = list(values)
        step = out[-1] - out[-2] if len(out) > 1 else 0
        while len(out) < rounds:
            out.append(type(out[-1])(out[-1] + step))
        return out

    pack = data["pack.yaml"]
    old = pack["rounds"]
    pack["rounds"] = rounds
    pack["budget"]["capex_per_round"] = pack["budget"]["capex_per_round"] + [pack["budget"]["capex_per_round"][-1]] * (rounds - old)
    for capability in data["capabilities.yaml"]:
        capability["demand_curve"] = grow(capability["demand_curve"])
    runtime = data["runtime.yaml"]
    lists = {f"/drivers/{k}": v for k, v in runtime["drivers"].items()}
    for key, values in lists.items():
        runtime["drivers"][key.rsplit("/", 1)[1]] = grow(values)
    accounting = runtime["accounting"]
    accounting["operating_allowances"] = accounting["operating_allowances"] + [accounting["operating_allowances"][-1]] * (rounds - old)
    accounting["capital_request"]["approval_rounds"] = list(range(1, rounds + 1))
    for section in ("units", "provenance"):
        registry = runtime[section]
        for pointer in [p for p in registry if p.endswith(f"/{old - 1}")]:
            base = pointer[: -len(str(old - 1))]
            for i in range(old, rounds):
                registry.setdefault(f"{base}{i}", registry[pointer])


def _install_transformation(out: Path, version: str = "0.7.0") -> None:
    """P2: the design/10 transformation model content (design/14).

    Installed only on the opt-in model pack. When the file is present, load_runtime_pack
    includes it in the pack digest. Live packs are built without it, so their digest
    stays the one they had."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_transformation_content", Path(__file__).with_name("build_transformation_content.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.write(out, version=version)


def _install_learning(out: Path) -> None:
    """Copy the authored walks, vendor demos, sample lesson, and data-hub explanations into the pack. Missing source is a build error."""
    dest = out / "learning"
    dest.mkdir(parents=True, exist_ok=True)
    for name in LEARNING_FILES:
        source = LEARNING_SRC / name
        if not source.is_file():
            raise FileNotFoundError(f"process walk source is missing: {source}")
        shutil.copyfile(source, dest / name)
    if not DEMO_SRC.is_file():
        raise FileNotFoundError(f"vendor demo source is missing: {DEMO_SRC}")
    shutil.copyfile(DEMO_SRC, dest / "vendor-demos.json")
    if not LESSON_SRC.is_file():
        raise FileNotFoundError(f"sample lesson source is missing: {LESSON_SRC}")
    shutil.copyfile(LESSON_SRC, dest / "lesson.json")
    if not DATA_SRC.is_file():
        raise FileNotFoundError(f"data hub source is missing: {DATA_SRC}")
    shutil.copyfile(DATA_SRC, dest / "data-hub.json")
    if not BRIEFS_SRC.is_file():
        raise FileNotFoundError(f"unit briefs source is missing: {BRIEFS_SRC}")
    shutil.copyfile(BRIEFS_SRC, dest / "unit-briefs.json")


def build(out: Path = OUT, facts: bool = True, identity: dict | None = None, rounds: int | None = None, model: bool = False,
          model_version: str = "0.7.0") -> Path:
    """Write the pack to `out`. facts=False writes the renamed Riverside skeleton only
    (names and wording, no Quellis numbers); tests replay it against Riverside exactly."""
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "preferences").mkdir()
    files = sorted(p.relative_to(SRC) for p in SRC.rglob("*.yaml"))
    data = {str(f): walk(yaml.safe_load((SRC / f).read_text(encoding="utf-8"))) for f in files}

    # pack.yaml
    pack = data["pack.yaml"]
    pack.update(pack_key="quellis_energy", pack_version=PACK_VERSION, display_name="Quellis Energy Systems", vertical="battery_manufacturing")
    pack.update(identity or {})
    pack["company"] = COMPANY if facts else {**pack["company"], "narrative": COMPANY["narrative"]}
    st = pack["initial_state"]
    st["needs_attention"] = ["order-to-cash system near capacity", "warehouse system deployed with no implementation support"]
    st["review"]["warnings"] = ["capacity added to order to cash with no training", "two open signals received no action",
                                "customer insight carries strategy weight with no spend"]
    for u in st["unit_responses"]:
        u["responding"] = [x.replace("picking_20_minutes_slower", "receiving_20_minutes_slower").replace("spreadsheets_still_daily", "stock_sheets_still_daily") for x in u["responding"]]
        if facts:
            if u["unit"] == "inbound_logistics":  # the warehouse system now sits with Outbound logistics
                u["unit"] = "outbound_logistics"
                u["responding"] = [x.replace("receiving_", "picking_") for x in u["responding"]]
            u["people"] = {"outbound_logistics": 22, "operations": 90, "finance": 35}.get(u["unit"], u["people"])

    # capabilities: procure-to-pay sits in inbound logistics and needs supplier data
    for c in data["capabilities.yaml"] if facts else []:
        if c["key"] == "procure_to_pay":
            c["chain_position"] = "primary/inbound_logistics"
            c["required_entities"] = [e if e["entity"] != "customer" else {"entity": "supplier", "min_level_of_detail": "supplier_site"} for e in c["required_entities"]]
    if facts:
        data["entities.yaml"].append({"key": "supplier", "levels_of_detail": ["supplier", "supplier_site"], "sensitivity": "medium",
                                      "provenance": {"source": "AUTHORED", "note": "Quellis: supplier master data for procure to pay (design/13)"}})

    # catalog: people, wording, supplier data owners
    for item in data["catalog.yaml"]:
        if facts:
            item["people_affected"]["org_unit"], item["people_affected"]["count"] = UNIT_OF[item["key"]]
        if item["key"] == CATALOG["erp_suite"]:
            item["description"], item["vendor_examples"] = ERP_TEXT
        if facts and item["key"] in ("supplier_portal", "oracle_fusion"):
            item.setdefault("owns_entities", []).append({"entity": "supplier", "level_of_detail": "supplier_site"})

    # personas
    for p in data["personas.yaml"]:
        p["voice"], p["stance"], p["safe_fallback"] = PERSONA_TEXT[p["key"]]

    # labels: renamed Riverside labels, then Quellis wording
    labels = data["labels.yaml"]
    for section, rows in LABELS.items():
        labels.setdefault(section, {}).update(rows)
    labels["catalog"] = {k: v for k, v in labels["catalog"].items() if k in LABELS["catalog"]}

    # Quellis events from the order-to-cash walk (design/11-layered-flow/processes/o2c.json).
    # Costs and losses are authored in Riverside's ranges; Q5 calibrates them.
    if facts:
        note = "Quellis Q3: from the order-to-cash walk, step {}. TODO: calibrate -- cost, revenue_loss and scorecard deltas are authored."
        new_events = [
            ("dangerous_goods_hold", "otc_cap_01", "warning", ["cost_leadership", "differentiation", "customer_supplier_intimacy", "focus_strategy"],
             "tom_becker", 15000, {"customer": -5, "internal_process": -3}, 8000, ["compliance", "capacity_risk"], 7,
             "Temporary dangerous-goods paperwork cover prevents this round's shipping hold. TODO: calibrate M1/M4"),
            ("cash_in_suspense", "fin_close_01", "warning", ["cost_leadership", "customer_supplier_intimacy", "focus_strategy"],
             "grace_liu", 12767, {"financial": -4, "internal_process": -2}, 7000, ["strategic_priority"], 9,
             "A temporary reconciliation team prevents this round's suspense consequence. TODO: calibrate M1/M4"),
            ("two_quotes_one_order", "cust_data_01", "warning", ["differentiation", "customer_supplier_intimacy", "focus_strategy"],
             "ines_moreau", 8000, {"customer": -5, "financial": -2}, 9000, ["strategic_priority", "compliance"], 1,
             "A one-off quote clean-up prevents this round's pricing consequence. TODO: calibrate M1/M4"),
        ]
        body = {"dangerous_goods_hold": "event_dangerous_goods_hold", "cash_in_suspense": "event_cash_in_suspense", "two_quotes_one_order": "event_two_quotes"}
        for key, signal, severity, affinity, persona, loss, scorecard, cost, tags, step, explanation in new_events:
            data["events.yaml"].append({
                "key": key, "preconditions": [{"type": "signal_open", "signal": signal, "severity": severity}],
                "strategy_affinity": affinity, "from_persona": persona, "body_key": body[key],
                "outcomes": {"revenue_loss": loss, "scorecard": scorecard},
                "options": [{"key": "fund", "tags": tags, "cost": cost}, {"key": "defer", "tags": ["cost_containment"], "cost": 0},
                            {"key": "reject", "tags": ["not_aligned_with_strategy"], "cost": 0}],
                "provenance": {"source": "AUTHORED", "note": note.format(step)}})
            data["runtime.yaml"]["response_disposition"][key] = {"fund_effect": "prevent_current_round", "explanation": explanation}

    # runtime: event response wording
    rd = data["runtime.yaml"]["response_disposition"]
    rd[EVENTS["checkout_queues_lengthen"]]["explanation"] = "Temporary expediting of cells prevents this round's line-stoppage consequence. TODO: calibrate M1/M4"
    rd[EVENTS["warehouse_rollout_gap"]]["explanation"] = "Temporary support on the receiving dock prevents this round's rollout disruption. TODO: calibrate M1/M4"

    # runtime: org units. With facts, the units are the ones UNIT_OF uses (same starting
    # resistance as Riverside's, which authored one value for every unit).
    runtime_units = data["runtime.yaml"]["people"]["units"]
    if facts:
        template = next(iter(runtime_units.values()))
        wanted = sorted({unit for unit, _ in UNIT_OF.values()})
        data["runtime.yaml"]["people"]["units"] = runtime_units = {key: {**template} for key in wanted}
        registry = data["runtime.yaml"]
        for section in ("units", "provenance"):
            entries = registry[section]
            sample = next(v for k, v in entries.items() if k.startswith("/people/units/"))
            for k in [k for k in entries if k.startswith("/people/units/")]:
                del entries[k]
            for key in wanted:
                entries[f"/people/units/{key}/initial_resistance"] = sample
    for key, unit in runtime_units.items():
        unit["label"] = UNIT_LABELS.get(key, key.replace("_", " ").capitalize())

    if facts:
        pack["economics"] = ECONOMICS
        pack["scoring"] = SCORING
        _scale_money(data)
        _add_hr(data)
        _tidy_catalog(data)
    if rounds is not None:
        _extend_rounds(data, rounds)

    if facts and model and model_version in ("0.8.0", "0.9.0"):
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_transformation_content", Path(__file__).with_name("build_transformation_content.py"))
        transform_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(transform_module)
        inbox_roster = transform_module.INBOX_PERSONAS
        for persona in data["personas.yaml"]:
            meta = inbox_roster.get(persona["key"])
            if meta is None:
                raise SystemExit(f"0.8.0 persona metadata missing for {persona['key']}")
            persona["management_level"] = meta["management_level"]
            persona["unit"] = meta["unit"]
            persona["function"] = meta["function"]
            persona["communication_style"] = meta["communication_style"]
            persona["ground_facts"] = list(meta["ground_facts"])

    for f, d in data.items():
        target = out / f
        target.write_text("# GENERATED by backend/scripts/build_quellis_pack.py from riverside_grocery. Do not edit by hand.\n"
                          + yaml.safe_dump(d, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
    # Facts packs are the ones students play. The rename-only skeleton used to
    # replay Riverside's numbers does not need the teaching walks.
    if facts:
        _install_learning(out)
        if model:
            _install_transformation(out, version=model_version)
    # Headless-game decision fixture (Riverside's six-round decision plans under Quellis names).
    if out != OUT:
        return out
    fixtures = ROOT / "tests" / "fixtures"
    decisions = json.loads((fixtures / "simulation_v1_decisions.json").read_text(encoding="utf-8"))
    (fixtures / "quellis_v1_decisions.json").write_text(json.dumps(quellis_decisions(decisions), indent=1) + "\n", encoding="utf-8")
    (out / "PROVENANCE.md").write_text(
        "# Quellis Energy Systems pack provenance\n\nGenerated by `backend/scripts/build_quellis_pack.py` (design/13, Q1–Q2).\n"
        "Numbers are the Riverside pack's validated skeleton under Quellis names; `provenance.note` entries are Riverside's.\n"
        "Quellis facts overridden: company, people affected per application (design/10 §3.1 system users), products with\n"
        "catalogue IDs (design/11-layered-flow/catalogue.md), managers and wording. Calibration to Quellis is Q5.\n"
        "Process walks in learning/ are copied from design/11-layered-flow/processes (Q6, PORT-01): procure-to-pay, order-to-cash, plan-to-produce, and issue-to-resolve. Vendor demos, the sample lesson, and the data-hub explanations are copied from design/11-layered-flow (PORT-01). All of these stay outside the pack digest.\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    build()
    build(TWIN, identity=TWIN_IDENTITY)
    build(MODEL, identity=MODEL_IDENTITY, rounds=MODEL_ROUNDS, model=True, model_version="0.7.0")
    build(MODEL_080, identity=MODEL_IDENTITY_080, rounds=MODEL_ROUNDS, model=True, model_version="0.8.0")
    build(MODEL_090, identity=MODEL_IDENTITY_090, rounds=MODEL_ROUNDS, model=True, model_version="0.9.0")
    sys.path.insert(0, str(ROOT))
    from app.casepack.validate import validate_pack_dir
    for target in (OUT, TWIN, MODEL, MODEL_080, MODEL_090):
        report = validate_pack_dir(target)
        for finding in getattr(report, "findings", []):
            print(finding)
        print(target.name, "exit", report.exit_code)
