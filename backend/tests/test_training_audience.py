"""V9 training quotes, charges, active coverage, support demand and behavior."""

from copy import deepcopy

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import operations
from app.transformation.catalogue import student_catalogue
from app.transformation.competition import (
    DecisionError,
    new_section,
    run_round,
    section_from_state,
    section_to_state,
    validate_team_round,
)
from app.transformation.competition_runtime import (
    initial_team_projection,
    preview_budget,
)
from test_operations_pilot import PACK


@pytest.fixture(scope="module")
def case():
    return operations.configure(
        student_catalogue(load_runtime_pack(PACK)), operations.CONTROL_PROFILE
    )


def section(case):
    return new_section(
        case["competition"],
        [dict(key="1", name="1", strategy="cost_leadership")],
    )


def close(s, *commands):
    return run_round(s, {"1": list(commands)})["1"]


def paid(record, category):
    return -sum(
        e["cash_effect"] for e in record["ledger_entries"] if e["category"] == category
    )


@pytest.mark.parametrize(
    "product,users", [("cloud", 16), ("kingdee", 169), ("knowledge", 273)]
)
def test_licences_price_and_limit_rollout(case, product, users):
    s = section(case)
    buy = dict(buy=product, rollout="role", cutover="phased", train=0.2, licences=0.5)
    quoted = preview_budget(case, None, 1, initial_team_projection(case, "1"), [buy])
    r = close(s, buy)
    assert quoted == pytest.approx(r["budget_left"])
    assert paid(r, "training") == pytest.approx(0.0006 * users * 0.5 * 0.2)
    while s.round_no < s.teams[0].options[product].go_live:
        assert r["kpis"]["trained"] == 0
        r = close(s)
    assert r["kpis"]["trained"] == pytest.approx(users * 0.5 * 0.2 / 273)
    assert r["support_need"] == pytest.approx(users * 0.5 * 0.15)


def test_paid_retraining_affects_licensed_users_adoption_and_work(case):
    s = section(case)
    close(s, dict(buy="knowledge", train=0.2, rollout="role", licences=0.5))
    prior = deepcopy(s)
    change = dict(existing_training="knowledge", train=0.8)
    quoted = validate_team_round(s.pack, s.teams[0], 2, [change])
    after = close(s, change)
    before = close(prior)
    assert quoted["budget_left"] == pytest.approx(after["budget_left"])
    assert paid(after, "training_existing") == pytest.approx(0.0002 * 273 * 0.5 * 0.8)
    assert after["kpis"]["trained"] == pytest.approx(0.4)
    assert before["kpis"]["trained"] == pytest.approx(0.1)
    assert (
        after["units"]["finance"]["adoption"] > before["units"]["finance"]["adoption"]
    )
    assert (
        after["capabilities"]["knowledge_mgmt"]
        > before["capabilities"]["knowledge_mgmt"]
    )
    resumed = section_from_state(
        s.pack, section_to_state(s), {"1": deepcopy(s.teams[0].records)}
    )
    after = close(s)
    before = close(prior)
    assert after == close(resumed)
    assert (
        after["payables"]["controls"]["required_minutes"]
        < before["payables"]["controls"]["required_minutes"]
    )
    assert after["support_need"] == pytest.approx(273 * 0.144)
    # A smaller refresher cannot erase earlier coverage or add another audience.
    assert close(s, dict(existing_training="knowledge", train=0.2))["kpis"][
        "trained"
    ] == pytest.approx(0.4)


def test_announcement_has_no_training_benefit_until_retrained(case):
    first = section(case)
    second = deepcopy(first)
    for s, share in ((first, 0.1), (second, 1.0)):
        r = close(s, dict(buy="knowledge", rollout="none", train=share))
        assert paid(r, "training") == 0
        assert s.teams[0].options["knowledge"].train == 0
    a, b = close(first), close(second)
    assert a["units"] == b["units"] and a["capabilities"] == b["capabilities"]
    assert a["kpis"]["trained"] == b["kpis"]["trained"] == 0
    a = close(first, dict(existing_training="knowledge", train=1))
    b = close(second)
    assert a["kpis"]["trained"] == 1
    assert a["capabilities"]["knowledge_mgmt"] > b["capabilities"]["knowledge_mgmt"]


def test_pending_training_and_inherited_assets(case):
    s = section(case)
    with pytest.raises(DecisionError, match="before retraining"):
        close(s, dict(existing_training="knowledge", train=1))
    close(s, dict(buy="kingdee", rollout="none", licences=0.5))
    r = close(
        s,
        dict(existing_training="kingdee", train=0.6),
        dict(existing_training="server_room", train=1),
    )
    assert paid(r, "training_existing") == pytest.approx(
        0.0002 * (169 * 0.5 * 0.6 + 16)
    )
    assert r["kpis"]["trained"] == pytest.approx(16 / 273)
    assert close(s)["kpis"]["trained"] == pytest.approx((16 + 169 * 0.5 * 0.6) / 273)


def test_v8_replay_uses_original_rollout_and_retraining():
    s = section(
        operations.configure(
            student_catalogue(load_runtime_pack(PACK)), operations.MEASURED_PROFILE
        )
    )
    record = close(s, dict(buy="knowledge", rollout="role", train=1))
    assert paid(record, "training") == pytest.approx(0.028090109890109887)
    record = close(s)
    assert record["support_need"] == pytest.approx(46.81684981684982 * 0.15)


def test_preview_tracks_real_charges_and_applies_course_effect_once(case):
    from app.transformation.competition_runtime import _legacy_preview, project_team
    from app.transformation.model import _active_training

    s = section(case)
    buy = dict(
        buy="knowledge",
        rollout="role",
        cutover="phased",
        train=0.1,
        licences=0.5,
        training_format="online",
    )
    base = initial_team_projection(case, "1")
    preview, _ = _legacy_preview(case, base, 1, [buy])
    r = close(s, buy)
    assert preview.spend_lines["training"] == pytest.approx(paid(r, "training"))
    assert _active_training(case, preview, "knowledge") == pytest.approx(0.1 * 0.85)
    team = project_team(case, preview, s.teams[0], r, 1)
    retrain = dict(existing_training="knowledge", train=0.8, training_format="online")
    preview, _ = _legacy_preview(case, team, 2, [retrain])
    quote = preview_budget(case, section_to_state(s), 2, team, [retrain])
    r = close(s, retrain)
    assert quote == pytest.approx(r["budget_left"])
    assert preview.spend_lines["training existing knowledge"] == pytest.approx(
        paid(r, "training_existing")
    )
    assert r["kpis"]["trained"] == pytest.approx(0.5 * 0.8 * 0.85)
    projected = project_team(case, preview, s.teams[0], r, 2)
    for view in (preview, projected):
        assert _active_training(case, view, "knowledge") == pytest.approx(0.8 * 0.85)
    weak, _ = _legacy_preview(case, projected, 3, [dict(retrain, train=0.2)])
    assert _active_training(case, weak, "knowledge") == pytest.approx(0.8 * 0.85)
    announced, _ = _legacy_preview(case, base, 1, [dict(buy, rollout="none")])
    assert _active_training(case, announced, "knowledge") == 0
    assert announced.spend_lines.get("training", 0) == 0
