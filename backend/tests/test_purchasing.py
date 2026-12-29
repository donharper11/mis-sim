"""E3 paired runs and P4 substitution audit against the original Finance pilot."""

from copy import deepcopy
import json
from pathlib import Path

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import (
    operations as ops,
    receipt_delivery,
    purchasing,
    ap_finance,
)
from app.transformation.competition import (
    new_section,
    run_round,
    section_to_state,
    section_from_state,
)
from app.transformation.invoice_register import SCALE, prepare
from app.transformation.company_history import project

CLEAR = {**dict.fromkeys(receipt_delivery.BASE_RISK, False), "integration": None}


@pytest.fixture(scope="module")
def content():
    return load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation


def company(content, profile=ops.STOCK_PROFILE):
    return new_section(
        ops.configure(content, profile)["competition"],
        [dict(key="1", name="Firm1", strategy="cost_leadership")],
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


def test_980_signed_goods_invoice_and_correction(content):
    firm = company(content).teams[0]
    event = prepare(firm, 1, None)
    delivery = receipt_delivery.Delivery(firm, 1, None, CLEAR)
    inputs = dict(
        period=1,
        firm="1",
        suppliers={},
        required=700,
        caps={},
        sources={},
        uptime=1,
        quality=1,
        policy="review",
        delivery=delivery,
    )
    supplier = firm.register["suppliers"][0]["id"]
    report = purchasing.settle(
        firm,
        1,
        [(supplier, 1000000, 980000, 1960000, 1000000)],
        dict(production=700, flex_up=0),
        700,
        1,
        0,
        0,
        False,
        inputs,
    )
    (row,) = report["rows"]
    assert (row["amount"], row["accepted"], row["issue"]) == (
        2000000,
        1960000,
        "Quantity",
    )
    assert report["stock"]["recorded_milli"] == 300000
    assert report["stock"]["variance_milli"] is None
    ap_finance.close(
        firm, report, event, dict(completed=[row["ref"]], remaining=[], staff_cost=0)
    )
    assert report["credit"]["closing"] == 1960000
    assert round(firm.ledger.balance("inventory") * SCALE) == 1960000
    assert report["stock"]["raw_cents"] == 560000
    assert report["stock"]["issued_cents"] == 1400000


def test_count_changes_next_order_only(content):
    base = company(content)
    step(base)
    counted = reload(base)
    before = step(base)["payables"]["stock"]
    after = step(counted, dict(stock_count="count"))["payables"]["stock"]
    assert before["variance_milli"] is None and after["variance_milli"] < 0
    assert before["recorded_milli"] + after["variance_milli"] == after["recorded_milli"]
    for k in ("raw_cents", "issued_milli", "sold_milli", "cogs_cents"):
        assert before[k] == after[k]
    assert (
        step(counted)["payables"]["stock"]["received_milli"]
        > step(base)["payables"]["stock"]["received_milli"]
    )


def test_same_delivery_different_observations(content):
    s = company(content)
    step(s, dict(buy="kingdee"))
    step(s)
    step(s, dict(ap_parallel="kingdee"), dict(buy="integration"))
    step(s, dict(ap_transfer="kingdee"))
    step(s, dict(stock_count="count"))
    results = [
        step(reload(s), integration=issue)["payables"] for issue in (None, "failed")
    ]
    good, failed = [p["stock"] for p in results]
    assert good["route"] == "connected"
    assert good["received_milli"] < failed["received_milli"]
    assert good["received_cents"] == failed["received_cents"]
    assert good["issued_milli"] == failed["issued_milli"]
    assert not results[0]["delivery"]["pending"] and results[1]["delivery"]["pending"]


def test_ten_quarter_material_and_cash_controls(content):
    totals = []
    for profile in (ops.WORKFORCE_PROFILE, ops.STOCK_PROFILE):
        s = company(content, profile)
        inventory = raw = finished = 0
        previous = s.teams[0].ledger.balance("cash")
        receipts = paid = expense = spot = 0
        for t in range(1, 11):
            if t == 5:
                s = reload(s)
            r = step(s)
            p = r["payables"]
            book = s.teams[0]
            ops_row = r["ops"]
            ledger = book.ledger
            lines = ledger.round_entries(t)

            def cash(kind):
                return round(
                    -sum(e["cash_effect"] for e in lines if e["category"] == kind)
                    * SCALE
                )

            assert r["balance_sheet"]["balanced"] and r["cash_flow"]["reconciles"]
            assert cash("ap_payment") == p["settled"]
            assert cash("production") == 0
            assert cash("flex") == round(ops_row["flex_cost"] * SCALE)
            assert (
                abs(
                    r["balance_sheet"]["cash"] - previous - r["cash_flow"]["net_change"]
                )
                < 1e-6
            )
            previous = r["balance_sheet"]["cash"]
            received = sum(row["accepted"] for row in p["rows"])
            assert received == p["credit"]["received_cents"]
            cogs = round(r["income_statement"]["materials_cogs"] * SCALE)
            receipts += received
            paid += cash("ap_payment")
            expense += cogs
            assert (
                receipts - paid
                == p["credit"]["accrual_closing"] + p["credit"]["closing"]
            )
            if profile == ops.WORKFORCE_PROFILE:
                assert "stock" not in p
                assert round(ops_row["production_cost"] * SCALE) == received
                continue
            st = p["stock"]
            raw += sum(x["received"] for x in p["rows"]) - st["issued_milli"]
            finished += st["produced_milli"] - st["sold_milli"]
            inventory += received - cogs
            assert min(raw, finished, inventory) >= 0
            assert raw == book.register["stock"]["raw_milli"]
            assert finished == st["finished_milli"]
            assert (
                inventory
                == st["raw_cents"] + st["finished_cents"]
                == round(ledger.balance("inventory") * SCALE)
            )
            assert round(ops_row["production_cost"] * SCALE) == st["issued_cents"]
            flex = sum(x["accepted"] for x in p["rows"] if x["supplier"] == "flex")
            spot += flex
            plant = s.pack["constants"]["plant"]
            assert cash("flex") == round(flex * plant["flex_material_premium"]) + round(
                ops_row["flex_up"] * plant["flex_overtime_per_unit"] * SCALE
            )
        project(s.teams[0].records, "1")
        totals.append((receipts, paid, expense, spot))
    assert totals[1][3] > 0 and totals[0][0] != totals[1][0]
    print("P4 receipts / paid / COGS / v5 spot cents", totals)


def test_finished_goods_carry_to_next_sale(content):
    s = new_section(
        ops.configure(content, ops.STOCK_PROFILE)["competition"],
        [
            dict(key=str(i + 1), name="Firm" + str(i), strategy="cost_leadership")
            for i in range(3)
        ],
    )
    # The forecast overshoots sales beyond the plant's downward flex limit.
    s.teams[0].last_demand = 5000
    first = step(s)["payables"]["stock"]
    assert first["finished_cents"] > 0 and first["raw_cents"] > 0
    second = step(reload(s))["payables"]["stock"]
    assert second["finished_open_milli"] == first["finished_milli"] > 0
    assert second["sold_milli"] > second["produced_milli"]
    assert (
        first["finished_cents"] + second["issued_cents"]
        == second["cogs_cents"] + second["finished_cents"]
    )
