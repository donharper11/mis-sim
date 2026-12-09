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
    assert cards["finance"].implemented == ["Sage 300 accounting (SW-100): 21 of 35 trained, process partial"]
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
