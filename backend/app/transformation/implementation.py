"""Single-writer operational registers. Only open work moves between applications."""

from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from . import hosting, portfolio, operations
from .model import DecisionError

SETTING = "module_implementation"
STATE = "implementations"


@dataclass(frozen=True)
class Register:
    title: str
    inherited: str
    products: tuple
    fields: tuple
    mapped: tuple
    total: str


BOOKS = {
    "orders": Register(
        "Customer orders",
        "Excel",
        ("salesforce", "hubspot", *portfolio.ERP),
        ("order_id", "customer", "segment", "origin", "price_cents", "open_milli"),
        ("order_id", "customer", "open_milli"),
        "open_milli",
    ),
    "receivables": Register(
        "Customer invoices",
        "Sage 300",
        portfolio.ERP,
        (
            "invoice_id",
            "shipment_id",
            "order_id",
            "customer",
            "segment",
            "origin",
            "period",
            "due_period",
            "gross_cents",
            "credit_cents",
            "net_cents",
        ),
        ("invoice_id", "customer", "due_period", "net_cents"),
        "net_cents",
    ),
    "inventory": Register(
        "Inventory",
        "SQL Server 2016",
        ("scm_suite", *portfolio.ERP),
        ("item", "quantity_milli", "value_cents"),
        ("item", "quantity_milli", "value_cents"),
        "value_cents",
    ),
    "employees": Register(
        "Employees",
        "Excel",
        ("workday",),
        ("employee_id", "department", "role", "package_cents"),
        ("employee_id", "department", "role", "package_cents"),
        "package_cents",
    ),
}
SERVICES = (
    set(portfolio.MODULES)
    - set(portfolio.HOSTS)
    - {p for spec in BOOKS.values() for p in spec.products}
)
LABELS = {
    "order_id": "Order number",
    "customer": "Customer ID",
    "segment": "Market segment",
    "origin": "Order quarter",
    "price_cents": "Unit price",
    "open_milli": "Units outstanding",
    "invoice_id": "Invoice number",
    "shipment_id": "Shipment number",
    "period": "Invoice quarter",
    "due_period": "Payment due quarter",
    "gross_cents": "Gross amount",
    "credit_cents": "Credit",
    "net_cents": "Amount outstanding",
    "item": "Stock category",
    "quantity_milli": "Recorded quantity",
    "value_cents": "Stock value",
    "employee_id": "Employee number",
    "department": "Department",
    "role": "Job role",
    "package_cents": "Quarterly employment cost",
}
# Training layouts. Distinct from commercial APIs.
ALIASES = {
    "sap": {
        "customer": "Sold-to party",
        "order_id": "Sales document",
        "invoice_id": "Billing document",
        "item": "Material",
    },
    "kingdee": {
        "order_id": "Sales bill",
        "invoice_id": "Receivable bill",
        "customer": "Customer code",
        "item": "Material code",
    },
    "netsuite": {
        "customer": "Account",
        "order_id": "Sales order",
        "invoice_id": "Transaction ID",
        "item": "Item",
    },
    "custom_erp": {
        "customer": "Account key",
        "item": "Inventory key",
        "order_id": "Order key",
        "invoice_id": "Invoice key",
    },
    "salesforce": {
        "customer": "Account ID",
        "order_id": "Order reference",
        "open_milli": "Unfulfilled quantity",
    },
    "hubspot": {
        "customer": "Company ID",
        "order_id": "Deal reference",
        "open_milli": "Remaining quantity",
    },
    "scm_suite": {
        "item": "Stock item",
        "quantity_milli": "On hand",
        "value_cents": "Carrying amount",
    },
    "workday": {
        "employee_id": "Worker ID",
        "department": "Business unit",
        "role": "Position",
        "package_cents": "Quarterly package",
    },
}


def fail(message):
    raise DecisionError("Implementation · " + message)


def current(book, key):
    if key == "orders":
        return book["sales"]["backlog"]
    if key == "receivables":
        return book["sales"]["items"]
    if key == "employees":
        return [
            dict(zip(BOOKS[key].fields, row, strict=True))
            for row in book["personnel"]["seats"]
        ]
    stock = book["stock"]
    # Preserve discrepancies. A transfer is not a physical count.
    return [
        dict(
            item="Raw materials",
            quantity_milli=stock["recorded_milli"],
            value_cents=stock["raw_cents"],
        ),
        dict(
            item="Finished goods",
            quantity_milli=stock["finished_milli"],
            value_cents=stock["finished_cents"],
        ),
    ]


