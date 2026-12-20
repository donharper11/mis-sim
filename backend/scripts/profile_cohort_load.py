"""QA-08 cohort load profile: repair-inclusive reads and ten-team round advance.

Run ONLY against a disposable database (for example a temporary PostgreSQL container
restored from a backup). It creates a new ``PROFILE`` section, plays a calibrated
10-team / 5-round section through the real SimulationService + transformation market,
and measures:

  * 60 concurrent repair-inclusive student reads (10 teams x 6 students per team);
  * 60 concurrent lightweight budget reads;
  * per-round sheet saves, locks and all-team advances (including the shared market round);
  * exact round-5 calibration equality against the pure engine for the 10-team mix.

Usage:
    python scripts/profile_cohort_load.py --rounds 5 --teams 10 --students-per-team 6
    python scripts/profile_cohort_load.py --output /tmp/cohort-load-profile.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.casepack.registry import aresolve_runtime_pack, resolve_runtime_pack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.platform import Course, Section, SimulationInstance, Team  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.services.platform import InstanceService, SectionService, TeamService  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import SheetPatchV1  # noqa: E402
from app.transformation.model import run_scripts, script_decisions  # noqa: E402
from app.transformation.models import TransformationRoundV1  # noqa: E402

PACK_KEY = "quellis_transformation"
PACK_VERSION = "0.8.0"
EXPECTED_ROUNDS = 10


def _scripts(count: int) -> list[str]:
    """Representative calibrated mix: 30% competent, 40% median, 30% negligent."""
    base = ["competent"] * max(1, round(count * 0.3)) + ["median"] * max(1, round(count * 0.4))
    base = base[:count]
    while len(base) < count:
        base.append("negligent")
    return base


def _commands(decisions: list[dict]) -> list[dict]:
    out: list[dict] = []
    for index, decision in enumerate(decisions):
        if "buy" in decision:
            out.append({
                "key": f"buy_{decision['buy']}", "op": "model_buy", "option": decision["buy"],
                "rollout": decision["rollout"], "train": float(decision["train"]),
                "licences": float(decision["licences"]), "cutover": decision["cutover"],
            })
        elif "hire" in decision:
            out.append({"key": f"hire_{decision['hire']}_{index}", "op": "model_hire",
                        "kind": decision["hire"], "units": int(decision.get("n", 1))})
        elif any(key in decision for key in ("audit", "cleanse", "govern")):
            action = next(key for key in ("audit", "cleanse", "govern") if key in decision)
            out.append({"key": f"{action}_{decision[action]}", "op": "model_data",
                        "action": action, "entity": decision[action]})
        else:
            raise SystemExit(f"unsupported script decision: {decision}")
    return out


async def _create_profile_section(teams: int, section_code: str, course_code: str) -> tuple[int, int, list[int]]:
    async with async_session() as session:
        try:
            await aresolve_runtime_pack(session, PACK_KEY, PACK_VERSION)
        except Exception as exc:
            raise SystemExit(f"REFUSED: {PACK_KEY}@{PACK_VERSION} is not registered: {exc}") from exc
        existing = await session.scalar(select(Section).where(Section.section_code == section_code))
        if existing is not None:
            raise SystemExit(f"REFUSED: section code {section_code} already exists; use a disposable database")
        course = await session.scalar(select(Course).where(Course.course_code == course_code))
        if course is None:
            raise SystemExit(f"REFUSED: course {course_code} was not found")
        section = await SectionService.create(
            session, course.id, section_code=section_code, section_name="Cohort load profile",
            max_teams=max(10, teams), team_size_min=1, team_size_max=6,
        )
        instance = await InstanceService.create(
            session, section.id, pack_key=PACK_KEY, pack_version=PACK_VERSION,
            total_rounds=EXPECTED_ROUNDS, settings={},
        )
        team_ids = []
        for number in range(1, teams + 1):
            team = await TeamService.create(session, instance.instance_id, section.id, name=f"Profile Team {number}")
            team_ids.append(team.id)
        await session.commit()
        return section.id, instance.instance_id, team_ids


def _measure_reads(service: SimulationService, instance_id: int, team_ids: list[int], students_per_team: int) -> dict:
    tasks = [team_id for team_id in team_ids for _ in range(students_per_team)]

    def timed_read(team_id: int) -> float:
        started = time.perf_counter()
        service.read(instance_id, team_id)
        return (time.perf_counter() - started) * 1000

    def timed_budget(team_id: int) -> float:
        started = time.perf_counter()
        service.read_budget(instance_id, team_id)
        return (time.perf_counter() - started) * 1000

    def pct(values: list[float], fraction: float) -> float:
        ordered = sorted(values)
        index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * fraction)))
        return ordered[index]

    with ThreadPoolExecutor(max_workers=min(60, len(tasks))) as pool:
        started = time.perf_counter()
        budget_ms = list(pool.map(timed_budget, tasks))
        budget_wall = (time.perf_counter() - started) * 1000
    with ThreadPoolExecutor(max_workers=min(60, len(tasks))) as pool:
        started = time.perf_counter()
        read_ms = list(pool.map(timed_read, tasks))
        read_wall = (time.perf_counter() - started) * 1000
    return {
        "read_repair_inclusive_ms": {
            "n": len(read_ms), "p50": round(statistics.median(read_ms), 2),
            "p95": round(pct(read_ms, 0.95), 2), "max": round(max(read_ms), 2),
            "wall": round(read_wall, 2),
        },
        "read_budget_ms": {
            "n": len(budget_ms), "p50": round(statistics.median(budget_ms), 2),
            "p95": round(pct(budget_ms, 0.95), 2), "max": round(max(budget_ms), 2),
            "wall": round(budget_wall, 2),
        },
    }


def _profile(instance_id: int, team_ids: list[int], rounds: int, students_per_team: int) -> dict:
    engine = make_engine()
    try:
        with Session(engine) as sync:
            pack = resolve_runtime_pack(sync, PACK_KEY, PACK_VERSION)
        content = pack.transformation
        service = SimulationService(engine, pack)
        scripts = _scripts(len(team_ids))
        for team_id in team_ids:
            service.initialize(instance_id, team_id, "cost_leadership")
        with Session(engine) as sync:
            instance = sync.get(SimulationInstance, instance_id)
            instance.status = "active"
            instance.current_round = 1
            instance.started_at = datetime.now(timezone.utc)
            sync.commit()

        # Warm the pack view and connection pool before measuring.
        started = time.perf_counter()
        service.read(instance_id, team_ids[0])
        single_read_ms = (time.perf_counter() - started) * 1000
        service.read_budget(instance_id, team_ids[0])
        reads_round1 = _measure_reads(service, instance_id, team_ids, students_per_team)

        round_timings: list[dict] = []
        last_results: dict[int, dict] = {}
        for round_number in range(1, rounds + 1):
            patches = []
            for team_id, script in zip(team_ids, scripts):
                commands = _commands(script_decisions(content, script, round_number))
                if commands:
                    patches.append((team_id, SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})))
            started = time.perf_counter()
            revisions = {}
            for team_id, patch in patches:
                view = service.patch_sheet(instance_id, team_id, round_number, 0, patch)
                revisions[team_id] = view.revision
            for team_id in team_ids:
                if team_id not in revisions:
                    revisions[team_id] = service.read(instance_id, team_id).sheet.revision
            save_seconds = time.perf_counter() - started

            started = time.perf_counter()
            locked = {team_id: service.lock(instance_id, team_id, round_number, revisions[team_id]).locked_revision for team_id in team_ids}
            lock_seconds = time.perf_counter() - started

            started = time.perf_counter()
            first_seconds = None
            for index, team_id in enumerate(team_ids):
                task_started = time.perf_counter()
                last_results[team_id] = service.advance(instance_id, team_id, round_number, locked[team_id])
                if index == 0:
                    first_seconds = time.perf_counter() - task_started
            advance_seconds = time.perf_counter() - started
            with Session(engine) as sync:
                instance = sync.get(SimulationInstance, instance_id)
                instance.current_round = round_number + 1
                sync.commit()
            round_timings.append({
                "round": round_number,
                "save_ms": round(save_seconds * 1000, 2),
                "lock_ms": round(lock_seconds * 1000, 2),
                "advance_ms": round(advance_seconds * 1000, 2),
                "first_advance_market_ms": round((first_seconds or 0) * 1000, 2),
                "transition_ms": round((save_seconds + lock_seconds + advance_seconds) * 1000, 2),
            })

        # Concurrent repair-inclusive and lightweight budget reads after five closed rounds.
        reads_round5 = _measure_reads(service, instance_id, team_ids, students_per_team)

        # Exact calibration check at the measured round against the pure engine.
        expected = run_scripts(content, scripts).teams
        mismatches = []
        for index, team_id in enumerate(team_ids):
            record = last_results[team_id].get("transformation", {}).get("record", {})
            want = expected[index].kpi_hist[rounds - 1]
            for field in ("firm_score", "revenue", "operating_profit"):
                got = float(record.get(field, 0.0))
                wanted = float(want[field])
                if abs(got - wanted) > 1e-9 * max(1.0, abs(wanted)):
                    mismatches.append((team_id, field, got, wanted))
        with Session(engine) as sync:
            last_row = sync.get(TransformationRoundV1, (instance_id, rounds))
            if last_row is None:
                raise SystemExit("profile failed: transformation round row missing")

        return {
            "teams": len(team_ids),
            "students": len(team_ids) * students_per_team,
            "rounds_closed": rounds,
            "single_read_round1_ms": round(single_read_ms, 2),
            "reads_round1": reads_round1,
            "reads_round5": reads_round5,
            "rounds": round_timings,
            "round_transition_ms": {
                "avg": round(statistics.mean(item["transition_ms"] for item in round_timings), 2),
                "max": max(item["transition_ms"] for item in round_timings),
            },
            "calibration_exact_round": rounds if not mismatches else None,
            "calibration_mismatches": mismatches,
            "last_transform_digest_prefix": last_row.state_digest[:12],
            "scripts": scripts,
        }
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--teams", type=int, default=10)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--students-per-team", type=int, default=6)
    parser.add_argument("--section-code", default="PROFILE")
    parser.add_argument("--course", default="MIS-PLATFORM")
    parser.add_argument("--output", default="/tmp/cohort-load-profile.json")
    args = parser.parse_args()
    if args.teams < 2 or args.rounds < 1 or args.rounds >= EXPECTED_ROUNDS or args.students_per_team < 1:
        raise SystemExit("REFUSED: use teams>=2, 1<=rounds<10, students-per-team>=1")
    print("QA-08 cohort load profile — run only on a disposable database")
    async def create_and_dispose():
        try:
            return await _create_profile_section(args.teams, args.section_code, args.course)
        finally:
            await async_engine.dispose()

    section_id, instance_id, team_ids = asyncio.run(create_and_dispose())
    print(f"created section {args.section_code} (id={section_id}) instance={instance_id} teams={len(team_ids)}")
    result = _profile(instance_id, team_ids, args.rounds, args.students_per_team)
    result.update({"section_code": args.section_code, "instance_id": instance_id, "section_id": section_id})
    Path(args.output).write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    read = result["reads_round5"]["read_repair_inclusive_ms"]
    budget = result["reads_round5"]["read_budget_ms"]
    transition = result["round_transition_ms"]
    if result["calibration_mismatches"]:
        raise SystemExit(f"calibration mismatch: {result['calibration_mismatches'][:3]}")
    if read["p95"] > 15000 or budget["p95"] > 5000 or transition["max"] > 30000:
        raise SystemExit(
            f"load profile above bound: read p95={read['p95']}ms budget p95={budget['p95']}ms "
            f"transition max={transition['max']}ms"
        )
    print("QA-08 profile complete: all-team rounds and 60-read cohorts finished within broad bounds; calibration exact")


if __name__ == "__main__":
    main()
