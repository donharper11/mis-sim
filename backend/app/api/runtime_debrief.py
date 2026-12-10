"""Read-only, persisted Debrief report for completed simulation rounds."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.words import humanize, word
from app.api.deps import get_current_instance, get_current_user, get_session
from app.api.runtime_platform import _label, _runtime_pack, _team_for_user
from app.models.platform import SimulationInstance, Team, User
from app.round.models import RoundResult
from app.simulation.models import SimulationCheckpointV1

router = APIRouter(tags=["debrief-runtime"])


class DebriefRoundOut(BaseModel):
    round: int
    scorecard: dict[str, Any] = Field(default_factory=dict)
    score: dict[str, Any] = Field(default_factory=dict)
    events: list[dict[str, Any]] = Field(default_factory=list)
    responses: list[dict[str, Any]] = Field(default_factory=list)
    data_freshness: dict[str, Any] = Field(default_factory=dict)
    prevented_events: list[dict[str, Any]] = Field(default_factory=list)
    state_changes: dict[str, Any] = Field(default_factory=dict)
    financials: dict[str, Any] = Field(default_factory=dict)
    financial_model: dict[str, Any] = Field(default_factory=dict)
    technical_debt: dict[str, Any] = Field(default_factory=dict)
    tco: list[dict[str, Any]] = Field(default_factory=list)


class DebriefTeamOut(BaseModel):
    id: int
    name: str
    status: str
    latest_round: int | None = None
    rounds: list[DebriefRoundOut] = Field(default_factory=list)


class DebriefOut(BaseModel):
    instance_id: int
    current_round: int
    total_rounds: int
    team: DebriefTeamOut | None = None


def _asset_names(state: Mapping[str, Any] | None, pack: Any | None) -> dict[str, str]:
    """Asset id (e.g. r1_warehouse) -> product name, from the team's latest checkpoint."""
    assets = state.get("assets") if isinstance(state, Mapping) and isinstance(state.get("assets"), Mapping) else {}
    return {str(key): _label(pack, str(raw.get("source_key", key))) for key, raw in assets.items() if isinstance(raw, Mapping)}


def _round_payload(row: RoundResult, pack: Any | None, asset_names: dict[str, str] | None = None) -> DebriefRoundOut:
    payload = row.payload if isinstance(row.payload, Mapping) else {}
    score = payload.get("score") if isinstance(payload.get("score"), Mapping) else {}
    scorecard = score.get("balanced_scorecard") if isinstance(score.get("balanced_scorecard"), Mapping) else payload.get("scorecard", {})
    state_changes = dict(payload.get("state_changes")) if isinstance(payload.get("state_changes"), Mapping) else {}
    names = asset_names or {}
    for field in ("arrived", "retired", "expired"):
        if isinstance(state_changes.get(field), list):
            state_changes[f"{field}_labels"] = [names.get(str(item), humanize(str(item))) for item in state_changes[field]]
    events = payload.get("events") if isinstance(payload.get("events"), list) else []
    if pack is not None:
        for capability in score.get("capabilities") or []:
            if isinstance(capability, dict) and capability.get("capability"):
                capability.setdefault("label", pack.casepack.labels.capabilities.get(capability["capability"], capability["capability"].replace("_", " ")))
        for event in events:
            if isinstance(event, dict) and event.get("key"):
                event.setdefault("label", pack.casepack.labels.event_names.get(event["key"], humanize(event["key"])))
    return DebriefRoundOut(
        round=row.round, scorecard=dict(scorecard) if isinstance(scorecard, Mapping) else {}, score=dict(score),
        events=[dict(event) for event in events if isinstance(event, Mapping)],
        responses=[{**dict(response), "option_label": word(pack, str(response.get("option", "")), "misc"),
                    "rationale_label": word(pack, str(response.get("rationale_tag", "")), "misc"),
                    "event_label": word(pack, str(response.get("event", "")), "event_names")}
                   for response in (payload.get("responses") or []) if isinstance(response, Mapping)],
        data_freshness=dict(payload.get("data_freshness") or {}),
        prevented_events=[dict(event) for event in (payload.get("prevented_events") or []) if isinstance(event, Mapping)],
        state_changes=dict(state_changes), financials=dict(payload.get("financials") or {}),
        financial_model=dict(payload.get("financial_model") or {}),
        technical_debt=dict(payload.get("technical_debt") or {}),
        tco=[dict(item) for item in (payload.get("tco") or []) if isinstance(item, Mapping)],
    )


