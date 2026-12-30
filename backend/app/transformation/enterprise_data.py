"""Invoice exercise v1. Shared field definitions for teaching and future document import.

This is a schema, not a second copy of a company's transactions. Identifiers are
local to a team. Callers supply one instance and one team per validation batch.
"""

from __future__ import annotations

from datetime import date
from dataclasses import dataclass

from app.transformation.operations import (
    INHERITED,
    PRODUCTS,
    SETTING,
    SALES_PROFILES,
    catalogue_for,
)


@dataclass(frozen=True)
class Record:
    name: str
    purpose: str
    fields: dict[str, str]


# A reference names the target record, whose key is always the text field "id".
# Quantities are positive integer thousandths. Currency amounts are integer cents.
RECORDS = {
    "supplier": Record(
        "Supplier",
        "Identify the company to pay and its agreed terms.",
        dict(name="text", currency="currency", terms="text", active="flag"),
    ),
    "item": Record(
        "Material",
        "Convert a supplier pack to the agreed stock unit.",
        dict(description="text", unit="text", units_per_pack="positive"),
    ),
    "order_line": Record(
        "Purchase order line",
        "Record the agreed quantity and price for one material.",
        dict(
            order_id="text",
            supplier="supplier",
            item="item",
            issued="date",
            quantity="quantity",
            unit_price="positive_money",
            currency="currency",
        ),
    ),
    "receipt": Record(
        "Goods receipt",
        "Link each accepted delivery to the line ordered.",
        dict(
            order_line="order_line", received="date", accepted="quantity", unit="text"
        ),
    ),
    "invoice": Record(
        "Supplier invoice",
        "Check a single-line bill against the order and deliveries.",
        dict(
            reference="text",
            supplier="supplier",
            order_line="order_line",
            billed="quantity",
            unit_price="positive_money",
            net="money",
            tax="money",
            gross="money",
            currency="currency",
            due="date",
            status="text",
        ),
    ),
    "payment": Record(
        "Payment allocation",
        "Apply an amount once to a specific invoice.",
        dict(
            payment_id="text",
            invoice="invoice",
            amount="positive_money",
            currency="currency",
            paid="date",
            posting="text",
        ),
    ),
    "copy": Record(
        "System record",
        "Track local identifiers, ownership and the last successful update.",
        dict(
            record_type="text",
            business_id="text",
            system="text",
            local_id="text",
            owner="flag",
            version="positive",
            captured="date",
            effective="date",
            source="text",
            quality="text",
        ),
    ),
    "decision": Record(
        "Invoice decision",
        "Explain the evidence, authority and work behind an action.",
        dict(
            invoice="invoice",
            period="positive",
            activity="text",
            actor="text",
            evidence="text",
            rule="text",
            authority="text",
            recommendation="text",
            action="text",
            minutes="count",
            outcome="text",
        ),
    ),
}
TYPES = {
    "text": "Text",
    "currency": "Three-letter currency code",
    "flag": "Yes or no",
    "quantity": "Thousandths of a unit",
    "money": "Cents",
    "positive_money": "Positive amount in cents",
    "date": "Year-month-day",
    "count": "Whole number",
    "positive": "Positive whole number",
}


FIELD_NAMES = {
    "id": "Record ID",
    "payment_id": "Payment ID",
    "order_id": "Purchase order ID",
    "local_id": "System ID",
    "business_id": "Company record ID",
    "accepted": "Accepted quantity",
    "billed": "Quantity billed",
    "due": "Due date",
    "reference": "Supplier reference",
    "net": "Amount before tax",
    "gross": "Amount including tax",
    "posting": "Journal reference",
    "paid": "Payment date",
    "owner": "Authoritative copy",
}


def reference(content):
    """An allowlisted reference. Never serialize team facts, aliases or hidden errors."""
    assets = {row["key"]: row["name"] for row in content["baseline"]["assets"]}
    names = {**assets, **{k: v["name"] for k, v in content["options"].items()}}
    result = {
        "version": content["competition"][SETTING],
        "records": [
            dict(
                key=k,
                name=r.name,
                purpose=r.purpose,
                fields=[
                    dict(
                        key=name,
                        label=FIELD_NAMES.get(
                            name, name.replace("_", " ").capitalize()
                        ),
                        format="Link to " + RECORDS[kind].name.lower()
                        if kind in RECORDS
                        else TYPES[kind],
                    )
                    for name, kind in {"id": "text", **r.fields}.items()
                ],
            )
            for k, r in RECORDS.items()
        ],
        "systems": [
            dict(
                key=key,
                name=names[key],
                role=product.role,
                inherited=key in INHERITED,
                records=[RECORDS[r].name for r in product.records],
                requires=[names[k] for k in product.requires],
                **({"requirements": [[names[k] for k in group] for group in
                                     content["competition"]["options"][key]["requires_live"]]}
                   if content["competition"].get("enterprise_catalogue") and key not in INHERITED else {}),
            )
            for key, product in {
                **INHERITED,
                **catalogue_for(content["competition"]),
            }.items()
        ],
    }

    if result["version"] in SALES_PROFILES:
        from .sales import COLUMNS

        for key, name, purpose in (
            (
                "customer_orders",
                "Customer order and shipment",
                "Trace each order across rounds. Match shipment ID to the customer invoice. Remaining units can carry forward once.",
            ),
            (
                "sales_invoices",
                "Customer invoice",
                "Subtract damage credits from the shipped value. Match the invoice ID to a later payment.",
            ),
            (
                "collections",
                "Customer collection",
                "Trace a customer's cash payment to one sales invoice.",
            ),
        ):
            fields = []
            for field in COLUMNS[key]:
                kind = (
                    "USD cents"
                    if field.endswith("_cents")
                    else "Thousandths of a unit"
                    if field.endswith("_milli")
                    else "Round number"
                    if field in ("origin", "period", "due_period")
                    else "Text"
                )
                fields.append(
                    dict(
                        key=field,
                        label=field.replace("_", " ").capitalize(),
                        format=kind,
                    )
                )
            result["records"].append(
                dict(key=key, name=name, purpose=purpose, fields=fields)
            )
            for system in result["systems"]:
                if system["key"] in ("erp", "kingdee", "custom_erp", "sap", "netsuite", "sql_server", "oracle_db", "mysql", "salesforce", "hubspot") or (
                    system["key"] == "integration" and key == "customer_orders"
                ):
                    system["records"].append(name)
    return result


