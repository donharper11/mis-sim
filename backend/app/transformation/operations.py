"""Opt-in invoice catalogue. Overlay a pack without mutating cached or frozen content."""

from __future__ import annotations

from dataclasses import dataclass

from app.transformation.model import DecisionError
from . import market_evidence

OLD_PROFILE = "invoice_operations_v1"
CREDIT_PROFILE = "invoice_operations_v2"
PROFILE = "invoice_operations_v3"
WORKFORCE_PROFILE = "invoice_operations_v4"
STOCK_PROFILE = "invoice_operations_v5"
SALES_PROFILE = "invoice_operations_v6"
PEOPLE_PROFILE = "invoice_operations_v7"
MEASURED_PROFILE = "invoice_operations_v8"
CONTROL_PROFILE = "invoice_operations_v9"
MEASURED_PROFILES = (MEASURED_PROFILE, CONTROL_PROFILE)
PEOPLE_PROFILES = (PEOPLE_PROFILE, *MEASURED_PROFILES)
SALES_PROFILES = (SALES_PROFILE, *PEOPLE_PROFILES)
STOCK_PROFILES = (STOCK_PROFILE, *SALES_PROFILES)
WORKFORCE_PROFILES = (WORKFORCE_PROFILE, *STOCK_PROFILES)
DELIVERY_PROFILES = (PROFILE, *WORKFORCE_PROFILES)
CREDIT_PROFILES = (CREDIT_PROFILE, *DELIVERY_PROFILES)
PROFILES = (OLD_PROFILE, *CREDIT_PROFILES)
SETTING = "operations_profile"
SHADOW = "outcome_scorecard_v1"
COMMERCIAL = "commercial_execution_v1"
PLANNING = "joint_planning_v1"
CONTINUITY = "connector_recovery_v1"
COMMITMENTS = "segment_commitments_v1"
SPECIALISTS = "specialist_workflows_v1"
CUSTOMERS = "customer_agreements_v1"
PROCESSES = "operating_processes_v1"
FAMILY_PRIORITIES = "family_priorities_v1"
STRATEGIC_ALIGNMENT = "strategic_alignment_v1"
OPERATING_RETURNS = "operating_returns_v1"
ERP_SHARING = "erp_sharing_v1"
WORKLOAD_HOSTS = "workload_hosts_v1"
TRAINED_USE = "trained_use_v1"
ERP = ("kingdee", "custom_erp")
HOSTS = ("onprem", "cloud")


@dataclass(frozen=True)
class Product:
    role: str
    addons: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    records: tuple[str, ...] = ()


DOCUMENTS = ("supplier", "item", "order_line", "receipt", "invoice", "payment")
PRODUCTS = {
    "cloud": Product("Cloud hosting for a custom ERP", ("security",)),
    "onprem": Product("Company servers for a custom ERP", ("security",)),
    "kingdee": Product(
        "Managed ERP with hosting included", ("automation",), (), DOCUMENTS
    ),
    "custom_erp": Product(
        "ERP on a company server or cloud host", ("automation",), HOSTS, DOCUMENTS
    ),
    "integration": Product(
        "Exchange records with a live ERP", ("integration",), ERP, DOCUMENTS[:-1]
    ),
    "ai_invoice": Product(
        "Review invoices from a live ERP",
        (),
        ERP,
        ("supplier", "order_line", "receipt", "invoice", "decision"),
    ),
}
PEOPLE_PRODUCTS = {
    **PRODUCTS,
    "knowledge": Product(
        "Look up supplier prices and receiving procedures in shared guides.",
        records=("order_line", "receipt", "invoice"),
    ),
    "collab": Product(
        "Refer price and receipt exceptions to Purchasing and the warehouse.",
        records=("receipt", "invoice"),
    ),
}


def catalogue_for(block):
    if block.get("enterprise_catalogue"):
        from .portfolio import PRODUCTS as expanded
        return expanded
    return products(block[SETTING])


def products(profile):
    return PEOPLE_PRODUCTS if profile in PEOPLE_PROFILES else PRODUCTS


def supports_people(content):
    return supports(content) and all(
        key in content["options"]
        and cap in content["competition"]["options"].get(key, {}).get("caps", {})
        for key, cap in (
            ("collab", "enterprise_collaboration"),
            ("knowledge", "knowledge_mgmt"),
        )
    )


