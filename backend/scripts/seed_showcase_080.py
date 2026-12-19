"""Create a pre-played pack 0.8.0 mid-game showcase section for hands-on inspection.

Creates a new section on ``quellis_transformation@0.8.0`` with two teams. Team 1 follows
the deterministic active-feature scenario (objectives, governance/audits, supply-chain
collaboration, Inbox response, ethics/social challenges, Powerhouse programs and all four
IT Lab modules) for the first five closed rounds; Team 2 follows the calibrated median
baseline path. The section is left open at round 6 of 10 with all five round results and
screens populated. The existing student ``M2-301`` is enrolled on Team 1 so the showcase
can be opened with the documented development login; Team 2 is left without a student.

Usage (inside the API container, or with DATABASE_URL set):

    python scripts/seed_showcase_080.py                       # dry run
    python scripts/seed_showcase_080.py --apply               # create and play 5 rounds
    python scripts/seed_showcase_080.py --apply --rounds 5
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.casepack.registry import aresolve_runtime_pack, resolve_runtime_pack  # noqa: E402
from app.database import async_session, engine as async_engine  # noqa: E402
from app.models.platform import Course, Section, SimulationInstance, Team, User  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.services.platform import EnrollmentService, InstanceService, SectionService, TeamService  # noqa: E402
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import SheetPatchV1  # noqa: E402
from app.transformation.model import script_decisions  # noqa: E402
from app.transformation.models import TransformationRoundV1  # noqa: E402

PACK_KEY = "quellis_transformation"
PACK_VERSION = "0.8.0"
EXPECTED_ROUNDS = 10
DEFAULT_SECTION_CODE = "S"
DEFAULT_SECTION_NAME = "Showcase 0.8.0 (mid-game)"
DEFAULT_STUDENT = "M2-301"

# The same deterministic active scenario asserted by test_transformation_080_calibration.py.
ACTIVE_ROUNDS = {
    1: [
        {"objectives": ["innovation", "operational_excellence"]},
        {"governance": {"ownership": "assigned", "access": "role_based", "quality_gate": "validation", "retention": "statutory", "audit_cadence": "sample"}},
        {"request_response": {"request": "stock_count_mismatch", "choice": "recount_tonight", "note": "Count tonight."}},
        {"challenge_response": {"challenge": "privacy_cameras_line2", "choice": "privacy_first", "note": "Consult first."}},
        {"program": "decision_rights_workshop", "target": "operations"},
        {"buy": "hybrid_plat", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
        {"buy": "edge_kit", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
        {"buy": "edi", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
        {"buy": "integration", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
    ],
    2: [
        {"supply_chain": {"signal_sharing": "collaborative"}},
        {"challenge_response": {"challenge": "ai_hiring_screening", "choice": "audit_and_human_review"}},
        {"lab": {"module": "lb04_quantum", "action": "buy"}},
        {"lab": {"module": "lb04_quantum", "action": "configure", "config": {"service": "braket", "qubits": 6, "steps": 8, "shots": 100}}},
        {"lab": {"module": "lb04_quantum", "action": "test"}},
        {"lab": {"module": "lb04_quantum", "action": "deploy"}},
    ],
    3: [
        {"challenge_response": {"challenge": "customer_meter_data", "choice": "opt_in_consent"}},
        {"challenge_response": {"challenge": "open_source_licence", "choice": "open_source_module"}},
        {"lab": {"module": "lb01_virtualization", "action": "buy"}},
        {"lab": {"module": "lb01_virtualization", "action": "configure", "config": {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}}},
        {"lab": {"module": "lb01_virtualization", "action": "test"}},
        {"lab": {"module": "lb01_virtualization", "action": "deploy"}},
        {"lab": {"module": "lb02_edge_box", "action": "buy"}},
        {"lab": {"module": "lb02_edge_box", "action": "configure", "config": {"sensors": 2, "processing": "edge", "data_mode": "alerts", "threshold": 84}}},
        {"lab": {"module": "lb02_edge_box", "action": "test"}},
        {"lab": {"module": "lb02_edge_box", "action": "deploy"}},
    ],
    4: [
        {"challenge_response": {"challenge": "firmware_release_quality", "choice": "delay_and_test"}},
        {"lab": {"module": "lb03_edge_vision", "action": "buy"}},
        {"lab": {"module": "lb03_edge_vision", "action": "configure", "config": {"model_size": "medium", "hardware": "npu", "threshold": 50, "labeled_images": 2000, "retrained": True}}},
        {"lab": {"module": "lb03_edge_vision", "action": "test"}},
        {"lab": {"module": "lb03_edge_vision", "action": "deploy"}},
    ],
    5: [
        {"challenge_response": {"challenge": "productivity_monitoring", "choice": "outcome_goals"}},
        {"program": "industry_standards_group"},
    ],
}


def _commands(decisions: list[dict], round_number: int) -> list[dict]:
    """Convert direct engine decisions into persisted sheet commands."""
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
        elif "objectives" in decision:
            out.append({"key": f"objectives_r{round_number}", "op": "model_objectives",
                        "objectives": list(decision["objectives"])})
        elif "governance" in decision:
            item = {"key": f"governance_r{round_number}", "op": "model_governance"}
            item.update(decision["governance"])
            out.append(item)
        elif "supply_chain" in decision:
            out.append({"key": f"supply_chain_r{round_number}", "op": "model_supply_chain",
                        "signal_sharing": decision["supply_chain"]["signal_sharing"]})
        elif "request_response" in decision:
            response = decision["request_response"]
            item = {"key": f"request_{response['request']}", "op": "model_request_response",
                    "request": response["request"], "choice": response["choice"]}
            if response.get("note"):
                item["note"] = response["note"]
            out.append(item)
        elif "challenge_response" in decision:
            response = decision["challenge_response"]
            item = {"key": f"challenge_{response['challenge']}", "op": "model_challenge_response",
                    "challenge": response["challenge"], "choice": response["choice"]}
            if response.get("note"):
                item["note"] = response["note"]
            out.append(item)
        elif "program" in decision:
            item = {"key": f"program_{decision['program']}", "op": "model_program",
                    "program": decision["program"]}
            if decision.get("target"):
                item["target"] = decision["target"]
            out.append(item)
        elif "lab" in decision:
            lab = decision["lab"]
            suffix = {"buy": "1_buy", "configure": "2_configure", "test": "3_test", "deploy": "4_deploy"}[lab["action"]]
            item = {"key": f"lab_{lab['module']}_{suffix}"[:48], "op": "model_lab",
                    "module": lab["module"], "action": lab["action"]}
            if lab.get("config") is not None:
                item["lab_config"] = dict(lab["config"])
            out.append(item)
        else:
            raise SystemExit(f"REFUSED: unsupported scenario decision in round {round_number}: {decision}")
    return out


async def _create_section(args: argparse.Namespace) -> tuple[int, int, list[tuple[int, str]]]:
    pack_info = None
    async with async_session() as session:
        try:
            runtime_pack = await aresolve_runtime_pack(session, PACK_KEY, PACK_VERSION)
            pack_info = runtime_pack.pack_digest
        except Exception as exc:
            raise SystemExit(f"REFUSED: {PACK_KEY}@{PACK_VERSION} is not registered: {exc}") from exc
        existing = await session.scalar(select(Section).where(Section.section_code == args.section_code))
        if existing is not None:
            raise SystemExit(f"REFUSED: section code {args.section_code} already exists (id {existing.id})")
        course = await session.scalar(select(Course).where(Course.course_code == args.course))
        if course is None:
            raise SystemExit(f"REFUSED: course {args.course} was not found")
        student = await session.scalar(select(User).where(User.student_id == args.student_id, User.role == "student"))
        if student is None:
            raise SystemExit(f"REFUSED: showcase student {args.student_id} was not found")
        print(f"showcase section {args.section_code} '{args.section_name}' on {PACK_KEY}@{PACK_VERSION} digest={pack_info}")
        print(f"  course={course.course_code} student={args.student_id} rounds_to_close={args.rounds} leave_open_round={args.rounds + 1}")
        if not args.apply:
            print("  teams: 2 (Team 1 active showcase scenario; Team 2 median baseline)")
            return 0, 0, []

        pack_dir = BACKEND / "packs" / "quellis_transformation_080"
        from app.transformation.model import load_content
        content = load_content(pack_dir)
        names = list((content.get("display") or {}).get("rival_companies") or ["Ampfield Energy", "Cellmark Power"])[:2]
        if len(names) < 2:
            names = ["Ampfield Energy", "Cellmark Power"]
        section = await SectionService.create(
            session, course.id, section_code=args.section_code, section_name=args.section_name,
            max_teams=8, team_size_min=1, team_size_max=6,
        )
        instance = await InstanceService.create(
            session, section.id, pack_key=PACK_KEY, pack_version=PACK_VERSION,
            total_rounds=EXPECTED_ROUNDS, settings={},
        )
        teams = []
        for name in names:
            teams.append(await TeamService.create(session, instance.instance_id, section.id, name=name))
        await EnrollmentService.create(session, section.id, student.id, team_id=teams[0].id)
        await session.commit()
        instance_id = instance.instance_id
        team_rows = [(team.id, team.name) for team in teams]
        print(f"  created section id={section.id}, instance={instance_id}, teams={team_rows}; enrolled {args.student_id} on team {teams[0].id}")
        return section.id, instance_id, team_rows


def _play(instance_id: int, team_rows: list[tuple[int, str]], rounds: int) -> None:
    if rounds < 1 or rounds >= EXPECTED_ROUNDS:
        raise SystemExit(f"REFUSED: rounds must be between 1 and {EXPECTED_ROUNDS - 1}")
    engine = make_engine()
    try:
        with Session(engine) as sync:
            pack = resolve_runtime_pack(sync, PACK_KEY, PACK_VERSION)
            digest = pack.pack_digest
        content = pack.transformation
        service = SimulationService(engine, pack)
        team1_id = team_rows[0][0]
        team2_id = team_rows[1][0]
        for team_id, _name in team_rows:
            service.initialize(instance_id, team_id, "cost_leadership")
        with Session(engine) as sync:
            instance = sync.get(SimulationInstance, instance_id)
            if instance is None or (instance.pack_key, instance.pack_version) != (PACK_KEY, PACK_VERSION):
                raise SystemExit(f"REFUSED: instance {instance_id} is not bound to target pack")
            instance.current_round = 1
            instance.status = "active"
            instance.started_at = datetime.now(timezone.utc)
            sync.commit()

        for t in range(1, rounds + 1):
            team1_commands = _commands(ACTIVE_ROUNDS.get(t, []), t)
            team2_commands = _commands(script_decisions(content, "median", t), t)
            revisions: dict[int, int] = {}
            for team_id, commands in ((team1_id, team1_commands), (team2_id, team2_commands)):
                if commands:
                    patch = SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})
                    view = service.patch_sheet(instance_id, team_id, t, 0, patch)
                else:
                    view = service.read(instance_id, team_id).sheet
                revisions[team_id] = view.revision
            locked = {}
            for team_id, _name in team_rows:
                locked[team_id] = service.lock(instance_id, team_id, t, revisions[team_id]).locked_revision
            results = {}
            for team_id, _name in team_rows:
                results[team_id] = service.advance(instance_id, team_id, t, locked[team_id])
            with Session(engine) as sync:
                instance = sync.get(SimulationInstance, instance_id)
                instance.current_round = t + 1
                instance.status = "active"
                sync.commit()
            team1_record = results[team1_id].get("transformation", {}).get("record", {})
            print(
                f"  round {t} closed: team {team1_id} score={team1_record.get('firm_score', 0):.4f} "
                f"revenue=${team1_record.get('revenue', 0):.1f}M; people/teams on round {t + 1}"
            )

        with Session(engine) as sync:
            instance = sync.get(SimulationInstance, instance_id)
            runs = {run.team_id: run for run in sync.scalars(select(SimulationRunV1).where(SimulationRunV1.instance_id == instance_id))}
            checkpoints = sync.scalar(select(func.count()).select_from(SimulationCheckpointV1).where(SimulationCheckpointV1.instance_id == instance_id))
            sheets = sync.scalar(select(func.count()).select_from(SimulationSheetV1).where(SimulationSheetV1.instance_id == instance_id))
            transform = sync.scalar(select(func.count()).select_from(TransformationRoundV1).where(TransformationRoundV1.instance_id == instance_id))
            last = sync.get(TransformationRoundV1, (instance_id, rounds))
        print(
            f"showcase ready: instance={instance_id} pack={PACK_KEY}@{PACK_VERSION} digest={digest[:12]} "
            f"round={instance.current_round}/{instance.total_rounds} {instance.status} "
            f"closed_rounds={rounds} runs={len(runs)} sheets={sheets} checkpoints={checkpoints} transformation_rows={transform} "
            f"last_transform_digest={(last.state_digest[:12] if last else 'none')}"
        )
        if instance.current_round != rounds + 1 or instance.status != "active":
            raise SystemExit("showcase did not finish at the expected open round")
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="create the section and play the rounds")
    parser.add_argument("--section-code", default=DEFAULT_SECTION_CODE)
    parser.add_argument("--section-name", default=DEFAULT_SECTION_NAME)
    parser.add_argument("--course", default="MIS-PLATFORM")
    parser.add_argument("--student-id", default=DEFAULT_STUDENT)
    parser.add_argument("--rounds", type=int, default=5)
    args = parser.parse_args()
    section_id, instance_id, team_rows = asyncio.run(_create_section(args))
    if not args.apply:
        print("dry run only; nothing was written. Re-run with --apply to create the showcase.")
        return
    _play(instance_id, team_rows, args.rounds)
    print(f"showcase complete: section_id={section_id} instance_id={instance_id}")


if __name__ == "__main__":
    main()
