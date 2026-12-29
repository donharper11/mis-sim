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
    for key, product in PRODUCTS.items():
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


def product_details(content: dict[str, Any], key: str) -> dict[str, Any]:
    """Derive relationships from the same rules used for the purchase checks."""
    row = content["options"][key]
    if key not in PRODUCTS or row.get("name") != PRODUCTS[key].name or "competition" not in content:
        return {}
    rules = content["competition"]["options"]
    modules = content["lab"]["modules"].values()
    return {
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
