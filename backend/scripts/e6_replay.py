"""Ten-firm v7 acceptance replay. Run with python scripts/e6_replay.py from backend.

All database connections use a new temporary SQLite directory or memory.
The benchmark has no option to connect to an existing database.
"""

# ruff: noqa: E402
import asyncio
import json
import os
import secrets
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from multiprocessing import get_context
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["SECRET_KEY"] = secrets.token_hex(32)

from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

import test_round_control_api as rc
from test_operations_pilot import PACK, buy
from app.models.base import Base
from app.models.platform import Enrollment, Section, SimulationInstance, Team, User
from app.round.db import make_engine
from app.scheduling.service import Scheduler
from app.services.instructor_start import RUNTIME_TABLES, start_instance
from app.simulation.content import load_runtime_pack
from app.simulation.service import SimulationService
from app.simulation.types import SimulationError

TEAMS = range(1, 11)
DB = "round_control.db"


async def setup(directory):
    rc.PACK = PACK
    engine, factory, data = await rc._fixture(directory)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(
                Base.metadata.create_all, tables=[m.__table__ for m in RUNTIME_TABLES]
            )
        async with factory() as session:
            instance = await session.get(SimulationInstance, 1)
            instance.status, instance.current_round = "setup", 0
            section = await session.get(Section, instance.section_id)
            section.max_teams = len(TEAMS)
            for tid in range(2, 11):
                if tid > 2:
                    session.add(
                        Team(
                            id=tid,
                            instance_id=1,
                            section_id=section.id,
                            name=f"Firm {tid}",
                        )
                    )
                student = User(
                    student_id=f"S{tid}",
                    name=f"Student {tid}",
                    email=f"s{tid}@example.test",
                    role="student",
                    password_hash=data["student"].password_hash,
                )
                session.add(student)
                await session.flush()
                session.add(
                    Enrollment(
                        section_id=section.id,
                        user_id=student.id,
                        team_id=tid,
                        role="student",
                    )
                )
            await session.flush()
            await start_instance(
                session,
                1,
                instance.pack_digest,
                {tid: "cost_leadership" for tid in TEAMS},
                invoice_pilot=True,
                workforce_pilot=True,
                stock_pilot=True,
                sales_pilot=True,
                people_pilot=True,
            )
            await session.commit()
    finally:
        await engine.dispose()


def plan(team, t):
    commands = []
    if t == 1 and team % 2:
        commands.extend([buy("knowledge"), buy("collab")])
    if t == 1 and team in (2, 4):
        commands.append(buy("kingdee"))
    if t in (3, 4) and team in (2, 4):
        action = "ap_parallel" if t == 3 else "ap_transfer"
        commands.append(dict(key=action, op="model_" + action, choice="kingdee"))
    if t == 5 and team in (2, 4):
        commands.append(buy("integration"))
    if t in (4, 7) and team % 3 == 0:
        commands.append(dict(key="stock_count", op="model_stock_count", choice="count"))
    if t == 2 and team % 2:
        commands.append(
            dict(key="collections", op="model_collections", choice="followup")
        )
    if t in (3, 6, 8) and team in (3, 5):
        commands.append(
            dict(
                key="guide_access",
                op="model_guide_access",
                choice={3: "limited", 6: "offline", 8: "shared"}[t],
            )
        )
    return dict(version=1, replace_categories={"transformation": commands})


def rejected(code, operation, *args):
    try:
        operation(*args)
    except SimulationError as exc:
        assert exc.code == code, exc
    else:
        raise AssertionError(f"Expected {code}")


def deadlines(engine, service):
    end = datetime.now(timezone.utc)
    grace = timedelta(minutes=1)
    with Session(engine) as session:
        scheduler = Scheduler(session)
        scheduler.set_schedule(
            1,
            1,
            end - timedelta(hours=1),
            end,
            auto_advance=True,
            grace_period_minutes=1,
        )
        session.commit()

        def check(when, state):
            (result,) = scheduler.tick(when)
            assert result["state"] == state and not result["failures"], result

        check(end - timedelta(seconds=1), "pending")
        check(end, "locked")
        rejected("locked", service.patch_sheet, 1, 1, 1, 1, plan(1, 1))
        check(end + grace - timedelta(seconds=1), "locked")
        start = perf_counter()
        check(end + grace, "advanced")
        duration = perf_counter() - start
        check(end + grace, "advanced")
        return duration