async def _read_team(session: AsyncSession, instance: SimulationInstance, team: Team, pack: Any | None) -> DebriefTeamOut:
    rows = list((await session.scalars(select(RoundResult).where(RoundResult.instance_id == instance.instance_id, RoundResult.team_id == team.id).order_by(RoundResult.round))).all())
    latest = await session.scalar(select(SimulationCheckpointV1).where(
        SimulationCheckpointV1.instance_id == instance.instance_id, SimulationCheckpointV1.team_id == team.id,
    ).order_by(SimulationCheckpointV1.round.desc()).limit(1))
    names = _asset_names(latest.state if latest is not None else None, pack)
    return DebriefTeamOut(id=team.id, name=team.name, status="ready" if rows else "no-results", latest_round=rows[-1].round if rows else None, rounds=[_round_payload(row, pack, names) for row in rows])


@router.get("/instances/{instance_id}/debrief", response_model=DebriefOut)
async def read_debrief(instance: SimulationInstance = Depends(get_current_instance), current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session), team_id: int | None = Query(default=None)):
    team = await _team_for_user(session, instance, current_user, team_id)
    pack = await _runtime_pack(session, instance)
    return DebriefOut(instance_id=instance.instance_id, current_round=max(instance.current_round, 1), total_rounds=instance.total_rounds, team=await _read_team(session, instance, team, pack) if team is not None else None)


def _report_text(report: DebriefOut) -> str:
    lines = [f"MIS Simulation debrief · instance {report.instance_id}", f"Rounds completed: {len(report.team.rounds) if report.team else 0}", ""]
    if report.team is None:
        lines.append("No team selected.")
        return "\n".join(lines) + "\n"
    if not report.team.rounds:
        lines.append("No round results yet — advance a locked round before downloading the debrief.")
        return "\n".join(lines) + "\n"
    for item in report.team.rounds:
        lines.extend([f"ROUND {item.round}", "========", "Balanced Scorecard"])
        lines.extend(f"  {key.replace('_', ' ').title()}: {value}" for key, value in item.scorecard.items())
        lines.append(f"  Firm score: {item.score.get('firm_score', '—')}")
        lines.append("Events: " + (", ".join(str(event.get("label", event.get("key", ""))) for event in item.events) if item.events else "none"))
        if item.responses:
            lines.append("Challenge responses: " + ", ".join(f"{response.get('event', '')}/{response.get('option', '')}" for response in item.responses))
        changes = item.state_changes
        lines.append("Arrived: " + (", ".join(changes.get("arrived", [])) if changes.get("arrived") else "none"))
        lines.append("Rollout changes: " + str(len(changes.get("changed_rollouts", []))))
        lines.append(f"Capital spend: {item.financials.get('capital_spend', '—')}")
        lines.append(f"Run-rate: {item.financials.get('opex_runrate', '—')}")
        lines.append(f"Revenue basis: {item.financial_model.get('revenue', '—')}")
        if item.financial_model.get("profit_margin") is not None:
            lines.append(f"Operating margin: {item.financial_model['profit_margin'] * 100:.1f}% (target {item.financial_model['margin_target'] * 100:.1f}%)")
            lines.append(f"Value from processes this round: {item.financial_model.get('benefit', 0)}")
        else:
            lines.append(f"Revenue kept after IT costs and losses: {item.financial_model.get('operating_margin', '—')}")
        lines.append(f"Financial model score: {item.financial_model.get('score', '—')}")
        lines.append(f"Technical debt: {item.technical_debt.get('closing', '—')}")
        lines.append("")
    return "\n".join(lines)


@router.get("/instances/{instance_id}/debrief/download", response_class=PlainTextResponse)
async def download_debrief(instance: SimulationInstance = Depends(get_current_instance), current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session), team_id: int | None = Query(default=None)):
    team = await _team_for_user(session, instance, current_user, team_id)
    pack = await _runtime_pack(session, instance)
    report = DebriefOut(instance_id=instance.instance_id, current_round=max(instance.current_round, 1), total_rounds=instance.total_rounds, team=await _read_team(session, instance, team, pack) if team is not None else None)
    return PlainTextResponse(_report_text(report), headers={"Content-Disposition": f'attachment; filename="mis-sim-debrief-{instance.instance_id}.txt"'})
