"""Wire the transformation model into round play (P2 S2/S3, design/14).

- Students record model decisions as sheet commands in the "transformation" category
  (model_buy, model_data, model_hire; types.py).
- Saving a sheet checks those decisions against the team's model state (`check_team`):
  unknown choices, options not yet unlocked and over-budget plans are refused at once.
- Advancing a round runs the model for the whole section once (`ensure_section_round`),
  after every team is locked, and stores one TransformationRoundV1 row; every team's own
  advance reuses that row, so a retried or partial advance gives the same result.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import asdict, fields
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.simulation.models import SimulationRunV1, SimulationSheetV1
from app.simulation.types import MODEL_BUY_OPTIONAL_FIELDS, MODEL_OPS, MODEL_TRAINING_OPTIONAL_FIELDS, SimulationError
from app.transformation.model import DecisionError, Section, Team as ModelTeam, apply_decisions, new_team, run_round
from app.transformation.ch9 import Ch9Error, validate_policy as validate_supply_chain_policy
from app.transformation import challenges, inbox, lab, programs, operations
from app.transformation.governance import GovernanceError, validate_policy as validate_governance_policy
from app.transformation.objectives import ObjectiveError, validate_selection as validate_objective_selection
from app.transformation.models import TransformationRoundV1

_SETS = {"governed", "cleansing", "audited"}


def team_to_json(team: ModelTeam) -> dict[str, Any]:
    data = asdict(team)
    for name in _SETS:
        data[name] = sorted(data[name])
    data["platform_pending"] = list(team.platform_pending) if team.platform_pending else None
    data["rows"] = [list(row) for row in team.rows]
    return data


def team_from_json(data: dict[str, Any]) -> ModelTeam:
    values = {f.name: copy.deepcopy(data[f.name]) for f in fields(ModelTeam) if f.name in data}
    for name in _SETS:
        values[name] = set(values.get(name, []))
    if values.get("platform_pending"):
        values["platform_pending"] = tuple(values["platform_pending"])
    values["rows"] = [tuple(row) for row in values.get("rows", [])]
    return ModelTeam(**values)


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def model_decisions(commands: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sheet commands -> model decisions. Hires and data actions come before purchases, so a
    specialist hired this round counts for a purchase made this round (§8.4). Programs are
    applied after purchases so a targeted go-live bought this round is available."""
    first, buys, program_plan = [], [], []
    for command in commands:
        op = command.get("op")
        if op == "model_hire":
            first.append({"hire": command["kind"], "n": int(command["units"])})
        elif op == "model_data":
            first.append({command["action"]: command["entity"]})
        elif op == "model_training":
            item = {"existing_training": command["target"], "train": float(command["train"])}
            for field in MODEL_TRAINING_OPTIONAL_FIELDS:
                if command.get(field) is not None:
                    item[field] = command[field]
            first.append(item)
        elif op == "model_bsc":
            first.append({"bsc": command["weights"]})
        elif op == "model_objectives":
            first.append({"objectives": list(command.get("objectives") or [])})
        elif op == "model_strategy":
            first.append({"strategy": command["strategy"]})
        elif op == "model_governance":
            first.append({"governance": {
                field: command.get(field) for field in
                ("ownership", "access", "quality_gate", "retention", "audit_cadence")
            }})
        elif op in ("model_ap_staff", "model_ap_lifecycle", "model_stock_count", "model_collections", "model_guide_access"):
            first.append({op.removeprefix("model_"): command["choice"]})
        elif op == "model_implementation":
            first.append({"implementation": {k: command[k] for k in ("module", "choice", "target", "mapping", "host") if k in command}})
        elif op == "model_ap_parallel":
            first.append({"ap_parallel": command["choice"], "host": command.get("target")})
        elif op == "model_ap_transfer":
            first.append({"ap_transfer": command["choice"], "host": command.get("target")})
        elif op == "model_ap_route":
            first.append({"ap_route": command["choice"]})
        elif op == "model_ap_policy":
            first.append({"ap_policy": command["choice"]})
        elif op == "model_supply_chain":
            first.append({"supply_chain": {"signal_sharing": command.get("signal_sharing")}})
        elif op == "model_request_response":
            response = {"request": command.get("request"), "choice": command.get("choice")}
            if command.get("note"):
                response["note"] = command.get("note")
            first.append({"request_response": response})
        elif op == "model_buy":
            item = {"buy": command["option"], "rollout": command["rollout"], "train": float(command["train"]),
                    "licences": float(command["licences"]), "cutover": command["cutover"]}
            for field in MODEL_BUY_OPTIONAL_FIELDS:
                if command.get(field) is not None:
                    item[field] = dict(command[field]) if field == "addons" else command[field]
            buys.append(item)
        elif op == "model_program":
            item = {"program": command["program"]}
            if command.get("target"):
                item["target"] = command["target"]
            program_plan.append(item)
        elif op == "model_lab":
            item = {"module": command["module"], "action": command["action"]}
            if command.get("lab_config") is not None:
                item["config"] = dict(command["lab_config"])
            first.append({"lab": item})
        elif op == "model_challenge_response":
            item = {"challenge": command.get("challenge"), "choice": command.get("choice")}
            if command.get("note"):
                item["note"] = command.get("note")
            first.append({"challenge_response": item})
    return first + buys + program_plan


