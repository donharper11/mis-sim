"""Reconciliation and isolation of W17B, W18B and W19 across the same closes."""

import json
from copy import deepcopy
import pytest
from app.transformation import competition, operations, score_evidence, sales
from scripts.w19_trials import actions, start, opening


def test_pilot_pinning_and_declaration():
    pack, state, history = json.loads(opening(*([True] * 10)))
    old, prior, records = json.loads(opening(*([True] * 8)))
    assert history == records
    assert {
        k: v
        for k, v in state.items()
        if k not in (operations.CONTINUITY, operations.COMMITMENTS)
    } == prior
    with pytest.raises(competition.DecisionError):
        competition.section_from_state(old, state, history)
    with pytest.raises(competition.DecisionError):
        competition.section_from_state(pack, prior, records)
    for section, target, strategy in [
        (
            competition.section_from_state(old, prior, records),
            "premium_ess",
            "focus_strategy",
        ),
        (start(True), "unknown", "focus_strategy"),
        (start(True), "premium_ess", "cost_leadership"),
    ]:
        with pytest.raises(competition.DecisionError, match="reachable"):
            competition.run_round(
                section, {"1": [dict(strategy=strategy, focus_segment=target)]}
            )
        assert section.round_no == 0


def test_receipts_sales_and_reports_resume_together():
    s = start(True)
    for t in range(1, 9):
        plans = {
            "1": actions("design", 1, t, None, False),
            "2": actions("scm", 3, t, "premium_ess", True),
            "3": actions("scm", 3, t, "service_industrial", False),
            "4": actions("core", 3, t, None, False),
        }
        if t == 8:
            state, records = json.loads(
                json.dumps(
                    [
                        competition.section_to_state(s),
                        {f.key: f.records for f in s.teams},
                    ]
                )
            )
            resumed = competition.section_from_state(s.pack, state, records)
            altered = deepcopy(state)
            altered["teams"][1]["focus_segment"] = "innovation_ev"
            with pytest.raises(competition.DecisionError, match="last close"):
                competition.section_from_state(s.pack, altered, records)
            down = competition.run_round(
                deepcopy(s),
                plans,
                {"2": dict(receipt_conditions=dict(integration="failed"))},
            )
            assert down["2"]["connector"] == dict(issue="failed", retries=[])
            assert down["2"]["operating_value"]["specialist"]["buffer_milli"] == 0
        rows = competition.run_round(s, plans)
        if t == 6:
            offers = rows["1"]["segment_offers"]
            assert any(
                o.get("commitment", {}).get("premium", 0) > 0 for o in offers.values()
            )
            assert all(
                o["price_factor"] <= s.pack["constants"]["market"]["price_factor_max"]
                for o in offers.values()
            )
            firm = deepcopy(s.teams[0])
            offer = next(
                o
                for o in firm.records[-1]["segment_offers"].values()
                if o.get("commitment")
            )
            offer["commitment"]["proof_milli"] += 1
            with pytest.raises(ValueError, match="Segment terms"):
                score_evidence.audit(s, firm, list(enumerate(firm.records, -3)))
    assert rows == competition.run_round(resumed, plans)
    assert rows["2"]["connector"] == dict(issue=None, retries=[0])
    assert rows["2"]["payables"]["sales"]["connected"]
    assert not rows["3"]["payables"]["sales"]["connected"]
    assert rows["4"]["payables"]["sales"]["connected"]
    assert rows["4"]["implementations"]["route"] == "delayed"
    assert rows["4"]["implementations"]["refresh"] < 8
    for firm in s.teams:
        sales.history(firm.records, firm.key)
    firm = s.teams[1]
    firm.records[-1]["connector"]["retries"].append(99)
    with pytest.raises(ValueError, match="Connector recovery"):
        score_evidence.audit(s, firm, list(enumerate(firm.records, -3)))
