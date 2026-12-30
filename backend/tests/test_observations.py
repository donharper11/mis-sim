from copy import deepcopy

import pytest

from app.transformation.fulfillment import fulfill
from app.transformation.observations import observe


def report(t=1, new=0, stock=100000, backlog=(), connected=False, segment="A"):
    sales = fulfill("F", t, {segment: new}, list(backlog), stock, 100, connected)
    return dict(
        period=t,
        version=7,
        rows=[],
        sales=dict(sales, connected=connected),
        stock=dict(
            period=t,
            opening_milli=0,
            received_milli=0,
            issued_milli=0,
            recorded_milli=0,
            counted=False,
            variance_milli=None,
        ),
    )


def run(*reports):
    history = [{"round": p["period"], "payables": p} for p in reports[:-1]]
    return observe(history, reports[-1], len(reports))


def test_count_cannot_erase_preexisting_error_or_double_count_units():
    first = report()
    first["rows"] = [dict(ref="a", received=98000, warehouse_milli=100000)]
    first["stock"].update(
        received_milli=100000, issued_milli=98000, recorded_milli=2000
    )
    counted = deepcopy(first)
    counted["stock"].update(counted=True, variance_milli=-2000, recorded_milli=0)
    for p in (first, counted):
        k = run(p)["inventory_accuracy"]
        assert (k["value"], k["numerator"], k["denominator"]) == (0.98, 98, 100)
        assert k["details"][0]["Before count"] == 2
    second = report(2)
    second["rows"] = [dict(ref="b", received=100000, warehouse_milli=100000)]
    second["stock"].update(received_milli=100000, issued_milli=100000)
    assert run(counted, second)["inventory_accuracy"]["value"] == 1
    second["stock"].update(opening_milli=2000, recorded_milli=2000)
    assert run(first, second)["inventory_accuracy"]["value"] == 100 / 102
    with pytest.raises(ValueError, match="opening"):
        run(counted, second)


def test_no_exposure_and_failure_to_dispatch_are_distinct():
    empty = run(report())
    assert empty["inventory_accuracy"]["value"] == 0.985
    assert empty["on_time"]["value"] == 0.82
    assert all(
        v["denominator"] == 0 and "No exposure" in v["status"] for v in empty.values()
    )
    missing = report(new=10000, stock=0)
    k = run(missing)["on_time"]
    assert k["value"] == k["denominator"] == 0 and k["details"][0]["Open units"] == 10
    second = report(2, backlog=missing["sales"]["backlog"], stock=0)
    v = run(missing, second)["on_time"]
    assert v["value"] == 0 and v["details"][0]["Cancelled units"] == 10
    assert run(missing, second, report(3))["on_time"]["value"] == 0


def test_cross_quarter_partial_shipment_keeps_promise_and_scores_each_part_once():
    first = report(new=100000)
    before = deepcopy(first)
    a = run(first)["on_time"]
    pending = a["details"][-1]
    assert (a["numerator"], a["denominator"]) == (70, 90)
    assert pending["Promised"] == "2026-04-06" and pending["Arrived"] is None
    assert pending["Shipped units"] == 4 and pending["Open units"] == 6
    second = report(2, backlog=first["sales"]["backlog"], connected=True)
    b = run(first, second)["on_time"]
    assert b["denominator"] == 10 and b["numerator"] == 0
    assert [x["Eligible units"] for x in b["details"]] == [4, 6]
    assert all(
        x["Promised"] == pending["Promised"] and x["Arrived"] > x["Promised"]
        for x in b["details"]
    )
    assert first == before and run(first)["on_time"] == a
    assert run(first, second, report(3))["on_time"]["denominator"] == 0


def test_actual_arrival_withheld_and_late_quantity_not_reassessed():
    first = report(new=100000, segment="I")
    late = run(first)["on_time"]["details"][-2]
    assert (
        late["Status"] == "Late"
        and late["Arrived"] is None
        and late["Eligible units"] == 10
    )
    following = report(2, backlog=first["sales"]["backlog"])
    posted = run(first, following)["on_time"]["details"][0]
    assert posted["Shipment"] == late["Shipment"]
    assert posted["Arrived"] == "2026-04-01" and posted["Eligible units"] == 0


def test_equal_fill_can_have_different_timeliness():
    manual = report(new=100000, stock=80000)
    connected = report(new=100000, stock=80000, connected=True)
    assert manual["sales"]["shipped_milli"] == connected["sales"]["shipped_milli"]
    assert run(manual)["on_time"]["value"] < run(connected)["on_time"]["value"]


def test_reject_bad_evidence():
    broken = report(new=20000)
    broken["sales"]["rows"][0]["shipment_id"] = "wrong"
    with pytest.raises(ValueError, match="shipment identity"):
        run(broken)
    empty = report()
    empty["stock"]["variance_milli"] = 0
    with pytest.raises(ValueError, match="inventory correction"):
        run(empty)
    with pytest.raises(ValueError, match="period"):
        run(report(2))
