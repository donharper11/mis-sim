"""Student API for the transformation model (P2, design/14).

GET  /instances/{id}/transformation   the team's model view: budget, options and their status,
                                      choices, current decisions, model state, round history
PATCH /instances/{id}/transformation  replace this round's model decisions (sheet category
                                      "transformation"); refusals come back as a sentence
"""

from __future__ import annotations

import asyncio
import copy
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.contracts import GroundingBlockV1, GroundingFactV1, ProviderRequestV1
from app.ai.orchestrator import ProviderOrchestrator
from app.transformation import handover
from app.api.company_history import router as history_router
from app.api.deps import get_current_instance, get_current_user, get_session
from app.api.runtime_persona import get_orchestrator
from app.api.runtime_platform import _runtime_pack, _team_for_user
from app.api.words import unit_label, word
from app.models.platform import SimulationInstance, Team, User
from app.round.db import make_engine
from app.simulation.models import SimulationCheckpointV1, SimulationRunV1, SimulationSheetV1
from app.simulation.service import SimulationService
from app.simulation.types import MODEL_OPS, SheetPatchV1, SimulationError
from app.transformation import inbox, operations
from app.transformation.catalogue import student_catalogue
from app.transformation.company import build_baseline, build_industry
from app.transformation.model import DecisionError, apply_decisions, new_team
from app.transformation.models import TransformationRoundV1
from app.transformation.present import build_student_view, coerce_shares, student_problem
from app.transformation.runtime import _known, model_decisions, team_from_json
from app.transformation import competition_present, competition_runtime
from app.transformation.objectives import pending_selection as pending_objective_selection

router = APIRouter(tags=["transformation"])
router.include_router(history_router)


class TransformationPatchIn(BaseModel):
    expected_revision: int = Field(ge=0)
    commands: list[dict[str, Any]] = Field(default_factory=list)


class TransformationPersonaTurnOut(BaseModel):
    instance_id: int
    team_id: int
    persona_key: str
    persona_name: str
    persona_role: str
    management_level: str
    level_label: str
    system_role: str
    unit: str
    function: str
    round: int
    text: str
    status: str
    provider: str
    tier: str
    latency_ms: float | None = None
    grounding_digest: str | None = None
    deterministic_fallback: bool = False


async def _strategy_key(session: AsyncSession, instance_id: int, team_id: int) -> str:
    run = await session.get(SimulationRunV1, (instance_id, team_id))
    if run is None:
        return ""
    checkpoint = await session.get(SimulationCheckpointV1, (instance_id, team_id, run.advanced_round))
    state = checkpoint.state if checkpoint is not None and isinstance(checkpoint.state, dict) else {}
    return str(state.get("strategy") or "")


async def _state_for_round(
    session: AsyncSession, instance_id: int, team_id: int, round_number: int, content: dict[str, Any],
):
    prior = await session.scalar(select(TransformationRoundV1).where(
        TransformationRoundV1.instance_id == instance_id,
        TransformationRoundV1.round < round_number,
    ).order_by(TransformationRoundV1.round.desc()).limit(1))
    key = str(team_id)
    if prior is not None and key in (prior.state or {}).get("teams", {}):
        return team_from_json(prior.state["teams"][key])
    return new_team(content, key)


