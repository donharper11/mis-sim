"""Point a named live section at the 10-round Quellis case (design/15 B5).

Usage (inside the API container, or with DATABASE_URL set):

    python scripts/switch_section_to_ten_round_case.py --section CODE
    python scripts/switch_section_to_ten_round_case.py --section CODE --apply

The first command is a dry run. Nothing is written unless --apply is present.
Each section code is required. This file does not choose a section on its own.

For a named section that is not already on quellis_transformation 0.4.2:

1. Refuse unless nothing has been played. Every team must be at round 1 with
   nothing advanced, every decision sheet empty at revision 0, and only the
   round-0 checkpoint present. A schedule, a transformation result, a hosting
   platform, or a row in the legacy round tables also refuses the switch.
2. Delete the teams' initial run rows, return the instance to setup, bind
   quellis_transformation 0.4.2 through InstanceService.bind_pack, set
   total_rounds to 10, initialize every team at round 1 with cost_leadership,
   and reopen the instance.

A section already on that pack version with 10 rounds is skipped. One left in
setup with no teams initialized is finished. Do not run this until you say to
switch that section. Sections A and B stay on the 6-round case until then.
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

from app.casepack.registry import aresolve_runtime_pack, register_casepack, resolve_runtime_pack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.host_platform import ALL_TABLES as HOST_TABLES  # noqa: E402
from app.models.platform import Casepack, Section, SimulationInstance, Team  # noqa: E402
from app.models.scheduling import RoundSchedule, RoundScheduleTeam  # noqa: E402
from app.round import models as round_models  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.services.platform import InstanceService  # noqa: E402
from app.simulation.content import load_runtime_pack  # noqa: E402
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.transformation.model import load_content  # noqa: E402
from app.transformation.models import TransformationRoundV1  # noqa: E402

PACK_KEY = "quellis_transformation"
PACK_VERSION = "0.4.2"
EXPECTED_ROUNDS = 10
STRATEGY = "cost_leadership"  # what seed_cohort and seed_readiness_demo initialize with
PLAYED_TABLES = (
    *round_models.ALL_TABLES,
    *HOST_TABLES,
    RoundSchedule,
    RoundScheduleTeam,
    TransformationRoundV1,
)


def _pack_directory() -> Path:
    return BACKEND / "packs" / "quellis_transformation"


def _require_ten_round_pack() -> None:
    """Read the on-disk pack and refuse anything other than the 10-round case."""
    metadata = load_runtime_pack(_pack_directory()).casepack.metadata
    identity = (metadata.pack_key, metadata.pack_version, metadata.rounds)
    if identity != (PACK_KEY, PACK_VERSION, EXPECTED_ROUNDS):
        raise SystemExit(
            f"REFUSED: on-disk pack is {metadata.pack_key}@{metadata.pack_version} "
            f"with {metadata.rounds} rounds"
        )


def _untouched(session: Session, instance_id: int) -> list[str]:
    """Reasons the instance is not safe to rebind; empty when nothing has been played."""
    problems = []
    for run in session.scalars(select(SimulationRunV1).where(SimulationRunV1.instance_id == instance_id)):
        if (run.current_round, run.advanced_round, run.status) != (1, 0, "draft"):
            problems.append(
                f"team {run.team_id} run is round {run.current_round}/{run.advanced_round} {run.status}"
            )
    for sheet in session.scalars(select(SimulationSheetV1).where(SimulationSheetV1.instance_id == instance_id)):
        if sheet.round != 1 or sheet.revision != 0 or sheet.commands or sheet.locked_revision is not None:
            problems.append(
                f"team {sheet.team_id} has decisions in round {sheet.round} (revision {sheet.revision})"
            )
    played = session.scalar(select(func.count()).select_from(SimulationCheckpointV1).where(
        SimulationCheckpointV1.instance_id == instance_id, SimulationCheckpointV1.round > 0))
    if played:
        problems.append(f"{played} checkpoints after round 0")
    for model in PLAYED_TABLES:
        column = getattr(model, "instance_id", None)
        if column is not None and session.scalar(
            select(func.count()).select_from(model).where(column == instance_id)
        ):
            problems.append(f"rows in {model.__tablename__}")
    return problems


async def _switch(apply: bool, codes: list[str]) -> list[tuple[int, str, str]]:
    """Register the 10-round pack if needed and rebind each named section."""
    todo: list[tuple[int, str, str]] = []
    async with async_session() as session:
        def register(sync: Session) -> None:
            existing = sync.scalar(select(Casepack).where(
                Casepack.pack_key == PACK_KEY, Casepack.pack_version == PACK_VERSION))
            if existing is None:
                print(f"register {PACK_KEY}@{PACK_VERSION}" + ("" if apply else " (dry run)"))
                if apply:
                    register_casepack(sync, _pack_directory())

        await session.run_sync(register)
        for code in codes:
            sections = (await session.scalars(
                select(Section).where(Section.section_code == code).order_by(Section.id)
            )).all()
            if len(sections) != 1:
                raise SystemExit(f"REFUSED section {code}: found {len(sections)} sections")
            section = sections[0]
            instance = await session.scalar(
                select(SimulationInstance).where(SimulationInstance.section_id == section.id)
            )
            if instance is None:
                raise SystemExit(f"REFUSED section {code}: no simulation instance")
            iid = instance.instance_id
            teams = await session.scalar(select(func.count()).select_from(Team).where(Team.instance_id == iid)) or 0
            runs = await session.scalar(
                select(func.count()).select_from(SimulationRunV1).where(SimulationRunV1.instance_id == iid)
            ) or 0
            on_target = (instance.pack_key, instance.pack_version) == (PACK_KEY, PACK_VERSION)
            if on_target:
                if instance.status == "setup" and not runs:
                    if not teams:
                        raise SystemExit(f"REFUSED section {code}: no teams")
                    if apply and instance.total_rounds != EXPECTED_ROUNDS:
                        instance.total_rounds = EXPECTED_ROUNDS
                    todo.append((iid, PACK_KEY, PACK_VERSION))
                    print(f"section {code} instance {iid}: on {PACK_KEY}, teams not initialized yet" + ("" if apply else " (dry run)"))
                    continue
                if instance.total_rounds != EXPECTED_ROUNDS:
                    raise SystemExit(
                        f"REFUSED section {code}: already on {PACK_KEY}@{PACK_VERSION} "
                        f"but total_rounds is {instance.total_rounds}"
                    )
                print(f"section {code} instance {iid}: already on {PACK_KEY}@{PACK_VERSION}; skipped")
                continue
            if not teams:
                raise SystemExit(f"REFUSED section {code}: no teams")
            problems = await session.run_sync(lambda sync, iid=iid: _untouched(sync, iid))
            if problems:
                raise SystemExit(f"REFUSED section {code} instance {iid}: " + "; ".join(problems))
            print(
                f"section {code} instance {iid}: {instance.pack_key}@{instance.pack_version} "
                f"({instance.total_rounds} rounds) -> {PACK_KEY}@{PACK_VERSION} ({EXPECTED_ROUNDS} rounds)"
                + ("" if apply else " (dry run)")
            )
            if not apply:
                continue
            for model in (SimulationSheetV1, SimulationCheckpointV1, SimulationRunV1):
                await session.execute(delete(model).where(model.instance_id == iid))
            instance.status, instance.current_round = "setup", 0
            await session.flush()
            company_names = load_content(_pack_directory())["display"]["rival_companies"]
            team_rows = list((await session.scalars(select(Team).where(
                Team.instance_id == iid).order_by(Team.id))).all())
            for team_index, team_row in enumerate(team_rows):
                if team_row.name.startswith(f"Section {code} Team "):
                    team_row.name = company_names[team_index % len(company_names)]
            bound = await InstanceService.bind_pack(session, iid, PACK_KEY, PACK_VERSION)
            runtime = await aresolve_runtime_pack(session, PACK_KEY, PACK_VERSION)
            rounds = runtime.casepack.metadata.rounds
            if rounds != EXPECTED_ROUNDS:
                raise SystemExit(f"REFUSED: registered {PACK_KEY}@{PACK_VERSION} has {rounds} rounds")
            bound.total_rounds = rounds
            todo.append((iid, PACK_KEY, PACK_VERSION))
        if apply:
            await session.commit()
    await async_engine.dispose()
    return todo


def _initialize(todo: list[tuple[int, str, str]]) -> None:
    engine = make_engine()
    try:
        with Session(engine) as session:
            work = []
            for iid, key, version in todo:
                instance = session.get(SimulationInstance, iid)
                pack = resolve_runtime_pack(session, key, version)
                if (
                    instance is None
                    or instance.total_rounds != EXPECTED_ROUNDS
                    or (instance.pack_key, instance.pack_version) != (PACK_KEY, PACK_VERSION)
                    or pack.casepack.metadata.rounds != EXPECTED_ROUNDS
                ):
                    raise SystemExit(f"REFUSED instance {iid}: not ready for a {EXPECTED_ROUNDS}-round start")
                team_ids = list(session.scalars(select(Team.id).where(Team.instance_id == iid).order_by(Team.id)))
                work.append((iid, pack, team_ids))
        for iid, pack, team_ids in work:
            for team_id in team_ids:
                SimulationService(engine, pack).initialize(iid, team_id, STRATEGY)
            with Session(engine) as session:
                instance = session.get(SimulationInstance, iid)
                if instance is None or instance.total_rounds != EXPECTED_ROUNDS:
                    found = None if instance is None else instance.total_rounds
                    raise SystemExit(f"REFUSED instance {iid}: total_rounds is {found}")
                instance.status, instance.current_round = "active", 1
                instance.started_at = datetime.now(timezone.utc)
                session.commit()
            print(
                f"instance {iid}: {len(team_ids)} teams initialized on {PACK_KEY}; "
                f"round 1 of {EXPECTED_ROUNDS} open"
            )
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--section", action="append", required=True, dest="sections", metavar="CODE",
        help="section code to point at the 10-round case; repeat for each section",
    )
    parser.add_argument("--apply", action="store_true", help="make the change (default: dry run)")
    args = parser.parse_args()
    codes = list(dict.fromkeys(args.sections))
    if not codes:
        raise SystemExit("REFUSED: name a section with --section CODE")
    _require_ten_round_pack()
    todo = asyncio.run(_switch(args.apply, codes))
    if args.apply and todo:
        _initialize(todo)
    print("done" if args.apply else "dry run only; re-run with --apply")


if __name__ == "__main__":
    main()