def fault_replay(path, pack):
    """Compare normal Q5 against two failed commit boundaries on a database copy."""
    branch = path.with_name("fault.db")
    with sqlite3.connect(path) as source, sqlite3.connect(branch) as dest:
        source.backup(dest)
    engine = make_engine(f"sqlite:///{branch}")

    @event.listens_for(engine, "connect")
    def enforce(conn, _):
        conn.execute("pragma foreign_keys=on")

    service = SimulationService(engine, pack)
    try:
        with engine.begin() as c:
            c.exec_driver_sql("CREATE TABLE parent(id INTEGER PRIMARY KEY)")
            c.exec_driver_sql(
                "CREATE TABLE fault(id INTEGER REFERENCES parent(id) DEFERRABLE INITIALLY DEFERRED)"
            )
        for table, market_rows in (("transformation_round_v1", 0), ("round_result", 1)):
            with engine.begin() as c:
                c.exec_driver_sql(
                    f"CREATE TRIGGER fail AFTER INSERT ON {table} BEGIN INSERT INTO fault VALUES(1); END"
                )
            try:
                service.advance(1, 1, 5, 1)
            except IntegrityError as exc:
                assert "FOREIGN KEY constraint failed" in str(exc)
            else:
                raise AssertionError("Deferred commit should fail")
            engine.dispose()
            with engine.begin() as c:
                assert (
                    c.exec_driver_sql(
                        "SELECT count(*) FROM transformation_round_v1 WHERE round=5"
                    ).scalar()
                    == market_rows
                )
                for name in ("round_result", "simulation_checkpoint_v1"):
                    assert (
                        c.exec_driver_sql(
                            f"SELECT count(*) FROM {name} WHERE round=5"
                        ).scalar()
                        == 0
                    )
                assert (
                    c.exec_driver_sql(
                        "SELECT count(*) FROM simulation_run_v1 WHERE advanced_round=4 AND status='locked'"
                    ).scalar()
                    == 10
                )
                c.exec_driver_sql("DROP TRIGGER fail")
        return service.advance(1, 1, 5, 1)
    finally:
        engine.dispose()


def close(path, first, last):
    pack = load_runtime_pack(PACK)
    engine = make_engine(f"sqlite:///{path}")
    service = SimulationService(engine, pack)
    timings = []
    try:
        for t in range(first, last + 1):
            for team in TEAMS:
                assert service.patch_sheet(1, team, t, 0, plan(team, t)).revision == 1
            if t == 1:
                elapsed = deadlines(engine, service)
            else:
                for team in TEAMS:
                    if team == 10 and t == 2:
                        rejected("round_state", service.advance, 1, 1, t, 1)
                    assert service.lock(1, team, t, 1).locked_revision == 1
                rejected("locked", service.patch_sheet, 1, 1, t, 1, plan(1, t))
                if t == 5:
                    recovered = fault_replay(path, pack)
                start = perf_counter()
                for team in TEAMS:
                    result = service.advance(1, team, t, 1)
                    assert result["transformation"]["record"]["balance_sheet"][
                        "balanced"
                    ]
                    if t == 5 and team == 1:
                        assert result == recovered, "Failed commit changed replay"
                elapsed = perf_counter() - start
            retry = perf_counter()
            with sqlite3.connect(path) as db:
                for team in TEAMS:
                    stored = db.execute(
                        "SELECT payload FROM round_result WHERE round=? AND team_id=?",
                        (t, team),
                    ).fetchone()[0]
                    assert service.advance(1, team, t, 1) == json.loads(stored)
                rejected("revision_conflict", service.advance, 1, 1, t, 0)
                assert (
                    db.execute("SELECT count(*) FROM round_result").fetchone()[0]
                    == 10 * t
                )
            repeat = perf_counter() - retry
            timings.append([round(elapsed, 3), round(repeat, 3)])
            print(f"Q{t} close and retry seconds: {timings[-1]}", flush=True)
        return timings
    finally:
        engine.dispose()


async def reports(path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{path}")
    factory = async_sessionmaker(engine, expire_on_commit=False)
    headers = rc._headers(SimpleNamespace(id=1, role="instructor"))
    latency = []
    sizes = []
    try:
        async with AsyncClient(
            transport=ASGITransport(app=rc._app(factory)), base_url="http://test"
        ) as client:
            for tid in TEAMS:
                start = perf_counter()
                res = await client.get(
                    "/api/instances/1/transformation/company-history",
                    params={"team_id": tid},
                    headers=headers,
                )
                latency.append(round(perf_counter() - start, 3))
                assert res.status_code == 200, res.text[:300]
                body = res.json()
                assert body["schema_version"] == 5 and body["through_round"] == 10
                sizes.append(len(res.content))
    finally:
        await engine.dispose()
    return dict(report_seconds=latency, report_bytes=sizes)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with TemporaryDirectory(prefix="mis-e6-") as folder:
        path = Path(folder) / DB
        asyncio.run(setup(path.parent))
        with ProcessPoolExecutor(
            max_workers=1, mp_context=get_context("spawn")
        ) as pool:
            times = pool.submit(close, path, 1, 5).result()
        # The worker exited. The second half reads the same database in a new runtime.
        times.extend(close(path, 6, 10))
        stats = asyncio.run(reports(path))
        with sqlite3.connect(path) as db:
            for table, field in (
                ("round_result", "payload"),
                ("transformation_round_v1", "results"),
                ("transformation_round_v1", "state"),
            ):
                stats[f"{table}_{field}_bytes"] = db.execute(
                    f"SELECT sum(length(cast({field} as blob))) FROM {table}"
                ).fetchone()[0]
            assert (
                db.execute(
                    "SELECT count(*) FROM simulation_run_v1 WHERE status='completed' AND advanced_round=10"
                ).fetchone()[0]
                == 10
            )
        stats.update(
            db_bytes=path.stat().st_size,
            median_close_seconds=median(t[0] for t in times),
        )
        print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
