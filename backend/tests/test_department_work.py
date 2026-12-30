"""Reconstruct department workloads, payroll, delay and temporary assignments."""

from copy import deepcopy
from pathlib import Path

import pytest
from test_ap_migration import reload, step
from test_module_implementation import plan

from app.simulation.content import load_runtime_pack
from app.transformation import (
    administration,
    department_work,
    handover,
    implementation_evidence,
    observations,
    operations,
)
from app.transformation.competition import (
    DecisionError,
    section_from_state,
    section_to_state,
)


@pytest.fixture(scope="module")
def inherited():
    pack = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    )
    c = operations.configure(
        pack.transformation,
        operations.CONTROL_PROFILE,
        enterprise=True,
        implementation=4,
    )
    state, history = handover.generate(
        c, [dict(key="A", name="Company", strategy="cost_leadership", objectives=[])]
    )
    return section_from_state(dict(c["competition"], legacy_year=True), state, history)


def test_checkpoint_and_history(inherited):
    s = reload(inherited)
    with pytest.raises(DecisionError, match="operating value"):
        section_from_state(dict(s.pack, module_implementation=3), section_to_state(s))
    records = s.teams[0].records
    tables = {t["key"]: t for t in administration.tables(records, "A")}
    rows = tables["department_work"]["rows"]
    assert len(rows) == 24 and {r["period"] for r in rows} == {-3, -2, -1, 0}
    for t in range(1, 6):
        prev = s.teams[0].records[-1]["administration"]["department_work"]
        r = step(s)
        data = r["administration"]
        queues = data["department_work"]
        for k, q in queues.items():
            assert q["opening_minutes"] == prev[k]["closing_minutes"]
            assert q["manual_minutes"] - q["saved_minutes"] == q["new_minutes"]
            assert (
                q["opening_minutes"] + q["new_minutes"]
                == q["completed_minutes"] + q["closing_minutes"]
            )
        assert (
            sum(p[4] for p in data["payroll"])
            == sum(q["overtime_cents"] for q in queues.values())
            + r["payables"]["workforce"]["overtime_cents"]
        )
        assert (
            sum(q["temporary_cents"] for q in queues.values())
            == data["overhead"]["temporary_staff"]
        )
        assert implementation_evidence.observe(r)["department_work"] == queues
        s = reload(s)
    records = s.teams[0].records
    records[-1]["administration"]["department_work"]["Sales"]["closing_minutes"] += 1
    with pytest.raises(ValueError, match="Department work"):
        administration.tables(records, "A")


def test_same_transactions_and_staff(inherited):
    r = inherited.teams[0].records[-1]
    admin = r["administration"]
    seats = [(x[0], x[1], x[2], x[9] - x[4]) for x in admin["payroll"]]
    p = deepcopy(r["payables"])
    prior = {"Sales": dict(closing_minutes=120 * 60)}

    def calc(caps):
        return department_work.calculate(1, p, caps, seats, admin["events"], prior)[0]

    base = calc({})
    assert base["Sales"]["temporary_staff"] == 2
    assert base["Sales"]["temporary_cents"] > 0
    tools = calc(dict(knowledge_mgmt=0.5, enterprise_collaboration=0.6))
    for k, row in tools.items():
        assert row["manual_minutes"] == base[k]["manual_minutes"]
        assert row["saved_minutes"] > 0
        assert row["opening_minutes"] == base[k]["opening_minutes"]
        assert row["overtime_minutes"] <= base[k]["overtime_minutes"]
    p["people"]["access"] = "offline"
    assert calc(dict(knowledge_mgmt=0.5, enterprise_collaboration=0.6)) == tools
    auto = calc(dict(ai_vision_quality=0.8))
    assert auto["Warehouse"]["saved_minutes"] > 0
    assert auto["Sales"] == base["Sales"]


def test_activation_and_reload(inherited):
    s = reload(inherited)
    step(s, [dict(buy="knowledge")])
    inactive = step(s)
    assert not sum(
        q["saved_minutes"]
        for q in inactive["administration"]["department_work"].values()
    )
    active = step(s, [plan("service", "knowledge", "activate")])
    assert (
        sum(
            q["lookup_saved_minutes"]
            for q in active["administration"]["department_work"].values()
        )
        > 0
    )
    assert step(reload(s)) == step(s)


def test_prior_backlog_delays_new_dispatch():
    from test_observations import report

    prior = dict(round=1, payables=report(t=1))
    now = report(t=2, new=1000)

    def release():
        return observations.observe([prior], now, 2)["on_time"]["details"][0][
            "Dispatched"
        ]

    from datetime import date

    first = date.fromisoformat(release())
    prior["administration"] = dict(
        department_work={k: dict(closing_minutes=480) for k in ["Sales", "Warehouse"]}
    )
    assert (date.fromisoformat(release()) - first).days == 2
