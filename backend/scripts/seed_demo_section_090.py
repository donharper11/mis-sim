"""Create and optionally play a fresh 0.9.0 seeded demo section (dry-run by default).

Creates a fresh section on ``quellis_transformation@0.9.0`` with six opening-company
teams, one seeded demo student on each team, initializes round 1, then can drive every
team with calibrated 0.9 rival scripts for several rounds and leave the next round open.
This is a disposable-database seeded demo/test tool; it never drops existing data and
refuses an existing section code.

Usage (inside the API container, or with DATABASE_URL set):
    python scripts/seed_demo_section_090.py
    python scripts/seed_demo_section_090.py --apply --rounds 6
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.casepack.registry import aresolve_runtime_pack, resolve_runtime_pack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.platform import Course, Enrollment, Section, SimulationInstance, Team, User  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.services.platform import (  # noqa: E402
    EnrollmentService,
    InstanceService,
    SectionService,
    TeamService,
)
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import SheetPatchV1  # noqa: E402
from app.transformation.competition import OPENING_COMPANY_NAMES  # noqa: E402
from app.transformation.competition_calibrate import script_decisions  # noqa: E402
from app.transformation.models import TransformationRoundV1  # noqa: E402
from pilot_common import commands_from_decisions  # noqa: E402

PACK_KEY = "quellis_transformation"
PACK_VERSION = "0.9.0"
EXPECTED_ROUNDS = 10
EXPECTED_DIGEST = "ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f"
DEFAULT_SECTION_CODE = "F"
DEFAULT_SECTION_NAME = "Section F (0.9.0 Seeded Demo)"
DEFAULT_STUDENTS = "M2-101,M2-102,M2-103,M2-104,M2-105,M2-106"

# Six calibrated archetypes spanning the authored 0.9 strategy and risk range.
DEMO_TEAM_SCRIPTS: dict[str, str] = {
    "Ampfield Energy": "competent_cost_leadership",
    "Cellmark Power": "competent_cost_leadership",
    "Northstar Cell Works": "competent_differentiation",
    "Kestrel Batteries": "competent_intimacy",
    "Helio Storage": "median",
    "Brimstone Cells": "negligent",
}


async def _create_section(args: argparse.Namespace) -> tuple[int, list[tuple[int, str]]]:
    student_ids = [item.strip() for item in args.students.split(",") if item.strip()]
    if len(student_ids) != 6:
        raise SystemExit("REFUSED: provide exactly six comma-separated --students (one per team)")
    async with async_session() as session:
        try:
            runtime_pack = await aresolve_runtime_pack(session, PACK_KEY, PACK_VERSION)
        except Exception as exc:
            raise SystemExit(f"REFUSED: {PACK_KEY}@{PACK_VERSION} is not registered: {exc}") from exc
        if runtime_pack.pack_digest != EXPECTED_DIGEST:
            raise SystemExit(f"REFUSED: unexpected pack digest {runtime_pack.pack_digest}")
        existing = await session.scalar(select(Section).where(Section.section_code == args.section_code))
        if existing is not None:
            raise SystemExit(
                f"REFUSED: section code {args.section_code} already exists (id {existing.id})"
            )
        course = await session.scalar(select(Course).where(Course.course_code == args.course))
        if course is None:
            raise SystemExit(f"REFUSED: course {args.course} was not found")
        students = []
        for student_id in student_ids:
            student = await session.scalar(
                select(User).where(User.student_id == student_id, User.role == "student")
            )
            if student is None or not student.is_active:
                raise SystemExit(f"REFUSED: active demo student {student_id} was not found")
            students.append(student)
        names = [str(name) for name in OPENING_COMPANY_NAMES[:6]]
        if len(names) != 6:
            raise SystemExit(f"REFUSED: expected six opening company names, found {len(names)}")
        print(
            f"demo section {args.section_code} '{args.section_name}' on {PACK_KEY}@{PACK_VERSION} "
            f"digest={runtime_pack.pack_digest}"
        )
        print(
            "  teams: "
            + ", ".join(f"{name} ({student_ids[index]})" for index, name in enumerate(names))
        )
        print(
            f"  course={args.course} rounds_to_close={args.rounds} "
            f"leave_open_round={args.rounds + 1 if args.rounds < EXPECTED_ROUNDS else 'none (completed)'}"
        )
        if not args.apply:
            print("dry run: nothing written; re-run with --apply")
            return 0, []
        section = await SectionService.create(
            session,
            course.id,
            section_code=args.section_code,
            section_name=args.section_name,
            max_teams=8,
            team_size_min=1,
            team_size_max=6,
            is_active=True,
        )
        instance = await InstanceService.create(
            session,
            section.id,
            pack_key=PACK_KEY,
            pack_version=PACK_VERSION,
            total_rounds=EXPECTED_ROUNDS,
            settings={},
        )
        teams = []
        for index, name in enumerate(names):
            team = await TeamService.create(session, instance.instance_id, section.id, name=name)
            teams.append(team)
            await EnrollmentService.create(
                session, section.id, students[index].id, team_id=team.id, role="student", is_active=True
            )
        await session.commit()
        print(
            f"created section id {section.id}, instance {instance.instance_id}, "
            f"teams={[(team.id, team.name) for team in teams]}"
        )
        return instance.instance_id, [(team.id, team.name) for team in teams]


def _play(instance_id: int, team_rows: list[tuple[int, str]], rounds: int) -> dict[str, Any]:
    if not 0 <= rounds <= EXPECTED_ROUNDS:
        raise SystemExit(f"REFUSED: rounds must be between 0 and {EXPECTED_ROUNDS}")
    engine = make_engine()
    try:
        with Session(engine) as sync:
            pack = resolve_runtime_pack(sync, PACK_KEY, PACK_VERSION)
        if pack.pack_digest != EXPECTED_DIGEST:
            raise SystemExit(f"REFUSED: live pack digest {pack.pack_digest} != {EXPECTED_DIGEST}")
        content = pack.transformation
        service = SimulationService(engine, pack)
        for team_id, _name in team_rows:
            service.initialize(instance_id, team_id, "cost_leadership")
        with Session(engine) as sync:
            instance = sync.get(SimulationInstance, instance_id)
            if instance is None or (instance.pack_key, instance.pack_version) != (PACK_KEY, PACK_VERSION):
                raise SystemExit(f"REFUSED: instance {instance_id} is not bound to {PACK_KEY}@{PACK_VERSION}")
            instance.current_round = 1
            instance.status = "active"
            instance.started_at = datetime.now(timezone.utc)
            instance.completed_at = None
            sync.commit()

        summary: list[dict[str, Any]] = []
        for round_number in range(1, rounds + 1):
            revisions: dict[int, int] = {}
            for team_id, name in team_rows:
                script = DEMO_TEAM_SCRIPTS.get(name, "median")
                decisions = script_decisions(content, script, round_number)
                commands = commands_from_decisions(decisions, round_number)
                if commands:
                    patch = SheetPatchV1.model_validate(
                        {"version": 1, "replace_categories": {"transformation": commands}}
                    )
                    view = service.patch_sheet(instance_id, team_id, round_number, 0, patch)
                else:
                    view = service.read(instance_id, team_id).sheet
                revisions[team_id] = view.revision
            locked: dict[int, int] = {}
            for team_id, _name in team_rows:
                locked[team_id] = service.lock(
                    instance_id, team_id, round_number, revisions[team_id]
                ).locked_revision
            results: dict[int, dict] = {}
            for team_id, _name in team_rows:
                results[team_id] = service.advance(instance_id, team_id, round_number, locked[team_id])
            completed = round_number == EXPECTED_ROUNDS
            with Session(engine) as sync:
                instance = sync.get(SimulationInstance, instance_id)
                instance.current_round = EXPECTED_ROUNDS if completed else round_number + 1
                instance.status = "completed" if completed else "active"
                if completed:
                    instance.completed_at = datetime.now(timezone.utc)
                sync.commit()
            rows = []
            for team_id, name in team_rows:
                record = results[team_id].get("transformation", {}).get("record", {})
                rows.append({
                    "team_id": team_id,
                    "team": name,
                    "script": DEMO_TEAM_SCRIPTS.get(name, "median"),
                    "firm_score": round(float(record.get("firm_score", 0.0)), 4),
                    "revenue": round(float(record.get("revenue", 0.0)), 3),
                    "operating_profit": round(float(record.get("operating_profit", 0.0)), 3),
                })
            summary.append({"round": round_number, "teams": rows})
            print(
                f"  round {round_number} closed: "
                + "; ".join(f"{row['team']}={row['firm_score']:.4f}" for row in rows)
            )

        with Session(engine) as sync:
            instance = sync.get(SimulationInstance, instance_id)
            runs = sync.scalar(
                select(func.count()).select_from(SimulationRunV1).where(SimulationRunV1.instance_id == instance_id)
            )
            sheets = sync.scalar(
                select(func.count()).select_from(SimulationSheetV1).where(SimulationSheetV1.instance_id == instance_id)
            )
            checkpoints = sync.scalar(
                select(func.count()).select_from(SimulationCheckpointV1).where(SimulationCheckpointV1.instance_id == instance_id)
            )
            transform_rows = sync.scalar(
                select(func.count()).select_from(TransformationRoundV1).where(TransformationRoundV1.instance_id == instance_id)
            )
        print(
            f"demo ready: instance={instance_id} round={instance.current_round}/{instance.total_rounds} "
            f"status={instance.status} runs={runs} sheets={sheets} checkpoints={checkpoints} "
            f"transformation_rows={transform_rows}"
        )
        return {
            "instance_id": instance_id,
            "round_closed": rounds,
            "next_round": None if rounds == EXPECTED_ROUNDS else rounds + 1,
            "status": "completed" if rounds == EXPECTED_ROUNDS else "active",
            "runs": runs,
            "sheets": sheets,
            "checkpoints": checkpoints,
            "transformation_rows": transform_rows,
            "summary": summary,
        }
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--course", default="MIS-PLATFORM")
    parser.add_argument("--section-code", default=DEFAULT_SECTION_CODE)
    parser.add_argument("--section-name", default=DEFAULT_SECTION_NAME)
    parser.add_argument("--students", default=DEFAULT_STUDENTS)
    parser.add_argument("--rounds", type=int, default=5)
    args = parser.parse_args()

    async def create_and_dispose():
        try:
            return await _create_section(args)
        finally:
            await async_engine.dispose()

    instance_id, team_rows = asyncio.run(create_and_dispose())
    if not args.apply:
        return
    _play(instance_id, team_rows, args.rounds)


if __name__ == "__main__":
    main()
