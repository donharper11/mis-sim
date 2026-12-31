"""Receipt delivery for the v3 pilot. A retry can update evidence, never the journal."""

from hashlib import blake2b
from types import SimpleNamespace

from . import operations, periods, implementation, erp_routes
from .model import DecisionError

HOSTS = (*operations.HOSTS, "hybrid_plat")
BASE_RISK = {
    "server_room": 0.06,
    "onprem": 0.08,
    "cloud": 0.045,
    "kingdee": 0.03,
    "sap": 0.03,
    "netsuite": 0.03,
    "hybrid_plat": 0.035,
    "custom_erp": 0.025,
    "ai_invoice": 0.04,
    "stock_database": 0.025,
}


def initial():
    return dict(host=None, route="auto", pending=[], last_complete=None, last_feed=None)


def hosts(firm, t):
    live = {o.key for o in firm.live_options(t)}
    return [key for key in HOSTS if key in live]


def view(firm, t, commands):
    state = firm.register["delivery"]
    return dict(
        host=state["host"],
        hosts=hosts(firm, t),
        pending=len(state["pending"]),
        **(
            dict(
                shared_stock=erp_routes.stock_shared(
                    firm.register["implementations"],
                    firm.register["owner"],
                    state["host"],
                ),
                dispatch=erp_routes.dispatch(firm.register["implementations"]),
            )
            if erp_routes.enabled(firm.register.get("implementations"))
            else {}
        ),
        connector=any(o.key == "integration" for o in firm.live_options(t))
        and implementation.allowed(firm.register, "integration", None),
        planned_host=next(
            (
                c.get("target")
                for c in commands
                if c["op"] in ("model_ap_transfer", "model_ap_parallel")
            ),
            None,
        ),
        route=next(
            (c["choice"] for c in commands if c["op"] == "model_ap_route"),
            state["route"],
        ),
    )


def place(firm, t, target, host):
    if target != "custom_erp":
        if host is not None:
            raise DecisionError("Only the custom ERP needs a host.")
        return None
    choices = hosts(firm, t)
    if host is None and len(choices) == 1:
        return choices[0]
    if host not in choices:
        raise DecisionError("Select one live server or cloud host for the custom ERP.")
    return host


def validate(firm, t):
    book = firm.register
    state = book["delivery"]
    if state["route"] not in ("manual", "auto") or state["host"] != place(
        firm, t, book["owner"], state["host"]
    ):
        raise DecisionError("Check the receipt route and ERP host.")
    seen = set()
    for msg in state["pending"]:
        ref = msg["ref"]
        if (
            ref in seen
            or not ref.startswith(f"{firm.key}-{periods.code(msg['period'])}-")
            or not book.get("first_period", 1) <= msg["period"] <= t
            or msg["quantity"] <= 0
            or msg["target"] != book["owner"]
        ):
            raise DecisionError("Invalid pending receipt.")
        seen.add(ref)


def draw(period, window, service):
    # Identical disruption schedule for teams using the same service.
    data = f"receipt-v1/{period}/{window}/{service}".encode()
    return int.from_bytes(blake2b(data, digest_size=4).digest(), "big") / 2**32


def probe(firm, t, shadow, overrides):
    """Record a test receipt from the opening window without touching either register or retry queue."""
    state = initial()
    state.update(host=shadow["host"], route=firm.register["delivery"]["route"])
    candidate = SimpleNamespace(
        register=dict(firm.register, owner=shadow["target"], delivery=state),
        live_options=firm.live_options,
    )
    path = Delivery(candidate, t, None, overrides)
    return dict(host=path.host, route=path.path, issue=path.issue(0), period=t)


