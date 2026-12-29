"""Joined market, warehouse, AR, cash and student evidence tests for v6."""

from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import operations as ops, receipt_delivery, company_snapshot
from app.transformation.competition import (
    new_section,
    run_round,
    section_from_state,
    section_to_state,
)
from app.transformation.invoice_register import SCALE

CLEAR = {**dict.fromkeys(receipt_delivery.BASE_RISK, False), "integration": None}


@pytest.fixture(scope="module")
def company():
    content = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation
    return new_section(
        ops.configure(content, ops.SALES_PROFILE)["competition"],
        [dict(key="1", name="Ampfield Energy", strategy="cost_leadership")],
    )


def step(s, *decisions, **faults):
    return run_round(
        s, {"1": list(decisions)}, {"1": {"receipt_conditions": {**CLEAR, **faults}}}
    )["1"]


def reload(s):
    return section_from_state(
        s.pack,
        json.loads(json.dumps(section_to_state(s))),
        records_by_team={"1": deepcopy(s.teams[0].records)},
    )


def snapshot(records):
    return company_snapshot.snapshot(
        records,
        section_id=1,
        instance_id=2,
        team_id=1,
        started_at=datetime(2026, 1, 1),
        pack_digest="order-lab",
    )


@pytest.fixture(scope="module")
def connected(company):
    s = deepcopy(company)
    step(s, dict(buy="kingdee", addons={"automation": 100}), dict(ap_staff="lean"))
    step(s)
    step(s, dict(ap_parallel="kingdee"), dict(buy="integration"))
    step(s, dict(ap_transfer="kingdee"), dict(ap_staff="support"))
    step(s)
    return s


def test_credit_ownership_and_replay(company):
    s = deepcopy(company)
    ordered = shipped = cancelled = net = paid = 0
    invoices = {}
    cash = set()
    for t in range(1, 11):
        if t == 5:
            s = reload(s)
        r = step(s)
        p = r["payables"]
        flow = p["sales"]
        assert flow["ordered_milli"] == round(
            sum(r["demand_by_segment"].values()) * 1000
        )
        ordered += flow["ordered_milli"]
        shipped += flow["shipped_milli"]
        cancelled += flow["cancelled_milli"]
        assert ordered == shipped + cancelled + flow["open_milli"]
        assert flow["shipped_milli"] == p["stock"]["sold_milli"]
        assert not any(x["category"] == "revenue" for x in r["ledger_entries"])
        assert r["balance_sheet"]["balanced"] and r["cash_flow"]["reconciles"]
        for payment in flow["collections"]:
            ref = payment["invoice_id"]
            assert ref not in cash
            cash.add(ref)
            assert invoices[ref]["net_cents"] == payment["amount_cents"]
            assert invoices[ref]["due_period"] <= t
            paid += payment["amount_cents"]
        for invoice in flow["invoices"]:
            assert invoice["invoice_id"] not in invoices
            invoices[invoice["invoice_id"]] = invoice
            net += invoice["gross_cents"] - invoice["credit_cents"]
        if t == 1:
            assert paid == 0 and net > 0
        assert (
            net - paid
            == flow["closing_cents"]
            == round(r["balance_sheet"]["trade_receivable"] * SCALE)
        )
    assert cancelled > 0
    report = snapshot(s.teams[0].records)
    assert report["schema_version"] == 4
    assert report["controls"]["receivable_cents"] == net - paid


def test_same_demand_service_failure_and_followup(connected):
    saved = snapshot(connected.teams[0].records)
    s = reload(connected)
    normal = step(s)
    assert snapshot(s.teams[0].records[:5]) == saved
    assert step(reload(connected)) == normal
    standard = normal["payables"]["sales"]
    followup = step(reload(connected), dict(collections="followup"))["payables"][
        "sales"
    ]
    failed = step(reload(connected), integration="failed")["payables"]["sales"]
    assert standard["connected"] and not failed["connected"]
    assert failed["ordered_milli"] == standard["ordered_milli"]
    assert failed["shipped_milli"] < standard["shipped_milli"]
    assert failed["returned_milli"] > standard["returned_milli"]
    assert failed["collected_cents"] == standard["collected_cents"]
    assert standard["invoices"] == followup["invoices"]
    assert standard["overdue_cents"] > 0 and followup["overdue_cents"] == 0
    assert followup["fee_cents"] == 250000
    assert (
        followup["collected_cents"] - standard["collected_cents"]
        == standard["overdue_cents"]
    )


@pytest.mark.parametrize("field", ["rows", "invoices", "collections", "ledger"])
def test_corrupted_sales_prefix_refused(connected, field):
    records = deepcopy(connected.teams[0].records)
    last = records[-1]
    if field == "ledger":
        entries = last["ledger_entries"]
        entries.append(next(e for e in entries if e["category"] == "ar_collection"))
    else:
        rows = last["payables"]["sales"][field]
        rows.append(rows[0])
    with pytest.raises(ValueError):
        snapshot(records)


def test_invalid_receivable_is_atomic(connected):
    s = reload(connected)
    s.teams[0].register["sales"]["items"][0]["net_cents"] += 1
    before = section_to_state(s)
    with pytest.raises(ValueError):
        step(s)
    assert section_to_state(s) == before
