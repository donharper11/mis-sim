"""E1 end-to-end checks using two firms in a disposable competitive section."""

import asyncio
import csv
import io
import json
from zipfile import ZipFile
from datetime import timedelta
from hashlib import sha256
from copy import deepcopy

from httpx import ASGITransport, AsyncClient
from sqlalchemy import update

import test_round_control_api as rc
from test_operations_pilot import PACK, buy
from app.config import settings
from app.models.base import Base
from app.models.platform import Enrollment, SimulationInstance, User
from app.round.db import make_engine
from app.round.models import RoundResult
from app.services.instructor_start import RUNTIME_TABLES
from app.simulation.service import SimulationService
from app.transformation import operations

TABLES = {"invoices", "payments", "receipt_history", "round_results", "events"}


def _tables(snapshot):
    assert snapshot["schema_version"] == 1
    assert snapshot["snapshot_id"]
    tables = {t["key"]: t for t in snapshot["tables"]}
    assert set(tables) == TABLES and len(snapshot["tables"]) == len(TABLES)
    for table in tables.values():
        columns = table["columns"]
        assert table["label"] and columns
        assert table["row_count"] == len(table["rows"])
        assert all(set(r) == set(columns) for r in table["rows"])
        assert all(
            1 <= r["round_no"] <= snapshot["through_round"] for r in table["rows"]
        )
        assert not set(columns) & {
            "observed",
            "issue",
            "err",
            "section_state",
            "decisions",
            "confidence",
            "external_effects",
        }
    return tables


def _check_csv(body, table):
    rows = csv.reader(io.StringIO(body.decode("utf-8-sig")))
    assert next(rows) == table["columns"]
    assert list(rows) == [
        [str(r[k]) if r[k] is not None else "" for k in table["columns"]]
        for r in table["rows"]
    ]


