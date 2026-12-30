"""Policy checks that need no classroom database."""

import pytest
from scripts import w11_pilot as pilot


@pytest.mark.parametrize("mode", pilot.MODES)
def test_response_to_failed_order_mapping(monkeypatch, mode):
    if mode == "prepared":
        # This branch never submits the broken mapping.
        actions, _ = pilot.decide("rollout", mode, 1, None)
        assert actions[0]["train"] == 1
        return
    monkeypatch.setattr(pilot, "observe", lambda r: dict(backlog=0, seat_coverage=0.1))
    prior = {
        "implementations": {
            "books": {
                "orders": dict(owner="legacy", trial=dict(issues=["duplicate"])),
                "inventory": dict(owner="scm_suite", trial=None),
            }
        }
    }
    actions, _ = pilot.decide("rollout", mode, 6, prior)
    if mode == "neglect":
        assert not actions
        return
    assert actions[0] == pilot.command("orders", "salesforce", "test")
    assert sum("existing_training" in x for x in actions) == (
        4 if mode == "repair" else 0
    )
    prior["implementations"]["books"]["orders"]["trial"]["issues"] = []
    assert pilot.decide("rollout", mode, 7, prior)[0] == [
        pilot.command("orders", "salesforce", "deploy")
    ]


def test_adoption_threshold(monkeypatch):
    monkeypatch.setattr(pilot, "observe", lambda r: dict(backlog=0, adoption=r["rate"]))
    prior = dict(
        implementations=dict(books=dict(orders=dict(owner="salesforce"))), rate=0.85
    )
    assert not pilot.decide("customer", "prepared", 8, prior)[0]
    prior["rate"] = 0.84
    assert pilot.decide("customer", "prepared", 8, prior)[0] == [
        dict(existing_training="salesforce", train=1)
    ]