def _check_training_choice(fields: dict[str, Any], d: dict[str, Any]) -> None:
    training = fields.get("training", {})
    if "training_format" in d and d["training_format"] not in training.get("formats", {}):
        raise DecisionError("choose a training format from the case's list")
    if "training_provider" in d and d["training_provider"] not in training.get("providers", {}):
        raise DecisionError("choose a training provider from the case's list")
    for name in ("training_hours", "training_practice", "training_coach"):
        if name in d and (type(d[name]) is not int or not 0 <= d[name] <= (40 if name == "training_hours" else 100)):
            raise DecisionError(f"{name} is out of range")
    if "training_hours" in d and not 2 <= d["training_hours"] <= 40:
        raise DecisionError("training_hours is out of range")


def _known(content: dict[str, Any], decisions: list[dict[str, Any]]) -> None:
    """Refuse choices the pack does not offer, before the rules see them."""
    entities = set(content["data"]["entities"])
    fields = content.get("decision_fields") or {}
    baseline_targets = {asset["key"] for asset in (content.get("baseline") or {}).get("assets") or []}
    if "competition" not in content and any("bsc" in d for d in decisions):
        raise DecisionError("This case does not use team scorecard weights.")
    strategy_decisions = [d for d in decisions if "strategy" in d]
    if len(strategy_decisions) > 1:
        raise DecisionError("save only one strategy choice each round")
    for d in strategy_decisions:
        if "competition" not in content:
            raise DecisionError("this case does not use model_strategy")
        if d.get("strategy") not in (content["competition"].get("strategies") or {}):
            raise DecisionError("choose a strategy from the case's list")
    objective_decisions = [d for d in decisions if "objectives" in d]
    if len(objective_decisions) > 1:
        raise DecisionError("save only one IS objectives choice each round")
    for d in objective_decisions:
        try:
            validate_objective_selection(content, d["objectives"])
        except ObjectiveError as exc:
            raise DecisionError(str(exc)) from exc
    governance_decisions = [d for d in decisions if "governance" in d]
    if len(governance_decisions) > 1:
        raise DecisionError("save only one governance policy each round")
    for d in governance_decisions:
        try:
            validate_governance_policy(content, d["governance"])
        except GovernanceError as exc:
            raise DecisionError(str(exc)) from exc
    profile = content.get("competition", {}).get(operations.SETTING)
    if any("implementation" in d for d in decisions) and not content.get("competition", {}).get("module_implementation"):
        raise DecisionError("Implementation · This section does not support module deployment.")
    if profile not in operations.PEOPLE_PROFILES and any("guide_access" in d for d in decisions):
        raise DecisionError("Guide access requires the productivity pilot")
    if profile not in operations.SALES_PROFILES and any("collections" in d for d in decisions):
        raise DecisionError("Customer collections require the order to cash pilot")
    if profile not in operations.STOCK_PROFILES and any("stock_count" in d for d in decisions):
        raise DecisionError("Stock counts require the physical inventory pilot")
    if profile not in operations.WORKFORCE_PROFILES and any({"ap_staff","ap_parallel","ap_lifecycle"}.intersection(d) for d in decisions):
        raise DecisionError("These decisions require the Finance staffing pilot")
    if any("ap_route" in d for d in decisions) and profile not in operations.DELIVERY_PROFILES:
        raise DecisionError("This section does not support receipt routing")
    if any("ap_transfer" in d for d in decisions) and profile not in operations.CREDIT_PROFILES:
        raise DecisionError("Invoice transfers require the credit pilot")
    if "competition" not in content and any("ap_policy" in d for d in decisions):
        raise DecisionError("invoice policies require competitive operations")
    supply_decisions = [d for d in decisions if "supply_chain" in d]
    if len(supply_decisions) > 1:
        raise DecisionError("save only one supply-chain demand-signal choice each round")
    for d in supply_decisions:
        try:
            validate_supply_chain_policy(content, d["supply_chain"])
        except Ch9Error as exc:
            raise DecisionError(str(exc)) from exc
    program_decisions = [d for d in decisions if "program" in d]
    if program_decisions and programs.block(content) is None:
        raise DecisionError("this case does not include IT Powerhouse programs")
    if program_decisions:
        raw = programs.block(content) or {}
        max_programs = int(raw.get("max_per_round") or 2)
        if len(program_decisions) > max_programs:
            raise DecisionError(f"commit at most {max_programs} programs per round")
        seen_programs: set[str] = set()
        for d in program_decisions:
            key = str(d.get("program") or "")
            if key in seen_programs:
                raise DecisionError("buy the same program at most once per round")
            seen_programs.add(key)
            row = programs.item(content, key)
            if row is None:
                raise DecisionError(f"program '{key}' is not in this case's Powerhouse catalogue")
            target = d.get("target")
            kind = row.get("target_kind") or "none"
            if kind == "none" and target:
                raise DecisionError(f"program '{row['name']}' is firm-wide and takes no target")
            if kind == "unit" and (not target or target not in (content.get("units") or {})):
                raise DecisionError(f"choose a unit for program '{row['name']}'")
            if kind == "golive" and (not target or target not in (content.get("options") or {})):
                raise DecisionError(f"choose a go-live for program '{row['name']}'")
    lab_decisions = [d for d in decisions if "lab" in d]
    if lab_decisions and lab.block(content) is None:
        raise DecisionError("this case does not include the IT Lab")
    for d in lab_decisions:
        item = d["lab"]
        row = lab.module(content, str(item.get("module") or ""))
        if row is None:
            raise DecisionError(f"lab module '{item.get('module')}' is not in this case's IT Lab catalogue")
        if item.get("action") not in lab.ACTIONS:
            raise DecisionError("lab action must be buy, configure, test or deploy")
        try:
            lab.normalize_config(content, str(item["module"]), item.get("config") or {})
        except lab.LabError as exc:
            raise DecisionError(str(exc)) from exc
    challenge_decisions = [d for d in decisions if "challenge_response" in d]
    if challenge_decisions and challenges.block(content) is None:
        raise DecisionError("this case does not include ethics and social challenges")
    seen_challenges: set[str] = set()
    for d in challenge_decisions:
        item = d["challenge_response"]
        cid = str(item.get("challenge") or "")
        if cid in seen_challenges:
            raise DecisionError("save only one response per challenge each round")
        seen_challenges.add(cid)
        challenge = challenges.find_challenge(content, cid)
        if challenge is None:
            raise DecisionError(f"challenge '{cid}' is not in this case's challenge bank")
        if challenges.find_response(challenge, str(item.get("choice") or "")) is None:
            raise DecisionError(f"choose one of the offered responses for '{challenge['title']}'")
        note_max = int((challenges.block(content) or {}).get("note_max") or 400)
        if len(str(item.get("note") or "")) > note_max:
            raise DecisionError(f"the optional note must be at most {note_max} characters")
    request_decisions = [d for d in decisions if "request_response" in d]
    if request_decisions and inbox.block(content) is None:
        raise DecisionError("this case does not include Inbox requests")
    seen_requests: set[str] = set()
    for d in request_decisions:
        response = d["request_response"]
        key = str(response.get("request") or "")
        if key in seen_requests:
            raise DecisionError("save only one response per request each round")
        seen_requests.add(key)
        request = inbox.find_request(content, key)
        if request is None:
            raise DecisionError(f"request '{key}' is not in this case's Inbox")
        if inbox.find_choice(request, str(response.get("choice") or "")) is None:
            raise DecisionError(f"choose one of the offered responses for '{request['title']}'")
        note = str(response.get("note") or "")
        note_max = int((inbox.block(content) or {}).get("note_max") or 400)
        if len(note) > note_max:
            raise DecisionError(f"the optional note must be at most {note_max} characters")
    for d in decisions:
        if "existing_training" in d:
            target = d["existing_training"]
            if target not in content["options"] and target not in baseline_targets:
                raise DecisionError(f"{target} is not an existing system in this case")
            _check_training_choice(fields, d)
        if "buy" in d:
            operations.check_purchase(content.get("competition",{}), d["buy"], d.get("addons",{}))
            if d["buy"] not in content["options"]:
                raise DecisionError(f"{d['buy']} is not an option in this case")
            if d["rollout"] not in content["rollout"] or d["cutover"] not in content["cutover"]:
                raise DecisionError("choose a rollout approach and a cut-over from the case's list")
            if "tier" in d and d["tier"] not in fields.get("tiers", {}):
                raise DecisionError("choose a tier from the case's list")
            addons = d.get("addons") or {}
            if not isinstance(addons, dict):
                raise DecisionError("addons must map add-on keys to levels between 0 and 100")
            option = content["options"][d["buy"]]
            for name, level in addons.items():
                row = fields.get("addons", {}).get(name)
                if row is None:
                    raise DecisionError(f"{name} is not an add-on in this case")
                if option.get("need") in (row.get("exclude_needs") or []):
                    raise DecisionError(f"{name} is not available for {d['buy']}")
                if type(level) is not int or not 0 <= level <= 100:
                    raise DecisionError(f"{name} level must be an integer between 0 and 100")
            _check_training_choice(fields, d)
            for name in ("rollout_redesign", "rollout_rights", "rollout_project_team",
                         "rollout_sponsor", "rollout_power_users", "rollout_incentives"):
                if name in d and name.removeprefix("rollout_") not in fields.get("rollout_assets", {}):
                    raise DecisionError(f"{name} is not a rollout asset in this case")
        if "hire" in d and d["hire"] not in content["hires"]:
            raise DecisionError(f"{d['hire']} is not a role the case can hire")
        for action in ("audit", "cleanse", "govern"):
            if action in d and d[action] not in entities:
                raise DecisionError(f"{d[action]} is not a data area in this case")


