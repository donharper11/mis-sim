"""Two firms in one disposable section. Only one undertakes a physical count."""

import asyncio

from test_workforce_pilot import _section

COUNT = dict(key="stock_count", op="model_stock_count", choice="count")


def _student(response):
    assert response.status_code == 200, response.text[:300]
    assert '"raw_milli"' not in response.text
    return response.json()


def _rows(snapshot, key):
    assert snapshot["schema_version"] == 3
    (table,) = [t for t in snapshot["tables"] if t["key"] == key]
    assert table["row_count"] == len(table["rows"])
    assert all(row.keys() == set(table["columns"]) for row in table["rows"])
    return table["rows"]


async def _exercise(tmp_path, monkeypatch, stock):
    async with _section(tmp_path, monkeypatch, stock=stock) as (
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

        async def save(*commands, revision=0):
            return await client.patch(
                url,
                headers=headers[a],
                json=dict(expected_revision=revision, commands=commands),
            )

        if not stock:
            assert (await save(COUNT)).status_code == 422
            assert (await read(a))["revision"] == 0
            snapshot = await read(a, history)
            assert snapshot["schema_version"] == 2
            assert all(t["key"] != "stock" for t in snapshot["tables"])
            return

        assert (await save(dict(COUNT, choice="skip"))).status_code == 422
        assert (await read(a))["revision"] == 0
        assert _rows(await read(a, history), "stock") == []
        forbidden = await client.get(history, headers=headers[a], params={"team_id": b})
        assert forbidden.status_code == 403

        before = None
        for period in (1, 2, 3):
            if period == 1:
                planned = _student(await save(COUNT))
                cleared = _student(await save(revision=planned["revision"]))
                assert not cleared["decisions"]
            if period == 2:
                _student(await save(COUNT))
                assert (await read(a))["decisions"] == [COUNT]
                assert (await read(b))["decisions"] == []
                assert await read(a, history) == before
            locked = {}
            for team in headers:
                plan = await read(team)
                warehouse = plan["competition"]["payables"]["register"]["stock"]
                assert warehouse["planned"] is (team == a and period == 2)
                assert warehouse["last_count"] == (
                    2 if team == a and period == 3 else None
                )
                locked[team] = service.lock(
                    iid, team, period, plan["revision"]
                ).locked_revision
            result = service.advance(iid, a, period, locked[a])
            assert result["transformation"]["record"]["balance_sheet"]["balanced"]
            assert (await read(b, history))["through_round"] == period - 1
            service.advance(iid, b, period, locked[b])
            assert service.advance(iid, a, period, locked[a]) == result
            if period == 1:
                before = await read(a, history)
                assert _rows(before, "stock")[0]["variance_milli"] is None

        assert await read(a, history, through_round=1) == before
        own = await read(a, history)
        rival = await read(b, history)
        assert own["snapshot_id"] != rival["snapshot_id"]
        for team, snapshot in ((a, own), (b, rival)):
            await read(team)
            invoices = _rows(snapshot, "invoices")
            assert invoices and all(
                r["invoice_id"].startswith(f"INV_{team}_") for r in invoices
            )
            stock_rows = _rows(snapshot, "stock")
            assert [r["period"] for r in stock_rows] == [1, 2, 3]
            opening = value = 0
            for row in stock_rows:
                counted = team == a and row["period"] == 2
                assert row["counted"] is counted
                assert row["count_cost"] == (250000 if counted else 0)
                variance = row["variance_milli"]
                if counted:
                    assert type(variance) is int and variance < 0
                else:
                    assert variance is None
                assert row["opening_milli"] == opening
                assert row["received_milli"] == sum(
                    r["warehouse_milli"]
                    for r in invoices
                    if r["round_no"] == row["period"]
                )
                opening += row["received_milli"] - row["issued_milli"] + (variance or 0)
                assert row["recorded_milli"] == opening
                value += row["received_cents"] - row["cogs_cents"]
                assert row["raw_cents"] + row["finished_cents"] == value


def test_stock_count_teams_and_frozen_prefix(tmp_path, monkeypatch):
    asyncio.run(_exercise(tmp_path, monkeypatch, True))


def test_workforce_only_rejects_stock_count(tmp_path, monkeypatch):
    asyncio.run(_exercise(tmp_path, monkeypatch, False))
