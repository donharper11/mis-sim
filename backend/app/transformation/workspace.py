"""Workspace product roles and committed supplier invoice register projection."""

from dataclasses import dataclass

from . import invoice_register as ap


@dataclass(frozen=True)
class Role:
    kind: str
    screen: str
    evidence: str


HOST = Role("Host", "ERP service status", "Bound custom ERP host and interruptions")
ERP = Role("Register", "Supplier invoices", "Open items, allocations and transfer controls")
CORE = {
    "onprem": HOST,
    "cloud": HOST,
    "kingdee": ERP,
    "custom_erp": ERP,
    "integration": Role("Connection", "Receipt delivery", "Route, failed copies and retries"),
    "ai_invoice": Role("Review", "Invoice decisions", "Actual agent decisions and exceptions"),
    "knowledge": Role("Reference", "Receiving and price guides", "Guide access and task minutes"),
    "collab": Role("Coordination", "Purchasing referrals", "Exception tasks and time saved"),
}

# Roles outside the focused v9 exercise. See portfolio.MODULES for enterprise access.
FUTURE = {
    "Hybrid hosting": ("hybrid_plat",),
    "Reporting data and refresh status": ("warehouse", "lake", "data_mart"),
    "Storage and processing status": ("nosql_store", "hadoop_platform"),
    "Master record conflicts": ("mdm",),
    "Production telemetry": ("edge_kit",),
    "Supplier confirmations": ("supplier_exchange", "extranet"),
    "Trading partner messages": ("edi",),
    "ERP module selection and register transfer": ("sap", "netsuite", "hybrid_erp"),
    "Production orders and batches": ("siemens_mes", "hybrid_mes"),
    "Materials and supply plans": ("scm_suite",),
    "Customer accounts and opportunities": ("salesforce", "hubspot"),
    "Employee records and staffing": ("workday",),
    "Management reports and analysis": ("bi_olap", "power_bi", "tableau", "executive_cockpit"),
    "Forecasts and actual demand": ("ml_forecast",),
    "Inspection decisions": ("ai_vision",),
    "Customer retention": ("ai_churn",),
    "Approvals and exceptions": ("process_automation_kit",),
    "Quality investigations": ("quality_control_tower",),
    "Plant scenarios": ("innovation_lab",),
    "Service requests": ("servitization_platform",),
    "Customer feedback": ("customer_value_platform",),
    "Planning scenarios": ("decision_modeler",),
    "Customer and order patterns": ("data_mining_workbench",),
}

INHERITED = {
    "erp": ERP,
    "server_room": Role("Host", "Sage service status", "Receipt interruptions"),
    "stock_database": Role("Source", "Inventory", "Stock and receipt evidence"),
    "spreadsheets": Role("Tool", "Worksheets", "Company tables and manual checks"),
    "email": Role("Tool", "Mail", "Company notices"),
    "server_os": Role("Dependency", "Server details", "Asset only"),
    "desktops": Role("Device", "Device details", "Asset only"),
    "phones": Role("Device", "Device details", "Asset only"),
    "plant_equipment": Role("Equipment", "Plant log", "No machine-level feed"),
    "firewall": Role("Dependency", "Network details", "Asset only"),
}

# Stable business meanings in invoice_register.encode/decode order.
AP_FIELDS = ("supplier", "invoice", "gross", "received")


def _register(product, phase, host=None, event_round=None):
    legacy = product == ap.LEGACY
    units = ("alias", "reference", "USD", "units") if legacy else (
        "code", "reference", "cents", "thousandths"
    )
    return {
        "product": product,
        "phase": phase,
        "host": host or ("server_room" if legacy else product),
        "event_round": event_round,
        "fields": [
            dict(key=key, field=name, format=unit)
            for key, name, unit in zip(AP_FIELDS, ap.FIELDS[product], units, strict=True)
        ],
    }


def manifest(firm, record=None):
    """Only persisted facts through the register close. Never use drafts or next-round readiness."""
    book = firm.register
    migration = book["migration"]
    delivery = book["delivery"]
    report = (record or {}).get("payables") or {}
    evidence = report.get("delivery") if report.get("period") == book["period"] else None
    active = _register(book["owner"], "active", delivery["host"])
    secondary = None
    if shadow := migration["shadow"]:
        secondary = _register(shadow["target"], "parallel", shadow["host"], shadow["period"])
    elif reserve := migration["reserve"]:
        secondary = _register(reserve["owner"], "standby", reserve["host"], reserve["period"])
    return {
        "version": 1,
        "through_round": book["period"],
        **({"processes": {
            **record["processes"],
            "measures": {k: record["kpis"][k] for k in ("churn", "nps", "yield", "on_time", "cost_kwh")},
        }} if evidence and "processes" in record else {}),
        "supplier_invoices": {
            "active": active,
            "secondary": secondary,
            "retired": list(migration["retired"]),
            "receipt_route": evidence["route"] if evidence else None,
            "last_complete": delivery["last_complete"],
            "last_feed": delivery["last_feed"],
            "receipt_copies_pending": len(delivery["pending"]),
            "unverified": len(book["unverified"]),
        },
    }
