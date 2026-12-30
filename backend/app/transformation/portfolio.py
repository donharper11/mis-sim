"""Enterprise catalogue overlay for new Quellis operating companies."""

from dataclasses import dataclass

from . import catalogue, operations as ops

SETTING = "enterprise_catalogue"
ERP = (*ops.ERP, "sap", "netsuite")
HOSTS = (*ops.HOSTS, "hybrid_plat")
DATABASES = {
    # Simulated one-time cost, quarterly cost (millions), implementation quarters, storage capability
    "sql_server": ("Microsoft SQL Server", "Microsoft", 0.19, 0.024, 1, 0.80),
    "oracle_db": ("Oracle Database", "Oracle", 0.29, 0.038, 2, 0.92),
    "mysql": ("MySQL", "Oracle", 0.11, 0.015, 1, 0.69),
}


@dataclass(frozen=True)
class Module:
    area: str
    tables: tuple[str, ...]
    measure: str


def module(area, tables, measure):
    return Module(area, tuple(tables.split()), measure)


ACCOUNTS = module("Accounting", "invoices payments round_results", "payables")
HOST = module("Hosting", "round_results receipt_history facilities", "interruptions")
CRM = module(
    "Customer accounts",
    "customer_orders sales_invoices collections sales_results",
    "customers",
)
BI = module(
    "Business intelligence",
    "sales_results income_statement stock work_summary ap_controls",
    "sales",
)
DB = module(
    "Relational database",
    "customer_orders sales_invoices collections invoices payments",
    "links",
)
MODULES = {
    **dict.fromkeys(ERP, ACCOUNTS),
    **dict.fromkeys(HOSTS, HOST),
    **dict.fromkeys(DATABASES, DB),
    "salesforce": CRM,
    "hubspot": CRM,
    "scm_suite": module(
        "Supply chain", "stock invoices receipt_history customer_orders", "shortage"
    ),
    "siemens_mes": module("Production", "stock facilities overhead", "production"),
    "workday": module(
        "Human resources", "staffing employees staff_events payroll", "staff"
    ),
    **dict.fromkeys(("power_bi", "tableau", "bi_olap"), BI),
    "ml_forecast": module(
        "Demand planning", "customer_orders sales_results stock", "demand"
    ),
    "decision_modeler": module(
        "Planning",
        "sales_results customer_orders stock cash_flow income_statement",
        "demand",
    ),
    "ai_vision": module("Quality", "stock customer_orders sales_results", "returns"),
    "ai_invoice": module(
        "Invoice automation", "invoices ap_controls work_tasks", "agent"
    ),
    "process_automation_kit": module(
        "Workflow", "work_tasks productivity work_summary", "tasks"
    ),
    "supplier_exchange": module(
        "Suppliers", "invoices receipt_history payments", "suppliers"
    ),
    "integration": module(
        "Data exchange", "receipt_history round_results sales_results", "interruptions"
    ),
    "warehouse": module(
        "Data warehouse", "sales_results stock round_results work_summary", "periods"
    ),
    "lake": module("Data lake", "events receipt_history work_tasks", "events"),
    "nosql_store": module(
        "Document database", "events invoices receipt_history", "events"
    ),
    "mdm": module("Master data", "invoices customer_orders payments", "suppliers"),
    "knowledge": module(
        "Knowledge management", "work_tasks work_summary productivity", "minutes"
    ),
    "collab": module(
        "Collaboration", "work_tasks productivity work_summary", "minutes"
    ),
    "edge_kit": module("Plant monitoring", "facilities stock overhead", "production"),
}


def supported(content):
    keys = MODULES.keys() - DATABASES.keys()
    return (
        ops.supports_people(content)
        and keys <= content["options"].keys()
        and keys <= content["competition"]["options"].keys()
    )


def extend(content):
    options = dict(content["options"])
    block = content["competition"]
    rules = dict(block["options"])
    for key, (name, vendor, cost, upkeep, lead, strength) in DATABASES.items():
        attrs = dict(
            name=name,
            category="Relational database",
            capex=cost,
            opex=upkeep,
            lead=lead,
            caps={"data_store": strength},
        )
        options[key] = dict(
            options["nosql_store"],
            **attrs,
            vendor=vendor,
            what="Link orders, invoices and payments by their business identifiers.",
        )
        rules[key] = dict(
            rules["nosql_store"], **attrs, key=key, requires_live=[list(HOSTS)]
        )
    return dict(content, options=options, competition=dict(block, options=rules))


def products():
    result = dict(ops.PEOPLE_PRODUCTS)
    records = {
        "scm_suite": ("supplier", "item", "order_line", "receipt", "invoice"),
        "supplier_exchange": ("supplier", "invoice", "receipt", "payment"),
        "mdm": ("supplier", "item", "invoice", "payment"),
        "nosql_store": ("invoice", "receipt"),
        "lake": ("receipt", "invoice"),
        "process_automation_kit": ("invoice",),
    }
    for key in MODULES:
        if key not in result:
            purpose = (
                catalogue.CATALOGUE[key].purpose
                if key in catalogue.CATALOGUE
                else "Link orders, invoices and payments by their business identifiers."
            )
            result[key] = ops.Product(purpose, records=records.get(key, ()))
    for key in ERP:
        result[key] = ops.Product(
            catalogue.CATALOGUE[key].purpose,
            ("automation",),
            HOSTS if key == "custom_erp" else (),
            ops.DOCUMENTS,
        )
    for key in ("integration", "ai_invoice"):
        old = result[key]
        result[key] = ops.Product(old.role, old.addons, ERP, old.records)
    result["hybrid_plat"] = ops.Product(result["hybrid_plat"].role, ("security",))
    for key in DATABASES:
        result[key] = ops.Product(
            result[key].role, requires=HOSTS, records=ops.DOCUMENTS
        )
    return result


PRODUCTS = products()


def project(record, firm, block):
    """Only a committed close can supply applications and evidence. Exclude planned purchases."""
    if not record or record["round"] != firm.register["period"]:
        return []
    from . import implementation

    result = []
    for key, meta in record["option_meta"].items():
        if not implementation.visible(record, key):
            continue
        state = record.get(implementation.STATE, {})
        deployed = state.get("services", {}).get(key)
        if key not in ERP:
            deployed = min(
                (
                    b["since"]
                    for b in state.get("books", {}).values()
                    if b["owner"] == key
                ),
                default=deployed,
            )
        spec = MODULES[key]
        offer = meta["offer"]
        effective = {
            cap: record["capabilities"][cap]
            for cap in offer
            if record["cap_sources"].get(cap) == key and cap in record["capabilities"]
        }
        result.append(
            dict(
                key=key,
                name=block["options"][key]["name"],
                area=spec.area,
                tables=list(spec.tables),
                measure=spec.measure,
                effective=effective,
                go_live=firm.options[key].go_live,
                deployed=deployed,
                plan=(
                    dict(
                        prior_milli=round(record["ops"]["forecast"] * 1000),
                        **record["outlook"],
                    )
                    if spec.measure in ("demand", "sales", "shortage")
                    and not (
                        key in implementation.REPORTING
                        and (
                            state.get("route") == "delayed"
                            or state.get("database_refresh", {}).get(
                                key, record["round"]
                            )
                            < record["round"]
                        )
                    )
                    else None
                ),
                kind="register"
                if key in ERP
                else "infrastructure"
                if key in catalogue.PRODUCTS or key in DATABASES
                else "application",
            )
        )
    return result
