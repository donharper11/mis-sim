"""Team-scoped company history and downloads. No current sheet or section state."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.deps import get_current_instance, get_current_user, get_session
from app.api.runtime_platform import _team_for_user, _runtime_pack
from app.models.platform import SimulationInstance, User, Team
from app.round.models import RoundResult
from app.simulation.models import SimulationRunV1, SimulationCheckpointV1
from app.transformation import company_snapshot, operations, company_opening, handover, implementation
from app.transformation.catalogue import student_catalogue

router = APIRouter(prefix="/instances/{instance_id}/transformation/company-history")
PRIVATE = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


async def _snapshot(
    instance: Annotated[SimulationInstance, Depends(get_current_instance)],
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    team_id: int | None = None,
    scope: str | None = None,
    through_round: Annotated[int | None, Query(ge=0)] = None,
):
    profile = (instance.settings or {}).get(operations.SETTING)
    if profile not in operations.DELIVERY_PROFILES:
        raise HTTPException(404, "Company history is unavailable in this section.")
    team = await _team_for_user(session, instance, user, team_id)
    if team_id is not None and (team is None or team.id != team_id):
        raise HTTPException(403, "You cannot view that company.")
    if team is None:
        raise HTTPException(409, "Select a team to see its company records.")
    iid = instance.instance_id
    run = await session.get(SimulationRunV1, (iid, team.id))
    if run is None or (
        instance.pack_digest and run.pack_digest != instance.pack_digest
    ):
        raise HTTPException(409, "The company records are unavailable for this run.")
    end = run.advanced_round if through_round is None else through_round
    if end > run.advanced_round:
        raise HTTPException(409, "Choose a closed round.")
    # RoundResult is committed with the team's checkpoint. A section-wide clearing
    # may already exist while this particular team has yet to finish advancing.
    stmt = (
        select(RoundResult.round, RoundResult.payload["transformation"]["record"])
        .join(
            SimulationInstance,
            SimulationInstance.instance_id == RoundResult.instance_id,
        )
        .where(
            RoundResult.instance_id == iid,
            RoundResult.team_id == team.id,
            SimulationInstance.started_at == instance.started_at,
            RoundResult.round.between(1, end),
        )
        .order_by(RoundResult.round)
    )
    rows = (await session.execute(stmt)).all()
    try:
        if len(rows) != end or any(
            n != idx or not isinstance(rec, dict) or rec.get("round") != n
            for idx, (n, rec) in enumerate(rows, 1)
        ):
            raise ValueError("Missing team close")
        opening = None
        inherited = []
        if end == 0 or (instance.settings or {}).get(handover.SETTING):
            pack = await _runtime_pack(session, instance)
            if pack is None or pack.pack_digest != run.pack_digest:
                raise ValueError("Unbound opening case")
            content = await session.run_sync(handover.bind, instance, student_catalogue(pack))
            if "_legacy_records" in content:
                inherited = content["_legacy_records"][str(team.id)]
                if [r["round"] for r in inherited] != [-3, -2, -1, 0]:
                    raise ValueError("Missing inherited quarter")
        if end == 0:
            roster = (
                await session.execute(
                    select(Team.id, Team.name, SimulationCheckpointV1.state["strategy"])
                    .outerjoin(
                        SimulationCheckpointV1,
                        (SimulationCheckpointV1.instance_id == Team.instance_id)
                        & (SimulationCheckpointV1.team_id == Team.id)
                        & (SimulationCheckpointV1.round == 0)
                        & (SimulationCheckpointV1.pack_digest == run.pack_digest),
                    )
                    .where(Team.instance_id == iid)
                    .order_by(Team.id)
                )
            ).all()
            specs = [
                dict(key=str(tid), name=name, strategy=strategy)
                for tid, name, strategy in roster
            ]
            if any(not strategy for _, _, strategy in roster) or not any(
                tid == team.id for tid, _, _ in roster
            ):
                raise ValueError("Missing opening checkpoint")
            opening = await run_in_threadpool(
                company_opening.tables,
                content,
                specs,
                team.id,
            )
        records = inherited + [rec for _, rec in rows]
        info = None
        if scope is not None:
            if not records or not instance.settings.get(implementation.SETTING):
                raise HTTPException(403, "This application is unavailable for that close.")
            info = implementation.scope_info(records[-1], scope)
            if not info:
                raise HTTPException(403, "This application is unavailable for that close.")
            if not 0 <= info["period"] <= end:
                raise ValueError("Invalid application period")
            records = records[:len(inherited) + info["period"]]
        report = await run_in_threadpool(
            company_snapshot.snapshot,
            records,
            historical=len(inherited),
            opening=opening,
            section_id=instance.section_id,
            instance_id=iid,
            team_id=team.id,
            started_at=instance.started_at,
            pack_digest=run.pack_digest,
            workforce=profile in operations.WORKFORCE_PROFILES,
            stock=profile in operations.STOCK_PROFILES,
            sales=profile in operations.SALES_PROFILES,
            people=profile in operations.PEOPLE_PROFILES,
            control=profile == operations.CONTROL_PROFILE,
        )
        if scope is not None:
            return company_snapshot.scoped(report, records[-1], scope, info, end)
        return report
    except (
        KeyError,
        TypeError,
        ValueError,
        IndexError,
        AttributeError,
        ArithmeticError,
    ) as exc:
        raise HTTPException(
            409,
            "The company records do not reconcile. Ask your instructor to check the run.",
        ) from exc


@router.get("")
async def company_history(report: Annotated[dict, Depends(_snapshot)]):
    return JSONResponse(report, headers=PRIVATE)


@router.get("/export")
async def company_export(
    report: Annotated[dict, Depends(_snapshot)],
    snapshot_id: str,
    table: str | None = None,
):
    if snapshot_id != report["snapshot_id"]:
        raise HTTPException(
            409, "This snapshot has changed. Reload company history before downloading."
        )
    if table is not None and table not in {entry["key"] for entry in report["tables"]}:
        raise HTTPException(422, "Select an available company table.")
    payload, mime, name = await run_in_threadpool(
        company_snapshot.download, report, table
    )
    return Response(
        payload,
        media_type=mime,
        headers={**PRIVATE, "Content-Disposition": f'attachment; filename="{name}"'},
    )