async def _view(session: AsyncSession, instance: SimulationInstance, team: Team, pack: Any) -> dict[str, Any]:
    content = await session.run_sync(handover.bind, instance, student_catalogue(pack))
    run = await session.get(SimulationRunV1, (instance.instance_id, team.id))
    if run is None:
        raise HTTPException(status_code=409, detail="The team runtime is not initialized")
    t = run.current_round
    sheet = await session.get(SimulationSheetV1, (instance.instance_id, team.id, t))
    raw_commands = list(sheet.commands) if sheet is not None and isinstance(sheet.commands, list) else []
    competition_mode = isinstance(content.get("competition"), dict)
    # At completion current_round stays on the last sheet. Its choices have
    # already been applied and must not be previewed a second time.
    completed = competition_mode and run.status == "completed"
    if completed:
        raw_commands = []
    commands = [c for c in raw_commands if c.get("op") in MODEL_OPS]
    pending_strategy = next((str(c.get("strategy")) for c in raw_commands
                             if c.get("op") in ("declare_strategy", "model_strategy") and c.get("strategy")), "")
    rows = list((await session.scalars(select(TransformationRoundV1).where(
        TransformationRoundV1.instance_id == instance.instance_id,
        TransformationRoundV1.round <= run.advanced_round).order_by(TransformationRoundV1.round))).all())
    prior = next((r for r in reversed(rows) if completed or r.round < t), None)
    key = str(team.id)
    teams = list((await session.scalars(select(Team).where(
        Team.instance_id == instance.instance_id).order_by(Team.id))).all())
    if competition_mode:
        # Latest closed round record carries the firm's declared strategy for 0.9 sections.
        async def _current_strategy(team_row: Team) -> str:
            for row in reversed(rows):
                if not completed and row.round >= t:
                    continue
                result = (row.results or {}).get(str(team_row.id))
                if isinstance(result, dict) and isinstance(result.get("record"), dict) and result["record"].get("strategy"):
                    return str(result["record"]["strategy"])
            return await _strategy_key(session, instance.instance_id, team_row.id) or "cost_leadership"

        keys = {row.id: await _current_strategy(row) for row in teams}
    else:
        keys = {row.id: await _strategy_key(session, instance.instance_id, row.id) for row in teams}
    labels = {row.id: (word(pack, keys[row.id], "strategies") if keys[row.id] else "") for row in teams}
    if competition_mode:
        team_state = (team_from_json(prior.state["teams"][key]) if prior is not None and key in prior.state["teams"]
                      else competition_runtime.initial_team_projection(content, key))
        competition_state = (prior.state.get("competition")
                             if prior is not None and isinstance(prior.state, dict) else None)
        if competition_state is None:
            competition_state = competition_runtime.initial_section_state(content, [
                {"key": str(row.id), "name": row.name, "strategy": keys.get(row.id, "cost_leadership"),
                 "objectives": []}
                for row in teams
            ])
    else:
        team_state = team_from_json(prior.state["teams"][key]) if prior is not None and key in prior.state["teams"] else new_team(content, key)
        competition_state = None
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
        completed=completed,
        locked=completed or (sheet is not None and sheet.locked_revision is not None),
        commands=commands,
        team=team_state,
        history=history,
        unit_labels={unit: unit_labels[unit] for unit in units},
        competition_state=competition_state,
        initial_strategy=keys.get(team.id, "cost_leadership"),
    )
    checkpoint_key = keys.get(team.id, "")
    effective_key = pending_strategy or checkpoint_key
    effective_label = word(pack, effective_key, "strategies") if effective_key else labels.get(team.id, "")
    display = content["display"]
    measures = display["measures"]
    strategies = []
    for strategy_key, note in (display.get("strategy_notes") or {}).items():
        focus = [measures[key]["name"] for key in (note.get("focus") or []) if key in measures]
        strategies.append({
            "key": strategy_key,
            "label": word(pack, strategy_key, "strategies") or strategy_key.replace("_", " ").title(),
            "summary": note.get("summary") or "",
            "focus": focus,
            "current": strategy_key == checkpoint_key,
            "pending": strategy_key == pending_strategy,
        })
    records: dict[int, dict[str, Any]] = {}
    if rows:
        for team_key, result in (rows[-1].results or {}).items():
            record = result.get("record") if isinstance(result, dict) else None
            if isinstance(record, dict):
                records[int(team_key)] = record
    view["strategies"] = strategies
    view["strategy"] = {
        "key": effective_key,
        "label": effective_label,
        "checkpoint_key": checkpoint_key,
        "pending_key": pending_strategy,
    }
    if isinstance(view.get("map"), dict):
        view["map"]["strategy_label"] = effective_label
        view["map"]["company"] = team.name
    view["owned"] = [
        {
            "option": option_key,
            "rollout": buy.get("rollout") if isinstance(buy, dict) else None,
            "cutover": buy.get("cutover") if isinstance(buy, dict) else None,
            "train": buy.get("train") if isinstance(buy, dict) else None,
            "licences": buy.get("licences") if isinstance(buy, dict) else None,
            "golive": team_state.golive.get(option_key),
            **({"tier": buy["tier"]} if isinstance(buy, dict) and buy.get("tier") else {}),
            **({"addons": buy["addons"]} if isinstance(buy, dict) and buy.get("addons") else {}),
            **({k: buy[k] for k in ("training_format", "training_provider", "training_hours", "training_practice", "training_coach") if isinstance(buy, dict) and buy.get(k) is not None}),
            **({k: buy[k] for k in ("rollout_redesign", "rollout_rights", "rollout_project_team", "rollout_sponsor", "rollout_power_users", "rollout_incentives") if isinstance(buy, dict) and buy.get(k) is not None}),
        }
        for option_key, buy in sorted(team_state.buy.items())
    ]
    if competition_mode:
        pending_objectives = pending_objective_selection(content, raw_commands)
        view["competition"] = competition_present.build_competition_view(
            content,
            teams=teams,
            current_team=team,
            rows=rows,
            prior=prior,
            round_number=t,
            commands=raw_commands,
            strategies_by_id=keys,
            strategy_labels=labels,
            pending_strategy=pending_strategy,
            pending_objectives=pending_objectives,
            completed=completed,
        )
    view["baseline"] = build_baseline(
        content,
        company=team.name,
        strategy=effective_label,
        unit_labels=unit_labels,
        strategy_key=effective_key,
        team_count=len(teams),
        opening=view["competition"]["baseline"]
        if competition_mode and content["competition"].get(operations.SETTING) == operations.CONTROL_PROFILE
        else None,
    )
    if competition_mode and view["competition"]["latest"]:
        for entry in view["competition"]["industry_board"]:
            if entry["kind"] == "team" and entry["team_id"] in records:
                team_id = entry["team_id"]
                records[team_id] = dict(records[team_id], cumulative_score=entry["cumulative_score"],
                                        rank=entry["rank"])
    view["industry"] = build_industry(
        content,
        teams=[{"team_id": row.id, "name": row.name, "strategy": labels.get(row.id, "")} for row in teams],
        current_team_id=team.id,
        records=records,
    )
    if competition_mode and content["competition"].get(operations.SETTING):
        from app.transformation.enterprise_data import reference
        view["competition"]["payables"]["dictionary"] = reference(content)
        if content["competition"][operations.SETTING] == operations.CONTROL_PROFILE:
            hours = view["competition"]["payables"]["support_base"]
            view["hiring_note"] += f" The existing team has {hours:,} hours per quarter for system support."
            for role in view["hires"]:
                extra = content["competition"]["hires"].get(role["key"], {}).get("support_hours", 0)
                if extra:
                    role["cost_text"] += f" · Adds {extra:g} IT support hours per quarter"
        for option in view["options"]:
            option["allowed_addons"] = list(operations.catalogue_for(content["competition"])[option["key"]].addons)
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
    competition_mode = isinstance(pack.transformation.get("competition"), dict)
    if competition_mode:
        opening = (team_from_json(prior.state["teams"][str(team_id_value)])
                   if prior is not None and str(team_id_value) in prior.state["teams"]
                   else competition_runtime.initial_team_projection(pack.transformation, str(team_id_value)))
        priced = copy.deepcopy(opening)
        refusal = None
        competition_state = (prior.state.get("competition")
                             if prior is not None and isinstance(prior.state, dict) else None)
        initial_strategy = await _strategy_key(session, instance_id, team_id_value) or "cost_leadership"
        try:
            content = await session.run_sync(handover.bind, instance, student_catalogue(pack))
            decided = model_decisions(kept)
            _known(content, decided)
            competition_runtime.preview_budget(
                content, competition_state, current_round, opening, decided,
                initial_strategy=initial_strategy,
            )
        except DecisionError as exc:
            refusal = student_problem(str(exc), opening.budget_left)
    else:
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


