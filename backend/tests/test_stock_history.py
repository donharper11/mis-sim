"""The student warehouse ledger records observations independently of AP."""

import csv
import io
import json
import zipfile
from copy import deepcopy

import pytest

from app.transformation import company_snapshot
from app.transformation.company_history import STOCK_COLUMNS, project
from test_ap_finance import firm  # noqa: F401
from test_workforce_history import history  # noqa: F401


@pytest.fixture
def records(history):  # noqa: F811
    # One signed receipt of 1.000, recorded as 1.050. Cost 101 cents.
    # Carry 0.400 raw and 0.270 finished into a second-quarter count.
    for t, record in enumerate(history[:2], 1):
        first = t == 1
        p = record["payables"]
        if first:
            p["rows"][0]["warehouse_milli"] = 1050
        else:
            p["delivery"]["route"] = "integration"
        p["version"] = 5
        p["stock"] = dict(
            period=t,
            opening_milli=0 if first else 450,
            received_milli=1050 if first else 0,
            issued_milli=600 if first else 400,
            recorded_milli=450 if first else 0,
            counted=not first,
            variance_milli=None if first else -50,
            finished_open_milli=0 if first else 270,
            produced_milli=540 if first else 360,
            sold_milli=270 if first else 630,
            finished_milli=270 if first else 0,
            raw_cents=40 if first else 0,
            finished_cents=30 if first else 0,
            issued_cents=61 if first else 40,
            cogs_cents=31 if first else 70,
            short_milli=0,
            flex_milli=0,
            count_cost=0 if first else 250_000,
            route="manual" if first else "connected",
            received_cents=101 if first else 0,
            raw_milli=400 if first else 0,
            hidden="private",
        )
        record["ops"] = dict(
            production=0.54 if first else 0.36, sold=0.27 if first else 0.63
        )
        record["balance_sheet"]["inventory"] = (70 if first else 0) / 100_000_000
        record["income_statement"] = dict(
            materials_cogs=p["stock"]["cogs_cents"] / 100_000_000
        )
    return history[:2]


def _snapshot(records, **flags):
    return company_snapshot.snapshot(
        records,
        team_id="F",
        instance_id=1,
        section_id=1,
        started_at=None,
        pack_digest="fixture",
        **flags,
    )


def test_versioned_stock_table(records):
    before = deepcopy(records)
    empty = _snapshot([], workforce=True, stock=True)
    assert empty["schema_version"] == 3
    assert all(not table["rows"] for table in empty["tables"])
    assert any(t["key"] == "stock" for t in empty["tables"])
    assert all(t["key"] != "stock" for t in _snapshot([], workforce=True)["tables"])
    with pytest.raises(ValueError):
        _snapshot(records, workforce=True, stock=False)
    prefix = _snapshot(records[:1])
    assert prefix["schema_version"] == 3
    snapshot = _snapshot(records)
    assert snapshot == _snapshot(records, workforce=True, stock=True)
    assert "raw_milli" not in json.dumps(snapshot) and "private" not in json.dumps(
        snapshot
    )
    data = project(records, "F")
    assert all(
        tuple(row) == STOCK_COLUMNS[key] for key, rows in data.items() for row in rows
    )
    assert data["invoices"][0]["warehouse_milli"] == 1050
    assert (
        next(e for e in data["events"] if e["event_type"] == "receipt")[
            "quantity_milli"
        ]
        == 1000
    )
    assert data["stock"][0]["variance_milli"] is None
    assert data["stock"][1]["variance_milli"] == -50
    assert data["stock"][0] == project(records[:1], "F")["stock"][0]
    payload, _, _ = company_snapshot.download(snapshot)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        stock = archive.read("stock.csv")
        assert stock == company_snapshot.download(snapshot, "stock")[0]
        rows = list(csv.DictReader(io.StringIO(stock.decode())))
        assert [row["variance_milli"] for row in rows] == ["", "-50"]
    assert records == before


@pytest.mark.parametrize(
    "field",
    [
        "opening_milli",
        "received_milli",
        "issued_milli",
        "recorded_milli",
        "variance_milli",
        "finished_open_milli",
        "produced_milli",
        "sold_milli",
        "finished_milli",
        "raw_cents",
        "finished_cents",
        "issued_cents",
        "cogs_cents",
        "count_cost",
        "flex_milli",
        "received_cents",
    ],
)
def test_rejects_movement_discrepancy(records, field):
    records[1]["payables"]["stock"][field] += 1
    with pytest.raises(ValueError):
        project(records, "F")


@pytest.mark.parametrize(
    "defect", ["premature", "route", "inventory", "cost", "receipt", "flag"]
)
def test_rejects_inconsistent_evidence(records, defect):
    r = records[0]
    p = r["payables"]
    if defect == "premature":
        p["stock"]["variance_milli"] = -50
    elif defect == "route":
        p["stock"]["route"] = "connected"
    elif defect == "inventory":
        r["balance_sheet"]["inventory"] = 0
    elif defect == "cost":
        r["income_statement"]["materials_cogs"] = 0
    elif defect == "receipt":
        p["rows"][0]["warehouse_milli"] = 1000
    else:
        p["stock"]["counted"] = 0
    with pytest.raises(ValueError):
        _snapshot(records)
