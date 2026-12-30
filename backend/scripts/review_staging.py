"""Two concurrent v7, v8 or v9 classrooms in a new socket-only PostgreSQL 16 cluster."""

import asyncio
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from time import perf_counter

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

# e6_replay establishes a fresh test signing key and an in-memory fallback URL.
from e6_replay import PACK, ROOT, load_runtime_pack, plan, rejected

from app.models.platform import (
    Casepack,
    Course,
    Enrollment,
    Section,
    SimulationInstance,
    Team,
    User,
)
from app.round.db import make_engine
from app.round.models import RoundResult
from app.scheduling.service import Scheduler
from app.services.instructor_start import start_instance
from app.simulation.service import SimulationService
from app.transformation.company_snapshot import snapshot

BIN = Path("/usr/lib/postgresql/16/bin")
CLASSES = (1, 2)


def roster(iid):
    return range((iid - 1) * 10 + 1, iid * 10 + 1)


async def seed(url, measured, control):
    engine = create_async_engine(url)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            runtime = load_runtime_pack(PACK)
            m = runtime.casepack.metadata
            pack = dict(
                pack_key=m.pack_key,
                pack_version=m.pack_version,
                pack_digest=runtime.pack_digest,
            )
            session.add(
                Casepack(
                    **pack,
                    schema_version=m.schema_version,
                    display_name=m.display_name,
                    vertical=m.vertical,
                    rounds=m.rounds,
                    path=str(PACK),
                    validation_json={"errors": [], "warnings": [], "exit_code": 0},
                )
            )
            session.add(
                User(
                    id=1,
                    role="instructor",
                    name="Teacher",
                    email="teacher@example.test",
                )
            )
            await session.flush()
            session.add(
                Course(
                    id=1,
                    course_code="MIS",
                    course_name="Replay",
                    academic_year="2026",
                    semester="A",
                    instructor_id=1,
                )
            )
            await session.flush()
            for iid in CLASSES:
                session.add(
                    Section(
                        id=iid,
                        course_id=1,
                        section_code=f"C{iid}",
                        section_name=f"Class {iid}",
                        max_teams=10,
                        team_size_min=1,
                    )
                )
                await session.flush()
                session.add(
                    SimulationInstance(
                        instance_id=iid, section_id=iid, total_rounds=m.rounds, **pack
                    )
                )
                await session.flush()
                for tid in roster(iid):
                    session.add(
                        Team(
                            id=tid, instance_id=iid, section_id=iid, name=f"Team {tid}"
                        )
                    )
                    session.add(
                        User(
                            id=tid + 1,
                            role="student",
                            name=f"Student {tid}",
                            student_id=f"S{tid}",
                            email=f"s{tid}@example.test",
                        )
                    )
                await session.flush()
                for tid in roster(iid):
                    session.add(
                        Enrollment(
                            team_id=tid, section_id=iid, user_id=tid + 1, role="student"
                        )
                    )
                await session.flush()
                await start_instance(
                    session,
                    iid,
                    runtime.pack_digest,
                    {tid: "cost_leadership" for tid in roster(iid)},
                    invoice_pilot=True,
                    workforce_pilot=True,
                    stock_pilot=True,
                    sales_pilot=True,
                    people_pilot=True,
                    measured_pilot=measured or control,
                    control_pilot=control,
                    limited_support=control and iid == CLASSES[-1],
                )
                await session.commit()
    finally:
        await engine.dispose()


