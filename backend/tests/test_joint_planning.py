"""W20–22. Workflow tests only. No calibration assumptions or score targets."""

import json
from copy import deepcopy
from types import SimpleNamespace
from statistics import mean
import pytest
from app.transformation import (
    competition,
    operations,
    score_evidence,
    joint_planning as joint,
)
from scripts.w19_trials import STACKS, opening, actions


@pytest.fixture
def plans(monkeypatch):
    for key, products in {
        "innovation": ("knowledge", "power_bi"),
        "campaign": ("scm_suite", "hubspot", "power_bi"),
        "scheduling": ("siemens_mes", "power_bi"),
        "care": ("salesforce", "decision_modeler"),
    }.items():
        monkeypatch.setitem(STACKS, key, products)

    def orders(t):
        result = {}
        for j, (stack, i) in enumerate(
            [
                ("innovation", 1),
                ("campaign", 3),
                ("scheduling", 0),
                ("care", 2),
                ("innovation", 1),
                ("legacy", 0),
            ],
            1,
        ):
            commands = actions(stack, i, t, "premium_ess", True)
            for a in commands:
                if a.get("buy") == "kingdee":
                    a.update(redesign=100, rights=100)
                if j == 1 and a.get("strategy"):
                    a["assurance_launch"] = "staged"
                if a.get("objectives"):
                    a["objectives"].append(joint.DECISIONS)
            result[str(j)] = commands
        return result

    return orders


def new():
    return competition.section_from_state(*json.loads(opening(*([True] * 11))))


def test_version_and_launch_guards():
    block, state, records = json.loads(opening(*([True] * 11)))
    old, prior, history = json.loads(opening(*([True] * 10)))
    assert records == history
    assert {k: v for k, v in state.items() if k != operations.PLANNING} == prior
    for pack, saved in [(block, prior), (old, state)]:
        with pytest.raises(competition.DecisionError, match="Joint planning"):
            competition.section_from_state(pack, saved, history)
    with pytest.raises(competition.DecisionError, match="connector recovery"):
        operations.configure({}, None, planning=True)
    for pack, saved, strategy, mode in [
        (block, state, "cost_leadership", "staged"),
        (block, state, "differentiation", "unknown"),
        (old, prior, "differentiation", "staged"),
    ]:
        section = competition.section_from_state(pack, saved, history)
        with pytest.raises(competition.DecisionError, match="assurance"):
            competition.run_round(
                section, {"1": [dict(strategy=strategy, assurance_launch=mode)]}
            )


def test_limits_and_retraining():
    product = SimpleNamespace(
        key="p",
        rollout="role",
        train=0.8,
        licences=1,
        rights=100,
        redesign=100,
        tier_effect=1,
        caps={"x": 0.7},
        addon_caps={},
    )

    def coverage(targets=None):
        return joint.participation(product, {"adoption": 1}, targets or {}, "x")

    assert coverage()["share"] == 0.7
    product.addon_caps["x"] = 0.2
    assert coverage()["share"] == 0.8
    product.tier_effect = 0.5
    assert coverage()["share"] == pytest.approx(0.45)
    product.tier_effect = 1
    for attr in ("rights", "redesign", "licences", "train"):
        old = getattr(product, attr)
        setattr(product, attr, 0)
        assert coverage()["share"] == 0
        setattr(product, attr, old)
    product.train = 0.1
    assert coverage()["share"] == 0.1
    assert coverage({"p": 0.65})["share"] == 0.65
    assert coverage({"other": 1})["share"] == 0.1


def test_seasonal_adjustment_uses_prior_year_and_rejects_incomplete_feeds():
    plan = dict(period=8, forecast_milli=100)
    history = [
        dict(round=i, payables=dict(sales=dict(ordered_milli=50 * i)))
        for i in (4, 5, 6)
    ]
    planning = dict(rules={joint.DECISIONS: dict(share=0.25)})
    payables = dict(delivery=dict(pending=[]), sales=dict(connected=True))
    result = joint.seasonal(plan, history, planning, payables)
    assert result["forecast_milli"] == 125 and result["seasonal_period"] == 4
    payables["delivery"]["pending"] = [1]
    assert joint.seasonal(plan, history, planning, payables)["forecast_milli"] == 100
    payables["delivery"]["pending"] = []
    payables["sales"]["connected"] = False
    assert joint.seasonal(plan, history, planning, payables)["forecast_milli"] == 100
    assert plan == dict(period=8, forecast_milli=100)