class Delivery:
    def __init__(self, firm, t, transfer, overrides=None, *, continuity=False):
        book = firm.register
        self.state = state = book["delivery"]
        self.t = t
        self.owner = book["owner"]
        self.overrides = overrides or {}
        if transfer:
            state["host"] = transfer["host"]
            state["last_complete"] = None
            state["last_feed"] = None
            for msg in state["pending"]:
                msg["target"] = self.owner
        self.host = state["host"] or (
            "server_room" if self.owner == "erp" else self.owner
        )
        live = {o.key: o for o in firm.live_options(t)}
        self.risk = dict(BASE_RISK)
        for host in HOSTS:
            if host in live:
                self.risk[host] *= 1 - 0.75 * live[host].addons.get("security", 0) / 100
        self.modules = book.get("implementations")
        self.native = state["route"] == "auto" and erp_routes.stock_shared(
            self.modules, self.owner, state["host"]
        )
        self.feed = self.native or (
            self.owner != "erp"
            and "integration" in live
            and state["route"] == "auto"
            and implementation.allowed(book, "integration", None)
        )
        self.path = "native" if self.native else "integration" if self.feed else "file"
        self.link_risk = (
            0.22 * (1 - 0.75 * live["integration"].addons.get("integration", 0) / 100)
            if "integration" in live
            else 0
        )
        connector = live.get("integration")
        self.retry_delays = (
            continuity
            and connector is not None
            and connector.tier == "premium"
            and connector.addons.get("integration") == 100
            and self.modules is not None
            and "integration" in self.modules["services"]
        )
        self.retries = []
        self.recovered = []
        self.last = state["last_complete"]
        self.opening = len(state["pending"])
        retained = []
        for msg in state["pending"]:
            issue = self.issue(0)
            if issue:
                retained.append(dict(msg, reason=issue))
            else:
                self.recovered.append(dict(msg, via=self.path))
        state["pending"] = retained

    def down(self, key, w):
        return self.overrides.get(key, draw(self.t, w, key) < self.risk[key])

    def issue(self, w):
        if self.down(self.host, w):
            return self.host
        if self.owner == "custom_erp" and self.down("custom_erp", w):
            return "custom_erp"
        if erp_routes.enabled(self.modules):
            outage = erp_routes.unavailable(self.modules, self, ("inventory",), w)
            if outage:
                return outage
        elif self.down("stock_database", w):
            return "stock_database"
        if self.path == "integration":
            return self.link_issue(w)
        return None

    def link_issue(self, w):
        if self.link_risk:
            score = draw(self.t, w, "integration")
            issue = self.overrides.get(
                "integration",
                "failed"
                if score < self.link_risk / 3
                else "delayed"
                if score < self.link_risk
                else None,
            )
            if issue == "delayed" and self.retry_delays:
                # All consumers share one successful retry in this window.
                if w not in self.retries:
                    self.retries.append(w)
                return None
            return issue
        return None

    def route(self, i, ref, quantity, agent):
        window = 1 + (i - 1) // 10
        reason = self.issue(window)
        if reason:
            self.state["pending"].append(
                dict(
                    ref=ref,
                    quantity=quantity,
                    period=self.t,
                    target=self.owner,
                    reason=reason,
                )
            )
        elif agent and self.down("ai_invoice", window):
            reason = "ai_invoice"
        extra = 0 if self.feed or self.owner == "erp" else 4
        if reason:
            extra = {"delayed": 5, "failed": 10, "ai_invoice": 3}.get(reason, 8)
        return dict(
            interruption=reason,
            extra=extra,
            window=window,
            receipt_path="paper" if reason and reason != "ai_invoice" else self.path,
        )

    def finish(self, rows):
        pending = self.state["pending"]
        if not pending and (rows or self.recovered):
            self.state["last_complete"] = self.t
            if self.feed:
                self.state["last_feed"] = self.t
        retries = len(self.recovered) * (2 if self.feed else 6)
        arrivals = sum(r["receipt_path"] == "paper" for r in rows)
        if self.opening + arrivals != len(pending) + len(self.recovered):
            raise ValueError("Receipt copies do not reconcile")
        return dict(
            host=self.host,
            route=self.path,
            opening=self.opening,
            last_complete=self.state["last_complete"],
            previous_complete=self.last,
            last_feed=self.state["last_feed"],
            pending=list(pending),
            recovered=self.recovered,
            retry_minutes=retries,
            extra_minutes=sum(r["extra"] for r in rows) + retries,
        )
