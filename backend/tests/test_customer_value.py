"""W16 economic and document boundaries."""

import json
from copy import deepcopy
from datetime import date, timedelta

import pytest

from app.transformation import (
    company_snapshot,
    customer_value as cv,
    fulfillment,
    implementation,
    observations,
    operating_value,
    operations,
    sales,
    score_evidence,
)
from scripts.w16_customers import competition, decisions, opening


def test_priority_uses_future_contribution_and_excludes_negative_accounts():
    previous = {
        "customers": {
            "accounts": {a: dict(clv_cents=v) for a, v in zip("abc", [500, 2000, -10])}
        }
    }
    rows = [
        dict(order=a, customer=a, segment="s", value=100, ordered=100, actionable=50)
        for a in "abc"
    ]
    work = dict(
        minutes=60, rights=1, queue=rows, segments={"s": dict(ordered=300, exposed=150)}
    )
    cv.prioritize(work, previous)
    assert rows[0]["customer"] == "b" and rows[0]["resolved"] == 50
    work["minutes"] = 180
    cv.prioritize(work, previous)
    assert work["used"] == 120 and rows[-1]["resolved"] == 0


def test_contract_price_survives_backlog_and_lost_business_cannot_ship():
    agreement = dict(
        lot=1,
        customer="C-1-a-001",
        status="Renewed",
        price_cents=110,
        quantity_milli=4000,
    )
    lost = dict(agreement, lot=2, customer="C-1-a-002", status="Lost")
    agreements = {"a": [agreement, lost]}
    value = dict(agreements=agreements, routing=0, learning=0)
    result = fulfillment.fulfill("1", 2, {"a": 6000}, [], 1000, 100, True, value=value)
    assert [r["customer"] for r in result["rows"]] == ["C-1-a-001", "C-1-a-2001"]
    fulfillment.check_open_orders(
        result["backlog"], result["rows"], {"a": 100}, agreements
    )
    next_sale = fulfillment.fulfill("1", 3, {}, result["backlog"], 5000, 140, True)
    assert next_sale["rows"][0]["price_cents"] == 110
    with pytest.raises(ValueError, match="exceed"):
        fulfillment.fulfill("1", 2, {"a": 3999}, [], 1000, 100, True, value=value)


def test_agreements_resume_and_reconcile_across_customer_lifecycle():
    pack, state, history = json.loads(opening(True, True, True, True, True, True, True))
    old, prior, records = json.loads(opening(True, True, True, True, True, True))
    assert history == records
    assert {k: v for k, v in state.items() if k != operations.CUSTOMERS} == prior
    with pytest.raises(competition.DecisionError, match="Customer agreements"):
        competition.section_from_state(old, state, history)
    section = competition.section_from_state(pack, state, history)
    renewed = lost = express = 0
    for t in range(1, 9):
        plans = {
            str(i): decisions("crm" if i % 2 else "mes", 2, t, "full")
            for i in range(1, 7)
        }
        if t == 6:
            state, history = json.loads(
                json.dumps(
                    [
                        competition.section_to_state(section),
                        {f.key: f.records for f in section.teams},
                    ]
                )
            )
            resumed = competition.section_from_state(pack, state, history)
            assert competition.run_round(
                deepcopy(section), plans
            ) == competition.run_round(deepcopy(resumed), plans)
            section = resumed
        records = competition.run_round(section, plans)
        for seg in section.prev_shares["1"]:
            assert sum(s[seg] for s in section.prev_shares.values()) == pytest.approx(1)
        for r in records.values():
            sales = r["payables"]["sales"]
            fresh = {x["customer"]: x for x in sales["rows"] if x["origin"] == t}
            activity = r["customers"]["activity"]
            assert sum(x["sales_cents"] for x in activity) == sales["revenue_cents"]
            assert (
                sum(x["collected_cents"] for x in activity) == sales["collected_cents"]
            )
            assert (
                sum(x["contribution_cents"] for x in activity)
                == sales["revenue_cents"]
                - r["payables"]["stock"]["cogs_cents"]
                - round(r["income_statement"]["flex_cost"] * 1e8)
                - r["administration"]["overhead"]["account_service"]
            )
            for x in activity:
                if x["outcome"] == "Renewed":
                    renewed += 1
                    doc = fresh[x["customer"]]
                    assert doc["order_id"] != x["prior_order"]
                    assert doc["ordered_milli"] == x["committed_milli"]
                    assert doc["price_cents"] == x["unit_price_cents"]
                    if x["service_per_unit_cents"]:
                        assert (
                            doc["order_id"] in sales["priority_orders"]
                            and t >= 5
                            and t != 8
                        )
                        express += 1
                if x["outcome"] == "Lost":
                    lost += 1
                    assert x["customer"] not in fresh and not x["clv_cents"]
    assert min(renewed, lost, express) > 0
    f = section.teams[0]
    # Legacy activity lists depended on the writing process's hash seed.
    activity = f.records[-1]["customers"]["activity"]
    activity.reverse()
    data = company_snapshot.snapshot(
        f.records,
        section_id=1,
        instance_id=1,
        team_id=1,
        started_at=None,
        pack_digest="test",
        historical=4,
    )
    scope = "product:salesforce"
    last = f.records[-1]
    info = implementation.scope_info(last, scope)
    report = company_snapshot.scoped(data, last, scope, info, 8)
    export, _, _ = company_snapshot.download(report, "customer_value")
    assert b"clv_cents" in export and b"Renewed" in export
    expected = cv.close(f.records[-2], last)
    assert cv.reconciles(last["customers"], expected)
    activity.append(activity[0])
    assert not cv.reconciles(last["customers"], expected)
    activity.pop()
    last["customers"]["activity"][0]["contribution_cents"] += 1
    with pytest.raises(ValueError, match="Customer contributions"):
        score_evidence.audit(section, f, list(enumerate(f.records, -3)))