def scale(field):
    return 100 if field.endswith("_cents") else 1000 if field.endswith("_milli") else 1


def layout(key, owner):
    result = {}
    for field in BOOKS[key].fields:
        label = ALIASES.get(owner, {}).get(field, LABELS[field])
        if scale(field) > 1:
            label += (
                (" (USD)" if scale(field) == 100 else " (units)")
                if owner == "legacy"
                else (" (cents)" if scale(field) == 100 else " (thousandths)")
            )
        result[field] = label
    return result


def display(field, value, owner):
    if scale(field) > 1 and owner == "legacy":
        return format(
            Decimal(value) / scale(field), ".2f" if scale(field) == 100 else ".3f"
        )
    return value


def encode(key, owner, rows):
    fields = layout(key, owner)
    return [
        {label: display(f, row[f], owner) for f, label in fields.items()}
        for row in rows
    ]


def restore(book, key, state):
    """Reconcile the persisted application copy before consuming it for this quarter."""
    owner = state["owner"]
    if owner == "legacy":
        return
    columns = layout(key, owner)
    local = state["rows"]
    expected = current(book, key)
    if local != encode(key, owner, expected) or any(
        type(row[col]) is not type(src[f])
        for row, src in zip(local, expected)
        for f, col in columns.items()
    ):
        fail("The active register does not reconcile with the company opening records.")
    rows = [{f: r[col] for f, col in columns.items()} for r in local]
    if key == "employees":
        book["personnel"]["seats"] = [list(r.values()) for r in rows]
    elif key == "inventory":
        book["stock"].update(
            recorded_milli=rows[0]["quantity_milli"],
            raw_cents=rows[0]["value_cents"],
            finished_milli=rows[1]["quantity_milli"],
            finished_cents=rows[1]["value_cents"],
        )
    else:
        book["sales"]["backlog" if key == "orders" else "items"] = rows


def verify(firm):
    book = firm.register
    state = book[STATE]
    live = {o.key for o in firm.live_options(book["period"])}
    if (
        state["books"].keys() != BOOKS.keys()
        or not state["services"].keys() <= SERVICES & live
        or any(
            type(t) is not int or not firm.options[p].go_live <= t <= book["period"]
            for p, t in state["services"].items()
        )
        or not 0 <= state.get("refresh", 0) <= book["period"]
    ):
        fail("Invalid deployment history.")
    for key, s in state["books"].items():
        allowed = set(BOOKS[key].products) & live
        names = [s["owner"], *s["retired"]]
        for item in (s["trial"], s["standby"]):
            if item:
                names.append(item["product"])
                if not 1 <= item["round"] <= book["period"]:
                    fail("Invalid comparison or standby period.")
        if (
            len(names) != len(set(names))
            or not set(names) <= allowed | {"legacy"}
            or not (0 if s["owner"] == "legacy" else firm.options[s["owner"]].go_live)
            <= s["since"]
            <= book["period"]
            or (s["owner"] == "legacy" and s["rows"])
            or (s["trial"] and s["trial"]["product"] == "legacy")
            or (s["trial"] and s["standby"])
        ):
            fail("Invalid register ownership.")
        restore(book, key, s)
        if s["trial"]:
            trial = s["trial"]
            if trial != compare(
                book, key, s, trial["product"], trial["mapping"], book["period"]
            ):
                fail("Repeat the comparison against current records.")

    hosting.verify(state, firm)


def initial():
    return dict(
        services={},
        books={
            key: dict(
                owner="legacy", since=0, trial=None, standby=None, retired=[], rows=[]
            )
            for key in BOOKS
        },
    )


def controls(key, rows):
    spec = BOOKS[key]
    return dict(
        count=len(rows), total=sum(r[spec.total] for r in rows), unit=spec.total
    )