def _valid(kind, value):
    if kind == "date":
        try:
            return (
                isinstance(value, str)
                and date.fromisoformat(value).isoformat() == value
            )
        except ValueError:
            return False
    if kind == "currency":
        return (
            isinstance(value, str)
            and len(value) == 3
            and value.isascii()
            and value.isalpha()
            and value.isupper()
        )
    if kind == "flag":
        return type(value) is bool
    if kind == "text" or kind in RECORDS:
        return isinstance(value, str) and bool(value.strip()) and value == value.strip()
    return type(value) is int and value >= (0 if kind in {"money", "count"} else 1)


def validate_snapshot(records):
    """Validate one complete current snapshot before an import. No writes or implied repairs."""
    if not isinstance(records, dict):
        raise ValueError("Expected a set of business records")
    unknown = set(records) - RECORDS.keys()
    if unknown:
        raise ValueError("Unknown document type")
    index = {kind: {} for kind in RECORDS}
    for kind, rows in records.items():
        if not isinstance(rows, list):
            raise ValueError(f"Expected a list of {kind} records")
        fields = {"id": "text", **RECORDS[kind].fields}
        for row in rows:
            if not isinstance(row, dict) or set(row) != set(fields):
                raise ValueError(f"Missing or extra {kind} fields")
            for key, typ in fields.items():
                if not _valid(typ, row[key]):
                    raise ValueError(f"Invalid {kind}.{key}")
            if row["id"] in index[kind]:
                raise ValueError(f"Duplicate {kind} ID")
            index[kind][row["id"]] = row
    for kind, rows in index.items():
        for row in rows.values():
            for key, typ in RECORDS[kind].fields.items():
                if typ in index and row[key] not in index[typ]:
                    raise ValueError(f"Unresolved {kind}.{key}")
    accepted, paid, invoices, allocations, aliases, owners = (
        {},
        {},
        set(),
        set(),
        set(),
        set(),
    )
    for receipt in index["receipt"].values():
        line = index["order_line"][receipt["order_line"]]
        if receipt["unit"] != index["item"][line["item"]]["unit"]:
            raise ValueError("Convert receipt to the stock unit first")
        accepted[line["id"]] = accepted.get(line["id"], 0) + receipt["accepted"]
        if accepted[line["id"]] > line["quantity"]:
            raise ValueError("Excess delivery needs review")
    for inv in index["invoice"].values():
        identity = (inv["supplier"], inv["reference"])
        if identity in invoices:
            raise ValueError("Duplicate supplier invoice")
        invoices.add(identity)
        line = index["order_line"][inv["order_line"]]
        if line["supplier"] != inv["supplier"] or line["currency"] != inv["currency"]:
            raise ValueError("Invoice supplier or currency differs from order")
        if (
            inv["net"] + inv["tax"] != inv["gross"]
            or (inv["billed"] * inv["unit_price"] + 500) // 1000 != inv["net"]
        ):
            raise ValueError("Invoice totals do not reconcile")
    payment_refs = set()
    for payment in index["payment"].values():
        invoice = index["invoice"][payment["invoice"]]
        allocation = (payment["posting"], invoice["id"])
        ref = (payment["payment_id"], invoice["id"])
        if allocation in allocations or ref in payment_refs:
            raise ValueError("Duplicate payment posting")
        payment_refs.add(ref)
        allocations.add(allocation)
        paid[invoice["id"]] = paid.get(invoice["id"], 0) + payment["amount"]
        if (
            payment["currency"] != invoice["currency"]
            or paid[invoice["id"]] > invoice["gross"]
        ):
            raise ValueError("Check payment currency or excess payment")
    systems = {**INHERITED, **PRODUCTS}
    represented = set()
    for copy in index["copy"].values():
        key = (copy["record_type"], copy["business_id"])
        alias = (copy["system"], key[0], copy["local_id"])
        if key[0] == "copy" or key[1] not in index.get(key[0], {}):
            raise ValueError("Unknown business record")
        system = systems.get(copy["system"])
        if not system or key[0] not in system.records:
            raise ValueError("System does not support this record")
        represented.add(key)
        if alias in aliases or (copy["owner"] and key in owners):
            raise ValueError("Conflicting alias or owner")
        aliases.add(alias)
        if copy["owner"]:
            owners.add(key)
    if represented != owners:
        raise ValueError("A copied record needs an authoritative owner")
