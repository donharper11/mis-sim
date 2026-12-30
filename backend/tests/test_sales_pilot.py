"""Order-to-cash pilot from instructor setup through three closed quarters."""

import asyncio

from test_stock_pilot import _student
from test_workforce_pilot import _section

TABLES = {"customer_orders", "sales_invoices", "collections", "sales_results"}


def _check_history(team, snapshot, payables, policy):
    assert snapshot["schema_version"] == 4
    tables = {t["key"]: t["rows"] for t in snapshot["tables"]}
    assert TABLES <= tables.keys()
    orders = tables["customer_orders"]
    invoices = tables["sales_invoices"]
    collections = tables["collections"]
    assert orders and all(r["order_id"].startswith(f"SO-{team}-") for r in orders)
    shipments = {o["shipment_id"] for o in orders if o["shipped_milli"]}
    assert shipments == {i["shipment_id"] for i in invoices}
    docs = {i["invoice_id"]: i for i in invoices}
    assert len(docs) == len(invoices) == len(shipments)
    assert collections and len({c["invoice_id"] for c in collections}) == len(
        collections
    )
    for payment in collections:
        invoice = docs[payment["invoice_id"]]
        assert payment["amount_cents"] == invoice["net_cents"]
        assert payment["period"] >= invoice["due_period"] == invoice["period"] + 1
        assert payment["customer"] == invoice["customer"]

    results = tables["sales_results"]
    assert [r["policy"] for r in results] == ["standard", policy, policy]
    assert results[0]["collected_cents"] == 0 < results[0]["revenue_cents"]
    if policy == "followup":
        assert results[1]["collected_cents"] == results[0]["closing_cents"]
        assert all(r["overdue_cents"] == 0 and r["fee_cents"] > 0 for r in results[1:])
    else:
        assert results[1]["collected_cents"] < results[0]["closing_cents"]
        assert all(r["overdue_cents"] > 0 and r["fee_cents"] == 0 for r in results[1:])
        assert any(
            c["period"] == 3 and docs[c["invoice_id"]]["period"] == 1
            for c in collections
        )

    balance = 0
    for r, period in zip(results, payables["periods"], strict=True):
        sales = period["sales"]
        assert period["version"] == 6
        assert r["shipped_milli"] == period["stock"]["sold_milli"]
        assert r == {k: period["period"] if k == "period" else sales[k] for k in r}
        assert r["opening_cents"] == balance
        balance += r["revenue_cents"] - r["collected_cents"]
        assert r["closing_cents"] == balance
    register = payables["register"]["sales"]
    assert register["policy"] == policy
    assert (
        register["closing_cents"] == snapshot["controls"]["receivable_cents"] == balance
    )
    assert register["overdue_cents"] == snapshot["controls"]["customer_overdue_cents"]
    assert register["open_milli"] == snapshot["controls"]["open_order_milli"]


async def _exercise(tmp_path, monkeypatch, sales):
    async with _section(tmp_path, monkeypatch, stock=True, sales=sales) as (
        client,
        service,
        iid,
        headers,
    ):
        a, b = headers
        url = f"/api/instances/{iid}/transformation"
        history = url + "/company-history"

        async def read(team, endpoint=url, **params):
            return _student(
                await client.get(endpoint, headers=headers[team], params=params)
            )

        async def choose(team, policy):
            return await client.patch(
                url,
                headers=headers[team],
                json=dict(
                    expected_revision=0,
                    commands=[
                        dict(key="collections", op="model_collections", choice=policy)
                    ],
                ),
            )

        empty = await read(a, history)
        if not sales:
            assert (await choose(a, "followup")).status_code == 422
            plan = await read(a)
            assert plan["revision"] == 0
            assert "sales" not in plan["competition"]["payables"]["register"]
            assert empty["schema_version"] == 3
            assert TABLES.isdisjoint(t["key"] for t in empty["tables"])
            return

        assert empty["schema_version"] == 4
        assert empty["opening"] and TABLES.isdisjoint(t["key"] for t in empty["tables"])
        assert (await choose(a, "wrong")).status_code == 422
        assert (await read(a))["revision"] == 0
        denied = await client.get(history, headers=headers[a], params={"team_id": b})
        assert denied.status_code == 403

        policies = {a: "followup", b: "standard"}
        first = None
        for t in (1, 2, 3):
            locks = {}
            for team, policy in policies.items():
                if t == 2:
                    _student(await choose(team, policy))
                plan = await read(team)
                register = plan["competition"]["payables"]["register"]["sales"]
                assert register["policy"] == ("standard" if t == 1 else policy)
                if t == 3:
                    assert not plan["decisions"]
                locks[team] = service.lock(
                    iid, team, t, plan["revision"]
                ).locked_revision
            record = service.advance(iid, a, t, locks[a])
            assert record["transformation"]["record"]["balance_sheet"]["balanced"]
            assert (await read(b, history))["through_round"] == t - 1
            service.advance(iid, b, t, locks[b])
            assert service.advance(iid, a, t, locks[a]) == record
            if t == 1:
                first = await read(a, history)

        assert await read(a, history, through_round=1) == first
        for team, policy in policies.items():
            snapshot = await read(team, history)
            assert snapshot["through_round"] == 3
            _check_history(
                team, snapshot, (await read(team))["competition"]["payables"], policy
            )
            assert await read(team, history) == snapshot


def test_sales_pilot_student_history(tmp_path, monkeypatch):
    asyncio.run(_exercise(tmp_path, monkeypatch, True))


def test_stock_only_rejects_collections(tmp_path, monkeypatch):
    asyncio.run(_exercise(tmp_path, monkeypatch, False))