def compare(book, key, state, target, mapping, t):
    spec = BOOKS[key]
    rows = current(book, key)
    source = state["owner"]
    fields = layout(key, source)
    destination = layout(key, target)
    if set(mapping) != set(spec.mapped) or not set(mapping.values()) <= set(
        spec.fields
    ):
        fail("Choose a source for each destination field.")
    issues = []
    for f in spec.mapped:
        if mapping[f] != f:
            issues.append(
                dict(
                    field=destination[f],
                    selected=fields[mapping[f]],
                    expected=fields[f],
                    reference=rows[0][spec.fields[0]] if rows else None,
                )
            )
    converted = []
    if not issues:
        source_rows = encode(key, source, rows) if source == "legacy" else state["rows"]
        for local in source_rows:
            destination_row = {}
            for f in spec.fields:
                raw = local[fields[mapping.get(f, f)]]
                if scale(f) > 1 and source == "legacy":
                    exact = Decimal(raw) * scale(f)
                    if exact != int(exact):
                        fail("Check the precision of amounts and quantities.")
                    raw = int(exact)
                destination_row[f] = raw
            converted.append(destination_row)
        if converted != rows or len({r[spec.fields[0]] for r in rows}) != len(rows):
            fail("Check duplicate references and missing fields.")
    return dict(
        product=target,
        round=t,
        source=source,
        mapping=mapping,
        issues=issues,
        **controls(key, rows),
        rows=encode(key, target, converted),
    )


def cost(action, n):
    minutes = {
        "test": 90 + n * 2,
        "deploy": 60 + n,
        "rollback": 120 + n,
        "cancel": 15,
        "retire": 30,
        "activate": 60,
    }[action]
    return dict(minutes=minutes, fee_cents=minutes * 150)


def apply(firm, t, decisions, enabled):
    actions = [d for d in decisions if d["op"] == "implementation"]
    if not enabled or t <= 0 or STATE not in firm.register:
        if actions:
            fail("This section does not support module deployment.")
        return []
    state = firm.register[STATE]
    verify(firm)
    live = {o.key for o in firm.live_options(t)}
    events = []
    seen = set()
    for d in actions:
        key, action, target, mapping = (
            d[k] for k in ("module", "choice", "target", "mapping")
        )
        token = target if key == "service" else key
        if token in seen or (action != "test" and mapping):
            fail("Choose one action per module and map fields only for a test.")
        seen.add(token)
        hosting.apply(state, key, target, action, d.get("host"), live)
        if key == "service":
            if (
                action != "activate"
                or target not in SERVICES & live
                or target in state["services"]
            ):
                fail("Select an available service that is ready for deployment.")
            state["services"][target] = t
            events.append(
                dict(module=key, action=action, target=target, **cost(action, 0))
            )
            continue
        if key not in BOOKS:
            fail("Unknown business register.")
        s = state["books"][key]
        owner = s["owner"]
        trial, standby = s["trial"], s["standby"]
        rows = current(firm.register, key)
        if action in ("test", "deploy"):
            if (
                standby
                or target not in BOOKS[key].products
                or target not in live
                or target in [owner, *s["retired"]]
            ):
                fail("Choose a ready destination and retire the standby system first.")
            if trial and trial["product"] != target:
                fail("Cancel the existing comparison before changing systems.")
            if target == "custom_erp" and not live.intersection(portfolio.HOSTS):
                fail("The custom ERP needs a live host.")
            if action == "test":
                s["trial"] = compare(firm.register, key, s, target, mapping, t)
            elif (
                not trial
                or trial["issues"]
                or trial["source"] != owner
                or trial["round"] != t - 1
            ):
                fail(
                    "Complete a successful comparison in a prior round before deployment."
                )
        elif action == "cancel":
            if not trial or trial["product"] != target:
                fail("There is no matching comparison to cancel.")
            s["trial"] = None
        elif action in ("retire", "rollback"):
            if not standby or standby["product"] != target:
                fail("Choose the current standby system.")
            if action == "retire":
                s["retired"].append(target)
                s["standby"] = None
        else:
            fail("Unknown implementation action.")
        if action in ("deploy", "rollback"):
            # Rollback converts today's work, never restores an old balance.
            imported = (
                trial["rows"] if action == "deploy" else encode(key, target, rows)
            )
            s.update(
                since=t,
                standby=dict(product=owner, round=t),
                owner=target,
                trial=None,
                rows=imported if target != "legacy" else [],
            )
            restore(firm.register, key, s)
        events.append(
            dict(
                module=key,
                action=action,
                source=owner,
                target=target,
                issues=len(s["trial"]["issues"]) if s["trial"] else 0,
                **controls(key, rows),
                **cost(action, len(rows)),
            )
        )
    return events


