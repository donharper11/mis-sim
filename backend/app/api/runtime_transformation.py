"""Student API for the transformation model (P2, design/14).

GET  /instances/{id}/transformation   the team's model view: budget, options and their status,
                                      choices, current decisions, model state, round history
PATCH /instances/{id}/transformation  replace this round's model decisions (sheet category
                                      "transformation"); refusals come back as a sentence
"""

from __future__ import annotations

import asyncio
import copy
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_instance, get_current_user, get_session
from app.api.runtime_platform import _runtime_pack, _team_for_user
from app.api.words import unit_label, word
from app.models.platform import SimulationInstance, Team, User
from app.round.db import make_engine
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1
from app.simulation.service import SimulationService
from app.simulation.types import MODEL_OPS, SheetPatchV1, SimulationError
from app.transformation.company import build_baseline, build_industry
from app.transformation.model import DecisionError, apply_decisions, new_team
from app.transformation.models import TransformationRoundV1
from app.transformation.present import build_student_view, coerce_shares, student_problem
from app.transformation.runtime import _known, model_decisions, team_from_json

router = APIRouter(tags=["transformation"])


class TransformationPatchIn(BaseModel):
    expected_revision: int = Field(ge=0)
    commands: list[dict[str, Any]] = Field(default_factory=list)


async def _strategy_key(session: AsyncSession, instance_id: int, team_id: int) -> str:
    run = await session.get(SimulationRunV1, (instance_id, team_id))
    if run is None:
        return ""
    checkpoint = await session.get(SimulationCheckpointV1, (instance_id, team_id, run.advanced_round))
    state = checkpoint.state if checkpoint is not None and isinstance(checkpoint.state, dict) else {}
    return str(state.get("strategy") or "")


async def _view(session: AsyncSession, instance: SimulationInstance, team: Team, pack: Any) -> dict[str, Any]:
    content = pack.transformation
    run = await session.get(SimulationRunV1, (instance.instance_id, team.id))
    if run is None:
        raise HTTPException(status_code=409, detail="The team runtime is not initialized")
    t = run.current_round
    sheet = await session.get(SimulationSheetV1, (instance.instance_id, team.id, t))
    commands = [c for c in (sheet.commands if sheet is not None else []) if c.get("op") in MODEL_OPS]
    rows = list((await session.scalars(select(TransformationRoundV1).where(
        TransformationRoundV1.instance_id == instance.instance_id).order_by(TransformationRoundV1.round))).all())
    prior = next((r for r in reversed(rows) if r.round < t), None)
    key = str(team.id)
    team_state = team_from_json(prior.state["teams"][key]) if prior is not None and key in prior.state["teams"] else new_team(content, key)
    history = [
        (row.round, row.results[key]["record"])
        for row in rows if key in row.results
    ]
    units = {unit for option in content["options"].values() for unit in option["units"]}
    unit_labels = {unit: unit_label(pack, unit) or "" for unit in (set(content["units"]) | units)}
    view = build_student_view(
        content,
        round_number=t,
        revision=sheet.revision if sheet is not None else 0,
        locked=sheet is not None and sheet.locked_revision is not None,
        commands=commands,
        team=team_state,
        history=history,
        unit_labels={unit: unit_labels[unit] for unit in units},
    )
    teams = list((await session.scalars(select(Team).where(
        Team.instance_id == instance.instance_id).order_by(Team.id))).all())
    keys = {row.id: await _strategy_key(session, instance.instance_id, row.id) for row in teams}
    labels = {row.id: (word(pack, keys[row.id], "strategies") if keys[row.id] else "") for row in teams}
    records: dict[int, dict[str, Any]] = {}
    if rows:
        for team_key, result in (rows[-1].results or {}).items():
            record = result.get("record") if isinstance(result, dict) else None
            if isinstance(record, dict):
                records[int(team_key)] = record
    view["baseline"] = build_baseline(
        content,
        company=team.name,
        strategy=labels.get(team.id, ""),
        unit_labels=unit_labels,
        strategy_key=keys.get(team.id, ""),
        team_count=len(teams),
    )
    view["industry"] = build_industry(
        content,
        teams=[{"team_id": row.id, "name": row.name, "strategy": labels.get(row.id, "")} for row in teams],
        current_team_id=team.id,
        records=records,
    )
    return view