INHERITED = {
    "spreadsheets": Product(
        "Manual invoice checks",
        records=("supplier", "order_line", "receipt", "invoice"),
    ),
    "erp": Product(
        "Accounting and purchasing",
        records=("supplier", "order_line", "invoice", "payment"),
    ),
    "stock_database": Product("Stock records", records=("item", "receipt")),
    "server_room": Product("Inherited server hosting"),
    "server_os": Product("Server operating system"),
}
# Only improve the selected product's existing job. Generic bundles also contain
# unrelated bonuses such as production execution and visual inspection.
BOOSTS = {
    "security": ("it_monitoring", "platform_redundancy"),
    "automation": ("ap_three_way_match",),
    "integration": ("data_integration",),
}
AP_ROLES = {
    "ap_three_way_match": ERP,
    "ai_invoice_matching": ("ai_invoice",),
    "data_integration": ("integration",),
    "supplier_collaboration": (),
}
DESCRIPTIONS = {
    "security": "Improve monitoring and redundancy on this host.",
    "automation": "Improve three-way invoice matching in this ERP.",
    "integration": "Improve the exchange of receiving and purchasing data.",
}


def supports(content):
    if not isinstance(content, dict):
        return False
    block = content.get("competition") or {}
    assets = {a["key"] for a in content.get("baseline", {}).get("assets", [])}
    return (
        isinstance(content.get("lab", {}).get("modules"), dict)
        and INHERITED.keys() <= assets
        and PRODUCTS.keys() <= content.get("options", {}).keys()
        and PRODUCTS.keys() <= block.get("options", {}).keys()
        and BOOSTS.keys() <= content.get("decision_fields", {}).get("addons", {}).keys()
        and all(
            set(caps) <= block.get("addons", {}).get(k, {}).get("caps", {}).keys()
            for k, caps in BOOSTS.items()
        )
        and all(
            cap in block["options"][k]["caps"]
            for cap, keys in AP_ROLES.items()
            for k in keys
        )
    )


LIMITED_SUPPORT = "limited_it_support"
ROLLOUT_HOURS = 60


def for_instance(content, instance):
    settings = (instance.settings or {}) if instance else {}
    return configure(content, settings.get(SETTING), limited=settings.get(LIMITED_SUPPORT, False),
                     enterprise=settings.get("enterprise_catalogue", False),
                     implementation=settings.get("module_implementation", 0),
                     trained_use=settings.get(TRAINED_USE, False), workload_hosts=settings.get(WORKLOAD_HOSTS, False),
                     market_rules=settings.get(market_evidence.SETTING, False),
                     shadow=settings.get(SHADOW, False),
                     commercial=settings.get(COMMERCIAL, False),
                     planning=settings.get(PLANNING, False),
                     continuity=settings.get(CONTINUITY, False),
                     commitments=settings.get(COMMITMENTS, False),
                     specialists=settings.get(SPECIALISTS, False),
                     customers=settings.get(CUSTOMERS, False),
                     processes=settings.get(PROCESSES, False),
                     family_priorities=settings.get(FAMILY_PRIORITIES, False),
                     strategic_alignment=settings.get(STRATEGIC_ALIGNMENT, False),
                     operating_returns=settings.get(OPERATING_RETURNS, False),
                     erp_sharing=settings.get(ERP_SHARING, False))


