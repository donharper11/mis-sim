"""Two student firms, live guide permissions, and closed invoice work evidence."""

import asyncio

from test_operations_pilot import buy
from test_stock_pilot import _student
from test_workforce_pilot import _section


TABLES = {"work_tasks", "productivity", "work_summary"}
APPS = {"knowledge", "collab"}


def _access(choice):
    return dict(key="guide_access", op="model_guide_access", choice=choice)


def _check_work(snapshot, team):
    assert snapshot["schema_version"] == 5
    tables = {t["key"]: t["rows"] for t in snapshot["tables"]}
    tasks = tables["work_tasks"]
    invoices = {r["invoice_id"] for r in tables["invoices"]}
    assert invoices and invoices == {r["invoice_id"] for r in tasks}
    assert all(i.startswith(f"INV_{team}_") for i in invoices)
    for summary in tables["work_summary"]:
        t = summary["period"]
        evidence = [r for r in tasks if r["period"] == t]
        groups = [r for r in tables["productivity"] if r["period"] == t]
        assert sum(r["completed"] for r in evidence) == summary["completed_count"]
        for key, field in (
            ("worked_minutes", "processing_minutes"),
            ("saved_minutes", "saved_minutes"),
        ):
            assert (
                sum(r[key] for r in evidence)
                == sum(g[key] for g in groups)
                == summary[field]
            )
        for row in evidence:
            assert row["worked_minutes"] + row["remaining_minutes"] == row["minutes"]
            if row["source_period"] == t:
                assert row["minutes"] + row["saved_minutes"] == row["base_minutes"]
                assert row["access"] == summary["access"]
            else:
                assert row["saved_minutes"] == 0
    return tables


async def _exercise(tmp_path, monkeypatch, people):
    async with _section(tmp_path, monkeypatch, sales=True, people=people) as (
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

        async def save(*commands):
            return await client.patch(
                url,
                headers=headers[a],
                json=dict(expected_revision=0, commands=commands),
            )

        initial = await read(a)
        assert "score_evidence" not in initial["competition"]
        keys = {o["key"] for o in initial["options"]}
        if not people:
            assert APPS.isdisjoint(keys)
            for command in (_access("shared"), buy("knowledge"), buy("collab")):
                assert (await save(command)).status_code == 422
            assert (await read(a))["revision"] == 0
            prior = await read(a, history)
            assert prior["schema_version"] == 4
            assert TABLES.isdisjoint(t["key"] for t in prior["tables"])
            return

        assert APPS <= keys
        assert (await save(_access("unknown"))).status_code == 422
        denied = await client.get(history, headers=headers[a], params={"team_id": b})
        assert denied.status_code == 403
        plans = {
            1: [buy("knowledge"), buy("collab")],
            2: [_access("shared")],
            3: [_access("limited")],
            4: [_access("offline")],
        }
        access = ["shared", "shared", "limited", "offline", "offline"]
        first = None
        for t, choice in enumerate(access, 1):
            if t in plans:
                _student(await save(*plans[t]))
            locks = {}
            for team in headers:
                view = await read(team)
                if t > 1:
                    audit = view["competition"]["score_evidence"]
                    assert audit["round_no"] == t - 1 and len(audit["rows"]) == 21
                    match = next(x for x in audit["rows"] if x["key"] == "ap_match")
                    period = view["competition"]["payables"]["periods"][-1]
                    assert match["denominator"] == len(period["rows"])
                    assert match["numerator"] == period["matched"]
                register = view["competition"]["payables"]["register"]["people"]
                assert register["access"] == (choice if team == a else "shared")
                if t >= 3:
                    assert (
                        register["knowledge_live"]
                        == register["collab_live"]
                        == (team == a)
                    )
                locks[team] = service.lock(
                    iid, team, t, view["revision"]
                ).locked_revision
            result = service.advance(iid, a, t, locks[a])
            report = result["transformation"]["record"]["payables"]
            assert report["version"] == 7 and report["people"]["access"] == choice
            assert (await read(b, history))["through_round"] == t - 1
            service.advance(iid, b, t, locks[b])
            assert service.advance(iid, a, t, locks[a]) == result
            if t == 2:
                first = await read(a, history)

        assert await read(a, history, through_round=2) == first
        latest, peer = await read(a, history), await read(b, history)
        assert len(first["evidence_ids"]) == 2
        assert latest["evidence_ids"][:2] == first["evidence_ids"]
        assert len(set(latest["evidence_ids"])) == len(access)
        assert set(latest["evidence_ids"]).isdisjoint(peer["evidence_ids"])
        own = _check_work(latest, a)
        rival = _check_work(peer, b)
        assert [r["access"] for r in own["work_summary"]] == access
        assert all(
            r["saved_minutes"] == 0 and r["access"] == "shared"
            for r in rival["work_summary"]
        )
        assert own["work_summary"][0]["saved_minutes"] == 0
        assert all(
            r["knowledge_bp"] > 0 and r["collab_bp"] > 0 and r["saved_minutes"] > 0
            for r in own["work_summary"][2:]
        )
        fresh = [
            r
            for r in own["work_tasks"]
            if r["source_period"] == r["period"] and r["kind"] != "Routine"
        ]
        assert any(
            r["source"] == "Price guide" for r in fresh if r["access"] == "shared"
        )
        limited = [r for r in fresh if r["access"] == "limited"]
        assert any(
            r["kind"] == "Price" and r["source"] == "Guide unavailable" for r in limited
        )
        assert any(r["source"] == "Quantity guide" for r in limited)
        offline = [r for r in fresh if r["access"] == "offline"]
        assert offline and all(
            r["source"] == "Guide unavailable" and r["channel"] == "Shared workspace"
            for r in offline
        )


def test_guide_access_and_evidence(tmp_path, monkeypatch):
    asyncio.run(_exercise(tmp_path, monkeypatch, True))


def test_sales_only_rejects_guide_access(tmp_path, monkeypatch):
    asyncio.run(_exercise(tmp_path, monkeypatch, False))
