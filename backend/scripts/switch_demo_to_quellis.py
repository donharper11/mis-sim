"""Move the demo cohort's instances to the current Quellis pack version (design/13 Q4, Q5).

Usage (inside the API container, or with DATABASE_URL set):
    python scripts/switch_demo_to_quellis.py            # dry run: reports what would change
    python scripts/switch_demo_to_quellis.py --apply    # does it

What it does, per instance bound to an older demo pack (Riverside, its isolation fixture, or
an earlier Quellis version):
1. Refuses unless nothing has been played: every team at round 1, nothing advanced, every
   decision sheet empty at revision 0, only the round-0 checkpoint, no schedule, no hosting
   platforms and no rows in the legacy round tables.
2. Deletes the teams' initial run rows (run, sheet, round-0 checkpoint), returns the instance
   to setup, binds the Quellis pack through `InstanceService.bind_pack` (the normal setup path),
   initializes every team at round 1 with the cohort's strategy, and reopens the instance.
Registers the Quellis packs first if the registry lacks them. Saved walk progress
(learning_progress) is pack-independent and is left alone. Re-running is safe: an instance
already on the current version is skipped, and one left in setup by an interrupted run is
finished. A pack content change needs a version bump (the registry keys on key and version),
then this script moves the untouched demo instances to it.
"""
from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import delete, func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.casepack.registry import register_casepack, resolve_runtime_pack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.host_platform import ALL_TABLES as HOST_TABLES  # noqa: E402
from app.models.platform import Casepack, SimulationInstance, Team  # noqa: E402
from app.round import models as round_models  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.seed.demo import DEMO_PACKS  # noqa: E402
from app.services.platform import InstanceService  # noqa: E402
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402

# Section A's lineage moves to DEMO_PACKS[0], section B's (the isolation twin) to DEMO_PACKS[1].
MOVES = {"riverside_grocery": DEMO_PACKS[0][1:], "quellis_energy": DEMO_PACKS[0][1:],
         "m2_isolation_fixture": DEMO_PACKS[1][1:], "quellis_isolation_fixture": DEMO_PACKS[1][1:]}
TARGETS = {(key, version) for _, key, version in DEMO_PACKS}
STRATEGY = "cost_leadership"  # what seed_cohort and seed_readiness_demo initialize with


def _untouched(session: Session, instance_id: int) -> list[str]:
    """Reasons the instance is not safe to rebind; empty when nothing has been played."""
    problems = []
    for run in session.scalars(select(SimulationRunV1).where(SimulationRunV1.instance_id == instance_id)):
        if (run.current_round, run.advanced_round, run.status) != (1, 0, "draft"):
            problems.append(f"team {run.team_id} run is round {run.current_round}/{run.advanced_round} {run.status}")
    for sheet in session.scalars(select(SimulationSheetV1).where(SimulationSheetV1.instance_id == instance_id)):
        if sheet.round != 1 or sheet.revision != 0 or sheet.commands or sheet.locked_revision is not None:
            problems.append(f"team {sheet.team_id} has decisions in round {sheet.round} (revision {sheet.revision})")
    played = session.scalar(select(func.count()).select_from(SimulationCheckpointV1).where(
        SimulationCheckpointV1.instance_id == instance_id, SimulationCheckpointV1.round > 0))
    if played:
        problems.append(f"{played} checkpoints after round 0")
    for model in (*round_models.ALL_TABLES, *HOST_TABLES):
        column = getattr(model, "instance_id", None)
        if column is not None and session.scalar(select(func.count()).select_from(model).where(column == instance_id)):
            problems.append(f"rows in {model.__tablename__}")
    return problems


async def _register_and_bind(apply: bool) -> list[tuple[int, str, str]]:
    """Registers the packs and rebinds every movable instance. Returns instances to initialize."""
    todo: list[tuple[int, str, str]] = []
    async with async_session() as session:
        def register(sync: Session) -> None:
            for name, key, version in DEMO_PACKS:
                if sync.scalar(select(Casepack).where(Casepack.pack_key == key, Casepack.pack_version == version)) is None:
                    print(f"register {key}@{version}" + ("" if apply else " (dry run)"))
                    if apply:
                        register_casepack(sync, BACKEND / "packs" / name)
        await session.run_sync(register)
        instances = (await session.scalars(select(SimulationInstance).order_by(SimulationInstance.instance_id))).all()
        for instance in instances:
            iid = instance.instance_id
            if (instance.pack_key, instance.pack_version) in TARGETS:
                runs = await session.scalar(select(func.count()).select_from(SimulationRunV1).where(SimulationRunV1.instance_id == iid))
                if instance.status == "setup" and not runs:
                    todo.append((iid, instance.pack_key, instance.pack_version))  # interrupted earlier: finish it
                    print(f"instance {iid}: on {instance.pack_key}, teams not initialized yet")
                else:
                    print(f"instance {iid}: already on {instance.pack_key}@{instance.pack_version}; skipped")
                continue
            if instance.pack_key not in MOVES:
                print(f"instance {iid}: {instance.pack_key} is not a demo pack; left alone")
                continue
            problems = await session.run_sync(lambda sync, iid=iid: _untouched(sync, iid))
            if problems:
                raise SystemExit(f"REFUSED instance {iid}: " + "; ".join(problems))
            key, version = MOVES[instance.pack_key]
            print(f"instance {iid}: {instance.pack_key}@{instance.pack_version} -> {key}@{version}" + ("" if apply else " (dry run)"))
            if not apply:
                continue
            for model in (SimulationSheetV1, SimulationCheckpointV1, SimulationRunV1):
                await session.execute(delete(model).where(model.instance_id == iid))
            instance.status, instance.current_round = "setup", 0
            await session.flush()
            await InstanceService.bind_pack(session, iid, key, version)
            todo.append((iid, key, version))
        if apply:
            await session.commit()
    await async_engine.dispose()
    return todo


def _initialize(todo: list[tuple[int, str, str]]) -> None:
    engine = make_engine()
    try:
        with Session(engine) as session:
            work = [(iid, resolve_runtime_pack(session, key, version),
                     list(session.scalars(select(Team.id).where(Team.instance_id == iid).order_by(Team.id))))
                    for iid, key, version in todo]
        for iid, pack, team_ids in work:
            for team_id in team_ids:
                SimulationService(engine, pack).initialize(iid, team_id, STRATEGY)
            with Session(engine) as session:
                instance = session.get(SimulationInstance, iid)
                instance.status, instance.current_round = "active", 1
                instance.started_at = datetime.now(timezone.utc)
                session.commit()
            print(f"instance {iid}: {len(team_ids)} teams initialized on {pack.casepack.metadata.pack_key}; round 1 open")
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="make the change (default: dry run)")
    args = parser.parse_args()
    todo = asyncio.run(_register_and_bind(args.apply))
    if args.apply and todo:
        _initialize(todo)
    print("done" if args.apply else "dry run only; re-run with --apply")


if __name__ == "__main__":
    main()