def _prior(session: Session, instance_id: int, round_number: int) -> TransformationRoundV1 | None:
    if round_number <= 1:
        return None
    return session.get(TransformationRoundV1, (instance_id, round_number - 1))


def _team_ids(session: Session, instance_id: int) -> list[int]:
    """The teams playing this instance: every initialized simulation run, in team order."""
    return list(session.scalars(select(SimulationRunV1.team_id).where(SimulationRunV1.instance_id == instance_id).order_by(SimulationRunV1.team_id)).all())


def _section_content(session, instance_id, content):
    from app.models.platform import SimulationInstance
    instance = session.get(SimulationInstance, instance_id)
    try:
        from . import handover
        return handover.bind(session, instance, content)
    except DecisionError as exc:
        raise SimulationError("invalid_input", "transformation", {"reason":str(exc)}) from exc


def check_team(session: Session, pack: Any, instance_id: int, team_id: int, round_number: int, commands: list[Any]) -> None:
    """Called when a sheet is saved: would this team's model decisions be accepted?"""
    content = pack.transformation
    if content is None:
        if any(getattr(c, "op", None) in MODEL_OPS for c in commands):
            raise SimulationError("unsupported_operation", "transformation", {"reason": "this case does not use the transformation model"})
        return
    payload = [c.model_dump(mode="python") if hasattr(c, "model_dump") else c for c in commands]
    decisions = model_decisions([c for c in payload if c.get("op") in MODEL_OPS])
    prior = _prior(session, instance_id, round_number)
    if isinstance(content.get("competition"), dict):
        from app.transformation import competition_runtime
        content = _section_content(session, instance_id, content)
        prior_team = (team_from_json(prior.state["teams"][str(team_id)])
                      if prior is not None and str(team_id) in prior.state["teams"]
                      else competition_runtime.initial_team_projection(content, str(team_id)))
        competition_state = prior.state.get("competition") if prior is not None and isinstance(prior.state, dict) else None
        strategy = competition_runtime.initial_strategy_from_session(session, instance_id, team_id)
        try:
            _known(content, decisions)
            competition_runtime.validate_competition_sheet(
                content, competition_state, round_number, prior_team, decisions, strategy
            )
        except DecisionError as exc:
            raise SimulationError("invalid_input", "transformation", {"reason": str(exc)}) from exc
        return
    team = team_from_json(prior.state["teams"][str(team_id)]) if prior is not None and str(team_id) in prior.state["teams"] else new_team(content, str(team_id))
    try:
        _known(content, decisions)
        apply_decisions(content, team, round_number, decisions)
    except DecisionError as exc:
        raise SimulationError("invalid_input", "transformation", {"reason": str(exc)}) from exc