@router.get("/instances/{instance_id}/transformation")
async def read_transformation(instance: SimulationInstance = Depends(get_current_instance), current_user: User = Depends(get_current_user),  # noqa: B008
                              session: AsyncSession = Depends(get_session), team_id: int | None = Query(default=None)):  # noqa: B008
    pack = await _runtime_pack(session, instance)
    if pack is None or pack.transformation is None:
        return {"enabled": False}
    team = await _team_for_user(session, instance, current_user, team_id)
    if team is None:
        raise HTTPException(status_code=409, detail="Select a team to see its transformation plan")
    return await _view(session, instance, team, pack)


@router.patch("/instances/{instance_id}/transformation")
async def patch_transformation(payload: TransformationPatchIn, instance: SimulationInstance = Depends(get_current_instance),  # noqa: B008
                               current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session),  # noqa: B008
                               team_id: int | None = Query(default=None)):
    expected_started_at = instance.started_at
    pack = await _runtime_pack(session, instance)
    if pack is None or pack.transformation is None:
        raise HTTPException(status_code=409, detail="This case does not use the transformation model.")
    team = await _team_for_user(session, instance, current_user, team_id)
    if team is None:
        raise HTTPException(status_code=409, detail="Select a team before editing decisions")
    run = await session.get(SimulationRunV1, (instance.instance_id, team.id))
    if run is None:
        raise HTTPException(status_code=409, detail="The team runtime is not initialized")
    commands = coerce_shares(payload.commands)
    kept = [c for c in commands if c.get("op") in MODEL_OPS]
    if len(kept) != len(commands):
        raise HTTPException(status_code=422, detail="Only transformation decisions can be saved here.")
    try:
        patch = SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": kept}})
    except Exception as exc:
        raise HTTPException(status_code=422, detail="These decisions are not complete. Check every choice and try again.") from exc
    instance_id, team_id_value, current_round = instance.instance_id, team.id, run.current_round
    prior = await session.scalar(select(TransformationRoundV1).where(
        TransformationRoundV1.instance_id == instance_id, TransformationRoundV1.round < current_round
    ).order_by(TransformationRoundV1.round.desc()).limit(1))
    opening = team_from_json(prior.state["teams"][str(team_id_value)]) if prior is not None and str(team_id_value) in prior.state["teams"] else new_team(pack.transformation, str(team_id_value))
    priced = copy.deepcopy(opening)
    refusal = None
    try:
        decided = model_decisions(kept)
        _known(pack.transformation, decided)
        apply_decisions(pack.transformation, priced, current_round, decided)
    except DecisionError as exc:
        refusal = student_problem(str(exc), priced.budget_left)

    def apply_patch():
        engine = make_engine()
        try:
            return SimulationService(engine, pack).patch_sheet(instance_id, team_id_value, current_round, payload.expected_revision, patch, expected_started_at=expected_started_at)
        finally:
            engine.dispose()

    try:
        await session.rollback()
        await asyncio.to_thread(apply_patch)
    except SimulationError as exc:
        reason = (exc.details or {}).get("reason") if hasattr(exc, "details") else None
        status = 409 if exc.code in {"revision_conflict", "locked", "round_state", "unaffordable", "not_found"} else 422
        detail = refusal if isinstance(reason, str) and refusal else (reason or {"code": exc.code, "field": exc.field})
        raise HTTPException(status_code=status, detail=detail) from exc
    await session.rollback()
    return await _view(session, await session.get(SimulationInstance, instance_id), await session.get(Team, team_id_value), pack)
