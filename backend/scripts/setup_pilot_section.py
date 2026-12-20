"""Prepare a clean 0.8.0 pilot section with N company teams and M2-301 on Team 1.

Only an unplayed section can be reset. Existing teams and enrollments are preserved;
extra teams are added from the pack's rival-company list. All teams are initialized at
round 1 of 10 with Cost Leadership. Later rounds are driven by ``advance_pilot_round.py``:
the M2-301 team is the human team and the other companies are calibrated AI rivals.

Usage:
    python scripts/setup_pilot_section.py --section C --teams 6
    python scripts/setup_pilot_section.py --section C --teams 6 --student M2-301 --apply
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import delete, func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.casepack.registry import aresolve_runtime_pack, resolve_runtime_pack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.grading import GradeConfig, GradeOverride  # noqa: E402
from app.models.host_platform import HostPlatform, HostPlatformMember  # noqa: E402
from app.models.learning import LearningProgress  # noqa: E402
from app.models.platform import Enrollment, Section, SimulationInstance, Team, User  # noqa: E402
from app.models.scheduling import RoundSchedule, RoundScheduleTeam  # noqa: E402
from app.round import models as round_models  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.services.platform import EnrollmentService, TeamService  # noqa: E402
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.transformation.model import load_content  # noqa: E402
from app.transformation.models import TransformationRoundV1  # noqa: E402
from pilot_common import ai_profile  # noqa: E402

PACK_KEY = "quellis_transformation"
PACK_VERSION = "0.8.0"
EXPECTED_ROUNDS = 10


async def _delete_runtime_rows(session, instance_id: int) -> None:
    for model in (
        LearningProgress, RoundScheduleTeam, RoundSchedule, HostPlatformMember, HostPlatform,
        SimulationSheetV1, SimulationCheckpointV1, SimulationRunV1, TransformationRoundV1,
        *reversed(round_models.ALL_TABLES), GradeOverride, GradeConfig,
    ):
        await session.execute(delete(model).where(model.instance_id == instance_id))


async def _prepare(code: str, teams_wanted: int, student_id: str, apply: bool) -> tuple[int, list[tuple[int, str]]]:
    async with async_session() as session:
        try:
            await aresolve_runtime_pack(session, PACK_KEY, PACK_VERSION)
        except Exception as exc:
            raise SystemExit(f"REFUSED: {PACK_KEY}@{PACK_VERSION} is not registered: {exc}") from exc
        sections = list((await session.scalars(select(Section).where(Section.section_code == code).order_by(Section.id))).all())
        if len(sections) != 1:
            raise SystemExit(f"REFUSED section {code}: found {len(sections)} sections")
        section = sections[0]
        instance = await session.scalar(select(SimulationInstance).where(SimulationInstance.section_id == section.id))
        if instance is None:
            raise SystemExit(f"REFUSED section {code}: no simulation instance")
        iid = instance.instance_id
        if (instance.pack_key, instance.pack_version) != (PACK_KEY, PACK_VERSION):
            raise SystemExit(f"REFUSED section {code}: not on {PACK_KEY}@{PACK_VERSION}")
        results = await session.scalar(select(func.count()).select_from(TransformationRoundV1).where(TransformationRoundV1.instance_id == iid)) or 0
        runs = list((await session.scalars(select(SimulationRunV1).where(SimulationRunV1.instance_id == iid))).all())
        if results or any((run.current_round, run.advanced_round, run.status) != (1, 0, "draft") for run in runs):
            raise SystemExit(f"REFUSED section {code}: section has played state; use a fresh section instead")
        student = await session.scalar(select(User).where(User.student_id == student_id, User.role == "student"))
        if student is None:
            raise SystemExit(f"REFUSED: student {student_id} was not found")
        teams = list((await session.scalars(select(Team).where(Team.instance_id == iid).order_by(Team.id))).all())
        print(
            f"section {code} (id {section.id}, instance {iid}, '{section.section_name}') on {PACK_KEY}@{PACK_VERSION}: "
            f"existing teams={[team.name for team in teams]}, target teams={teams_wanted}, human={student_id}"
        )
        if len(teams) > teams_wanted:
            raise SystemExit(f"REFUSED section {code}: already has {len(teams)} teams, more than target {teams_wanted}")
        if not apply:
            print("dry run: would reset runtime rows, add teams, enroll/assign the human student and initialize round 1")
            return iid, [(team.id, team.name) for team in teams]

        content = load_content(BACKEND / "packs" / "quellis_transformation_080")
        names = list((content.get("display") or {}).get("rival_companies") or [])
        await _delete_runtime_rows(session, iid)
        instance.status = "setup"
        instance.current_round = 0
        instance.started_at = None
        instance.completed_at = None
        section.max_teams = max(section.max_teams, teams_wanted)
        await session.flush()

        existing_names = {team.name for team in teams}
        for name in names:
            if len(teams) >= teams_wanted:
                break
            if name in existing_names:
                continue
            teams.append(await TeamService.create(session, iid, section.id, name=name))
            existing_names.add(name)
        while len(teams) < teams_wanted:
            teams.append(await TeamService.create(session, iid, section.id, name=f"Team {len(teams) + 1}"))

        enrollment = await session.scalar(select(Enrollment).where(
            Enrollment.section_id == section.id, Enrollment.user_id == student.id
        ))
        if enrollment is None:
            await EnrollmentService.create(session, section.id, student.id, team_id=teams[0].id)
        elif enrollment.team_id is None:
            enrollment.team_id = teams[0].id
        await session.commit()
        roster = [(team.id, team.name) for team in teams]
        print(f"prepared roster: {roster}; {student_id} -> team {teams[0].id} ({teams[0].name})")
    return iid, roster


def _initialize(instance_id: int, roster: list[tuple[int, str]]) -> None:
    engine = make_engine()
    try:
        with Session(engine) as sync:
            pack = resolve_runtime_pack(sync, PACK_KEY, PACK_VERSION)
        service = SimulationService(engine, pack)
        for team_id, _name in roster:
            service.initialize(instance_id, team_id, "cost_leadership")
        with Session(engine) as sync:
            instance = sync.get(SimulationInstance, instance_id)
            instance.status = "active"
            instance.current_round = 1
            instance.started_at = datetime.now(timezone.utc)
            sync.commit()
        print(f"instance {instance_id}: initialized {len(roster)} teams; round 1 open")
        for team_id, name in roster:
            role = "HUMAN M2-301" if team_id == roster[0][0] else f"AI/{ai_profile(name)}"
            print(f"  team {team_id}: {name} ({role})")
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--section", required=True)
    parser.add_argument("--teams", type=int, default=6)
    parser.add_argument("--student", default="M2-301")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.teams < 1:
        raise SystemExit("REFUSED: teams must be positive")
    async def prepare_and_dispose():
        try:
            return await _prepare(args.section, args.teams, args.student, args.apply)
        finally:
            await async_engine.dispose()

    instance_id, roster = asyncio.run(prepare_and_dispose())
    if not args.apply:
        print("dry run only; nothing was written. Re-run with --apply.")
        return
    _initialize(instance_id, roster)


if __name__ == "__main__":
    main()
