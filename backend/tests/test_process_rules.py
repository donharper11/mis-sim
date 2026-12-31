"""Closed-order process evidence, competition and historical compatibility."""

from copy import deepcopy
import json

import pytest

from app.transformation import (
    company_history,
    competition,
    operations,
    process_rules as rules,
    score_evidence,
    workspace,
)
from scripts.w15_processes import decisions, opening

READY = dict(blocked=None, active=1, redesign=1, rights=1)


def test_queue_prioritizes_by_exposure_and_excludes_pending_and_carried_orders():
    def line(i, price, sent=1000, origin=1):
        return dict(
            order_id=i,
            shipment_id=i if sent else None,
            customer=i,
            segment="a",
            ordered_milli=1000,
            shipped_milli=sent,
            returned_milli=0,
            origin=origin,
            price_cents=price,
        )

    rows = [
        line("a", 100),
        line("b", 200),
        line("c", 300),
        line("d", 400, 0),
        line("e", 900, origin=0),
    ]
    status = {"a": "Late", "b": "Late", "e": "Late"}
    r = rules.renewals(rows, 1, status, 0, READY, 0.5)
    assert [x["order"] for x in r["queue"]] == ["b", "a", "d"]
    assert r["used"] == 60 and r["segments"]["a"]["resolved"] == 1000
    later = rules.renewals([], 2, {"c": "Late"}, 0, READY, 1, pending=[rows[2]])
    assert later["used"] == 60 and later["queue"][0]["order"] == "c"
    for reason in ("failed", "rights", "inactive"):
        blocked = rules.renewals(rows, 1, status, 0, dict(READY, blocked=reason), 1)
        assert blocked["used"] == 0 and not blocked["segments"]["a"]["resolved"]


def test_schedule_recovers_only_avoidable_setups_and_unspent_hours():
    lines = [
        dict(origin=1, ordered_milli=1000, order_id=i, segment=i % 2) for i in range(20)
    ]
    plan = rules.schedule(lines, 1, READY)
    assert (plan["before"], plan["after"]) == (19, 1)
    assert sorted(plan["sequence"]) == list(range(20))
    assert rules.dispatch_days(plan, 110, 95, 100) == 2
    assert rules.dispatch_days(plan, 110, 110, 100) == 0
    for jobs in ([], lines[::2]):
        assert not rules.schedule(jobs, 1, READY)["saved_minutes"]
    assert not rules.schedule(lines, 1, dict(READY, blocked="outage"))["saved_minutes"]


def test_matched_deployments_survive_resume_and_audit():
    block, state, history = json.loads(opening(True, True, True, True, True, True))
    old, prior, records = json.loads(opening(True, True, True, True, True))
    assert records == history
    with pytest.raises(competition.DecisionError, match="Operating processes"):
        competition.section_from_state(old, state, history)
    assert {k: v for k, v in state.items() if k != operations.PROCESSES} == prior
    section = competition.section_from_state(block, state, history)
    cases = [
        ("crm", 2, "full"),
        ("mes", 0, "full"),
        ("crm", 2, "basic"),
        ("mes", 0, "basic"),
        ("crm", 0, "full"),
        ("mes", 2, "full"),
    ]
    for t in range(1, 8):
        plans = {
            str(j): decisions(stack, i, t, case)
            for j, (stack, i, case) in enumerate(cases, 1)
        }
        if t == 7:
            before = deepcopy(section)
            saved = json.loads(
                json.dumps(
                    [
                        competition.section_to_state(section),
                        {f.key: f.records for f in section.teams},
                    ]
                )
            )
            section = competition.section_from_state(block, *saved)
            outage = competition.run_round(
                before,
                plans,
                {
                    str(j): dict(receipt_conditions=dict(integration="failed"))
                    for j in [1, 2]
                },
            )
            assert outage["1"]["processes"]["renewals"]["used"] == 0
            assert outage["2"]["processes"]["schedule"]["saved_minutes"] == 0
        rows = competition.run_round(section, plans)
        for seg in section.prev_shares["1"]:
            assert sum(s[seg] for s in section.prev_shares.values()) == pytest.approx(1)
        for r in rows.values():
            assert all(
                abs(x["residual"]) < 1e-8
                for x in r["bridges"]["share"]["segments"].values()
            )
            assert abs(r["trial_balance_sum"]) < 1e-6
    assert rows["1"]["processes"]["renewals"]["used"] > 0
    assert rows["2"]["processes"]["schedule"]["saved_minutes"] > 0
    for key in ("3", "4", "5", "6"):
        assert not rows[key]["processes"]["renewals"]["used"]
        assert not rows[key]["processes"]["schedule"]["saved_minutes"]
    for f in section.teams[:2]:
        company_history.project(f.records, f.key)
        assert (
            workspace.manifest(f, f.records[-1])["processes"]["measures"]["churn"]
            == f.records[-1]["kpis"]["churn"]
        )
    f = section.teams[0]
    f.records[-1]["processes"]["renewals"]["used"] += 60
    with pytest.raises(ValueError, match="Renewal queue"):
        score_evidence.audit(section, f, list(enumerate(f.records, -3)))
