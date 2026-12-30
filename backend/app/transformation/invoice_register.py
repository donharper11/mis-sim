"""AP credit pilot. One team register, one writer, immutable round evidence.

The register holds only open items. All monetary document fields are USD cents.
The journal uses millions. Receipt values use the actual allocated lot cost.
"""

from collections import defaultdict
from copy import deepcopy
from datetime import date
from decimal import Decimal

from . import operations, periods, receipt_delivery, portfolio
from .model import DecisionError

SCALE = 100_000_000
LEGACY = "erp"
RULE = "open-usd-1"
TERMS = "Half next quarter, remainder the following quarter"
# Destination names in the exercise, not vendor API definitions.
FIELDS = {
    LEGACY: ("Vendor", "Invoice", "AmountUSD", "Received"),
    "sap": ("Supplier", "DocumentNumber", "GrossCents", "QuantityMilli"),
    "netsuite": ("VendorID", "BillReference", "AmountCents", "UnitsMilli"),
    "kingdee": ("SupplierCode", "BillNo", "TotalCents", "ReceivedMilli"),
    "custom_erp": ("supplier_id", "invoice_ref", "gross_cents", "qty_milli"),
}


def day(t):
    return date(2026 + (t - 1) // 4, 1 + 3 * ((t - 1) % 4), 1).isoformat()


def start(pack):
    from . import physical_stock

    vendors = {s["key"]: s["name"] for s in pack["suppliers"]["list"]}
    vendors["flex"] = "Flex purchase"
    return dict(
        rule=RULE,
        **(
            {"delivery": receipt_delivery.initial()}
            if pack.get(operations.SETTING) in operations.DELIVERY_PROFILES
            else {}
        ),
        **(
            dict(
                workforce=dict(policy="standard", retry_remaining=0),
                unverified=[],
                migration=dict(shadow=None, reserve=None, retired=[]),
            )
            if pack.get(operations.SETTING) in operations.WORKFORCE_PROFILES
            else {}
        ),
        **(
            {"stock": physical_stock.initial()}
            if pack.get(operations.SETTING) in operations.STOCK_PROFILES
            else {}
        ),
        **(
            {"sales": dict(policy="standard", backlog=[], items=[])}
            if pack.get(operations.SETTING) in operations.SALES_PROFILES
            else {}
        ),
        **(
            {"guide_access": "shared"}
            if pack.get(operations.SETTING) in operations.PEOPLE_PROFILES
            else {}
        ),
        owner=LEGACY,
        period=0,
        items=[],
        suppliers=[
            dict(
                id=k,
                name=v,
                currency="USD",
                terms=TERMS,
                active=True,
                code=f"{i:04}",
                alias=f"V{i:04}",
            )
            for i, (k, v) in enumerate(vendors.items(), 1)
        ],
        material=dict(
            id="MAT", description="Production material", unit="unit", units_per_pack=1
        ),
    )


def encode(owner, vendor, ref, amount, qty):
    values = (vendor["code"], ref, amount, qty)
    if owner == LEGACY:
        values = (
            vendor["alias"],
            ref,
            format(Decimal(amount) / 100, ".2f"),
            format(Decimal(qty) / 1000, ".3f"),
        )
    return dict(zip(FIELDS[owner], values))


def decode(book, row):
    owner = book["owner"]
    raw = row["local"]
    if raw.keys() != set(FIELDS[owner]):
        raise ValueError("Missing or unknown source field")
    code, ref, amount, qty = (raw[k] for k in FIELDS[owner])
    key = "alias" if owner == LEGACY else "code"
    vendors = [v for v in book["suppliers"] if v[key] == code]
    if len(vendors) != 1 or vendors[0]["id"] != row["supplier"]:
        raise ValueError("Check supplier alias")
    if ref != row["ref"] or not ref:
        raise ValueError("Check invoice reference")
    if owner == LEGACY:
        try:
            amount = Decimal(amount) * 100
            qty = Decimal(qty) * 1000
        except ArithmeticError as exc:
            raise ValueError("Check amount and quantity formats") from exc
    elif type(amount) is not int or type(qty) is not int:
        raise ValueError("Check cents and thousandths")
    if amount != row["accepted"] or qty != row["received"]:
        raise ValueError("Check gross amount and receipt quantity")
    return vendors[0], ref, int(amount), int(qty)


def reconcile(book):
    """Check references, allocations and distinct keys before comparing control totals."""
    if book["rule"] != RULE or book["owner"] not in FIELDS:
        raise ValueError("Unsupported invoice register")
    for key in ("code", "alias", "id"):
        values = [v[key] for v in book["suppliers"]]
        if len(set(values)) != len(values) or not all(values):
            raise ValueError("Duplicate or missing supplier " + key)
    for v in book["suppliers"]:
        if v["terms"] != TERMS or v["currency"] != "USD":
            raise ValueError("Verify supplier terms and currency")
    totals = defaultdict(
        lambda: dict(quantity=0, recognized=0, paid=0, balance=0, count=0)
    )
    refs = set()
    payments = set()
    for row in book["items"]:
        ref = row["ref"]
        if ref in refs:
            raise ValueError("Duplicate invoice " + ref)
        refs.add(ref)
        if (
            not row.get("receipt")
            or row["receipt"] != "GR-" + ref
            or row["order"] != "PO-" + ref
        ):
            raise ValueError("Verify order and receipt for " + ref)
        if (
            row["unit"] != book["material"]["unit"]
            or not 0 < row["received"] <= row["ordered"]
        ):
            raise ValueError("Check stock unit and quantity for " + ref)
        if (
            row["currency"] != "USD"
            or type(row["accepted"]) is not int
            or row["accepted"] <= 0
        ):
            raise ValueError("Check USD amount for " + ref)
        v, _, _, _ = decode(book, row)
        paid = 0
        for p in row["payments"]:
            if (
                p["id"] in payments
                or p["invoice"] != ref
                or type(p["amount"]) is not int
                or p["amount"] <= 0
                or p["currency"] != row["currency"]
                or p["owner"] not in FIELDS
                or p["id"] != p["posting"].replace("AP-", "PAY-") + "-" + ref
            ):
                raise ValueError("Check payment allocation for " + ref)
            payments.add(p["id"])
            paid += p["amount"]
        if paid >= row["accepted"]:
            raise ValueError("Check outstanding balance for " + ref)
        t = totals[v["id"]]
        t["count"] += 1
        t["quantity"] += row["received"]
        t["recognized"] += row["accepted"]
        t["paid"] += paid
        t["balance"] += row["accepted"] - paid
    return dict(totals)


def balance(book):
    return sum(t["balance"] for t in reconcile(book).values())


def transfer(book, target, verified):
    """Pure trial and final conversion. Replays against the current owner are no-ops."""
    if target not in portfolio.ERP and not (
        target == LEGACY
        and (book.get("migration", {}).get("reserve") or {}).get("owner") == LEGACY
    ):
        raise ValueError("Choose an ERP")
    controls = reconcile(book)
    candidate = deepcopy(book)
    if target == book["owner"]:
        return candidate, controls
    candidate["owner"] = target
    for row in candidate["items"]:
        vendor, ref, amount, qty = decode(book, row)
        if not verified:
            # Direct field copies do not resolve legacy aliases or decimal units.
            raw = row["local"]
            values = [raw[k] for k in FIELDS[book["owner"]]]
            row["local"] = dict(zip(FIELDS[target], values))
            try:
                decode(candidate, row)
            except ValueError as exc:
                raise ValueError(
                    f"INV-{ref} uses supplier {values[0]}. Purchasing must link vendor aliases to supplier codes. Finance must verify dollars and stock units."
                ) from exc
        else:
            row["local"] = encode(target, vendor, ref, amount, qty)
    if reconcile(candidate) != controls:
        raise ValueError("Supplier balances differ after transfer")
    return candidate, controls


def trial(book, target, verified):
    result = dict(
        target=target,
        source=book["owner"],
        rule=RULE,
        verified=verified,
        fields=list(zip(FIELDS[book["owner"]], FIELDS[target])),
    )
    try:
        candidate, controls = transfer(book, target, verified)
        result.update(
            count=len(candidate["items"]),
            controls=controls,
            balance=sum(x["balance"] for x in controls.values()),
        )
        if candidate["items"]:
            result["sample"] = [
                book["items"][0]["local"],
                candidate["items"][0]["local"],
            ]
    except ValueError as exc:
        result["blocked"] = str(exc)
    return result


def price(firm):
    # Simulated one-off implementation fee, with credit for prior supplier cleansing.
    return 1_000_000 if "vendor" in firm.cleansing else 2_000_000


def verify_opening(firm, t):
    book = firm.register
    opening = balance(book)
    if book["period"] != t - 1 or opening != round(
        -firm.ledger.balance("trade_payable") * SCALE
    ):
        raise ValueError("Invoice register differs from opening ledger or period")
    if book["owner"] != LEGACY and book["owner"] not in {
        o.key for o in firm.live_options(t - 1)
    }:
        raise ValueError("Invoice owner is unavailable")
    for row in book["items"]:
        if (
            not row["ref"].startswith(f"{firm.key}-{periods.code(row['period'])}-")
            or not (book.get("first_period", 1) if "unverified" in book else t - 2) <= row["period"] < t
        ):
            raise ValueError("Invoice belongs to a different firm or period")
        if row["due"] != day(row["period"] + 2):
            raise ValueError("Check final due date")
    if "workforce" in book:
        from . import ap_migration

        ap_migration.validate(firm, t)
    return opening


def view(firm, t, commands):
    book = firm.register
    from . import ap_migration, productivity, purchasing, sales

    return dict(
        **(
            {"stock": purchasing.view(book["stock"], commands)}
            if "stock" in book
            else {}
        ),
        **({"sales": sales.view(book, commands)} if "sales" in book else {}),
        **(
            {"people": productivity.view(firm, t, commands)}
            if "guide_access" in book
            else {}
        ),
        **(ap_migration.view(firm, commands) if "workforce" in book else {}),
        owner=book["owner"],
        **(
            {"delivery": receipt_delivery.view(firm, t, commands)}
            if "delivery" in book
            else {}
        ),
        balance=balance(book),
        items=[
            dict(
                ref=r["ref"],
                supplier=r["supplier"],
                due=r["due"],
                amount=r["accepted"],
                balance=outstanding(r),
                local=r["local"],
            )
            for r in book["items"]
        ],
        cost=price(firm),
        planned=next(
            (
                c["choice"]
                for c in commands
                if c["op"] in ("model_ap_transfer", "model_ap_parallel")
            ),
            None,
        ),
        targets=[
            dict(
                key=k,
                live=firm.options[k].go_live,
                ready=firm.options[k].go_live <= t,
                trials=[trial(book, k, v) for v in (False, True)],
            )
            for k in portfolio.ERP
            if k in firm.options
            and k != book["owner"]
            and k not in book.get("migration", {}).get("retired", [])
        ],
    )


def authorize(firm, t, target):
    if (
        not firm.register
        or target not in portfolio.ERP
        or target == firm.register["owner"]
        or target not in {o.key for o in firm.live_options(t)}
    ):
        raise DecisionError("Choose a different live ERP for invoice transfer.")
    check = trial(firm.register, target, True)
    if "blocked" in check:
        raise DecisionError(check["blocked"])
    check["fee"] = price(firm)
    return check


def recognize(book, r, t):
    vendor = next(v for v in book["suppliers"] if v["id"] == r["supplier"])
    ref = r["ref"]
    return dict(
        ref=ref,
        supplier=vendor["id"],
        issued=day(t),
        period=t,
        due=day(t + 2),
        order="PO-" + ref,
        receipt="GR-" + ref,
        ordered=r["ordered"],
        received=r["received"],
        unit="unit",
        currency="USD",
        accepted=r["accepted"],
        payments=[],
        local=encode(book["owner"], vendor, ref, r["accepted"], r["received"]),
    )


def allocate(row, t, cents, owner):
    key = f'PAY-{periods.posting(t)}-{row["ref"]}'
    if any(p["id"] == key for p in row["payments"]):
        raise ValueError("Duplicate payment")
    if type(cents) is not int or not 0 < cents <= outstanding(row):
        raise ValueError("Invalid payment amount")
    p = dict(
        id=key,
        invoice=row["ref"],
        amount=cents,
        paid=day(t),
        currency="USD",
        owner=owner,
        posting=f"AP-{periods.posting(t)}",
    )
    row["payments"].append(p)
    return p


def outstanding(row):
    return row["accepted"] - sum(p["amount"] for p in row["payments"])


def post(ledger, t, recognized, paid):
    value = recognized / SCALE
    ledger.post(
        t,
        "Material receipts",
        [("inventory", value), ("receipt_accrual", -value)],
        "noncash",
        "production",
    )
    ledger.post(
        t,
        "Verified supplier invoices",
        [("receipt_accrual", value), ("trade_payable", -value)],
        "noncash",
        "ap_recognition",
    )
    ledger.post(
        t,
        f"Supplier payments AP-{periods.posting(t)}",
        [("trade_payable", paid / SCALE), ("cash", -paid / SCALE)],
        "operating",
        "ap_payment",
    )


def prepare(firm, t, check):
    book = firm.register
    opening = verify_opening(firm, t)
    payments = []
    for row in book["items"]:
        due = outstanding(row)
        if t == row["period"] + 1:
            due = max(0, row["accepted"] // 2 - (row["accepted"] - due))
        if due:
            payments.append(allocate(row, t, due, book["owner"]))
    book["items"] = [r for r in book["items"] if outstanding(r)]
    event = dict(opening=opening, payments=payments)
    if check:
        # Refresh from the source after this quarter's payments. No stale trial import.
        book, controls = transfer(book, check["target"], True)
        firm.register = book
        event["transfer"] = dict(
            **check,
            final=controls,
            imported=balance(book),
            references=[r["ref"] for r in book["items"]],
        )
    event["owner"] = book["owner"]
    return event


def close(firm, report, event):
    t = report["period"]
    book = firm.register
    recognized = report["settled"]
    paid = sum(p["amount"] for p in event["payments"])
    for r in report["rows"]:
        if r["accepted"]:
            row = recognize(book, r, t)
            book["items"].append(row)
            r.update(due=row["due"], local=row["local"])
    book["period"] = t
    closing = balance(book)
    if event["opening"] + recognized - paid != closing:
        raise ValueError("Invoice movements do not reconcile")
    post(firm.ledger, t, recognized, paid)
    if (
        round(-firm.ledger.balance("trade_payable") * SCALE) != closing
        or abs(firm.ledger.balance("receipt_accrual")) > 1e-9
    ):
        raise ValueError("Supplier accounts differ from register")
    report.update(
        version=3 if "delivery" in book else 2,
        settled=paid,
        credit=dict(
            **event,
            recognized=recognized,
            closing=closing,
            suppliers=reconcile(book),
            open_count=len(book["items"]),
        ),
    )
