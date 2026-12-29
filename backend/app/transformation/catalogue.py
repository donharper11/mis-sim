"""Student-facing Quellis catalogue. Keep registered packs and saved decision IDs intact."""

from typing import Any, NamedTuple


class Product(NamedTuple):
    name: str
    vendor: str
    category: str
    purpose: str


PRODUCTS = {
    "onprem": Product("Lenovo ThinkSystem", "Lenovo", "On-premises servers",
                      "Run applications on servers the company owns and maintains at its site."),
    "cloud": Product("Amazon EC2", "Amazon Web Services", "Public cloud · IaaS",
                     "Rent computing capacity for applications. The company does not own the physical servers."),
    "hybrid_plat": Product("Lenovo ThinkSystem + Amazon EC2", "Lenovo and Amazon Web Services", "Hybrid cloud",
                           "Run some workloads on company servers and rent cloud capacity for others."),
    "warehouse": Product("Alibaba Cloud MaxCompute", "Alibaba Cloud", "Cloud data warehouse",
                         "Combine historical sales, production and finance data for reporting and analysis."),
    "lake": Product("Amazon S3", "Amazon Web Services", "Data lake storage",
                    "Store raw files, transaction records and sensor data for later analysis."),
    "nosql_store": Product("MongoDB", "MongoDB", "NoSQL database",
                           "Store records with different fields, including product documents and sensor readings."),
    "hadoop_platform": Product("Apache Hadoop", "Apache Software Foundation", "Big data processing",
                               "Process large collections of records across multiple computers."),
    "integration": Product("MuleSoft Anypoint Platform", "MuleSoft", "Systems integration",
                           "Connect applications so departments can exchange data without re-entering it."),
    "mdm": Product("Informatica MDM", "Informatica", "Master data management",
                   "Maintain consistent customer, supplier and product records across systems."),
    "collab": Product("Microsoft 365", "Microsoft", "Collaboration and email · SaaS",
                      "Provide staff with email, meetings and shared documents."),
    "knowledge": Product("Confluence", "Atlassian", "Knowledge management",
                         "Publish procedures, project decisions and lessons learned for staff to find and reuse."),
    "edge_kit": Product("Siemens Industrial Edge", "Siemens", "Edge computing and IoT",
                        "Collect and process sensor readings near the production line so staff can detect problems locally."),
    "supplier_exchange": Product("SAP Business Network", "SAP", "Supplier collaboration",
                                 "Exchange orders, confirmations and shipment information with suppliers."),
}

