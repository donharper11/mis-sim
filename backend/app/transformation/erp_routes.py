"""Choose a data path for each pair of registers from deployed ownership."""

from . import operations, portfolio


def enabled(state):
    return bool(state and state.get(operations.ERP_SHARING))


def stock_shared(state, owner, host):
    if not enabled(state) or owner not in portfolio.ERP:
        return False
    if state["books"]["inventory"]["owner"] != owner:
        return False
    return owner != "custom_erp" or (
        host in portfolio.HOSTS and state["bindings"]["inventory"] == host
    )


def dispatch(state):
    owner = state["books"]["orders"]["owner"]
    if owner == "legacy":
        return "file"
    if stock_shared(state, owner, state["bindings"].get("orders")):
        return "native"
    return "integration" if "integration" in state["services"] else "file"


def unavailable(state, delivery, modules, window):
    for module in modules:
        owner = state["books"][module]["owner"]
        if owner == "custom_erp":
            host = state["bindings"][module]
            if delivery.down(host, window):
                return host
        if owner in portfolio.ERP and delivery.down(owner, window):
            return owner
    if delivery.down("stock_database", window):
        return "stock_database"
    return None


def dispatch_status(state, delivery):
    """Opening dispatch availability shared by sales and strategic use."""
    path = dispatch(state)
    if path == "file":
        return False, None
    issue = unavailable(state, delivery, ("orders", "inventory"), 0)
    if path == "integration" and not issue:
        issue = delivery.link_issue(0)
    return True, issue
