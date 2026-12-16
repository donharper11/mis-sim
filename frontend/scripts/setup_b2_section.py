"""Add a three-team model section to a disposable readiness database.

The competent, middle, and negligent rehearsal shares one market, so the three
teams have to be in one section. Refuses any database that is not the local
browser file. Does not print the student password.
"""

from __future__ import annotations

import ast
import asyncio
import json
import os
import sys
from pathlib import Path

from sqlalchemy.engine import make_url

ROSTER = (
    ("M2-311", "M2 Student 3-11", "m2.student.3.11@example.edu", "Competent"),
    ("M2-312", "M2 Student 3-12", "m2.student.3.12@example.edu", "Middle"),
    ("M2-313", "M2 Student 3-13", "m2.student.3.13@example.edu", "Negligent"),
)


def student_password() -> str:
    src = (Path(__file__).resolve().parents[2] / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        func = node.func
        name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
        if name != "hash_password":
            continue
        arg = node.args[0]
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    raise SystemExit("student password literal was not found")


def main() -> None:
    url = make_url(os.environ["DATABASE_URL"])
    if url.get_backend_name() != "sqlite" or not str(Path(url.database or "").resolve()).startswith("/tmp/mis_sim_browser_"):
        raise SystemExit("refusing a database that is not a local browser file")
    backend = Path(__file__).resolve().parents[2] / "backend"
    sys.path.insert(0, str(backend))
    asyncio.run(add_section())


async def add_section() -> None:
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.casepack.registry import register_casepack
    from app.database import async_session
    from app.models.platform import Course, Section, SimulationInstance, User
    from app.round.db import make_engine
    from app.services.auth import hash_password
    from app.services.platform import EnrollmentService, InstanceService, SectionService, TeamService
    from app.simulation.service import SimulationService

    pack_dir = Path(__file__).resolve().parents[2] / "backend" / "packs" / "quellis_transformation"
    password_hash = hash_password(student_password())
    async with async_session() as session:
        course = await session.scalar(select(Course).where(Course.course_code == "MIS-PLATFORM"))
        if course is None:
            raise SystemExit("the disposable cohort is missing")
        existing = await session.scalar(select(Section).where(Section.course_id == course.id, Section.section_code == "C"))
        if existing is not None:
            raise SystemExit("section C already exists")

        def register(sync):
            register_casepack(sync, pack_dir)

        await session.run_sync(register)
        section = await SectionService.create(session, course.id, section_code="C", section_name="Section C")
        instance = await InstanceService.create(
            session, section.id, pack_key="quellis_transformation", pack_version="0.4.1", total_rounds=10, settings={},
        )
        from app.transformation.model import load_content
        from datetime import datetime, timezone
        company_names = load_content(pack_dir)["display"]["rival_companies"][2:2 + len(ROSTER)]
        teams = []
        for (_student_id, _name, _email, _team_name), team_name in zip(ROSTER, company_names):
            teams.append(await TeamService.create(session, instance.instance_id, section.id, name=team_name))
        for (student_id, name, email, _team_name), team in zip(ROSTER, teams):
            student = User(
                student_id=student_id, name=name, email=email, role="student",
                password_hash=password_hash, is_active=True,
            )
            session.add(student)
            await session.flush()
            await EnrollmentService.create(session, section.id, student.id, team_id=team.id)
        await session.commit()
        instance_id = instance.instance_id
        team_ids = [team.id for team in teams]

    engine = make_engine()
    try:
        from app.casepack.registry import resolve_runtime_pack
        with Session(engine) as sync:
            row = sync.get(SimulationInstance, instance_id)
            pack = resolve_runtime_pack(sync, row.pack_key, row.pack_version)
        service = SimulationService(engine, pack)
        for team_id in team_ids:
            service.initialize(instance_id, team_id, "cost_leadership")
        with Session(engine) as sync:
            row = sync.get(SimulationInstance, instance_id)
            row.current_round = 1
            row.status = "active"
            row.started_at = datetime.now(timezone.utc)
            sync.commit()
    finally:
        engine.dispose()
    Path("/tmp/b2-section.json").write_text(json.dumps({
        "instance_id": instance_id,
        "students": [row[0] for row in ROSTER],
        "teams": [row[3] for row in ROSTER],
    }), encoding="utf-8")
    print(f"section C instance {instance_id} with Competent, Middle, and Negligent")


if __name__ == "__main__":
    main()
