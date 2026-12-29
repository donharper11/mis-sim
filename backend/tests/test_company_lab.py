import csv
import sqlite3
from copy import deepcopy
import pytest
from scripts import company_lab as lab


@pytest.fixture(scope="module")
def records():
    return lab.simulate()


def test_lab_roundtrip(records, tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "simulate", lambda: records)
    path = tmp_path / "lab"
    lab.export(path)
    with sqlite3.connect(path / "company.sqlite") as db:
        for table in ("invoices", "payments", "receipt_history", "round_results"):
            with (path / (table + ".csv")).open() as f:
                rows = list(csv.DictReader(f))
            assert (
                len(rows)
                == db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                > 0
            )
            assert all(
                "-" not in value
                for row in rows
                for k, value in row.items()
                if k.endswith("_id") or k == "journal"
            )
        assert db.execute(
            "SELECT count(*) FROM payments LEFT JOIN invoices USING(invoice_id) WHERE invoices.round_no IS NULL"
        ).fetchone() == (0,)
        assert db.execute(
            "SELECT count(*) FROM receipt_history LEFT JOIN invoices USING(receipt_id) WHERE invoices.round_no IS NULL"
        ).fetchone() == (0,)
        assert db.execute(
            "SELECT count(*) FROM round_results WHERE opening_cents + recognized_cents - paid_cents <> closing_cents"
        ).fetchone() == (0,)
        assert (
            db.execute(
                "SELECT count(*) FROM round_results WHERE ap_match > 0 AND ap_index=0"
            ).fetchone()[0]
            > 0
        )


@pytest.mark.parametrize(
    "defect", ["firm", "payment", "amount", "transfer", "queue", "score"]
)
def test_bad_snapshot_rejected(records, defect):
    data = deepcopy(records)
    row = data[2]
    p = row["payables"]
    if defect == "firm":
        row["firm"] = "other"
    elif defect == "payment":
        p["credit"]["payments"].append(p["credit"]["payments"][0])
    elif defect == "amount":
        p["rows"][0]["accepted"] += 1
    elif defect == "transfer":
        p["credit"]["transfer"]["imported"] += 1
    elif defect == "queue":
        p["delivery"]["opening"] += 1
    else:
        row["kpis"]["ap_match"] = 1
    with pytest.raises(ValueError):
        lab.project(data)
