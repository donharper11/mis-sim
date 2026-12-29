"""Closed student projections must be repeatable, team-specific and reconciled."""

from copy import deepcopy
import json
from pathlib import Path

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import operations
from app.transformation.company_history import COLUMNS, project
from app.transformation.competition import new_section, run_round
from scripts import company_lab


@pytest.fixture(scope="module")
def records():
    return company_lab.simulate()


def test_empty_and_first_close(records):
    assert project([], "401") == {name: [] for name in COLUMNS}
    first = project(records[:1], "1")
    assert not first["payments"]
    assert all(x["source_round"] == 1 for x in first["events"])
    assert all(x["round_no"] == 1 for rows in first.values() for x in rows)
    assert set(first) == {
        "invoices",
        "round_results",
        "payments",
        "receipt_history",
        "events",
    }


def test_reconciled_projection(records):
    before = deepcopy(records)
    tables = project(records, "1")
    assert before == records
    assert project(json.loads(json.dumps(records)), "1") == tables
    assert all(
        tuple(row) == COLUMNS[name] for name, rows in tables.items() for row in rows
    )
    events = tables["events"]
    assert len({e["event_id"] for e in events}) == len(events)
    assert all(e["source_round"] <= e["round_no"] for e in events)
    for summary in tables["round_results"]:
        t = summary["round_no"]
        batch = [e for e in events if e["round_no"] == t]
        for kind, key in (
            ("invoice", "recognized_cents"),
            ("payment", "paid_cents"),
            ("transfer", "transferred_cents"),
        ):
            assert (
                sum(e["amount_cents"] for e in batch if e["event_type"] == kind)
                == summary[key]
            )
        assert (
            sum(e["minutes"] or 0 for e in batch) + summary["retry_minutes"]
            == summary["total_minutes"]
        )
        assert (
            sum(e["event_type"] == "match" and e["outcome"] == "matched" for e in batch)
            == summary["matched"]
        )
        assert sum(e["event_type"] == "recovery" for e in batch) == summary["recovered"]
    moved = next(e for e in events if e["event_type"] == "transfer")
    linked = [e for e in events if e["invoice_id"] == moved["invoice_id"]]
    assert {e["system"] for e in linked if e["event_type"] == "payment"} == {
        "erp",
        "kingdee",
    }
    assert all(e["source_round"] == 2 for e in linked)
    assert project(records[:3], "1")["events"] == [
        e for e in events if e["round_no"] <= 3
    ]


def test_other_team_and_hidden_fields():
    content = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation
    pack = operations.configure(content, "invoice_operations_v3")["competition"]
    s = new_section(pack, [dict(key=k, name=k) for k in ("401", "402")])
    rec = run_round(s, {})
    for k in rec:
        record = rec[k]
        record["future"] = "not-yet-known"
        record["payables"]["rows"][0]["local"] = {"debug": "not-yet-known"}
        record["payables"]["rows"][0]["observed"] = "not-yet-known"
        data = project([record], k)
        assert "not-yet-known" not in json.dumps(data)
        assert all(x["invoice_id"].startswith(f"INV_{k}_") for x in data["invoices"])
    with pytest.raises(ValueError):
        project([rec["402"]], "401")


@pytest.mark.parametrize(
    "defect",
    [
        "future",
        "duplicate",
        "misdirected",
        "duplicate_transfer",
        "altered_payment",
        "ref",
        "missing",
        "bad_profile",
        "open_round",
        "nested_cell",
        "nonfinite",
    ],
)
def test_broken_reference_invalidates_entire_snapshot(records, defect):
    data = deepcopy(records[:3])
    p = data[-1]["payables"]
    recovered = p["delivery"]["recovered"]
    if defect == "future":
        recovered[0]["period"] = 4
    elif defect == "duplicate":
        recovered.append(deepcopy(recovered[0]))
    elif defect == "misdirected":
        recovered[0]["target"] = "custom_erp"
    elif defect == "duplicate_transfer":
        refs = p["credit"]["transfer"]["references"]
        refs.append(refs[0])
    elif defect == "altered_payment":
        p["credit"]["payments"][0]["id"] = "PAY-3-OTHER"
    elif defect == "ref":
        p["rows"][0]["ref"] = "10-03-001"
    elif defect == "missing":
        del p["credit"]
    elif defect == "nested_cell":
        p["rows"][0]["supplier"] = {"hidden": "data"}
    elif defect == "nonfinite":
        row = data[-1]
        row["firm_score"] = float("nan")
    elif defect == "bad_profile":
        p["version"] = 2
    else:
        data.pop(1)
    with pytest.raises(ValueError):
        project(data, "1")