# Sourcing remains a case decision. Hybrid projects combine a package with local development.
APPLICATIONS = {
    "sap": Product("SAP S/4HANA Cloud", "SAP", "Enterprise resource planning (ERP)",
                   "Connect purchasing, inventory, production planning and accounting in one system."),
    "netsuite": Product("Oracle NetSuite", "Oracle", "Enterprise resource planning (ERP)",
                        "Track orders, stock, supplier invoices and financial results in a shared cloud system."),
    "kingdee": Product("Kingdee Cloud Galaxy", "Kingdee", "Enterprise resource planning (ERP)",
                       "Use sales orders and inventory records to plan materials, match invoices and prepare accounts."),
    "custom_erp": Product("Custom ERP", "In-house development", "Enterprise resource planning (ERP)",
                          "Build finance, purchasing and production planning around the firm's own procedures. The company maintains the software."),
    "hybrid_erp": Product("Oracle Fusion Cloud ERP", "Oracle", "Enterprise resource planning (ERP)",
                          "Combine Oracle's finance and purchasing software with custom planning and inventory workflows."),
    "siemens_mes": Product("Siemens Opcenter", "Siemens", "Manufacturing execution (MES)",
                           "Schedule production work, trace batches and monitor quality on the factory floor."),
    "hybrid_mes": Product("Customized MES", "Joint development", "Manufacturing execution (MES)",
                          "Adapt an existing manufacturing system to the plant's production lines and quality checks."),
    "scm_suite": Product("Oracle Fusion Cloud SCM", "Oracle", "Supply chain management (SCM)",
                         "Coordinate demand forecasts, supplier orders and transport plans to reduce shortages and late deliveries."),
    "extranet": Product("Supplier portal", "In-house development", "Supplier collaboration",
                        "Give suppliers access to orders and delivery schedules so they can confirm quantities and dates."),
    "edi": Product("OpenText Trading Grid", "OpenText", "Electronic data interchange (EDI)",
                   "Exchange orders and invoices directly with customers' and suppliers' systems to reduce manual entry."),
    "salesforce": Product("Salesforce Sales Cloud", "Salesforce", "Customer relationship management (CRM)",
                          "Track customer accounts, sales opportunities and follow-up work across the sales team."),
    "hubspot": Product("HubSpot CRM", "HubSpot", "Customer relationship management (CRM)",
                       "Keep customer contacts, sales conversations and service requests in a shared record."),
    "workday": Product("Workday HCM", "Workday", "Human resources (HR)",
                       "Manage employee records, recruitment and staff learning in one place."),
    "bi_olap": Product("FineBI", "FanRuan", "Business intelligence and OLAP",
                       "Compare results by product, region and period, then investigate what caused a change."),
    "ml_forecast": Product("Alibaba Cloud PAI", "Alibaba Cloud", "Demand forecasting",
                           "Use past orders to predict demand and plan production and material purchases."),
    "ai_vision": Product("IBM Maximo Visual Inspection", "IBM", "Visual quality inspection",
                         "Analyze production images to identify possible defects for quality staff to review."),
    "ai_invoice": Product("Basware AP Automation", "Basware", "Invoice matching",
                          "Check supplier invoices against purchase orders and receipts before authorizing payment."),
    "ai_churn": Product("Customer churn model", "In-house development", "Customer retention",
                        "Identify customers at risk of leaving so account managers can prioritize follow-up."),
    "data_mart": Product("Amazon Redshift", "Amazon Web Services", "Departmental data mart",
                         "Give a department a consistent set of data for its own reports and analysis."),
    "process_automation_kit": Product("Microsoft Power Automate", "Microsoft", "Workflow automation",
                                      "Route approvals and quality exceptions to the right people and track completion."),
    "quality_control_tower": Product("ETQ Reliance", "Hexagon", "Quality management",
                                     "Track defects, investigate recurring problems and assign corrective actions."),
    "innovation_lab": Product("Tecnomatix Plant Simulation", "Siemens", "Digital twin",
                              "Test proposed production changes on a virtual model of the plant before investing in equipment."),
    "servitization_platform": Product("Dynamics 365 Field Service", "Microsoft", "After-sales service",
                                      "Manage service requests and maintenance visits for products already sold."),
    "customer_value_platform": Product("Qualtrics XM Discover", "Qualtrics", "Customer experience",
                                       "Analyze feedback and service conversations to identify improvements customers value."),
    "decision_modeler": Product("SAP Analytics Cloud", "SAP", "Decision support (DSS)",
                                "Compare planning scenarios and assess how changes in demand affect business decisions."),
    "executive_cockpit": Product("Alibaba Cloud Quick BI", "Alibaba Cloud", "Executive reporting (ESS)",
                                 "Give senior managers a dashboard of performance against the company's objectives."),
    "data_mining_workbench": Product("IBM SPSS Modeler", "IBM", "Data mining",
                                      "Find patterns in customer and order data to improve demand estimates."),
    "power_bi": Product("Microsoft Power BI", "Microsoft", "Business intelligence (BI)",
                        "Combine data from different sources into interactive reports for managers."),
    "tableau": Product("Tableau", "Salesforce", "Business intelligence (BI)",
                       "Explore trends and outliers visually and share dashboards with business teams."),
}

CATALOGUE = {**PRODUCTS, **APPLICATIONS}

ASSETS = {
    "phones": ("Xiaomi Redmi phones", "Xiaomi"),
    "plant_equipment": ("Assembly line with two ESTUN robot cells", "ESTUN (robots)"),
    "firewall": ("Huawei HiSecEngine firewall", "Huawei"),
}

ADDONS = {
    "integration": "Data integration and MDM",
    "security": "Cybersecurity and monitoring",
    "mobile_portal": "Mobile and web access",
}