def test_end_to_end_orders_planning_and_replay(plans):
    s = new()
    for t in range(1, 11):
        if t == 6:
            saved = json.loads(
                json.dumps(
                    [
                        competition.section_to_state(s),
                        {f.key: f.records for f in s.teams},
                    ]
                )
            )
            resumed = competition.section_from_state(s.pack, *saved)
            changed = deepcopy(saved)
            changed[0]["teams"][0]["assurance_launch"] = "full"
            with pytest.raises(competition.DecisionError, match="last close"):
                competition.section_from_state(s.pack, *changed)
            outage = competition.run_round(
                deepcopy(s),
                plans(t),
                {
                    k: dict(receipt_conditions=dict(integration="failed"))
                    for k in ("1", "2", "3", "4")
                },
            )
            for key in ("1", "2", "3", "4"):
                p = outage[key]["operating_value"]["planning"]
                assert p["blocked"] == "failed" and not p["reserve_milli"]
                assert all(not rule["share"] for rule in p["rules"].values())
        rows = competition.run_round(s, plans(t))
        if t == 6:
            assert rows == competition.run_round(resumed, plans(t))
        for firm in s.teams:
            r = rows[firm.key]
            p = r["operating_value"]["planning"]
            assert (
                r["ops"]["forecast"]
                == firm.records[-2]["outlook"]["forecast_milli"] / 1000
            )
            assert p["reserve_milli"] == max(
                p["niche_milli"],
                min(p["affordable_milli"], max(p["requests"].values())),
            )
            assert abs(r["trial_balance_sum"]) < 1e-6
            assert r["cumulative_score"] == pytest.approx(
                mean(x["firm_score"] for x in firm.records if x["round"] > 0)
            )
            if t < 5 or firm.key == "6":
                assert not p["reserve_milli"] and "seasonal_share" not in r["outlook"]
        if t == 5:
            assert rows["1"]["outlook"]["seasonal_period"] == 2
            assert (
                rows["1"]["outlook"]["base_milli"]
                != rows["1"]["outlook"]["forecast_milli"]
            )
        if t == 6:
            assert set(
                k for k, v in rows["1"]["segment_offers"].items() if v.get("commitment")
            ) == {"premium_ess"}
            assert (
                sum("commitment" in v for v in rows["5"]["segment_offers"].values()) > 1
            )
            for key, objective in [
                ("1", joint.INNOVATION),
                ("3", joint.EFFICIENCY),
                ("4", joint.INTIMACY),
                ("2", joint.INTIMACY),
            ]:
                p = rows[key]["operating_value"]["planning"]
                assert p["requests"][objective] > 0
                assert p["rules"][objective]["share"] > 0
                assert all(
                    not amount for k, amount in p["requests"].items() if k != objective
                )
            assert rows["1"]["outlook"].get("deferred")
            prior = {
                r["order_id"]
                for rec in s.teams[3].records[-3:-1]
                for r in rec["payables"]["sales"]["rows"]
            }
            assert (
                set(
                    rows["4"]["operating_value"]["planning"]["rules"][joint.INTIMACY][
                        "cases"
                    ]
                )
                <= prior
            )
            panel = joint.summary(
                rows["1"], s.pack, {key: key for key in s.pack["objectives"]}
            )
            assert panel["launch"] == "staged" and panel["reserve"] > 0
            assert panel["actions"][1]["blocked"] == "Incomplete feed at close"
        if t == 7:
            assert (
                len(rows["1"]["operating_value"]["specialist"]["launch_segments"]) > 1
            )
            assert "seasonal_share" not in rows["1"]["outlook"]
        if t == 8:
            assert rows["1"]["connector"]["retries"] == [0]
    f = s.teams[0]
    f.records[-1]["operating_value"]["planning"]["reserve_milli"] += 1
    with pytest.raises(ValueError, match="Joint planning"):
        score_evidence.audit(s, f, list(enumerate(f.records, -3)))


def test_without_authority_or_objectives_only_ordinary_operations_continue(plans):
    s = new()
    for t in range(1, 7):
        commands = plans(t)
        for k, changes in [
            ("1", dict(rights=0)),
            ("2", dict(redesign=0)),
            ("3", dict(rollout="none")),
        ]:
            for order in commands[k]:
                if order.get("buy") == "power_bi":
                    order.update(changes)
        # The DSS requires Decision Making at purchase. Withdraw the objective
        # during the allowed strategy review while retaining the application.
        if t == 3:
            commands["4"].append(dict(objectives=[joint.INTIMACY]))
        for command in commands["5"]:
            if command.get("buy") == "kingdee":
                command["rights"] = 0
        rows = competition.run_round(s, commands)
    for key in ("1", "2", "3", "4", "5"):
        p = rows[key]["operating_value"]["planning"]
        assert p["rules"][joint.DECISIONS]["blocked"]
        assert "seasonal_share" not in rows[key]["outlook"]
        assert rows[key]["payables"]["sales"]["shipped_milli"] > 0
    assert (
        rows["4"]["operating_value"]["planning"]["rules"][joint.DECISIONS]["blocked"]
        == "Objective not selected"
    )
    assert rows["5"]["operating_value"]["planning"]["reserve_milli"] == 0
