"""Physical shipment constraints and quarter-to-quarter order identity."""

from copy import deepcopy

import pytest

from app.transformation.fulfillment import fulfill, verify_ids


def _run(**overrides):
    case = dict(
        firm="team-1",
        period=1,
        demand_milli={"oem": 10000},
        backlog=[],
        available_milli=10000,
        price_cents=999,
        connected=True,
    )
    return fulfill(**(case | overrides))


@pytest.mark.parametrize(
    "connected,qty,shipped,damaged",
    [
        (False, 10000, 9400, 94),
        (True, 10000, 10000, 20),
        (False, 600000, 380000, 3800),
        (True, 600000, 520000, 1040),
        (False, 101, 95, 0),
        (True, 0, 0, 0),
    ],
)
def test_capacity_and_nonrestockable_returns(connected, qty, shipped, damaged):
    result = _run(
        connected=connected, demand_milli={"retail": qty}, available_milli=qty
    )
    assert result["shipped_milli"] == shipped
    assert result["returned_milli"] == damaged
    assert result["open_milli"] == qty - shipped
    assert sum(row["reserved_milli"] for row in result["rows"]) == qty
    assert sum(row["returned_milli"] for row in result["rows"]) == damaged


def test_carry_original_terms_fifo_cancel_remainder_once():
    first = _run(available_milli=3000)
    (original,) = first["rows"]
    backlog = deepcopy(first["backlog"])
    assert backlog == [
        dict(
            order_id=original["order_id"],
            customer=original["customer"],
            origin=1,
            segment="oem",
            price_cents=999,
            open_milli=7000,
        )
    ]
    second = _run(
        period=2, backlog=first["backlog"], available_milli=5000, price_cents=1234
    )
    assert first["backlog"] == backlog
    old, new = second["rows"]
    assert old["order_id"] == original["order_id"] != new["order_id"]
    assert old["shipment_id"] != original["shipment_id"]
    assert old["ordered_milli"] == second["opening_milli"] == 7000
    assert old["price_cents"] == 999 and new["price_cents"] == 1234
    assert old["shipped_milli"] == 5000
    assert old["cancelled_milli"] == second["cancelled_milli"] == 2000
    assert new["shipment_id"] is None
    assert new["open_milli"] == second["ordered_milli"] == 10000
    third = _run(period=3, demand_milli={}, backlog=second["backlog"])
    assert third["backlog"] == []
    assert third["rows"][0]["order_id"] == new["order_id"]
    assert third["shipped_milli"] == 10000 and third["ordered_milli"] == 0


@pytest.mark.parametrize("connected", [True, False])
def test_lot_conservation_under_changing_supply(connected):
    backlog = []
    demand = {"retail": 26999, "bulk-sales": 38118, "export": 1}
    for t, available in enumerate([100, 0, 75111, 300000], 1):
        case = dict(
            period=t, available_milli=available, backlog=backlog, connected=connected
        )
        result = _run(demand_milli=demand, **case)
        assert result == _run(demand_milli=dict(reversed(demand.items())), **case)
        rows = result["rows"]
        assert len({r["order_id"] for r in rows}) == len(rows)
        assert sum(r["reserved_milli"] for r in rows) <= available
        assert result["opening_milli"] == sum(r["open_milli"] for r in backlog)
        assert result["ordered_milli"] == sum(demand.values())
        for key in ("shipped_milli", "open_milli", "cancelled_milli", "returned_milli"):
            assert result[key] == sum(r[key] for r in rows)
        for row in rows:
            verify_ids("team-1", t, row)
            assert (
                0
                <= row["returned_milli"]
                <= row["shipped_milli"]
                == row["picked_milli"]
                <= row["reserved_milli"]
                <= row["ordered_milli"]
                <= 10000
            )
            assert (
                row["ordered_milli"]
                == row["shipped_milli"] + row["open_milli"] + row["cancelled_milli"]
            )
            assert bool(row["shipment_id"]) == bool(row["shipped_milli"])
        for segment, qty in demand.items():
            assert (
                sum(
                    r["ordered_milli"]
                    for r in rows
                    if r["origin"] == t and r["segment"] == segment
                )
                == qty
            )
        backlog = result["backlog"]


@pytest.mark.parametrize(
    "invalid",
    [
        dict(firm=""),
        dict(firm=7),
        dict(period=True),
        dict(period=0),
        dict(price_cents=-1),
        dict(connected=1),
        dict(available_milli=False),
        dict(available_milli=-1),
        dict(demand_milli=[]),
        dict(demand_milli={"": 1}),
        dict(demand_milli={"x": -1}),
        dict(demand_milli={"x": 1.0}),
        dict(backlog=None),
        dict(backlog=[{}]),
    ],
)
def test_invalid_input(invalid):
    with pytest.raises(ValueError):
        _run(**invalid)


def test_reject_bad_backlog():
    queue = _run(available_milli=0, demand_milli={"oem": 16000})["backlog"]
    for case in (
        dict(period=3),
        dict(firm="other"),
        dict(backlog=queue[::-1]),
        dict(backlog=queue + queue),
    ):
        with pytest.raises(ValueError):
            _run(**(dict(period=2, backlog=queue) | case))
    for change in (
        dict(open_milli=0),
        dict(open_milli=10001),
        dict(price_cents=True),
        dict(origin=False),
        dict(order_id="SO-other"),
        dict(segment="bad"),
        dict(customer="x"),
        dict(extra=3),
    ):
        with pytest.raises(ValueError):
            _run(period=2, backlog=[dict(queue[0], **change)])


def test_reject_stale_and_foreign_shipments():
    (row,) = _run()["rows"]
    for firm, period, change in (
        ("team-2", 1, {}),
        ("team-1", 2, {}),
        ("team-1", 3, {}),
        ("team-1", 1, dict(shipment_id=None)),
        ("team-1", 1, dict(shipped_milli=0)),
        ("team-1", 1, dict(customer="C-other")),
    ):
        with pytest.raises(ValueError):
            verify_ids(firm, period, dict(row, **change))


def test_verify_persisted_invoice_scope_and_lot():
    row = _run(demand_milli={"oem": 40000}, available_milli=40000)["rows"][-1]
    invoice = {
        k: row[k] for k in ("order_id", "customer", "segment", "origin", "shipment_id")
    }
    invoice["invoice_id"] = "AR-" + row["shipment_id"]
    assert verify_ids("team-1", 1, invoice) == 4
    with pytest.raises(ValueError):
        verify_ids("team-1", 1, dict(invoice, invoice_id="AR-wrong"))