@router.get("/instances/{instance_id}/transformation/persona/{persona_key}", response_model=TransformationPersonaTurnOut)
async def transformation_persona_turn(
    persona_key: str,
    instance: SimulationInstance = Depends(get_current_instance),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
    session: AsyncSession = Depends(get_session),  # noqa: B008
    orchestrator: ProviderOrchestrator = Depends(get_orchestrator),  # noqa: B008
    team_id: int | None = Query(default=None),  # noqa: B008
) -> TransformationPersonaTurnOut:
    """Grounded persona turn for the Chapter 2 Inbox.

    The authored deterministic reply is always available when AI providers are disabled
    or unavailable; AI narration is optional, read-only and never scores or recommends.
    """
    pack = await _runtime_pack(session, instance)
    if pack is None or pack.transformation is None or inbox.block(pack.transformation) is None:
        raise HTTPException(status_code=404, detail="This case does not include Inbox personas")
    team = await _team_for_user(session, instance, current_user, team_id)
    if team is None:
        raise HTTPException(status_code=409, detail="Could not resolve team for user")
    meta = inbox.persona_meta(pack.transformation, persona_key)
    if meta is None:
        raise HTTPException(status_code=404, detail=f"Persona '{persona_key}' not found in this case's Inbox roster")
    run = await session.get(SimulationRunV1, (instance.instance_id, team.id))
    if run is None:
        raise HTTPException(status_code=409, detail="The team runtime is not initialized")
    round_number = run.current_round
    view = await _view(session, instance, team, pack)
    team_state = await _state_for_round(session, instance.instance_id, team.id, round_number, pack.transformation)
    inbox_view = view.get("inbox") or inbox.build_view(pack.transformation, team_state, round_number, [])
    fallback = inbox.deterministic_reply(pack.transformation, team_state, round_number, inbox_view, persona_key)
    facts: list[GroundingFactV1] = []
    for key, display, numeric, unit in inbox.grounding_facts(pack.transformation, team_state, round_number, inbox_view):
        facts.append(GroundingFactV1(
            key=key, display_value=display, numeric_value=numeric, unit=unit,
            source_path=f"/transformation/{key}", round=round_number,
        ))
    state_payload = json.dumps({
        "instance_id": instance.instance_id, "team_id": team.id, "round": round_number,
        "facts": [fact.display_value for fact in facts], "persona": persona_key,
    }, sort_keys=True, separators=(",", ":"))
    grounding = GroundingBlockV1.from_digest(
        instance_id=instance.instance_id, team_id=team.id, round=round_number,
        state=state_payload, facts=facts,
    )
    level = meta.get("management_level") or "operational"
    level_label = (inbox.levels(pack.transformation).get(level) or {}).get("label") or level.title()
    system_role = (inbox.levels(pack.transformation).get(level) or {}).get("system_role") or ""
    fact_lines = "\n".join(f"- {fact.key.replace('_', ' ').title()}: {fact.display_value}" for fact in facts)
    authored = " ".join(meta.get("ground_facts") or [])
    request_lines = [row for row in inbox_view.get("requests") or [] if row.get("persona") == persona_key]
    request_context = ""
    if request_lines:
        row = request_lines[0]
        request_context = f"Current Inbox request: {row['title']}. {row['prompt']}"
    system_prompt = (
        f"You are {meta.get('name')}, {meta.get('role')} at Quellis Energy Systems. "
        f"Unit: {meta.get('unit')}. Management level: {level_label} ({system_role}).\n\n"
        f"Voice: {meta.get('communication_style')}\n\n"
        f"Authored stance: {' '.join(meta.get('ground_facts') or [])}\n\n"
        "Rules:\n"
        f"- Respond in character as {meta.get('name')}.\n"
        "- Keep the reply to two or three short sentences.\n"
        "- Do not recommend what the team should do, evaluate their plan, or rank options.\n"
        "- Do not cite textbook chapters or course materials.\n"
        "- Quote only numbers listed under Grounded facts; do not invent or estimate any number."
    )
    user_prompt = (
        f"The team is in round {round_number}.\nGrounding facts:\n{fact_lines}\n\n"
        f"Authored role facts: {authored}\n{request_context}\n\n"
        "What would you say to the team from your role right now? Do not make a recommendation."
    )
    result = orchestrator.generate(
        ProviderRequestV1(
            purpose="persona", system_prompt=system_prompt, user_prompt=user_prompt,
            grounding=grounding, timeout_ms=9000, max_output_tokens=512,
        ),
        safe_fallback=fallback,
    )
    generated = result.status == "generated" and bool(result.text)
    return TransformationPersonaTurnOut(
        instance_id=instance.instance_id, team_id=team.id, persona_key=persona_key,
        persona_name=meta.get("name") or "", persona_role=meta.get("role") or "",
        management_level=level, level_label=level_label, system_role=system_role,
        unit=meta.get("unit") or "", function=meta.get("function") or "",
        round=round_number, text=result.text if generated else fallback,
        status=result.status, provider=result.provider, tier=result.tier,
        latency_ms=result.latency_ms, grounding_digest=result.grounding_digest,
        deterministic_fallback=not generated,
    )
