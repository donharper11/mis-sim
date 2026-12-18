"""Add a pack 0.8.0 (IS objectives) section to a disposable browser database.

The demo seed keeps sections A and B on the live packs. This registers the 0.8.0
quellis_transformation pack and adds Section O with two teams and two students so
the Strategy objective selector, gates and derived advantage can be proved.
Refuses any database that is not the local browser file.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from sqlalchemy.engine import make_url


def main() -> None:
    url = make_url(os.environ["DATABASE_URL"])
    if url.get_backend_name() != "sqlite" or not str(Path(url.database or "").resolve()).startswith("/tmp/mis_sim_browser_"):
        raise SystemExit("refusing a database that is not a local browser file")
    backend = Path(__file__).resolve().parents[2] / "backend"
    sys.path.insert(0, str(backend))
    asyncio.run(add_section())


async def add_section() -> None:
    from datetime import datetime, timezone

    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.casepack.registry import register_casepack
    from app.database import async_session
    from app.models.platform import Course, Section, SimulationInstance, Team, User
    from app.round.db import make_engine
    from app.services.auth import hash_password
    from app.services.platform import EnrollmentService, InstanceService, SectionService, TeamService
    from app.simulation.service import SimulationService
    from app.transformation.model import load_content

    pack_dir = Path(__file__).resolve().parents[2] / "backend" / "packs" / "quellis_transformation_080"
    async with async_session() as session:
        course = await session.scalar(select(Course).where(Course.course_code == "MIS-PLATFORM"))
        if course is None:
            raise SystemExit("the disposable cohort is missing")
        existing = await session.scalar(select(Section).where(Section.course_id == course.id, Section.section_code == "O"))
        if existing is not None:
            raise SystemExit("section O already exists")

        def register(sync):
            register_casepack(sync, pack_dir)

        await session.run_sync(register)
        section = await SectionService.create(session, course.id, section_code="O", section_name="Section Objectives")
        instance = await InstanceService.create(
            session, section.id, pack_key="quellis_transformation", pack_version="0.8.0", total_rounds=10, settings={},
        )
        company_names = load_content(pack_dir)["display"]["rival_companies"]
        teams = []
        for number in (1, 2):
            teams.append(await TeamService.create(session, instance.instance_id, section.id, name=company_names[number - 1]))
        students = []
        for number, team in zip((1, 2), teams):
            student = User(
                student_id=f"M2-60{number}", name=f"M2 Student 6-{number}", email=f"m2.student.6.{number}@example.edu",
                role="student", password_hash=hash_password("StudentPass!2026"), is_active=True,
            )
            session.add(student)
            await session.flush()
            await EnrollmentService.create(session, section.id, student.id, team_id=team.id)
            students.append(student.student_id)
        await session.commit()
        instance_id = instance.instance_id
        section_id = section.id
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
    Path("/tmp/objectives-section.json").write_text(json.dumps({
        "section_id": section_id, "instance_id": instance_id,
        "student_id": students[0], "second_student_id": students[1],
        "team_ids": team_ids,
    }), encoding="utf-8")
    print(f"section O instance {instance_id} on quellis_transformation 0.8.0; students {students[0]}, {students[1]}")


if __name__ == "__main__":
    main()
