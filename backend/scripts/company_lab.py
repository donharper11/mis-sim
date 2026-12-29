"""Offline design 21 exercise. No student identities, live database or external writes."""

import argparse
import csv
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

from app.simulation.content import load_runtime_pack
from app.transformation import company_history, operations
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
    """Retain the original four-table lab exercise."""
    tables = company_history.project(records, "1")
    return {
        name: tables[name]
        for name in ("invoices", "payments", "receipt_history", "round_results")
    }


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
