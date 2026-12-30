"""Team-scoped company history and downloads. No current sheet or section state."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.deps import get_current_instance, get_current_user, get_session
from app.api.runtime_platform import _team_for_user
from app.models.platform import SimulationInstance, User
from app.round.models import RoundResult
from app.simulation.models import SimulationRunV1
from app.transformation import company_snapshot, operations

router = APIRouter(prefix="/instances/{instance_id}/transformation/company-history")
PRIVATE = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


async def _snapshot(
    instance: Annotated[SimulationInstance, Depends(get_current_instance)],
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    team_id: int | None = None,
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
        return await run_in_threadpool(
            company_snapshot.snapshot,
            [rec for _, rec in rows],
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
            "The closed records do not reconcile. Ask your instructor to check the run.",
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
    if report["through_round"] == 0:
        raise HTTPException(409, "Close the first round before exporting.")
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
