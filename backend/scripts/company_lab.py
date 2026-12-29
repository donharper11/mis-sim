"""Offline design 21 exercise. No student identities, live database or external writes."""

import argparse
import csv
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

from app.simulation.content import load_runtime_pack
from app.transformation import operations
from app.transformation.competition_runtime import run_section_competition


def simulate():
    pack = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    )
    content = operations.configure(pack.transformation, "invoice_operations_v3")

    def purchase(key, **addons):
        return dict(
            buy=key,
            rollout="role",
            train=1.0,
            cutover="phased",
            licences=1.0,
            addons=addons,
        )

    decisions = {
        1: [purchase("kingdee", automation=100)],
        3: [dict(ap_transfer="kingdee"), purchase("ai_invoice")],
        4: [purchase("integration")],
        6: [dict(ap_route="manual")],
        7: [dict(ap_route="auto")],
    }
    history = []
    for t in range(1, 8):
        state, results = run_section_competition(
            content,
            [1],
            {1: decisions.get(t, [])},
            {1: "cost_leadership"},
            history[-1] if history else None,
            history,
            t,
        )
        # Cross the JSON persistence boundary before the next round.
        state, results = json.loads(json.dumps([state, results], allow_nan=False))
        history.append(SimpleNamespace(round=t, state=state, results=results))
    return [h.results["1"]["record"] for h in history]


def project(records):
    invoices, payments, rounds, copies = [], [], [], []
    open_items = {}
    paid_ids = set()
    pending = set()
    for t, r in enumerate(records, 1):
        p = r["payables"]
        c, d = p["credit"], p["delivery"]
        if (r["firm"], r["round"], p["period"], p["version"]) != ("1", t, t, 3):
            raise ValueError("Unexpected team, round or profile")
        if c["opening"] != sum(open_items.values()) or d["opening"] != len(pending):
            raise ValueError("Opening balance or queue mismatch")
        for x in c["payments"]:
            ref = x["invoice"]
            if x["id"] in paid_ids or not 0 < x["amount"] <= open_items.get(ref, 0):
                raise ValueError("Invalid payment")
            paid_ids.add(x["id"])
            open_items[ref] -= x["amount"]
            payments.append(
                dict(
                    round_no=t,
                    payment_id=x["id"],
                    invoice_id="INV-" + ref,
                    paying_system=x["owner"],
                    paid_cents=x["amount"],
                    journal=x["posting"],
                )
            )
        m = c.get("transfer")
        if m and (
            m["imported"] != sum(open_items.values())
            or set(m["references"]) != {k for k, v in open_items.items() if v}
        ):
            raise ValueError("Unreconciled transfer")
        for x in p["rows"]:
            ref = x["ref"]
            if ref in open_items or not ref.startswith(f"1-{t:02}-"):
                raise ValueError("Invalid invoice reference")
            open_items[ref] = x["accepted"]
            invoices.append(
                dict(
                    round_no=t,
                    invoice_id="INV-" + ref,
                    order_id="PO-" + ref,
                    receipt_id="GR-" + ref,
                    supplier=x["supplier"],
                    record_system=c["owner"],
                    actor=x["actor"],
                    receipt_path=x["receipt_path"],
                    interruption=x["interruption"] or "none",
                    first_pass=int(x["first"]),
                    staff_minutes=x["minutes"],
                    billed_cents=x["amount"],
                    recognized_cents=x["accepted"],
                    due_date=x.get("due"),
                )
            )
            if x["receipt_path"] == "paper":
                pending.add(ref)
        for x in d["recovered"]:
            pending.remove(x["ref"])
        if pending != {x["ref"] for x in d["pending"]}:
            raise ValueError("Unreconciled receipt queue")
        for status in ("pending", "recovered"):
            for x in d[status]:
                copies.append(
                    dict(
                        round_no=t,
                        receipt_id="GR-" + x["ref"],
                        source_round=x["period"],
                        status=status,
                        reason=x["reason"],
                        destination=x["target"],
                        recovered_via=x.get("via"),
                    )
                )
        if (
            c["closing"] != sum(open_items.values())
            or c["closing"]
            != round(r["balance_sheet"].get("trade_payable", 0) * 100_000_000)
            or sum(x["accepted"] for x in p["rows"]) != c["recognized"]
            or sum(x["amount"] for x in c["payments"]) != p["settled"]
            or sum(x["minutes"] for x in p["rows"]) + d["retry_minutes"] != p["minutes"]
            or sum(x["first"] for x in p["rows"]) != p["matched"]
            or (p["rows"] and p["matched"] / len(p["rows"]) != r["kpis"]["ap_match"])
        ):
            raise ValueError("Closed figures differ from documents")
        rounds.append(
            dict(
                round_no=t,
                record_system=c["owner"],
                host=d["host"],
                receipt_route=d["route"],
                opening_cents=c["opening"],
                paid_cents=p["settled"],
                transferred_cents=m["imported"] if m else 0,
                recognized_cents=c["recognized"],
                closing_cents=c["closing"],
                invoice_count=len(p["rows"]),
                matched=p["matched"],
                retry_minutes=d["retry_minutes"],
                total_minutes=p["minutes"],
                overtime_cents=p["overtime"],
                waiting=len(pending),
                recovered=len(d["recovered"]),
                ap_match=r["kpis"]["ap_match"],
                ap_index=r["kpi_indices"]["ap_match"],
                internal_score=r["perspectives"]["internal"],
                firm_score=r["firm_score"],
            )
        )
    # Nexus infers dates for hyphenated references. Fixture IDs contain no underscores.
    for row in invoices + payments + copies:
        for key, value in row.items():
            if key.endswith("_id") or key == "journal":
                if "_" in value:
                    raise ValueError("Ambiguous document identifier")
                row[key] = value.replace("-", "_")
    return dict(
        invoices=invoices,
        payments=payments,
        receipt_history=copies,
        round_results=rounds,
    )


def export(path):
    tables = project(simulate())
    path.mkdir(parents=True, exist_ok=False)
    with sqlite3.connect(path / "company.sqlite") as db:
        for name, rows in tables.items():
            fields = list(rows[0])
            with (path / (name + ".csv")).open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            types = {int: "INTEGER", float: "REAL", str: "TEXT"}
            columns = ", ".join(
                key
                + " "
                + types[next(type(x[key]) for x in rows if x[key] is not None)]
                for key in fields
            )
            db.execute(f"CREATE TABLE {name} ({columns})")
            db.executemany(
                f"INSERT INTO {name} VALUES ({','.join(':'+key for key in fields)})",
                rows,
            )
            print(name, len(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output", type=Path, help="new folder for the synthetic firm's reports"
    )
    export(parser.parse_args().output)