def configure(content, profile, *, limited=False, enterprise=False, implementation=0, trained_use=False, workload_hosts=False, market_rules=False, erp_sharing=False, operating_returns=False, strategic_alignment=False, family_priorities=False, processes=False, customers=False, specialists=False, commitments=False, continuity=False, planning=False, commercial=False, shadow=False):
    if type(shadow) is not bool or (shadow and not commercial):
        raise DecisionError("Outcome scorecard requires commercial execution.")
    if type(commercial) is not bool or (commercial and not planning):
        raise DecisionError("Commercial execution requires joint planning.")
    if type(planning) is not bool or (planning and not continuity):
        raise DecisionError("Joint planning requires connector recovery.")
    if type(continuity) is not bool or (continuity and not commitments):
        raise DecisionError("Connector recovery requires segment commitments.")
    if type(commitments) is not bool or (commitments and not specialists):
        raise DecisionError("Segment commitments require specialist workflows.")
    if type(specialists) is not bool or (specialists and not customers):
        raise DecisionError("Specialist workflows require customer agreements.")
    if type(customers) is not bool or (customers and not processes):
        raise DecisionError("Customer agreements require operating processes.")
    if type(processes) is not bool or (processes and not family_priorities):
        raise DecisionError("Operating processes require family priorities.")
    if type(family_priorities) is not bool or (family_priorities and not strategic_alignment):
        raise DecisionError("Family priorities require strategic alignment.")
    if type(strategic_alignment) is not bool or (strategic_alignment and not operating_returns):
        raise DecisionError("Strategic alignment requires operating returns.")
    if type(operating_returns) is not bool or (operating_returns and not erp_sharing):
        raise DecisionError("Operating returns require enterprise ERP sharing.")
    if type(erp_sharing) is not bool or (erp_sharing and not market_rules):
        raise DecisionError("ERP sharing requires enterprise market rules.")
    if type(market_rules) is not bool or (market_rules and not workload_hosts):
        raise DecisionError("Market evidence requires enterprise workload hosting.")
    if type(workload_hosts) is not bool or (workload_hosts and implementation != 4):
        raise DecisionError("Workload hosting requires enterprise implementation v4.")
    if type(trained_use) is not bool or (trained_use and implementation != 4):
        raise DecisionError("Trained use requires enterprise implementation v4.")
    if implementation and (type(implementation) is not int or implementation not in (1, 2, 3, 4) or not enterprise):
        raise DecisionError("Invalid module implementation version.")
    if enterprise:
        from . import portfolio
        if profile != CONTROL_PROFILE or not portfolio.supported(content):
            raise DecisionError("The enterprise catalogue requires a compatible operating company.")
        content = portfolio.extend(content)
    if limited and profile != CONTROL_PROFILE:
        raise DecisionError("Limited IT support requires invoice controls v9.")
    if profile is None:
        return content
    if profile not in PROFILES or not supports(content):
        raise DecisionError("This case cannot run the selected invoice exercise.")
    block = content["competition"]
    fields = content["decision_fields"]
    unlocks, options, rules, addons, definitions = {}, {}, {}, {}, {}
    if profile in PEOPLE_PROFILES and not supports_people(content):
        raise DecisionError("This case cannot run the productivity exercise.")
    if profile in MEASURED_PROFILES:
        from .measured import scoring_pack
        block = scoring_pack(block)
        if profile == CONTROL_PROFILE:
            if limited:
                constants = block["constants"]
                support = dict(constants["support"], base_hours=ROLLOUT_HOURS)
                block = dict(block, constants=dict(constants, support=support))
            name = "Invoice processing and controls"
            block["kpis"]["ap_match"] = dict(block["kpis"]["ap_match"], low=0., high=1., name=name)
            # The strategy brief, map and history use the original case display keys.
            key = "K15_ap_match"
            measures = dict(content["display"]["measures"])
            measures[key] = dict(measures[key], name=name)
            kpis = dict(content["scoring"]["kpis"])
            kpis[key] = dict(kpis[key], start=0.5, best=1.0, scale="fraction")
            content = dict(
                content,
                display=dict(content["display"], measures=measures),
                scoring=dict(content["scoring"], kpis=kpis),
            )
    if enterprise:
        block = dict(block, enterprise_catalogue=True)
        if implementation:
            block["module_implementation"] = implementation
    if workload_hosts:
        block = dict(block, **{WORKLOAD_HOSTS: True})
    if shadow:
        block = dict(block, **{SHADOW: True})
    if commercial:
        block = dict(block, **{COMMERCIAL: True})
    if planning:
        block = dict(block, **{PLANNING: True})
    if continuity:
        block = dict(block, **{CONTINUITY: True})
    if commitments:
        block = dict(block, **{COMMITMENTS: True})
    if specialists:
        block = dict(block, **{SPECIALISTS: True})
    if customers:
        block = dict(block, **{CUSTOMERS: True})
    if processes:
        block = dict(block, **{PROCESSES: True})
    if family_priorities:
        block = dict(block, **{FAMILY_PRIORITIES: True})
    if strategic_alignment:
        block = dict(block, **{STRATEGIC_ALIGNMENT: True})
    if operating_returns:
        block = dict(block, **{OPERATING_RETURNS: True})
    if erp_sharing:
        block = dict(block, **{ERP_SHARING: True})
    if market_rules:
        block = dict(block, **{market_evidence.SETTING: True})
    if trained_use:
        from .trained_use import NAME
        specs = dict(block["kpis"])
        specs["trained"] = dict(specs["trained"], name=NAME)
        block = dict(block, kpis=specs, **{TRAINED_USE: True})
        measures = dict(content["display"]["measures"])
        measures["K19_trained"] = dict(measures["K19_trained"], name=NAME)
        content = dict(content, display=dict(content["display"], measures=measures))
    catalogue = portfolio.PRODUCTS if enterprise else products(profile)
    for key, product in catalogue.items():
        options[key] = dict(content["options"][key], what=product.role)
        groups = [list(product.requires)] if product.requires else []
        if enterprise and not groups:
            groups = [[k for k in group if k in catalogue] for group in block["options"][key].get("requires_live", [])]
            if any(not group for group in groups):
                raise DecisionError("Missing prerequisite for " + key)
        rules[key] = dict(block["options"][key], requires_live=groups)
        if groups or rules[key].get("max_error"):
            names = " and ".join(" or ".join(content["options"][k]["name"] for k in group)
                                 for group in groups)
            unlocks[key] = dict(
                requires=groups,
                max_error=rules[key].get("max_error", {}),
                why=f"Requires {names} live." if names else "Check data quality.",
            )
    for key, allowed in BOOSTS.items():
        raw = block["addons"][key]
        caps = {k: raw["caps"][k] for k in allowed}
        addons[key] = dict(raw, caps=caps)
        row = fields["addons"][key]
        definitions[key] = dict(
            row,
            caps=caps,
            label={
                "integration": "Data exchange",
                "security": "Monitoring and redundancy",
                "automation": "Invoice matching",
            }[key],
            description=DESCRIPTIONS[key],
            levels=[
                dict(band, description=DESCRIPTIONS[key]) for band in row["levels"]
            ],
        )
    modules = {}
    for key, row in content["lab"]["modules"].items():
        requires = row.get("requires", {})
        deps = requires.get("options", [])
        selected = [k for k in deps if k in catalogue]
        if deps and not selected:
            continue
        if deps:
            row = dict(row, requires=dict(requires, options=selected))
        modules[key] = row
    while True:
        invalid = [
            k
            for k, row in modules.items()
            if set(row.get("requires", {}).get("deployed", [])) - modules.keys()
        ]
        if not invalid:
            break
        for key in invalid:
            del modules[key]
    return dict(
        content,
        options=options,
        unlocks=unlocks,
        lab=dict(content["lab"], modules=modules),
        decision_fields=dict(fields, addons=definitions),
        competition=dict(
            block, options=rules, addons=addons, operations_profile=profile
        ),
    )


