"""Move named, unplayed sections from their current pack onto clean 0.8.0 round 1.

The script preserves the section, its teams, and its enrollments. It refuses sections
that have played rounds or transformation results; it clears only unsubmitted round-1
decision sheets, round-0 checkpoints, runs, schedules and runtime rows, then rebinds the
instance to ``quellis_transformation@0.8.0`` and reinitializes every team at round 1 of 10
using its existing round-0 strategy (normally ``cost_leadership``).

Usage (inside the API container, or with DATABASE_URL set):

    python scripts/migrate_sections_to_080.py --section A --section B --section C
    python scripts/migrate_sections_to_080.py --section A --section B --section C --apply

The default is a dry run. Take a database backup before running with --apply.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import delete, func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.casepack.registry import aresolve_runtime_pack, resolve_runtime_pack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.grading import GradeConfig, GradeOverride  # noqa: E402
from app.models.host_platform import HostPlatform, HostPlatformMember  # noqa: E402
from app.models.learning import LearningProgress  # noqa: E402
from app.models.platform import Section, SimulationInstance, Team  # noqa: E402
from app.models.scheduling import RoundSchedule, RoundScheduleTeam  # noqa: E402
from app.round import models as round_models  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.services.platform import InstanceService  # noqa: E402
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.transformation.models import TransformationRoundV1  # noqa: E402

PACK_KEY = "quellis_transformation"
PACK_VERSION = "0.8.0"
EXPECTED_ROUNDS = 10
DEFAULT_STRATEGY = "cost_leadership"


def _section_codes(args: argparse.Namespace) -> list[str]:
    codes: list[str] = []
    for value in args.section or []:
        codes.extend(part.strip() for part in value.split(",") if part.strip())
    if not codes:
        raise SystemExit("REFUSED: pass at least one --section CODE")
    seen: set[str] = set()
    ordered = []
    for code in codes:
        if code not in seen:
            seen.add(code)
            ordered.append(code)
    return ordered


async def _delete_runtime_rows(session, instance_id: int) -> None:
    for model in (
        LearningProgress,
        RoundScheduleTeam,
        RoundSchedule,
        HostPlatformMember,
        HostPlatform,
        SimulationSheetV1,
        SimulationCheckpointV1,
        SimulationRunV1,
        TransformationRoundV1,
        *reversed(round_models.ALL_TABLES),
        GradeOverride,
        GradeConfig,
    ):
        await session.execute(delete(model).where(model.instance_id == instance_id))


async def _plan_and_apply(codes: list[str], apply: bool) -> list[tuple[int, list[tuple[int, str]]]]:
    todo: list[tuple[int, list[tuple[int, str]]]] = []
    async with async_session() as session:
        try:
            target = await aresolve_runtime_pack(session, PACK_KEY, PACK_VERSION)
        except Exception as exc:
            raise SystemExit(f"REFUSED: {PACK_KEY}@{PACK_VERSION} is not registered: {exc}") from exc
        print(f"target pack: {PACK_KEY}@{PACK_VERSION} digest={target.pack_digest}")

        for code in codes:
            sections = list((await session.scalars(
                select(Section).where(Section.section_code == code).order_by(Section.id)
            )).all())
            if len(sections) != 1:
                raise SystemExit(f"REFUSED section {code}: found {len(sections)} sections")
            section = sections[0]
            instance = await session.scalar(
                select(SimulationInstance).where(SimulationInstance.section_id == section.id)
            )
            if instance is None:
                raise SystemExit(f"REFUSED section {code}: no simulation instance")
            iid = instance.instance_id
            teams = list((await session.scalars(select(Team).where(Team.instance_id == iid).order_by(Team.id))).all())
            if not teams:
                raise SystemExit(f"REFUSED section {code}: no teams")
            runs = list((await session.scalars(select(SimulationRunV1).where(SimulationRunV1.instance_id == iid))).all())
            sheets = list((await session.scalars(select(SimulationSheetV1).where(SimulationSheetV1.instance_id == iid))).all())
            checkpoints = list((await session.scalars(select(SimulationCheckpointV1).where(SimulationCheckpointV1.instance_id == iid))).all())
            transform_rows = await session.scalar(
                select(func.count()).select_from(TransformationRoundV1).where(TransformationRoundV1.instance_id == iid)
            ) or 0
            if transform_rows:
                raise SystemExit(f"REFUSED section {code}: {transform_rows} transformation result rows exist (already played)")
            for run in runs:
                if (run.current_round, run.advanced_round, run.status) != (1, 0, "draft"):
                    raise SystemExit(
                        f"REFUSED section {code}: team {run.team_id} run is round {run.current_round}/{run.advanced_round} {run.status}; "
                        "this script only resets unplayed sections"
                    )
            for sheet in sheets:
                if sheet.round != 1 or sheet.locked_revision is not None:
                    raise SystemExit(
                        f"REFUSED section {code}: team {sheet.team_id} sheet is round {sheet.round} locked={sheet.locked_revision}"
                    )
            for checkpoint in checkpoints:
                if checkpoint.round > 0:
                    raise SystemExit(f"REFUSED section {code}: checkpoint round {checkpoint.round} exists; already played")
            saved_commands = sum(len(sheet.commands or []) for sheet in sheets)
            already_target = (
                (instance.pack_key, instance.pack_version) == (PACK_KEY, PACK_VERSION)
                and instance.status == "active" and instance.current_round == 1
                and bool(runs) and not saved_commands and not transform_rows
            )
            print(
                f"section {code} (id {section.id}, instance {iid}, '{section.section_name}'): "
                f"{instance.pack_key}@{instance.pack_version} {instance.status} round {instance.current_round}/{instance.total_rounds} "
                f"-> {PACK_KEY}@{PACK_VERSION} clean round 1/{EXPECTED_ROUNDS}; "
                f"teams={len(teams)} runs={len(runs)} sheets={len(sheets)} checkpoints={len(checkpoints)} "
                f"saved_commands_to_clear={saved_commands}"
            )
            if already_target:
                print(f"  section {code}: already on target with clean round 1; skipped")
                continue
            if not apply:
                todo.append((iid, [(team.id, team.name) for team in teams]))
                continue

            await _delete_runtime_rows(session, iid)
            instance.status = "setup"
            instance.current_round = 0
            instance.started_at = None
            instance.completed_at = None
            await session.flush()
            bound = await InstanceService.bind_pack(session, iid, PACK_KEY, PACK_VERSION)
            bound.total_rounds = EXPECTED_ROUNDS
            await session.commit()
            todo.append((iid, [(team.id, team.name) for team in teams]))
            print(f"  section {code}: cleared runtime rows and rebound instance {iid} to {PACK_KEY}@{PACK_VERSION}")

    await async_engine.dispose()
    return todo


def _initialize(todo: list[tuple[int, list[tuple[int, str]]]]) -> None:
    if not todo:
        return
    engine = make_engine()
    try:
        with Session(engine) as sync:
            pack = resolve_runtime_pack(sync, PACK_KEY, PACK_VERSION)
            if pack.casepack.metadata.rounds != EXPECTED_ROUNDS:
                raise SystemExit(
                    f"REFUSED: {PACK_KEY}@{PACK_VERSION} has {pack.casepack.metadata.rounds} rounds, expected {EXPECTED_ROUNDS}"
                )
        service = SimulationService(engine, pack)
        for instance_id, teams in todo:
            for team_id, _name in teams:
                service.initialize(instance_id, team_id, DEFAULT_STRATEGY)
            with Session(engine) as sync:
                instance = sync.get(SimulationInstance, instance_id)
                if instance is None or (instance.pack_key, instance.pack_version) != (PACK_KEY, PACK_VERSION):
                    raise SystemExit(f"REFUSED: instance {instance_id} is not bound to {PACK_KEY}@{PACK_VERSION}")
                instance.current_round = 1
                instance.status = "active"
                instance.started_at = datetime.now(timezone.utc)
                sync.commit()
            print(f"  instance {instance_id}: initialized {len(teams)} teams and opened round 1 of {EXPECTED_ROUNDS}")
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--section", action="append", help="section code; repeat or pass comma-separated codes")
    parser.add_argument("--apply", action="store_true", help="write changes (default is a dry run)")
    args = parser.parse_args()
    codes = _section_codes(args)
    todo = asyncio.run(_plan_and_apply(codes, args.apply))
    if not args.apply:
        print("dry run only; nothing was written. Re-run with --apply to migrate.")
        return
    _initialize(todo)
    print("migration complete")


if __name__ == "__main__":
    main()
