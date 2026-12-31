"""Order-to-cash flow using the section's market allocation and physical stock."""

import math

from . import erp_routes, fulfillment, operating_value, periods, receivables
from .invoice_register import SCALE
from .ledger import Ledger

COLUMNS = {
    "customer_orders": (
        "period",
        "order_id",
        "customer",
        "segment",
        "origin",
        "price_cents",
        "ordered_milli",
        "reserved_milli",
        "picked_milli",
        "shipped_milli",
        "cancelled_milli",
        "open_milli",
        "returned_milli",
        "shipment_id",
    ),
    "sales_invoices": (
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
    "collections": (
        "collection_id",
        "invoice_id",
        "customer",
        "period",
        "amount_cents",
    ),
    "sales_results": (
        "period",
        "policy",
        "connected",
        "interruption",
        "ordered_milli",
        "opening_milli",
        "shipped_milli",
        "open_milli",
        "cancelled_milli",
        "returned_milli",
        "opening_cents",
        "gross_cents",
        "credit_cents",
        "revenue_cents",
        "collected_cents",
        "closing_cents",
        "overdue_cents",
        "fee_cents",
    ),
}


def view(book, commands):
    state = book["sales"]
    policy = next(
        (c["choice"] for c in commands if c["op"] == "model_collections"),
        state["policy"],
    )
    return dict(
        policy=policy,
        open_milli=sum(x["open_milli"] for x in state["backlog"]),
        closing_cents=sum(x["net_cents"] for x in state["items"]),
        overdue_cents=sum(
            x["net_cents"] for x in state["items"] if x["due_period"] <= book["period"]
        ),
        fee_cents=receivables.FOLLOWUP_FEE if state["items"] else 0,
    )


def validate(team):
    book = team.register
    state = book["sales"]
    if state["policy"] not in ("standard", "followup") or view(book, [])[
        "closing_cents"
    ] != round(team.ledger.balance("trade_receivable") * SCALE):
        raise ValueError("Opening customer balances differ from receivables")
    # Exercise the same identity and age checks on resume, without issuing documents.
    first = book.get("first_period", 1)
    fulfillment.fulfill(
        team.key, book["period"] + 1, {}, state["backlog"], 0, 1, False, first
    )
    receivables.settle(
        team.key, book["period"] + 1, [], state["items"], state["policy"], first
    )


def quantities(demand):
    # Allocate a rounded total by cumulative segment demand. Never draw demand twice.
    result = {}
    total = previous = 0
    for key, value in sorted(demand.items()):
        if not math.isfinite(value) or value < 0:
            raise ValueError("Invalid market demand")
        total += value
        current = round(total * 1000)
        result[key] = current - previous
        previous = current
    return result


def calculate(
    key, t, state, demand, price, available, feed, interruption, first=1, value=None,
    *, prior_priority=(),
):
    connected = feed and interruption is None
    orders = fulfillment.fulfill(
        key,
        t,
        quantities(demand),
        state["backlog"],
        available,
        {segment: round(value * SCALE) for segment, value in price.items()}
        if isinstance(price, dict)
        else round(price * SCALE),
        connected,
        first,
        value,
    )
    money = receivables.settle(
        key, t, orders["rows"], state["items"], state["policy"], first, value
    )
    next_state = dict(
        backlog=orders.pop("backlog"), items=money.pop("items"), policy=state["policy"]
    )
    report = dict(
        **orders,
        **money,
        policy=state["policy"],
        connected=connected,
        interruption=interruption,
        **({"routing": value["routing"]} if value is not None else {}),
    )
    if value is not None and "agreements" in value:
        priority = {
            a["customer"]
            for group in value["agreements"].values()
            for a in group
            if a["service_cents"]
        }
        # Backlog is at most one quarter old. Match by order, since the
        # same buyer can have an ordinary order and a priority renewal.
        # None is reserved for replay of reports predating this rule.
        if prior_priority is not None:
            report["priority_carry"] = True
        report["priority_orders"] = [
            row["order_id"]
            for row in report["rows"]
            if (row["origin"] == t and row["customer"] in priority)
            or row["order_id"] in (prior_priority or ())
        ]
    return next_state, report


def process(team, t, demand, price, available, delivery, value=None):
    if isinstance(price, dict) and team.records:
        previous = team.records[-1]
        quoted = previous["segment_offers"]
        fulfillment.check_open_orders(
            team.register["sales"]["backlog"],
            previous["payables"]["sales"]["rows"],
            {k: round(offer["price"] * SCALE) for k, offer in quoted.items()},
            previous.get("operating_value",{}).get("agreements"),
        )
    # A spreadsheet cannot supply the automated dispatch feed.
    deployed = team.register.get("implementations")
    if erp_routes.enabled(deployed):
        feed, issue = erp_routes.dispatch_status(deployed, delivery)
    else:
        feed = delivery.feed and (
            not deployed or deployed["books"]["orders"]["owner"] != "legacy"
        )
        issue = delivery.issue(0) if feed else None
        if deployed and feed and issue is None:
            host = deployed.get("workloads", {}).get("orders")
            if host in deployed.get("offline", ()):
                issue = host
    team.register["sales"], report = calculate(
        team.key,
        t,
        team.register["sales"],
        demand,
        price,
        available,
        feed,
        issue,
        team.register.get("first_period", 1),
        value,
        prior_priority=(
            team.records[-1]["payables"]["sales"].get("priority_orders", ())
            if team.records and value is not None and "agreements" in value else ()
        ),
    )
    return report


def history(records, key):
    """Rebuild orders from market demand, then reapply credit and collections once."""
    state = dict(backlog=[], items=[], policy="standard")
    tables = {name: [] for name in COLUMNS}
    prior_priority = ()
    carry_enabled = False
    for t, r in enumerate(records, periods.start(records)):
        p = r["payables"]
        s = p["sales"]
        stock = p["stock"]
        if "operating_value" in r:
            for name, share in operating_value.work(r["capabilities"]).items():
                if r["operating_value"][name] != share:
                    raise ValueError(f"Invalid work share for {name}")
        state["policy"] = s["policy"]
        feed = p["delivery"]["route"] == "integration"
        if erp_routes.enabled(r.get("implementations")):
            path = erp_routes.dispatch(r["implementations"])
            feed = path != "file"
            if path == "native" and s["interruption"] in ("failed", "delayed"):
                raise ValueError("Shared order records do not use a connector")
        elif "implementations" in r:
            feed = feed and r["implementations"]["books"]["orders"]["owner"] != "legacy"
        issue = s["interruption"]
        if issue is not None and (
            not feed
            or issue
            not in (
                "server_room",
                "onprem",
                "cloud",
                "kingdee",
                "sap",
                "netsuite",
                "hybrid_plat",
                "custom_erp",
                "stock_database",
                "failed",
                "delayed",
            )
        ):
            raise ValueError("Invalid dispatch interruption")
        available = stock["finished_open_milli"] + stock["produced_milli"]
        price = r["price"]
        if "controls" in p:
            price = {k: offer["price"] for k, offer in r["segment_offers"].items()}
        carry_enabled = carry_enabled or "priority_carry" in s
        state, expected = calculate(
            key,
            t,
            state,
            r["demand_by_segment"],
            price,
            available,
            feed,
            issue,
            periods.start(records),
            r.get("operating_value"),
            prior_priority=prior_priority if carry_enabled else None,
        )
        prior_priority = expected.get("priority_orders", ())
        if (
            s != expected
            or type(s["connected"]) is not bool
            or s["shipped_milli"] != stock["sold_milli"]
            or s["closing_cents"]
            != round(r["balance_sheet"].get("trade_receivable", 0) * SCALE)
            or s["revenue_cents"] != round(r["income_statement"]["revenue"] * SCALE)
        ):
            raise ValueError("Customer documents differ from stock, market or accounts")
        # Reconstruct the permitted sales journals independently from stored journals.
        ledger = Ledger()
        ledger.balances["trade_receivable"] = expected["opening_cents"] / SCALE
        receivables.post(ledger, t, dict(expected, items=state["items"]))
        actual = [
            entry
            for entry in r["ledger_entries"]
            if entry["category"]
            in ("ar_invoice", "ar_collection", "ar_followup", "revenue")
            or any(
                account in ("revenue", "trade_receivable")
                for account, _ in entry["lines"]
            )
        ]
        if actual != ledger.round_entries_json(t):
            raise ValueError("Customer journals differ from invoices or collections")
        for name, rows in (
            ("customer_orders", s["rows"]),
            ("sales_invoices", s["invoices"]),
            ("collections", s["collections"]),
            ("sales_results", [s]),
        ):
            for row in rows:
                values = {"period": t, **row}
                tables[name].append({k: values[k] for k in COLUMNS[name]})
    return tables