def allowed(book, product, cap):
    state = book.get(STATE)
    if state and hosting.FIELD in state and not hosting.available(state, product, cap):
        return False
    if not state or product in portfolio.HOSTS:
        return True
    if product in SERVICES:
        return product in state["services"]
    if product in portfolio.ERP:
        if cap == "ap_three_way_match":
            return product == book["owner"]
        if cap in ("mrp_planning", "inventory_tracking"):
            module = "inventory"
        else:
            module = "receivables"
    else:
        module = {
            "workday": "employees",
            "scm_suite": "inventory",
            "salesforce": "orders",
            "hubspot": "orders",
        }[product]
    return state["books"][module]["owner"] == product


def close(firm, record, events, *, workload_hosts=False, erp_sharing=False):
    book = firm.register
    t = record["round"]
    if t == 0:
        book[STATE] = initial()
        if erp_sharing:
            book[STATE][operations.ERP_SHARING] = True
        if workload_hosts:
            book[STATE].update(
                bindings={}, workloads={}, offline=[], database_refresh={}
            )
    if t < 0 or STATE not in book:
        return
    state = book[STATE]
    for key, s in state["books"].items():
        rows = current(book, key)
        if s["owner"] != "legacy":
            s["rows"] = encode(key, s["owner"], rows)
        if trial := s["trial"]:
            s["trial"] = compare(book, key, s, trial["product"], trial["mapping"], t)
    verify(firm)
    record[STATE] = dict(
        **({operations.ERP_SHARING: True} if state.get(operations.ERP_SHARING) else {}),
        **(
            {k: deepcopy(state[k]) for k in (hosting.FIELD, "workloads", "offline")}
            if hosting.FIELD in state
            else {}
        ),
        copies={
            k: encode(k, s["owner"], current(book, k))
            for k, s in state["books"].items()
        },
        events=events,
        services=dict(state["services"]),
        books={
            key: dict(
                owner=s["owner"],
                since=s["since"],
                standby=deepcopy(s["standby"]),
                retired=list(s["retired"]),
                trial={k: v for k, v in s["trial"].items() if k != "rows"}
                if s["trial"]
                else None,
                **controls(key, current(book, key)),
            )
            for key, s in state["books"].items()
        },
    )
    from .training_audience import effective_share

    # Freeze training at the close. One person may use several products.
    record[STATE]["training"] = {
        o.key: dict(
            seats=o.licences
            * sum(
                record["units"][u]["users"]
                for u, weight in o.unit_scope.items()
                if weight > 0
            ),
            share=effective_share(o, firm.train_existing_targets),
        )
        for o in firm.live_options(t)
        if visible(record, o.key) and o.key not in portfolio.HOSTS
    }
    refresh(firm, record)


def active(state, ap_owner, product):
    if product in portfolio.HOSTS and hosting.FIELD in state:
        return product in state["workloads"].values()
    return (
        product in portfolio.HOSTS
        or product in state["services"]
        or ap_owner == product
        or any(s["owner"] == product for s in state["books"].values())
    )


def operating_age(firm, option, t):
    """Start adoption and rollout pressure on first use after any inactive stretch."""
    state = (firm.register or {}).get(STATE)
    if state is None or (option.key in portfolio.HOSTS and hosting.FIELD not in state):
        return option.live_age(t)
    if not active(state, firm.register["owner"], option.key):
        return None
    age = 0
    for record in reversed(firm.records):
        if record["round"] < option.go_live or not visible(record, option.key):
            break
        age += 1
        if age == 2:
            break
    return age


def visible(record, product):
    if STATE not in record:
        return True
    return active(record[STATE], record["payables"]["credit"]["owner"], product)


REPORTING = {
    "power_bi",
    "tableau",
    "bi_olap",
    "warehouse",
    "lake",
    "nosql_store",
    "decision_modeler",
    "ml_forecast",
    "mdm",
    *portfolio.DATABASES,
}


