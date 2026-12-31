import json
from copy import deepcopy
import pytest
from scripts.w22ef import launch_orders, opening, competition
from app.transformation import commercial, score_evidence, joint_planning


@pytest.mark.parametrize(
    "limit,room",
    [("materials", 1000), ("plant", 2000), ("dispatch", 20000), ("cash", 3000)],
)
def test_capacity_limit(limit, room):
    last = dict(
        payables=dict(
            stock=dict(recorded_milli=0, received_milli=600000, finished_milli=0),
            sales=dict(connected=True, open_milli=10000),
        ),
        outlook=dict(forecast_milli=490000),
        kpis={"yield": 1},
        ops=dict(capacity_effective=600),
    )
    if limit == "materials":
        last["payables"]["stock"]["received_milli"] = 501000
    if limit == "plant":
        last["ops"]["capacity_effective"] = 502
    review = commercial.capacity_review(
        last, dict(coverage=0), 40000, 3000 if limit == "cash" else 80000
    )
    assert review["binding"] == limit and review["allowed"] == room
    assert review["share"] == room / 40000
    last["payables"]["sales"]["open_milli"] = 200000
    assert not commercial.capacity_review(last, dict(coverage=0), 40000, 80000)["share"]


def test_release_replay(monkeypatch):
    from scripts.w22_review import STACKS

    monkeypatch.setitem(STACKS, "review", ())
    old = competition.section_from_state(*json.loads(opening(*([True] * 11))))
    with pytest.raises(competition.DecisionError, match="assurance"):
        competition.run_round(old, {"1": launch_orders("Knowledge", "capacity", 1)})
    s = competition.section_from_state(*json.loads(opening(*([True] * 12))))
    for t in range(1, 11):
        plans = {
            str(i + 1): launch_orders(stack, "capacity", t)
            for i, stack in enumerate(("Knowledge", "Knowledge+SCM+MES"))
        }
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
                {"1": dict(receipt_conditions=dict(integration="failed"))},
            )
            assert not any(
                x.get("commitment") for x in failed["1"]["segment_offers"].values()
            )
        r = competition.run_round(s, plans)
        if t == 6:
            assert r == competition.run_round(restored, plans)
        for k in plans:
            rec = r[k]
            panel = joint_planning.summary(
                rec, s.pack, {i: i for i in s.pack["objectives"]}
            )
            gate = panel["capacity"]
            assert panel["launch"] == "capacity"
            assert gate["allowed"] <= gate["requested"]
            for offer in rec["segment_offers"].values():
                assert (offer.get("commitment") or {}).get("released", 0) <= gate[
                    "share"
                ]
    f = s.teams[0]
    f.records[-1]["operating_value"]["specialist"]["capacity_review"]["allowed"] += 1
    with pytest.raises(ValueError, match="Specialist policy"):
        score_evidence.audit(s, f, list(enumerate(f.records, -3)))
