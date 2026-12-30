"""V9 customer quotes and prior-close supplier payment evidence."""

from copy import deepcopy
import json

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import fulfillment, operations, purchasing, sales
from app.transformation.competition import (
    OPENING_COMPANY_NAMES,
    new_section,
    run_round,
    section_from_state,
    section_to_state,
)
from app.transformation.invoice_register import SCALE
from scripts.e6_calibration import PACK, STRATEGIES


@pytest.fixture(scope="module")
def content():
    return load_runtime_pack(PACK).transformation


def classroom(content, profile=operations.CONTROL_PROFILE):
    pack = operations.configure(content, profile)["competition"]
    return new_section(
        pack,
        [
            dict(key=str(i), name=OPENING_COMPANY_NAMES[i], strategy=STRATEGIES[i])
            for i in range(3)
        ],
    )


def test_obligations_include_previously_late_and_unverified():
    def close(amount, paid=0, late=0):
        credit = dict(payments=[dict(amount=paid)] if paid else [], late_cents=late)
        return dict(
            payables=dict(credit=credit, rows=[dict(accepted=amount)], settled=paid)
        )

    history = [close(101)]
    assert (
        purchasing.payment_standing([]) == purchasing.payment_standing(history) == 0.25
    )
    history.append(close(200, 40, 10))
    assert purchasing.payment_standing(history) == 0.8
    # 51 cents from the first receipt, plus 100 from the second, plus 10 in arrears.
    history.append(close(700, 140, 21))
    assert purchasing.payment_standing(history) == pytest.approx(140 / 161)
    history[-1]["payables"]["credit"]["late_cents"] = 0
    with pytest.raises(ValueError, match="installments"):
        purchasing.payment_standing(history)


def test_lean_and_support_supplier_effect_lags_a_quarter(content):
    def path(staff):
        section = classroom(content)
        choice = {f.key: [dict(ap_staff=staff)] for f in section.teams}
        return [run_round(section, choice)["0"] for _ in range(4)]

    lean, support = path("lean"), path("support")
    assert lean[2]["payables"]["credit"]["late_cents"] > 0
    assert support[2]["payables"]["credit"]["late_cents"] == 0
    assert (
        lean[2]["supplier_evidence"]["payment"]
        == support[2]["supplier_evidence"]["payment"]
        == 1
    )
    assert (
        lean[3]["supplier_evidence"]["payment"]
        < support[3]["supplier_evidence"]["payment"]
    )
    for key, supplier in lean[3]["suppliers"].items():
        other = support[3]["suppliers"][key]
        assert supplier["standing"] < other["standing"]
        assert supplier["price_multiplier"] > other["price_multiplier"]


def test_prices_survive_partial_delivery_returns_and_collection():
    state = dict(policy="standard", backlog=[], items=[])
    quotes = {"a": 0.1, "b": 0.2}
    state, first = sales.calculate(
        "A", 1, state, {"a": 10, "b": 10}, quotes, 12500, True, None
    )
    assert [r["shipped_milli"] for r in first["rows"]] == [10000, 2500]
    assert [x["gross_cents"] for x in first["invoices"]] == [100_000_000, 50_000_000]
    state, second = sales.calculate(
        "A", 2, state, {"b": 1}, {"b": 0.3}, 10000, True, None
    )
    old, new = second["rows"]
    assert old["order_id"] == first["rows"][1]["order_id"]
    assert old["price_cents"] == 20_000_000 and new["price_cents"] == 30_000_000
    assert [x["gross_cents"] for x in second["invoices"]] == [150_000_000, 30_000_000]
    assert second["credit_cents"] == 360_000
    assert second["collected_cents"] == first["revenue_cents"] == 149_700_000
    assert second["closing_cents"] == second["revenue_cents"]
    with pytest.raises(ValueError, match="Segment prices"):
        fulfillment.fulfill("A", 1, {"a": 1000}, [], 1000, {"b": 100}, True)


def test_history_rebuilds_by_segment_and_rejects_repricing(content):
    s = classroom(content)
    r = run_round(s, {})["2"]
    rows = r["payables"]["sales"]["rows"]
    assert len({o["price_cents"] for o in rows}) > 1
    for order in rows:
        assert order["price_cents"] == round(
            r["segment_offers"][order["segment"]]["price"] * SCALE
        )
    checkpoint = json.loads(json.dumps(section_to_state(s)))
    restored = section_from_state(
        s.pack, checkpoint, {f.key: deepcopy(f.records) for f in s.teams}
    )
    assert run_round(s, {}) == run_round(restored, {})
    records = deepcopy(s.teams[2].records)
    assert sales.history(records, "2")["customer_orders"]
    records[0]["segment_offers"][rows[0]["segment"]]["price"] += 0.01
    with pytest.raises(ValueError, match="Customer documents"):
        sales.history(records, "2")
    s.teams[2].register["sales"]["backlog"][0]["price_cents"] += 1
    with pytest.raises(ValueError, match="Outstanding orders"):
        run_round(s, {})


def test_earlier_classes_keep_average_price_and_capability_signal(content):
    s = classroom(content, operations.MEASURED_PROFILE)
    for _ in range(4):
        r = run_round(s, {})["2"]
        assert r["supplier_evidence"]["payment"] == 0.25
        assert all(
            x["price_cents"] == round(r["price"] * SCALE)
            for x in r["payables"]["sales"]["rows"]
            if x["origin"] == r["round"]
        )
    assert sales.history(s.teams[2].records, "2")["sales_invoices"]