def check_purchase(block, key, addons):
    if block.get(SETTING) is None:
        return
    catalogue = catalogue_for(block)
    if block.get("enterprise_catalogue") and key not in catalogue:
        raise DecisionError("Choose a system from the enterprise catalogue.")
    if block[SETTING] in PEOPLE_PROFILES and key not in catalogue:
        raise DecisionError(
            "Choose one of the eight systems in the productivity exercise."
        )
    if block[SETTING] not in PROFILES or key not in catalogue:
        raise DecisionError("Choose one of the six systems in the invoice exercise.")
    if not isinstance(addons, dict):
        raise DecisionError("Choose add-ons for this system.")
    for name, level in addons.items():
        if type(level) is not int or not 0 <= level <= 100:
            raise DecisionError("Use whole percentages from 0 to 100.")
        if level and name not in catalogue[key].addons:
            raise DecisionError("This add-on cannot be used with the selected system.")


def restrict(block, strengths, sources, live):
    """An employee, programme or external bonus cannot stand in for a live system."""
    if block.get(SETTING) not in PROFILES:
        return
    catalogue = catalogue_for(block)
    roles = AP_ROLES
    if block.get("enterprise_catalogue"):
        from . import portfolio
        roles = dict(AP_ROLES, ap_three_way_match=portfolio.ERP,
                     supplier_collaboration=("supplier_exchange", "scm_suite"))
    for cap, allowed in roles.items():
        source = sources.get(cap)
        if (
            source not in allowed
            or source not in live
            or (
                catalogue[source].requires
                and not live.intersection(catalogue[source].requires)
            )
        ):
            strengths.pop(cap, None)
            sources.pop(cap, None)
