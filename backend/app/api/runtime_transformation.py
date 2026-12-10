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
from app.api.words import humanize, unit_label
from app.models.platform import SimulationInstance, Team, User
from app.round.db import make_engine
from app.simulation.models import SimulationRunV1, SimulationSheetV1
from app.simulation.service import SimulationService
from app.simulation.types import MODEL_OPS, SheetPatchV1, SimulationError
from app.transformation.model import DecisionError, apply_decisions, new_team, unlock_ok
from app.transformation.models import TransformationRoundV1
from app.transformation.runtime import _known, model_decisions, team_from_json

router = APIRouter(tags=["transformation"])


class TransformationPatchIn(BaseModel):
    expected_revision: int = Field(ge=0)
    commands: list[dict[str, Any]] = Field(default_factory=list)


def _money(value: float) -> float:
    """Model money is $M; the API reports whole dollars."""
    return round(value * 1_000_000)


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

    # Budget now, and after this round's saved decisions (the same rules the advance applies).
    available = team_state.budget_left + content["budget_per_round"]
    projected, problem = None, None
    trial = copy.deepcopy(team_state)
    try:
        decisions = model_decisions(commands)
        _known(content, decisions)
        apply_decisions(content, trial, t, decisions)
        projected = trial.budget_left
    except DecisionError as exc:
        problem = str(exc)

    options = []
    for option_key, o in content["options"].items():
        ok, why = unlock_ok(content, option_key, team_state, t)
        live_round = team_state.golive.get(option_key)
        status = "live" if live_round is not None and live_round <= t - 1 else "ordered" if live_round is not None else "available" if ok else "locked"
        options.append({
            "key": option_key, "label": humanize(option_key), "kind": o["kind"], "risk": o["risk"],
            "capex": _money(o["capex"]), "opex": _money(o["opex"]), "lead": o["lead"], "fit": o["fit"],
            "capabilities": {humanize(c): level for c, level in o["caps"].items()},
            "units": [unit_label(pack, u) for u in o["units"]],
            "status": status, "live_round": live_round, "locked_because": None if ok else why,
            "adoption": round(team_state.adopt.get(option_key, 0.0), 4),
        })
    history = [{"round": r.round, **{k: r.results[key]["record"].get(k) for k in (
        "revenue", "operating_profit", "op_margin", "K11_yield", "K8_on_time", "NPS", "K15_ap_match", "DQ_index", "demand", "sold")}}
        for r in rows if key in r.results]
    for row in history:
        for money in ("revenue", "operating_profit"):
            if row[money] is not None:
                row[money] = _money(row[money])
    return {
        "enabled": True, "round": t, "total_rounds": content["rounds"],
        "revision": sheet.revision if sheet is not None else 0,
        "locked": sheet is not None and sheet.locked_revision is not None,
        "budget": {"available": _money(available), "after_decisions": _money(projected) if projected is not None else None,
                   "per_round": _money(content["budget_per_round"]), "problem": problem},
        "options": options,
        "rollouts": [{"key": k, "label": humanize(k), "promotion": v["promotion"], "training_per_user": _money(v["training_per_user"])} for k, v in content["rollout"].items()],
        "cutovers": [{"key": k, "label": humanize(k), "capex_multiplier": v["capex_multiplier"]} for k, v in content["cutover"].items()],
        "hires": [{"key": k, "label": humanize(k), "cost_per_round": _money(v["cost"]), "count": team_state.hires.get(k, 0)} for k, v in content["hires"].items()],
        "data": [{"entity": e, "label": humanize(e), "error": round(team_state.err[e], 4), "audited": e in team_state.audited,
                  "cleansing": e in team_state.cleansing, "governed": e in team_state.governed} for e in content["data"]["entities"]],
        "data_costs": {"audit": _money(content["data"]["audit_cost"]), "cleanse_per_round": _money(content["data"]["cleanse_cost"])},
        "platform": team_state.platform,
        "decisions": commands,
        "history": history,
    }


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
    commands = [c for c in payload.commands if c.get("op") in MODEL_OPS]
    if len(commands) != len(payload.commands):
        raise HTTPException(status_code=422, detail="Only transformation decisions can be saved here.")
    try:
        patch = SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})
    except Exception as exc:
        raise HTTPException(status_code=422, detail="These decisions are not complete. Check every choice and try again.") from exc
    instance_id, team_id_value, current_round = instance.instance_id, team.id, run.current_round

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
        raise HTTPException(status_code=status, detail=reason or {"code": exc.code, "field": exc.field}) from exc
    await session.rollback()
    return await _view(session, await session.get(SimulationInstance, instance_id), await session.get(Team, team_id_value), pack)
