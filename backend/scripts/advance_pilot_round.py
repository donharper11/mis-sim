"""Advance a pilot/demo section one round: lock the human team, drive AI rivals, advance.

Works for ``quellis_transformation@0.8.0`` and ``@0.9.0`` sections. The human student's
saved round sheet is left untouched and locked as-is. Every other team is driven by its
calibrated AI profile (median/competent/negligent; on 0.9.0 the competitive model's
authored script names) for the current round. All teams must be locked before the shared
transformation market round runs.

Usage (inside the API container):
    python scripts/advance_pilot_round.py --section C
    python scripts/advance_pilot_round.py --section C --apply
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.casepack.registry import resolve_runtime_pack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.platform import Enrollment, Section, SimulationInstance, Team, User  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import SheetPatchV1  # noqa: E402
from app.transformation.model import script_decisions  # noqa: E402
from pilot_common import ai_profile, commands_from_decisions  # noqa: E402

PACK_KEY = "quellis_transformation"
SUPPORTED_PACK_VERSIONS = {"0.8.0", "0.9.0"}


async def _load(code: str, student_id: str) -> dict[str, Any]:
    async with async_session() as session:
        section = await session.scalar(select(Section).where(Section.section_code == code))
        if section is None:
            raise SystemExit(f"REFUSED: section {code} was not found")
        instance = await session.scalar(select(SimulationInstance).where(SimulationInstance.section_id == section.id))
        if instance is None or instance.pack_key != PACK_KEY or instance.pack_version not in SUPPORTED_PACK_VERSIONS:
            raise SystemExit(
                f"REFUSED: section {code} is not on a supported {PACK_KEY} version "
                f"(supported: {', '.join(sorted(SUPPORTED_PACK_VERSIONS))})"
            )
        if instance.status != "active":
            raise SystemExit(f"REFUSED: section {code} is {instance.status}, not active")
        teams = list((await session.scalars(select(Team).where(Team.instance_id == instance.instance_id).order_by(Team.id))).all())
        student = await session.scalar(select(User).where(User.student_id == student_id, User.role == "student"))
        if student is None:
            raise SystemExit(f"REFUSED: student {student_id} was not found")
        enrollment = await session.scalar(select(Enrollment).where(
            Enrollment.section_id == section.id, Enrollment.user_id == student.id, Enrollment.is_active.is_(True)
        ))
        if enrollment is None or enrollment.team_id is None:
            raise SystemExit(f"REFUSED: {student_id} is not assigned to a team in section {code}")
        return {
            "section_id": section.id, "instance_id": instance.instance_id,
            "pack_version": instance.pack_version,
            "round": instance.current_round, "total_rounds": instance.total_rounds,
            "teams": [(team.id, team.name) for team in teams],
            "human_team_id": enrollment.team_id, "student_id": student_id,
        }


def _advance(info: dict[str, Any]) -> dict[str, Any]:
    engine = make_engine()
    try:
        pack_version = info["pack_version"]
        with Session(engine) as sync:
            pack = resolve_runtime_pack(sync, PACK_KEY, pack_version)
        content = pack.transformation
        service = SimulationService(engine, pack)
        instance_id = info["instance_id"]
        round_number = info["round"]
        if round_number < 1 or round_number > info["total_rounds"]:
            raise SystemExit(f"REFUSED: section is at round {round_number}/{info['total_rounds']}")
        human_id = info["human_team_id"]
        locked: dict[int, int] = {}
        human_commands = 0
        for team_id, name in info["teams"]:
            view = service.read(instance_id, team_id).sheet
            if team_id == human_id:
                human_commands = len(view.commands or [])
                revision = view.revision
                if view.locked_revision is None:
                    locked[team_id] = service.lock(instance_id, team_id, round_number, revision).locked_revision
                else:
                    locked[team_id] = view.locked_revision
                continue
            if view.locked_revision is not None:
                locked[team_id] = view.locked_revision
                continue
            revision = view.revision
            if revision == 0 and not (view.commands or []):
                profile = ai_profile(name, pack_version)
                decisions = script_decisions(content, profile, round_number)
                commands = commands_from_decisions(decisions, round_number)
                if commands:
                    patch = SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})
                    patched = service.patch_sheet(instance_id, team_id, round_number, 0, patch)
                    revision = patched.revision
            locked[team_id] = service.lock(instance_id, team_id, round_number, revision).locked_revision

        results: dict[int, dict] = {}
        for team_id, _name in info["teams"]:
            results[team_id] = service.advance(instance_id, team_id, round_number, locked[team_id])

        with Session(engine) as sync:
            instance = sync.get(SimulationInstance, instance_id)
            next_round = round_number + 1 if round_number < info["total_rounds"] else None
            instance.current_round = next_round if next_round is not None else round_number
            instance.status = "active" if next_round is not None else "completed"
            if instance.status == "completed":
                instance.completed_at = datetime.now(timezone.utc)
            sync.commit()

        summary = []
        for team_id, name in info["teams"]:
            record = results[team_id].get("transformation", {}).get("record", {})
            profile = "HUMAN" if team_id == human_id else f"AI/{ai_profile(name, pack_version)}"
            summary.append({
                "team_id": team_id, "team": name, "profile": profile,
                "firm_score": round(float(record.get("firm_score", 0.0)), 4),
                "revenue": round(float(record.get("revenue", 0.0)), 3),
                "operating_profit": round(float(record.get("operating_profit", 0.0)), 3),
            })
        return {
            "section_id": info["section_id"], "instance_id": instance_id,
            "pack_version": pack_version,
            "round_closed": round_number, "next_round": next_round, "status": "active" if next_round is not None else "completed",
            "human_team_id": human_id, "human_commands": human_commands,
            "human_sheet_locked": locked.get(human_id), "summary": summary,
        }
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--section", required=True)
    parser.add_argument("--student", default="M2-301")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    async def load_and_dispose():
        try:
            return await _load(args.section, args.student)
        finally:
            await async_engine.dispose()

    info = asyncio.run(load_and_dispose())
    print(
        f"pilot section {args.section}: instance {info['instance_id']} "
        f"{PACK_KEY}@{info['pack_version']} round {info['round']}/{info['total_rounds']}"
    )
    for team_id, name in info["teams"]:
        role = (f"HUMAN {args.student}" if team_id == info["human_team_id"]
                else f"AI/{ai_profile(name, info['pack_version'])}")
        print(f"  team {team_id}: {name} ({role})")
    if not args.apply:
        print("dry run only; nothing was written. Re-run with --apply to lock, drive AI rivals and advance.")
        return
    result = _advance(info)
    print(json.dumps(result, indent=2))
    Path(f"/tmp/pilot-round-{result['round_closed']}.json").write_text(json.dumps(result, indent=2))
    print(f"pilot round {result['round_closed']} closed; next round={result['next_round']} status={result['status']}")


if __name__ == "__main__":
    main()
