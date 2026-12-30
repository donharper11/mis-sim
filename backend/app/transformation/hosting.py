"""Host assignments for enterprise workloads. AP owns its own migration path."""

from . import portfolio
from .model import DecisionError

FIELD = "bindings"


def select(live, requested):
    choices = set(portfolio.HOSTS) & live
    if requested is None and len(choices) == 1:
        return next(iter(choices))
    if requested not in choices:
        raise DecisionError("Choose a live host for this workload.")
    return requested


def apply(state, module, target, action, host, live):
    """Persist the tested host and move it with the register on cutover or rollback."""
    required = target in portfolio.DATABASES or target == "custom_erp"
    if host is not None and (
        FIELD not in state or not required or action not in ("test", "activate")
    ):
        raise DecisionError(
            "Select a host only when testing a custom ERP or activating a database."
        )
    if FIELD not in state:
        return
    links = state[FIELD]
    if module == "service":
        if required:
            links[target] = select(live, host)
            state["database_refresh"][target] = 0
        return
    trial, standby = "trial:" + module, "standby:" + module
    if action == "test" and required:
        links[trial] = select(live, host if host is not None else links.get(trial))
    elif action == "cancel":
        links.pop(trial, None)
    elif action == "retire":
        links.pop(standby, None)
    elif action in ("deploy", "rollback"):
        new = links.pop(trial if action == "deploy" else standby, None)
        old = links.pop(module, None)
        if old:
            links[standby] = old
        if new:
            links[module] = new


def verify(state, firm):
    if FIELD not in state:
        return
    expected = {k: t for k, t in state["services"].items() if k in portfolio.DATABASES}
    for module, book in state["books"].items():
        if book["owner"] == "custom_erp":
            expected[module] = book["since"]
        for slot in ("trial", "standby"):
            item = book[slot]
            if item and item["product"] == "custom_erp":
                expected[slot + ":" + module] = item["round"]
    links = state[FIELD]
    if (
        not isinstance(links, dict)
        or links.keys() != expected.keys()
        or any(
            host not in portfolio.HOSTS
            or host not in firm.options
            or firm.options[host].go_live > expected[key]
            for key, host in links.items()
        )
    ):
        raise DecisionError(
            "Workload host assignment does not match deployment history."
        )
    assigned = active(state, firm.register["delivery"]["host"])
    offline = state.get("offline")
    if (
        state.get("workloads") != assigned
        or not isinstance(offline, list)
        or any(h not in assigned.values() for h in offline)
        or offline != sorted(set(offline))
    ):
        raise DecisionError("Active workloads differ from their host assignments.")
    refresh = state.get("database_refresh")
    if (
        not isinstance(refresh, dict)
        or refresh.keys() != portfolio.DATABASES.keys() & state["services"].keys()
        or any(
            type(t) is not int
            or (t != 0 and not state["services"][db] <= t <= firm.register["period"])
            for db, t in refresh.items()
        )
    ):
        raise DecisionError("Invalid database refresh history.")


def active(state, ap_host):
    links = {k: h for k, h in state[FIELD].items() if ":" not in k}
    if ap_host in portfolio.HOSTS:
        links["payables"] = ap_host
    return links


def at_close(firm, delivery):
    """Use the existing opening-window incident schedule for non-AP capabilities."""
    book = firm.register
    state = book["implementations"]
    links = active(state, book["delivery"]["host"])
    state["workloads"] = links
    state["offline"] = sorted({h for h in links.values() if delivery.down(h, 0)})


def available(state, product, cap):
    links = state["workloads"]
    if product in portfolio.HOSTS:
        # Inventory supplies production. Financial and reporting hosts do not run the plant.
        return links.get("inventory") == product and product not in state["offline"]
    if product in portfolio.DATABASES:
        return links.get(product) not in state["offline"]
    if product == "custom_erp" and cap != "ap_three_way_match":
        module = (
            "inventory"
            if cap in ("inventory_tracking", "mrp_planning")
            else "receivables"
        )
        return links.get(module) not in state["offline"]
    return True


def view(firm, period):
    state = firm.register["implementations"]
    if FIELD not in state:
        return {}
    return dict(
        hosting=dict(
            hosts={
                k: firm.options[k].go_live
                for k in portfolio.HOSTS
                if k in firm.options and firm.options[k].go_live <= period
            },
            bindings=dict(state[FIELD]),
            workloads=dict(state["workloads"]),
            offline=list(state["offline"]),
            databases=sorted(portfolio.DATABASES),
        )
    )
