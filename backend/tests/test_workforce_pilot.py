"""Two student firms sharing a market, with independent staff and posting authority."""

import asyncio
from contextlib import asynccontextmanager

from httpx import ASGITransport, AsyncClient

import test_round_control_api as rc
from test_operations_pilot import PACK, buy
from app.config import settings
from app.models.base import Base
from app.models.platform import Enrollment, SimulationInstance, User
from app.round.db import make_engine
from app.services.instructor_start import RUNTIME_TABLES
from app.simulation.service import SimulationService
from app.transformation import operations


@asynccontextmanager
async def _section(
    tmp_path,
    monkeypatch,
    *,
    stock=False,
    sales=False,
    people=False,
    measured=False,
    control=False,
    limited=False,
    historical=False,
    enterprise=False,
):
    measured = measured or control
    people = people or measured
    sales = sales or people
    monkeypatch.setattr(rc, "PACK", PACK)
    engine, factory, data = await rc._fixture(tmp_path)
    db_url = f"sqlite:///{data['db_path']}"
    monkeypatch.setattr(settings, "DATABASE_URL", db_url)
    sync = make_engine(db_url)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(
                Base.metadata.create_all, tables=[m.__table__ for m in RUNTIME_TABLES]
            )
        if measured:
            from app.models.grading import GradeConfig, GradeOverride

            async with engine.begin() as conn:
                await conn.run_sync(
                    Base.metadata.create_all,
                    tables=[GradeConfig.__table__, GradeOverride.__table__],
                )
        iid = data["instance"].instance_id
        a, b = data["team_a"].id, data["team_b"].id
        async with factory() as session:
            instance = await session.get(SimulationInstance, iid)
            instance.status = "setup"
            instance.current_round = 0
            peer = User(
                student_id="S2",
                name="Student B",
                email="peer@rc.test",
                role="student",
                password_hash=data["student"].password_hash,
            )
            session.add(peer)
            await session.flush()
            session.add(
                Enrollment(
                    section_id=instance.section_id,
                    user_id=peer.id,
                    team_id=b,
                    role="student",
                )
            )
            await session.commit()
        headers = {a: rc._headers(data["student"]), b: rc._headers(peer)}
        owner = rc._headers(data["owner"])
        start = f"/api/instructor/instances/{iid}/start"
        async with AsyncClient(
            transport=ASGITransport(app=rc._app(factory)), base_url="http://test"
        ) as client:
            readiness = (await client.get(start + "-readiness", headers=owner)).json()
            assert readiness["ready"], readiness
            body = dict(
                invoice_pilot=True,
                workforce_pilot=True,
                confirm_instance_id=iid,
                expected_pack_digest=readiness["pack_digest"],
                team_strategies=[
                    dict(team_id=tid, strategy_key="cost_leadership") for tid in headers
                ],
            )
            if stock or sales:
                body["stock_pilot"] = True
                missing_staff = await client.post(
                    start, headers=owner, json=dict(body, workforce_pilot=False)
                )
                assert missing_staff.status_code == 422
            if sales:
                body["sales_pilot"] = True
                missing_stock = await client.post(
                    start, headers=owner, json=dict(body, stock_pilot=False)
                )
                assert missing_stock.status_code == 422
            if control:
                assert readiness["control_pilot_available"]
                assert (
                    await client.post(start, headers=owner, json=dict(body, limited_support=True))
                ).status_code == 422
                body["control_pilot"] = True
                body["operating_history"] = historical
                if enterprise:
                    assert readiness["enterprise_available"]
                    body["enterprise_catalogue"] = True
                body["limited_support"] = limited
                assert (
                    await client.post(start, headers=owner, json=body)
                ).status_code == 422
            if measured:
                assert readiness["measured_pilot_available"]
                body["measured_pilot"] = True
                assert (
                    await client.post(start, headers=owner, json=body)
                ).status_code == 422
            if people:
                assert readiness["people_pilot_available"]
                body["people_pilot"] = True
                missing_sales = await client.post(
                    start, headers=owner, json=dict(body, sales_pilot=False)
                )
                assert missing_sales.status_code == 422
            invalid = await client.post(
                start, headers=owner, json=dict(body, invoice_pilot=False)
            )
            assert invalid.status_code == 422
            response = await client.post(start, headers=owner, json=body)
            assert response.status_code == 200, response.text
            async with factory() as session:
                instance = await session.get(SimulationInstance, iid)
                profile = "invoice_operations_v5" if stock else "invoice_operations_v4"
                if sales:
                    profile = "invoice_operations_v6"
                if people:
                    profile = "invoice_operations_v7"
                if measured:
                    profile = (
                        "invoice_operations_v9" if control else "invoice_operations_v8"
                    )
                assert instance.settings[operations.SETTING] == profile
            result = client, SimulationService(sync, data["runtime"]), iid, headers
            yield (*result, owner) if measured else result
    finally:
        sync.dispose()
        await engine.dispose()


def ap(action, choice, **values):
    return dict(key="ap_" + action, op="model_ap_" + action, choice=choice, **values)