def close(url, t, control):
    engine = make_engine(url)
    try:
        service = SimulationService(engine, load_runtime_pack(PACK))
        for iid in CLASSES:
            for n, team in enumerate(roster(iid), 1):
                sheet = service.patch_sheet(iid, team, t, 0, plan(n, t))
                assert sheet.revision == 1
        end = datetime.now(timezone.utc) - timedelta(seconds=1)
        with Session(engine) as session:
            scheduler = Scheduler(session)
            for iid in CLASSES:
                scheduler.set_schedule(
                    iid,
                    t,
                    end - timedelta(hours=1),
                    end,
                    auto_advance=True,
                    grace_period_minutes=1,
                )
            session.commit()
            # Expiry must reject a student change even before a worker ticks.
            for iid in CLASSES:
                rejected(
                    "locked", service.patch_sheet, iid, roster(iid)[0], t, 1, plan(1, t)
                )
            states = [r for r in scheduler.tick(end) if r["round_number"] == t]
            assert len(states) == 2 and all(
                r["state"] == "locked" and not r["failures"] for r in states
            ), states
        barrier = Barrier(2, timeout=30)

        def advance(iid):
            with Session(engine) as session:
                scheduler = Scheduler(session)
                barrier.wait()
                start = perf_counter()
                result = scheduler.advance_now(iid, t, end + timedelta(minutes=1))
                elapsed = perf_counter() - start
                assert result["state"] == "advanced" and not result["failures"], result
                return elapsed

        start = perf_counter()
        with ThreadPoolExecutor(max_workers=2) as pool:
            elapsed = list(pool.map(advance, CLASSES))
        wall = perf_counter() - start
        assert wall < sum(elapsed)
        print(
            f"Q{t} simultaneous advances: {[round(x,3) for x in elapsed]} seconds, wall {wall:.3f}",
            flush=True,
        )
        validate(engine, t, control)
    finally:
        engine.dispose()


def validate(engine, t, control):
    with Session(engine) as session:
        for table, expected in (
            ("transformation_round_v1", 2 * t),
            ("round_result", 20 * t),
            ("simulation_checkpoint_v1", 20 * (t + 1)),
        ):
            assert session.scalar(text(f"SELECT count(*) FROM {table}")) == expected
        assert (
            session.scalar(
                text("SELECT count(*) FROM simulation_run_v1 WHERE advanced_round=:t"),
                {"t": t},
            )
            == 20
        )
        for iid in CLASSES:
            instance = session.get(SimulationInstance, iid)
            for tid in roster(iid):
                results = session.scalars(
                    select(RoundResult.payload)
                    .where(RoundResult.instance_id == iid, RoundResult.team_id == tid)
                    .order_by(RoundResult.round)
                ).all()
                assert len(results) == t
                records = [r["transformation"]["record"] for r in results]
                report = snapshot(
                    records,
                    section_id=iid,
                    instance_id=iid,
                    team_id=tid,
                    started_at=instance.started_at,
                    pack_digest=instance.pack_digest,
                    people=True,
                    workforce=True,
                    stock=True,
                    sales=True,
                )
                assert (
                    report["schema_version"] == (6 if control else 5)
                    and report["through_round"] == t
                )
                assert all(
                    r["firm"] == str(tid) and r["balance_sheet"]["balanced"]
                    for r in records
                )


async def verify_final_reports(url):
    """Exercise the final student read and both grade exports on the disposable class."""
    import csv
    import io
    from math import isclose
    from app.api.runtime_transformation import read_transformation
    from app.api.instructor import GradeConfigIn, export_grades, update_grade_config

    engine = create_async_engine(url)
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            max_difference = 0.0
            teacher = await session.get(User, 1)
            for iid in CLASSES:
                instance = await session.get(SimulationInstance, iid)
                scores = {}
                for tid in roster(iid):
                    student = await session.get(User, tid + 1)
                    view = await read_transformation(instance, student, session, None)
                    comp = view["competition"]
                    limited = iid == CLASSES[-1]
                    assert comp["payables"]["support_base"] == (60 if limited else 2000)
                    assert all(p["it_support"]["available"] >= comp["payables"]["support_base"]
                               for p in comp["payables"]["periods"])
                    results = (
                        await session.scalars(
                            select(RoundResult.payload)
                            .where(
                                RoundResult.instance_id == iid,
                                RoundResult.team_id == tid,
                            )
                            .order_by(RoundResult.round)
                        )
                    ).all()
                    values = [
                        x["transformation"]["record"]["firm_score"] for x in results
                    ]
                    assert (
                        len(values)
                        == len(comp["payables"]["periods"])
                        == comp["score_evidence"]["round_no"]
                        == 10
                    )
                    # The independent evidence sums perspective components in a
                    # different order. Reject differences beyond floating-point noise.
                    evidence = comp["score_evidence"]["firm_score"]
                    max_difference = max(max_difference, abs(evidence - values[-1]))
                    assert isclose(evidence, values[-1], rel_tol=0, abs_tol=1e-12), (
                        tid,
                        evidence,
                        values[-1],
                    )
                    scores[f"Team {tid}"] = values
                for mode in ("final", "average"):
                    await update_grade_config(
                        iid,
                        GradeConfigIn(
                            rounds_mode=mode,
                            weight_financial=0.25,
                            weight_customer=0.25,
                            weight_learning_growth=0.25,
                            weight_internal_process=0.25,
                        ),
                        session,
                        teacher,
                    )
                    response = await export_grades(iid, session, teacher)
                    rows = list(
                        csv.DictReader(io.StringIO(response.body.decode("utf-8-sig")))
                    )
                    assert (
                        len(rows) == len(scores)
                        and {r["team_name"] for r in rows} == scores.keys()
                    )
                    for row in rows:
                        group = row["comparison_group"]
                        assert ("limited support" if limited else "standard support") in group
                        assert "10 firms" in group and f"{mode} | 10 rounds" in group
                        values = scores[row["team_name"]]
                        expected = (
                            values[-1] if mode == "final" else sum(values) / len(values)
                        )
                        assert isclose(
                            float(row["final_grade"]), expected, abs_tol=1e-6
                        )
                        assert isclose(
                            float(row["final_realised_value"]), values[-1], abs_tol=1e-6
                        )
        print(f"Largest absolute score difference {max_difference:.3g}")
        print("PASS: all 20 final student views and 40 final/average grades")
    finally:
        await engine.dispose()