async def _exercise(tmp_path, monkeypatch):
    monkeypatch.setattr(rc, "PACK", PACK)
    engine, factory, data = await rc._fixture(tmp_path)
    db_url = f"sqlite:///{data['db_path']}"
    monkeypatch.setattr(settings, "DATABASE_URL", db_url)
    sync = make_engine(db_url)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(
                Base.metadata.create_all, tables=[x.__table__ for x in RUNTIME_TABLES]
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
        owner = rc._headers(data["owner"])
        student = rc._headers(data["student"])
        rival = rc._headers(peer)
        service = SimulationService(sync, data["runtime"])
        url = f"/api/instances/{iid}/transformation"
        history = url + "/company-history"
        export = history + "/export"
        start = f"/api/instructor/instances/{iid}/start"
        async with AsyncClient(
            transport=ASGITransport(app=rc._app(factory)), base_url="http://test"
        ) as client:

            async def read(headers=student, **params):
                response = await client.get(history, headers=headers, params=params)
                assert response.status_code == 200, response.text[:300]
                assert "no-store" in response.headers["cache-control"]
                return response.json()

            readiness = (await client.get(start + "-readiness", headers=owner)).json()
            assert readiness["ready"], readiness
            response = await client.post(
                start,
                headers=owner,
                json=dict(
                    invoice_pilot=True,
                    confirm_instance_id=iid,
                    expected_pack_digest=readiness["pack_digest"],
                    team_strategies=[
                        dict(team_id=tid, strategy_key="cost_leadership")
                        for tid in (a, b)
                    ],
                ),
            )
            assert response.status_code == 200, response.text
            assert (await client.get(history)).status_code == 401
            assert (
                await client.get(history, headers=rc._headers(data["other"]))
            ).status_code == 403
            assert (
                await client.get(history, headers=student, params={"team_id": b})
            ).status_code == 403
            assert (
                await client.get(history, headers=student, params={"through_round": 1})
            ).status_code == 409
            empty = await read()
            assert empty["through_round"] == 0
            assert empty["opening"] is True
            opening = {t["key"]: t for t in empty["tables"]}
            assert opening["systems"]["row_count"] > 0
            assert opening["vendors"]["row_count"] > 0
            assert opening["quality"]["columns"] == ["record", "symptom"]
            assert opening["quality"]["row_count"] > 0
            assert all(
                row["amount_cents"] == 0 for row in opening["opening_accounts"]["rows"]
            )
            assert any(
                row["amount_cents"]
                for row in opening["benchmark_balance_sheet"]["rows"]
            )
            assert "benchmark" in empty["basis"].lower()
            assert not TABLES.intersection(opening)
            assert (await read(rival))["snapshot_id"] != empty["snapshot_id"]
            assert (
                await client.get(
                    export,
                    headers=student,
                    params=dict(snapshot_id=empty["snapshot_id"], through_round=0),
                )
            ).status_code == 200
            csv_file = await client.get(
                export,
                headers=student,
                params=dict(
                    snapshot_id=empty["snapshot_id"], through_round=0, table="systems"
                ),
            )
            _check_csv(csv_file.content, opening["systems"])
            saved = await client.patch(
                url,
                headers=student,
                json=dict(expected_revision=0, commands=[buy("kingdee")]),
            )
            assert saved.status_code == 200, saved.text
            assert await read() == empty

            def lock(t):
                return {
                    tid: service.lock(
                        iid, tid, t, service.read(iid, tid).sheet.revision
                    ).locked_revision
                    for tid in (a, b)
                }

            locks = lock(1)
            assert await read() == empty
            original = service.advance(iid, a, 1, locks[a])
            # The market row for B already exists. Its own close has not committed.
            assert (await read(rival))["through_round"] == 0
            first = await read()
            assert first["through_round"] == 1
            service.advance(iid, b, 1, locks[b])
            assert service.advance(iid, a, 1, locks[a]) == original
            assert await read() == first
            competitor = await read(rival)
            assert competitor["snapshot_id"] != first["snapshot_id"]
            assert await read(owner, team_id=b) == competitor
            assert (
                "section_state"
                not in (await client.get(url, headers=student)).json()["competition"]
            )
            assert await read(through_round=0) == empty
            own = _tables(first)
            other = _tables(competitor)
            ids = {r["invoice_id"] for r in own["invoices"]["rows"]}
            assert ids and ids.isdisjoint(
                r["invoice_id"] for r in other["invoices"]["rows"]
            )
            assert all(i.startswith(f"INV_{a}_") for i in ids)
            assert (
                first["controls"]["invoice_count"]
                == len(original["transformation"]["record"]["payables"]["rows"])
                == len(ids)
            )

            for t in (2, 3):
                if t == 3:
                    command = dict(
                        key="ap_transfer", op="model_ap_transfer", choice="kingdee"
                    )
                    saved = await client.patch(
                        url,
                        headers=student,
                        json=dict(expected_revision=0, commands=[command]),
                    )
                    assert saved.status_code == 200, saved.text
                locks = lock(t)
                for tid in (a, b):
                    service.advance(iid, tid, t, locks[tid])
            latest = await read()
            assert latest["through_round"] == 3
            assert first == await read(through_round=1)
            assert latest["snapshot_id"] != first["snapshot_id"]
            tables = _tables(latest)
            events = tables["events"]["rows"]
            assert events and len({r["event_id"] for r in events}) == len(events)
            assert [r for r in events if r["round_no"] == 1] == own["events"]["rows"]
            payments = tables["payments"]["rows"]
            assert (
                payments
                and sum(r["paid_cents"] for r in payments)
                == latest["controls"]["paid_cents"]
            )
            assert (
                latest["controls"]["invoice_count"] == tables["invoices"]["row_count"]
            )
            totals = tables["round_results"]["rows"]
            assert totals[-1]["transferred_cents"] > 0
            assert latest["controls"]["closing_cents"] == totals[-1]["closing_cents"]

            params = dict(through_round=3, snapshot_id=latest["snapshot_id"])
            assert (
                await client.get(
                    export, headers=student, params=dict(params, team_id=b)
                )
            ).status_code == 403
            assert (
                await client.get(export, headers=rival, params=params)
            ).status_code == 409
            assert (
                await client.get(
                    export, headers=student, params=dict(params, through_round=1)
                )
            ).status_code == 409
            response = await client.get(export, headers=student, params=params)
            assert response.status_code == 200
            assert "no-store" in response.headers["cache-control"]
            assert (
                await client.get(export, headers=student, params=params)
            ).content == response.content
            assert (
                await client.get(
                    export, headers=student, params=dict(params, table="section_state")
                )
            ).status_code == 422
            with ZipFile(io.BytesIO(response.content)) as archive:
                assert set(archive.namelist()) == {
                    "manifest.json",
                    *(k + ".csv" for k in TABLES),
                }
                manifest = json.loads(archive.read("manifest.json"))
                assert manifest["snapshot_id"] == latest["snapshot_id"]
                assert manifest["controls"] == latest["controls"]
                for meta in manifest["tables"]:
                    assert (
                        sha256(archive.read(meta["file"])).hexdigest() == meta["sha256"]
                    )
                for key, table in tables.items():
                    _check_csv(archive.read(key + ".csv"), table)
            old = dict(
                through_round=1, snapshot_id=first["snapshot_id"], table="events"
            )
            response = await client.get(export, headers=student, params=old)
            assert (
                response.status_code == 200
                and "events.csv" in response.headers["content-disposition"]
            )
            _check_csv(response.content, own["events"])
            # The section-wide row is still present. A damaged per-team close
            # must not cause a fallback to it, or affect earlier prefixes.
            async with factory() as session:
                result = await session.get(RoundResult, (iid, a, 3))
                broken = deepcopy(result.payload)
                broken["transformation"]["record"]["firm"] = str(b)
                result.payload = broken
                await session.commit()
            assert (await client.get(history, headers=student)).status_code == 409
            assert first == await read(through_round=1)
            # Preserve the peer's records, change only the run generation.
            old_peer = await read(rival)
            async with factory() as session:
                instance = await session.get(SimulationInstance, iid)
                instance.started_at += timedelta(seconds=1)
                await session.commit()
            peer_after = await read(rival)
            assert old_peer["tables"] == peer_after["tables"]
            assert old_peer["snapshot_id"] != peer_after["snapshot_id"]
            assert (
                await client.get(
                    export,
                    headers=rival,
                    params=dict(through_round=3, snapshot_id=old_peer["snapshot_id"]),
                )
            ).status_code == 409
            async with factory() as session:
                await session.execute(
                    update(Enrollment)
                    .where(Enrollment.user_id == data["student"].id)
                    .values(is_active=False)
                )
                await session.commit()
            assert (
                await client.get(export, headers=student, params=params)
            ).status_code == 403
            async with factory() as session:
                instance = await session.get(SimulationInstance, iid)
                instance.settings = {operations.SETTING: operations.CREDIT_PROFILE}
                await session.commit()
            assert (await client.get(history, headers=rival)).status_code == 404
            assert (
                await client.get(export, headers=rival, params=params)
            ).status_code == 404
    finally:
        sync.dispose()
        await engine.dispose()


def test_history_and_exports_across_team_closes(tmp_path, monkeypatch):
    asyncio.run(_exercise(tmp_path, monkeypatch))
