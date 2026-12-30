"""Enterprise family policy. Classify by the workload, never its add-ons."""

from . import portfolio

FAMILY = {
    **dict.fromkeys(portfolio.HOSTS, "Hosting"),
    **dict.fromkeys(portfolio.ERP, "ERP"),
    **dict.fromkeys(
        (*portfolio.DATABASES, "warehouse", "lake", "nosql_store", "mdm"),
        "Data infrastructure",
    ),
    "integration": "Integration",
    "salesforce": "CRM",
    "hubspot": "CRM",
    "siemens_mes": "Manufacturing",
    "edge_kit": "Manufacturing",
    "scm_suite": "Supply chain",
    "supplier_exchange": "Supply chain",
    "workday": "Human resources",
    **dict.fromkeys(
        ("power_bi", "tableau", "bi_olap", "decision_modeler", "ml_forecast"),
        "Analytics",
    ),
    "ai_vision": "Quality",
    "ai_invoice": "Automation",
    "process_automation_kit": "Automation",
    "knowledge": "Knowledge and collaboration",
    "collab": "Knowledge and collaboration",
}

SHARED = {"Hosting", "ERP", "Integration", "Data infrastructure"}
PRIMARY = {
    "cost_leadership": {"Manufacturing", "Supply chain", "Automation"},
    "customer_supplier_intimacy": {
        "CRM",
        "Supply chain",
        "Analytics",
        "Knowledge and collaboration",
    },
    "differentiation": {"CRM", "Quality", "Analytics", "Knowledge and collaboration"},
    "focus_strategy": {"CRM", "Supply chain", "Analytics"},
}
# Only the two specialist conflicts tested in W14L incur an explicit reduction.
MISMATCH = {"cost_leadership": {"CRM"}, "customer_supplier_intimacy": {"Manufacturing"}}


def role(strategy, product):
    family = FAMILY[product]
    if family in SHARED:
        return "Shared"
    if family in PRIMARY[strategy]:
        return "Primary"
    if family in MISMATCH.get(strategy, ()):
        return "Mismatch"
    return "Supporting"


def multiplier(priority, objective_mult, disruption):
    """Return the ordinary offer multiplier and eligibility for strategic use."""
    if priority in ("Shared", "Supporting"):
        return 1.0, 0.5
    fit = float(priority == "Primary")
    if disruption:
        return 1.0, fit
    if priority == "Mismatch":
        return 0.50 * objective_mult, fit
    return min(1.25, 1.20 * objective_mult), fit