def test_priority_carry_preserves_express_by_order_and_replays_legacy():
    state = dict(backlog=[], items=[], policy="standard")
    records = []
    ledger = sales.Ledger()
    for t in (1, 2):
        agreement = dict(
            lot=1,
            customer="C-1-a-001",
            status="Renewed",
            price_cents=110 if t == 1 else 100,
            service_cents=10 if t == 1 else 0,
            quantity_milli=4000,
        )
        value = dict(operating_value.work({}), agreements={"a": [agreement]})
        available = 1000 if t == 1 else 7000
        prior = records[-1]["payables"]["sales"]["priority_orders"] if records else ()
        state, report = sales.calculate(
            "1",
            t,
            state,
            {"a": 4},
            0.1,
            available,
            True,
            None,
            value=value,
            prior_priority=prior,
        )
        sales.receivables.post(ledger, t, dict(report, items=state["items"]))
        records.append(
            dict(
                round=t,
                capabilities={},
                operating_value=value,
                demand_by_segment={"a": 4},
                price=0.1,
                payables=dict(
                    sales=report,
                    delivery=dict(route="integration"),
                    stock=dict(
                        finished_open_milli=0,
                        produced_milli=available,
                        sold_milli=report["shipped_milli"],
                    ),
                ),
                ledger_entries=ledger.round_entries_json(t),
                balance_sheet=dict(trade_receivable=ledger.balance("trade_receivable")),
                income_statement=dict(revenue=report["revenue_cents"] / sales.SCALE),
            )
        )
    first, second = [r["payables"]["sales"] for r in records]
    assert second["priority_orders"] == [first["rows"][0]["order_id"]]
    sales.history(records, "1")
    a, b, c = date(2026, 1, 1), date(2026, 4, 1), date(2026, 7, 1)
    carry, _ = observations._orders(first, {}, 1, a, b)
    _, paid = observations._orders(second, carry.copy(), 2, b, c)
    second["priority_orders"] = []
    with pytest.raises(ValueError, match="Customer documents"):
        sales.history(records, "1")
    for r in (first, second):
        del r["priority_carry"]
    sales.history(records, "1")
    _, old = observations._orders(second, carry, 2, b, c)
    assert old[0][-1] - paid[0][-1] == timedelta(days=2)
    assert old[1][-1] == paid[1][-1]