def refresh(firm, record):
    # Closed company reports are an independent source. Cross-system reporting
    # products retain their last delivery when the integrated feed breaks.
    state = firm.register[STATE]
    t = record["round"]
    delivery = record["payables"]["delivery"]
    route = delivery["route"]
    if state.get(operations.ERP_SHARING) and route == "native":
        # External reporting still needs a connector or a file.
        route = "integration" if "integration" in state["services"] else "file"
    connected = route == "integration"
    interrupted = bool(
        delivery["pending"] or record["payables"]["sales"]["interruption"]
        or record.get("connector", {}).get("issue")
    )
    if not connected or not interrupted:
        state["refresh"] = t
    if hosting.FIELD in state:
        refreshed = state["database_refresh"]
        for db in sorted(portfolio.DATABASES & state["services"].keys()):
            if hosting.available(state, db, None) and (
                not connected or not interrupted
            ):
                refreshed[db] = t
        record[STATE]["database_refresh"] = dict(refreshed)
    record[STATE]["refresh"] = state.get("refresh", 0)
    record[STATE]["route"] = "delayed" if connected and interrupted else route


def view(firm, commands, history, period=None):
    from .implementation_evidence import observe

    book = firm.register
    state = book[STATE]
    result = dict(
        **hosting.view(firm, period or book["period"] + 1),
        books={},
        services=[],
        history=[],
        pending=[d for d in commands if d["op"] == "model_implementation"],
    )
    result["outcomes"] = [
        dict(observe(record), cumulative_score=record.get("cumulative_score"))
        for _, record in history
    ]
    for period, record in history:
        for action in record.get(STATE, {}).get("events", []):
            result["history"].append(dict(action, round=period))
    for key, s in state["books"].items():
        rows = current(book, key)
        spec = BOOKS[key]
        trial = s["trial"]
        result["books"][key] = dict(
            **(
                {"contract_cents": result["outcomes"][-1]["contract_cents"]}
                if result["outcomes"] and "contract_cents" in result["outcomes"][-1]
                else {}
            ),
            compatible=[
                p for p in spec.products if p not in s["retired"] and p != s["owner"]
            ],
            title=spec.title,
            inherited=spec.inherited,
            owner=s["owner"],
            source=layout(key, s["owner"]),
            mapped=spec.mapped,
            sample=encode(key, s["owner"], rows[:1]),
            standby=s["standby"],
            retired=s["retired"],
            trial={k: v for k, v in trial.items() if k != "rows"} if trial else None,
            preview=trial["rows"][:1] if trial else [],
            targets=[
                dict(product=p, ready=firm.options[p].go_live, fields=layout(key, p))
                for p in spec.products
                if p in firm.options and p != s["owner"] and p not in s["retired"]
            ],
            costs={
                a: cost(a, len(rows))
                for a in ("test", "deploy", "rollback", "cancel", "retire")
            },
            **controls(key, rows),
        )
    result["services"] = [
        dict(
            product=p,
            ready=o.go_live,
            active=state["services"].get(p),
            **cost("activate", 0),
        )
        for p, o in firm.options.items()
        if p in SERVICES
    ]
    return result


def scope_info(record, scope):
    """Resolve access from this team's requested close, never a draft or a client-supplied table list."""
    state = record.get(STATE)
    if not state:
        return None
    kind, _, key = scope.partition(":")
    if kind == "product" and key in record["option_meta"] and visible(record, key):
        spec = portfolio.MODULES[key]
        if key in portfolio.ERP:
            return None
        remote = key in REPORTING
        if key in state.get("database_refresh", {}):
            period = state["database_refresh"][key]
            return dict(
                period=period,
                tables=list(spec.tables),
                route="delayed" if period < record["round"] else state["route"],
            )
        return dict(
            period=state["refresh"] if remote else record["round"],
            tables=list(spec.tables)+(["customer_value"] if spec is portfolio.CRM and "customers" in record else []),
            route=state["route"] if remote else "company",
        )
    if kind in ("book", "archive") and key in BOOKS:
        info = state["books"][key]
        if kind == "archive" and not info["standby"]:
            return None
        return dict(
            period=info["standby"]["round"] - 1
            if kind == "archive"
            else record["round"],
            tables=[key],
            route=kind,
        )
    return None