def rehearse(measured=False, control=False):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with TemporaryDirectory(prefix="mis-pg-", dir="/tmp") as tmp:
        data = Path(tmp) / "data"
        url = f"postgresql+asyncpg://postgres@/postgres?host={tmp}"
        env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
        env.update(DATABASE_URL=url, PYTHONPATH=str(ROOT))

        def run(program, *args):
            subprocess.run(
                [program, *args],
                check=True,
                cwd=ROOT,
                env=env,
                stdout=subprocess.DEVNULL,
            )

        run(
            BIN / "initdb",
            "-D",
            data,
            "-U",
            "postgres",
            "--auth-local=trust",
            "--auth-host=reject",
            "--encoding=UTF8",
            "--no-locale",
        )

        def pg_control(*args):
            run(BIN / "pg_ctl", "-D", data, "-w", *args)

        def start():
            pg_control(
                "start",
                "-l",
                Path(tmp) / "server.log",
                "-o",
                f"-k {tmp} -c listen_addresses=''",
            )

        start()
        try:
            engine = make_engine(url)
            try:
                with engine.connect() as connection:
                    location = connection.execute(
                        text(
                            "SELECT current_setting('data_directory'),inet_server_addr(),current_setting('server_version')"
                        )
                    ).one()
                    assert (
                        location[0] == str(data)
                        and location[1] is None
                        and location[2].startswith("16.")
                    ), location
                    print(f"Isolated PostgreSQL {location[2]}", flush=True)
            finally:
                engine.dispose()
            run(sys.executable, "-m", "alembic", "upgrade", "head")
            asyncio.run(seed(url, measured, control))
            close(url, 1, control)
            pg_control("stop", "-m", "fast")
            start()
            engine = make_engine(url)
            try:
                validate(engine, 1, control)
                service = SimulationService(engine, load_runtime_pack(PACK))
                with Session(engine) as session:
                    for iid in CLASSES:
                        team = roster(iid)[0]
                        assert (
                            service.advance(iid, team, 1, 1)
                            == session.get(RoundResult, (iid, team, 1)).payload
                        )
            finally:
                engine.dispose()
            for quarter in range(2, 11):
                close(url, quarter, control)
            if control:
                asyncio.run(verify_final_reports(url))
            print("PASS: restart, deadlines, two concurrent sections, 200 team closes")
        finally:
            pg_control("stop", "-m", "fast")


if __name__ == "__main__":
    # Do not inherit libpq service or host overrides in the client process.
    for key in tuple(os.environ):
        if key.startswith("PG"):
            del os.environ[key]
    import argparse

    cli = argparse.ArgumentParser()
    cli.add_argument(
        "--measured", action="store_true", help="Rehearse v8 instead of v7"
    )
    cli.add_argument(
        "--controls", action="store_true", help="Rehearse v9 invoice controls"
    )
    args = cli.parse_args()
    rehearse(args.measured, args.controls)