def student_catalogue(pack: Any) -> dict[str, Any]:
    """Copy only display branches for the current case, without changing the registered content."""
    source = pack.transformation
    meta = pack.casepack.metadata
    if (meta.pack_key, meta.pack_version) != ("quellis_transformation", "0.9.0"):
        return source

    options = dict(source["options"])
    competition = source["competition"]
    competing = dict(competition["options"])
    platforms = dict(source["display"]["platforms"])
    for key, product in CATALOGUE.items():
        options[key] = {**options[key], "name": product.name, "category": product.category,
                        "vendor": product.vendor, "what": product.purpose}
        competing[key] = {**competing[key], "name": product.name}
        if platform := options[key].get("platform"):
            platforms[platform] = product.name

    baseline = source["baseline"]
    assets = []
    for asset in baseline["assets"]:
        if asset["key"] in ASSETS:
            name, vendor = ASSETS[asset["key"]]
            asset = {**asset, "name": name, "vendor": vendor}
        assets.append(asset)

    fields = source["decision_fields"]
    addons = {key: {**row, "label": ADDONS.get(key, row["label"])} for key, row in fields["addons"].items()}
    modules = dict(source["lab"]["modules"])
    for key, detail in {
        "lb01_virtualization": "This project needs new company-owned servers. The existing Dell servers and cloud-only hosting do not qualify in this case.",
        "lb02_edge_box": "Line 2 needs local computing equipment to process sensor readings.",
    }.items():
        row = modules[key]
        modules[key] = {**row, "requires": {**row["requires"], "description": detail}}
    modules["lb02_edge_box"].update(name="Edge computing on Line 2",
                                    tagline="Process sensor readings on Line 2 to detect failures even during a network outage.")
    fields_edge = modules["lb02_edge_box"]["fields"]
    processing = fields_edge["processing"]
    modules["lb02_edge_box"]["fields"] = {
        **fields_edge,
        "processing": {**processing, "options": [
            {**choice, "label": "On the production line (works offline)"} if choice["key"] == "edge" else choice
            for choice in processing["options"]
        ]},
    }
    vision = modules["lb03_edge_vision"]
    modules["lb03_edge_vision"] = {**vision, "tagline": "Detect defective cells on Line 2 and weigh quality gains against scrap costs.",
                                   "requires": {**vision["requires"],
                                   "description": "Deploy Edge computing on Line 2 (LB-02) first."}}
    return {
        **source, "options": options,
        "competition": {**competition, "options": competing},
        "display": {**source["display"], "platforms": platforms},
        "baseline": {**baseline, "assets": assets},
        "decision_fields": {**fields, "addons": addons},
        "lab": {**source["lab"], "modules": modules},
    }


def product_details(content: dict[str, Any], key: str, team: Any, round_number: int) -> dict[str, Any]:
    """Derive relationships from the same rules used for the purchase checks."""
    row = content["options"][key]
    if key not in CATALOGUE or not row.get("vendor") or not row.get("what") or "competition" not in content:
        return {}
    rules = content["competition"]["options"]
    modules = content["lab"]["modules"].values()
    requirements = []
    if key in APPLICATIONS:
        # Match unlock_ok exactly, including items going live this round.
        rule = content["unlocks"].get(key, {})
        for group in rule.get("requires", []):
            requirements.append({
                "type": "system", "met": any(team.golive.get(k, 99) <= round_number for k in group),
                "alternatives": [{"key": k, "name": content["options"][k]["name"],
                                  "area": content["options"][k]["asset_class"],
                                  "round": team.golive.get(k)} for k in group],
            })
        for entity, ceiling in rule.get("max_error", {}).items():
            # Only expose the threshold. Actual error rates still require an audit.
            requirements.append({"type": "data", "entity": entity,
                                 "name": content["display"]["entities"][entity]["name"],
                                 "limit": f"{ceiling:.0%}"})
    return {
        "requirements": requirements,
        "vendor": row["vendor"],
        "what": row["what"],
        "platform": row.get("platform"),
        "requires_live": [[content["options"][k]["name"] for k in group]
                          for group in rules[key].get("requires_live", [])],
        "related_products": [item["name"] for item in rules.values()
                             if any(key in group for group in item.get("requires_live", []))],
        "related_labs": [f"{m['name']} ({m['code']})" for m in modules
                         if key in m.get("requires", {}).get("options", [])],
    }