def ensure_section_round(engine: Any, pack: Any, instance_id: int, round_number: int) -> TransformationRoundV1:
    """Run the model for the whole section once for this round, after every team is locked."""
    content = pack.transformation
    with Session(engine) as session:
        existing = session.get(TransformationRoundV1, (instance_id, round_number))
        if existing is not None:
            if existing.pack_digest != pack.pack_digest:
                raise SimulationError("pack_mismatch", "transformation_round.pack_digest")
            return existing
        team_ids = _team_ids(session, instance_id)
        decisions: list[list[dict[str, Any]]] = []
        for team_id in team_ids:
            sheet = session.get(SimulationSheetV1, (instance_id, team_id, round_number))
            if sheet is None or sheet.locked_revision is None:
                raise SimulationError("round_state", "transformation", {"reason": "every team must be locked before the market round runs", "team": team_id})
            decisions.append(model_decisions([c for c in (sheet.commands or []) if c.get("op") in MODEL_OPS]))
        prior = _prior(session, instance_id, round_number)
        if round_number > 1 and prior is None:
            raise SimulationError("round_state", "transformation", {"reason": "the previous market round is missing"})
        if prior is not None and prior.pack_digest != pack.pack_digest:
            raise SimulationError("pack_mismatch", "transformation_round.pack_digest")
        if isinstance(content.get("competition"), dict):
            from app.transformation import competition_runtime
            content = _section_content(session, instance_id, content)
            prior_rows = list(session.scalars(select(TransformationRoundV1).where(
                TransformationRoundV1.instance_id == instance_id,
                TransformationRoundV1.round < round_number,
            ).order_by(TransformationRoundV1.round)).all())
            initial_strategies = {
                t: competition_runtime.initial_strategy_from_session(session, instance_id, t) for t in team_ids
            }
            from app.models.platform import Team as PlatformTeam
            team_names = {
                row.id: row.name for row in (session.scalars(
                    select(PlatformTeam).where(PlatformTeam.instance_id == instance_id)
                ).all())
            }
            decisions_by_team = {t: d for t, d in zip(team_ids, decisions)}
            try:
                state, results = competition_runtime.run_section_competition(
                    content, team_ids, decisions_by_team, initial_strategies, prior, prior_rows, round_number,
                    team_names=team_names,
                )
            except DecisionError as exc:
                raise SimulationError("invalid_input", "transformation", {"reason": str(exc)}) from exc
        else:
            section = Section(content=content, teams=[
                team_from_json(prior.state["teams"][str(t)]) if prior is not None and str(t) in prior.state["teams"] else new_team(content, str(t))
                for t in team_ids
            ], a0=prior.state.get("a0") if prior is not None else None)
            try:
                records = run_round(section, round_number, decisions)
            except DecisionError as exc:
                raise SimulationError("invalid_input", "transformation", {"reason": str(exc)}) from exc
            state = {"a0": section.a0, "teams": {str(t): team_to_json(team) for t, team in zip(team_ids, section.teams)}}
            results = {str(t): {"decisions": d, "record": r} for t, d, r in zip(team_ids, decisions, records)}
        row = TransformationRoundV1(instance_id=instance_id, round=round_number, pack_digest=pack.pack_digest,
                                    state=state, results=results, state_digest=_digest(state))
        session.add(row)
        try:
            session.commit()
        except IntegrityError:
            # Another advance stored this round first; the round is deterministic, so use it.
            session.rollback()
            row = session.get(TransformationRoundV1, (instance_id, round_number))
            if row is None:
                raise
        session.refresh(row)
        session.expunge(row)
        return row
