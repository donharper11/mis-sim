"""P2: the instructor's advance locks every team first, then runs the shared market round once."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parent))
import test_round_control_api as rc  # noqa: E402

from app.config import settings  # noqa: E402
from app.models.base import Base  # noqa: E402
from app.round.db import make_engine  # noqa: E402
from app.round.models import RoundResult  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import SheetPatchV1  # noqa: E402
from app.transformation.models import TransformationRoundV1  # noqa: E402

MODEL_PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation"


def test_advance_locks_everyone_and_runs_one_market_round(tmp_path, monkeypatch):
    monkeypatch.setattr(rc, "PACK", MODEL_PACK)

    async def run():
        engine, factory, data = await rc._fixture(tmp_path)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all, tables=[TransformationRoundV1.__table__])
        runtime, iid = data["runtime"], data["instance"].instance_id
        team_a, team_b = data["team_a"].id, data["team_b"].id
        db_url = f"sqlite:///{data['db_path']}"
        sync = make_engine(db_url)
        try:
            service = SimulationService(sync, runtime)
            for team in (team_a, team_b):
                service.initialize(iid, team, runtime.casepack.strategies[0].key)
            service.patch_sheet(iid, team_a, 1, 0, SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": [
                {"key": "audit_vendor", "op": "model_data", "action": "audit", "entity": "vendor"}]}}))
        finally:
            sync.dispose()

        with patch.object(settings, "DATABASE_URL", db_url):
            async with AsyncClient(transport=ASGITransport(app=rc._app(factory)), base_url="http://test") as client:
                response = await client.post(f"/api/instances/{iid}/round-control/advance", headers=rc._headers(data["owner"]))
        assert response.status_code == 200, response.text
        assert sorted(response.json()["advanced"]) == sorted([team_a, team_b])

        sync = make_engine(db_url)
        try:
            with Session(sync) as session:
                rows = session.scalars(select(TransformationRoundV1).where(TransformationRoundV1.instance_id == iid)).all()
                assert [r.round for r in rows] == [1]
                assert rows[0].results[str(team_a)]["decisions"] == [{"audit": "vendor"}]
                for team in (team_a, team_b):
                    payload = session.get(RoundResult, (iid, team, 1)).payload
                    assert payload["transformation"]["record"]["revenue"] > 0
        finally:
            sync.dispose()
        await engine.dispose()
    asyncio.run(run())