def _tables(snapshot):
    assert snapshot["schema_version"] == 2
    tables = {}
    for table in snapshot["tables"]:
        assert table["row_count"] == len(table["rows"])
        assert all(row.keys() == set(table["columns"]) for row in table["rows"])
        tables[table["key"]] = table["rows"]
    return tables


async def _exercise(tmp_path, monkeypatch):
    async with _section(tmp_path, monkeypatch) as (client, service, iid, headers):
        a, b = headers
        url = f"/api/instances/{iid}/transformation"
        history = url + "/company-history"

        async def read(tid, endpoint=url, **params):
            response = await client.get(endpoint, headers=headers[tid], params=params)
            assert response.status_code == 200, response.text[:300]
            return response.json()

        async def save(tid, *commands, revision=0, status=200):
            response = await client.patch(
                url,
                headers=headers[tid],
                json=dict(expected_revision=revision, commands=commands),
            )
            assert response.status_code == status, response.text[:500]
            return response.json()

        response = await client.get(history, headers=headers[a], params={"team_id": b})
        assert response.status_code == 403
        parallel = ap("parallel", "kingdee")
        transfer = ap("transfer", "kingdee")
        rollback = ap("lifecycle", "rollback")
        lean = ap("staff", "lean")
        support = ap("staff", "support")
        for invalid in (
            ap("staff", "unlimited"),
            ap("lifecycle", "reset"),
            parallel,
            transfer,
            rollback,
            ap("lifecycle", "retire"),
        ):
            await save(a, invalid, status=422)
        assert (await read(a))["revision"] == 0

        for t in range(1, 6):
            if t == 1:
                await save(a, buy("kingdee"), lean)
            elif t == 2:
                await save(a, parallel, status=422)
                await save(a, ap("staff", "standard"))
            elif t == 3:
                # A live application alone does not authorize posting.
                await save(a, transfer, status=422)
                await save(a, dict(parallel, target="cloud"), status=422)
                await save(a, parallel, transfer, status=422)
                draft = await save(a, support, parallel)
                await save(a, support, revision=draft["revision"])
                cleared = await read(a)
                assert [d["op"] for d in cleared["decisions"]] == ["model_ap_staff"]
                await save(a, support, parallel, revision=cleared["revision"])
            elif t == 4:
                await save(a, support, transfer)
            else:
                await save(a, support, rollback)
            assert (await read(b))["revision"] == 0
            # The plan endpoint resolves the enrolled team even with a rival ID.
            assert (await read(a, team_id=b))["revision"] > 0
            await save(b, lean)
            locks = {}
            for tid in headers:
                view = await read(tid)
                book = view["competition"]["payables"]["register"]
                expected = ("lean", "standard", "support", "support", "support")
                assert book["workforce"]["policy"] == (
                    expected[t - 1] if tid == a else "lean"
                )
                action = (None, None, "parallel", "switch", "rollback")[t - 1]
                assert book["migration"]["planned"] == (action if tid == a else None)
                if tid == a and t in (3, 4):
                    assert book["planned"] == "kingdee"
                if tid == a and t == 5:
                    assert book["migration"]["reserve"]["owner"] == "erp"
                assert view["budget"]["problem"] is None
                locks[tid] = service.lock(iid, tid, t, view["revision"]).locked_revision
            result = service.advance(iid, a, t, locks[a])
            assert result["transformation"]["record"]["balance_sheet"]["balanced"]
            assert (await read(b, history))["through_round"] == t - 1
            service.advance(iid, b, t, locks[b])
            assert service.advance(iid, a, t, locks[a]) == result
            if t == 3:
                before_switch = await read(a, history)

        assert await read(a, history, through_round=3) == before_switch
        own = _tables(await read(a, history))
        rival = _tables(await read(b, history))
        rows = own["round_results"]
        assert [r["record_system"] for r in rows] == [
            "erp",
            "erp",
            "erp",
            "kingdee",
            "erp",
        ]
        assert [r["staffing_policy"] for r in rows] == [
            "lean",
            "standard",
            "support",
            "support",
            "support",
        ]
        assert [r["staff_cost_cents"] for r in rows] == [0, 0, 80000, 80000, 80000]
        assert rows[2]["compared"] and rows[2]["transferred_cents"] == 0
        assert all(r["project_minutes"] > 0 for r in rows[2:])
        assert len(rival["round_results"]) == 5
        for row in rival["round_results"]:
            assert row["record_system"] == "erp"
            assert row["staffing_policy"] == "lean"
            assert row["staff_cost_cents"] == row["overtime_cents"] == 0
        for tid, tables in ((a, own), (b, rival)):
            ids = {row["invoice_id"] for row in tables["invoices"]}
            assert ids and all(ref.startswith(f"INV_{tid}_") for ref in ids)
            payments = tables["payments"]
            assert payments and {p["invoice_id"] for p in payments} <= ids
            assert len({p["payment_id"] for p in payments}) == len(payments)
            for row in tables["round_results"]:
                assert (
                    row["opening_cents"] + row["recognized_cents"] - row["paid_cents"]
                    == row["closing_cents"]
                )


def test_workforce_migration_and_team_isolation(tmp_path, monkeypatch):
    asyncio.run(_exercise(tmp_path, monkeypatch))
