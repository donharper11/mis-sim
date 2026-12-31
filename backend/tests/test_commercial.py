"""W22A–D. Commercial evidence and constraints, independent of score targets."""

import json
from copy import deepcopy
from statistics import mean
import pytest
from app.transformation import (
    commercial,
    operations,
    process_rules,
    competition,
    score_evidence,
    joint_planning,
)
from scripts.w22_review import commands, opening


def test_no_service_credit_for_unshipped_goods():
    line = dict(
        origin=4,
        ordered_milli=10000,
        shipped_milli=4000,
        returned_milli=10,
        shipment_id="S",
        order_id="O",
        customer="C",
        segment="X",
        price_cents=100,
    )
    ready = dict(blocked=None, active=1, redesign=1, rights=1)
    for handling in [0, 0.5, 1]:
        work = process_rules.renewals(
            [line], 4, {"S": "Late"}, handling, ready, 1, cohort=True
        )
        service = commercial.service(dict(renewals=work))
        assert service["experience"] == pytest.approx(0.4)
        assert (
            work["segments"]["X"]["exposed"] - work["segments"]["X"]["resolved"] == 6000
        )
    assert commercial.service(dict(renewals=dict(queue=[])))["experience"] == 0.8


def test_forecast_uses_prior_errors_and_staff_limit():
    history = [
        dict(payables=dict(sales=dict(ordered_milli=v)), outlook=dict(forecast_milli=v))
        for v in [20, 30, 40, 50, 60]
    ]
    p = dict(base_milli=65)
    good = commercial.adapt(p, history, 70, 0.5)
    assert good["adjusted_milli"] == 80 and good["forecast_milli"] == 72
    assert good["seasonal_share"] == 0.5 and good["samples"] == 1
    bad = commercial.adapt(p, history, 60, 0.5)
    assert not bad["seasonal_share"] and bad["forecast_milli"] == 65


def test_pin():
    block, state, records = json.loads(opening(*([True] * 12)))
    _, old, inherited = json.loads(opening(*([True] * 11)))
    assert records == inherited
    with pytest.raises(competition.DecisionError, match="Commercial"):
        competition.section_from_state(block, old, records)
    with pytest.raises(competition.DecisionError, match="joint planning"):
        operations.configure({}, None, commercial=True)


def test_commercial_trial(monkeypatch):
    from scripts.w22_review import STACKS

    monkeypatch.setitem(STACKS, "review", ())
    s = competition.section_from_state(*json.loads(opening(*([True] * 12))))
    released = priced = False
    for t in range(1, 11):
        plans = {str(i + 1): commands(i % 4, i % 4, "prepared", t) for i in range(6)}
        if t == 6:
            saved = json.loads(
                json.dumps(
                    [
                        competition.section_to_state(s),
                        {f.key: f.records for f in s.teams},
                    ]
                )
            )
            restored = competition.section_from_state(s.pack, *saved)
            failed = competition.run_round(
                deepcopy(s),
                plans,
                {
                    k: dict(receipt_conditions=dict(integration="failed"))
                    for k in ("2", "4")
                },
            )
            assert not any(
                x.get("commitment", {}).get("released")
                for x in failed["2"]["segment_offers"].values()
            )
            assert not failed["4"]["processes"]["renewals"]["niche"]["availability"]
        rows = competition.run_round(s, plans)
        if t == 6:
            assert rows == competition.run_round(restored, plans)
        for f in s.teams:
            r = rows[f.key]
            assert (
                sum(x["orders_milli"] for x in r["commercial"].values())
                == r["payables"]["sales"]["ordered_milli"]
            )
            assert sum(x["sales_cents"] for x in r["commercial"].values()) == sum(
                x["net_cents"] for x in r["payables"]["sales"]["invoices"]
            )
            assert r["cumulative_score"] == pytest.approx(
                mean(x["firm_score"] for x in f.records if x["round"] > 0)
            )
            for k, v in r["commercial"].items():
                assert v["retained_milli"] <= v["offered_milli"]
                offer = r["segment_offers"][k].get("commitment", {})
                if offer.get("released"):
                    assert t >= 6 and r["strategy"] == "differentiation"
                    assert (
                        offer["released"]
                        <= f.records[-2]["operating_value"]["specialist"][
                            "development"
                        ][k]["completed"]
                    )
                    released = True
                    priced |= offer["innovation_premium"] > 0
            if "samples" in r["outlook"]:
                assert (
                    r["outlook"]["seasonal_share"]
                    <= r["operating_value"]["planning"]["rules"][
                        joint_planning.DECISIONS
                    ]["share"]
                )
    assert released and priced
    f = s.teams[3]
    panel = joint_planning.summary(
        f.records[-1], s.pack, {k: k for k in s.pack["objectives"]}
    )
    assert [v["name"] for v in panel["segments"] if v["target"]] == ["Premium ESS"]
    f.records[-1]["commercial"]["premium_ess"]["contribution_cents"] += 1
    with pytest.raises(ValueError, match="Commercial outcomes"):
        score_evidence.audit(s, f, list(enumerate(f.records, -3)))


def test_niche_allocates_only_covered_appointments():
    from app.transformation.customer_value import terms

    queue = [
        dict(
            customer=f"C-{i}",
            order=str(i),
            segment="A",
            status="On time",
            ordered=1000,
            exposed=0,
            resolved=0,
        )
        for i in range(1, 5)
    ]

    def buyers(coverage, segment="A"):
        renewals = dict(
            queue=queue,
            blocked="No CRM",
            active=0,
            rights=0,
            redesign=0,
            niche=dict(
                segment=segment,
                availability=coverage,
                margin={"C-4": 8, "C-3": 3, "C-1": -1},
            ),
        )
        deals = terms(
            {},
            renewals,
            dict(key="A", weights=dict(service=0.2)),
            2000,
            0.1,
            0.1,
            1.15,
            6,
        )
        assert sum(d["quantity_milli"] for d in deals) == 2000
        return [d["customer"] for d in deals]

    assert buyers(0) == buyers(1, "B") == buyers(0.49) == ["C-1", "C-2"]
    assert buyers(0.5) == ["C-4", "C-1"]
    assert set(buyers(1)) == {"C-3", "C-4"}
    queue[3]["status"] = "Unshipped"
    assert buyers(0.5) == ["C-3", "C-1"]
