"""Receipt delivery for the v3 pilot. A retry can update evidence, never the journal."""

from hashlib import blake2b
from types import SimpleNamespace

from . import operations, periods, implementation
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
        connector=any(o.key == "integration" for o in firm.live_options(t)) and implementation.allowed(firm.register,"integration",None),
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
    return dict(host=path.host, route="integration" if path.feed else "file",
                issue=path.issue(0), period=t)


class Delivery:
    def __init__(self, firm, t, transfer, overrides=None):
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
        if self.host in HOSTS:
            self.risk[self.host] *= (
                1 - 0.75 * live[self.host].addons.get("security", 0) / 100
            )
        self.feed = (
            self.owner != "erp" and "integration" in live and state["route"] == "auto"
            and implementation.allowed(book,"integration",None)
        )
        self.link_risk = (
            0.22 * (1 - 0.75 * live["integration"].addons.get("integration", 0) / 100)
            if self.feed
            else 0
        )
        self.recovered = []
        self.last = state["last_complete"]
        self.opening = len(state["pending"])
        retained = []
        for msg in state["pending"]:
            issue = self.issue(0)
            if issue:
                retained.append(dict(msg, reason=issue))
            else:
                self.recovered.append(
                    dict(msg, via="integration" if self.feed else "file")
                )
        state["pending"] = retained

    def down(self, key, w):
        return self.overrides.get(key, draw(self.t, w, key) < self.risk[key])

    def issue(self, w):
        if self.down(self.host, w):
            return self.host
        if self.owner == "custom_erp" and self.down("custom_erp", w):
            return "custom_erp"
        if self.down("stock_database", w):
            return "stock_database"
        if self.feed:
            score = draw(self.t, w, "integration")
            return self.overrides.get(
                "integration",
                "failed"
                if score < self.link_risk / 3
                else "delayed"
                if score < self.link_risk
                else None,
            )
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
            receipt_path="paper"
            if reason and reason != "ai_invoice"
            else "integration"
            if self.feed
            else "file",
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
            route="integration" if self.feed else "file",
            opening=self.opening,
            last_complete=self.state["last_complete"],
            previous_complete=self.last,
            last_feed=self.state["last_feed"],
            pending=list(pending),
            recovered=self.recovered,
            retry_minutes=retries,
            extra_minutes=sum(r["extra"] for r in rows) + retries,
        )
