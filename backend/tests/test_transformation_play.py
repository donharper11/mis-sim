"""P2 S2/S3: the transformation model played through the real round machinery.

A section of three teams on the 10-round model pack records its decisions as sheet commands,
locks, and advances through SimulationService. The section-wide market round must equal the
pure engine (run_scripts) exactly, every team's round result must carry its record, retries
must reuse the stored round, and bad decisions must be refused when the sheet is saved.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_quellis_pack import _engine as _base_engine  # noqa: E402

from app.round.models import RoundResult  # noqa: E402
from app.simulation.content import load_runtime_pack  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import SheetPatchV1, SimulationError  # noqa: E402
from app.transformation.model import run_scripts, script_decisions  # noqa: E402
from app.transformation.models import TransformationRoundV1  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation"


def _engine(path):
    db = _base_engine(path)
    TransformationRoundV1.__table__.create(db)
    return db
TEAMS = {1: "competent", 2: "median", 3: "negligent"}


def _commands(decisions):
    """Model decisions -> sheet commands (the inverse of runtime.model_decisions)."""
    out = []
    for i, d in enumerate(decisions):
        if "buy" in d:
            out.append({"key": f"buy_{d['buy']}", "op": "model_buy", "option": d["buy"], "rollout": d["rollout"],
                        "train": float(d["train"]), "licences": float(d["licences"]), "cutover": d["cutover"]})
        elif "hire" in d:
            out.append({"key": f"hire_{d['hire']}_{i}", "op": "model_hire", "kind": d["hire"], "units": int(d.get("n", 1))})
        else:
            action = next(k for k in ("audit", "cleanse", "govern") if k in d)
            out.append({"key": f"{action}_{d[action]}", "op": "model_data", "action": action, "entity": d[action]})
    return out


def _patch(commands):
    return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}} if commands else {"version": 1, "replace_categories": {}})


@pytest.fixture()
def played(tmp_path):
    pack = load_runtime_pack(PACK)
    engine = _engine(tmp_path / "model.db")
    service = SimulationService(engine, pack)
    for team in TEAMS:
        service.initialize(1, team, "cost_leadership")
    results, locks = {}, {}
    for t in range(1, pack.casepack.metadata.rounds + 1):
        locked = {}
        for team, script in TEAMS.items():
            commands = _commands(script_decisions(pack.transformation, script, t))
            view = service.patch_sheet(1, team, t, 0, _patch(commands)) if commands else service.read(1, team).sheet
            locked[team] = service.lock(1, team, t, view.revision).locked_revision
        for team in TEAMS:
            results[(t, team)] = service.advance(1, team, t, locked[team])
            locks[(t, team)] = locked[team]
    yield pack, engine, service, results, locks
    engine.dispose()


def test_section_play_equals_the_pure_engine(played):
    pack, engine, _service, results, _locks = played
    expected = {i + 1: team for i, team in enumerate(run_scripts(pack.transformation, list(TEAMS.values())).teams)}
    with Session(engine) as session:
        last = session.get(TransformationRoundV1, (1, pack.casepack.metadata.rounds))
        state = last.state["teams"]
    for team_id, want in expected.items():
        got = state[str(team_id)]
        for key in ("rev", "gm", "op", "spend", "inv"):
            assert math.isclose(got[key], getattr(want, key), rel_tol=1e-12, abs_tol=1e-12), (team_id, key)
        assert got["golive"] == want.golive
    # every team's own round result carries its part of the market round
    for (t, team), result in results.items():
        record = result["transformation"]["record"]
        assert math.isclose(record["revenue"], expected[team].kpi_hist[t - 1]["revenue"], rel_tol=1e-12)


def test_a_retried_advance_reuses_the_stored_round(played):
    from app.transformation.runtime import ensure_section_round
    pack, engine, service, results, locks = played
    with Session(engine) as session:
        before = session.get(TransformationRoundV1, (1, 3)).state_digest
    assert service.advance(1, 1, 3, locks[(3, 1)]) == results[(3, 1)]  # an advanced round is immutable
    assert ensure_section_round(engine, pack, 1, 3).state_digest == before  # the market round is reused


def test_bad_model_decisions_are_refused_on_save(tmp_path):
    pack = load_runtime_pack(PACK)
    engine = _engine(tmp_path / "refuse.db")
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")
    for commands, reason in (
        ([{"key": "buy_x", "op": "model_buy", "option": "no_such_option", "rollout": "role", "train": 1.0, "licences": 1.0, "cutover": "phased"}], "not an option"),
        ([{"key": "buy_bi", "op": "model_buy", "option": "bi_olap", "rollout": "role", "train": 1.0, "licences": 1.0, "cutover": "phased"}], "not available yet"),
        ([{"key": f"buy_{k}", "op": "model_buy", "option": k, "rollout": "none", "train": 0.0, "licences": 1.0, "cutover": "bigbang"} for k in ("sap", "hybrid_erp", "custom_erp")], "over budget"),
    ):
        with pytest.raises(SimulationError) as caught:
            service.patch_sheet(1, 1, 1, 0, _patch(commands))
        assert reason in caught.value.details["reason"]
    engine.dispose()


def test_packs_without_the_model_refuse_model_decisions(tmp_path):
    pack = load_runtime_pack(PACK.parent / "quellis_energy")
    assert pack.transformation is None
    engine = _engine(tmp_path / "plain.db")
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")
    with pytest.raises(SimulationError) as caught:
        service.patch_sheet(1, 1, 1, 0, _patch([{"key": "audit_vendor", "op": "model_data", "action": "audit", "entity": "vendor"}]))
    assert caught.value.code == "unsupported_operation"
    engine.dispose()


def test_ten_teams_one_market_round_matches_the_pure_engine(tmp_path):
    """S3: ten teams, the designed section size, share one market round.

    The round equals run_round, a second read reuses it, and the ten advances finish
    within the timing bound. The bound is a hang check, not a benchmark.
    """
    import time

    from app.transformation.model import new_section, run_round
    from app.transformation.runtime import ensure_section_round

    names = ["competent"] * 3 + ["median"] * 4 + ["negligent"] * 3
    pack = load_runtime_pack(PACK)
    engine = _engine(tmp_path / "ten.db")
    service = SimulationService(engine, pack)
    teams = list(range(1, 11))
    try:
        for team in teams:
            service.initialize(1, team, "cost_leadership")
        locked = {}
        for team, script in zip(teams, names):
            commands = _commands(script_decisions(pack.transformation, script, 1))
            view = service.patch_sheet(1, team, 1, 0, _patch(commands)) if commands else service.read(1, team).sheet
            locked[team] = service.lock(1, team, 1, view.revision).locked_revision
        started = time.perf_counter()
        results = {team: service.advance(1, team, 1, locked[team]) for team in teams}
        elapsed = time.perf_counter() - started
        assert elapsed < 30.0, f"{elapsed:.2f}s"

        content = pack.transformation
        pure = new_section(content, [str(team) for team in teams])
        records = run_round(pure, 1, [script_decisions(content, script, 1) for script in names])
        with Session(engine) as session:
            row = session.get(TransformationRoundV1, (1, 1))
            assert row is not None
            stored = row.state_digest
            state = row.state
        assert ensure_section_round(engine, pack, 1, 1).state_digest == stored
        for team, rec, pure_team in zip(teams, records, pure.teams):
            got = results[team]["transformation"]["record"]
            assert math.isclose(got["revenue"], rec["revenue"], rel_tol=1e-12, abs_tol=1e-12), team
            assert math.isclose(state["teams"][str(team)]["rev"], pure_team.rev, rel_tol=1e-12, abs_tol=1e-12), team
    finally:
        engine.dispose()
