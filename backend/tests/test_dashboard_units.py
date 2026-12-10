"""Dashboard unit cards show each unit's own applications, not every rollout in the firm."""
from pathlib import Path

from app.api.dashboard import _modern_units
from app.simulation.content import load_runtime_pack
from app.simulation.service import initialize_state, _state_payload

PACK = Path(__file__).parents[1] / "packs" / "quellis_energy"


def test_units_carry_only_their_own_applications():
    pack = load_runtime_pack(PACK)
    state = _state_payload(initialize_state(pack, "cost_leadership"))
    cards = {card.key: card for card in _modern_units(state, pack)}
    assert set(cards) == set(state["unit_resistance"])
    assert cards["finance"].running == ["Sage 300 accounting (SW-100)"]
    assert cards["finance"].name == "Firm infrastructure (finance)" and cards["sales_marketing"].name == "Sales and marketing"
    assert cards["finance"].implemented == ["Sage 300 accounting (SW-100): 21 of 35 trained (60%), process partly redesigned, adoption 60%"]
    assert cards["finance"].contributing == [pack.casepack.labels.capabilities["record_to_report"]]
    assert cards["outbound_logistics"].contributing == []
    assert "Sage 300 accounting (SW-100)" not in cards["operations"].running
    assert cards["sales_marketing"].running == ["Sage 300 order entry (SW-100)"]
    assert cards["outbound_logistics"].running == [] and cards["outbound_logistics"].adoption is None  # WMS not bought yet
    # Every initial application appears under exactly one unit.
    shown = [name for card in cards.values() for name in card.running]
    assert len(shown) == len(set(shown)) == len(state["rollouts"])


def test_units_without_pack_show_no_rollouts():
    pack = load_runtime_pack(PACK)
    state = _state_payload(initialize_state(pack, "cost_leadership"))
    assert all(card.running == [] and card.implemented == [] for card in _modern_units(state))


def test_history_rows_read_each_round_result(tmp_path):
    """Dashboard trend charts plot only what each round's result recorded."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from test_quellis_pack import _engine
    from app.api.dashboard import _history_row
    from app.simulation.games import run_game

    pack = load_runtime_pack(PACK)
    db = _engine(tmp_path / "history.db")
    reports = run_game(db, pack, "balanced", "cost_leadership", 1, 1)
    db.dispose()
    rows = [_history_row(r["round"], r) for r in reports]
    assert [r.round for r in rows] == [1, 2, 3, 4, 5, 6]
    for row, report in zip(rows, reports):
        assert row.firm_score == report["score"]["firm_score"]
        assert row.scorecard.financial == report["scorecard"]["financial"]
        assert row.profit_margin == report["financial_model"]["profit_margin"]
        assert row.margin_target == 0.1
        assert row.capital_spend == report["financials"]["capital_spend"]
    empty = _history_row(1, None)
    assert empty.firm_score is None and empty.profit_margin is None


def test_signals_carry_the_pack_names():
    from app.api.dashboard import DashboardSignal, _label_signals
    pack = load_runtime_pack(PACK)
    [named, unknown] = _label_signals([DashboardSignal(key="sec_identity_01", capability="firm_infrastructure"),
                                       DashboardSignal(key="not_in_pack")], pack)
    assert named.label == "Nobody manages who can sign in"
    assert named.capability_label == pack.casepack.labels.capabilities["firm_infrastructure"]
    assert unknown.label is None and unknown.capability_label is None
    assert _label_signals([named], None) == [named]
