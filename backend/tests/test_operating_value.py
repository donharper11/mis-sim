"""Compare deployment against continuing with the same opening company."""

from copy import deepcopy
from pathlib import Path

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import (
    company_history,
    handover,
    implementation_evidence,
    operating_value,
    score_evidence,
    operations,
)
from app.transformation.competition import (
    DecisionError,
    section_from_state,
    section_to_state,
)
from test_ap_migration import step, reload
from test_module_implementation import plan


@pytest.fixture(scope="module")
def inherited():
    pack = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    )
    c = operations.configure(
        pack.transformation,
        operations.CONTROL_PROFILE,
        enterprise=True,
        implementation=2,
    )
    state, history = handover.generate(
        c, [dict(key="A", name="Company", strategy="cost_leadership", objectives=[])]
    )
    return section_from_state(dict(c["competition"], legacy_year=True), state, history)


def test_version(inherited):
    with pytest.raises(DecisionError, match="operating value"):
        section_from_state(
            dict(inherited.pack, module_implementation=1), section_to_state(inherited)
        )


@pytest.mark.parametrize(
    "key,product",
    [
        ("orders", "salesforce"),
        ("inventory", "scm_suite"),
        ("employees", "workday"),
        ("receivables", "kingdee"),
    ],
)
def test_cutover(inherited, key, product):
    s = deepcopy(inherited)
    step(s, [dict(buy=product)])
    while s.round_no + 1 < s.teams[0].options[product].go_live:
        step(s)
    step(s, [plan(key, product, "test")])
    control = reload(s)
    for n in range(3):
        old = implementation_evidence.observe(step(control))
        r = step(s, [plan(key, product, "deploy")] if not n else [])
        new = implementation_evidence.observe(r)
        if key == "orders":
            assert new["recovered_share"] > old["recovered_share"]
            assert new["churn"] < old["churn"]
        elif key == "employees":
            assert new["recruiting_saved_cents"] > 0
            assert new["recruitment_cents"] < old["recruitment_cents"]
        elif key == "inventory":
            assert new["returned_milli"] < old["returned_milli"]
            assert new["on_time"] > old["on_time"]
        else:
            assert new["early_count"] > 0
            if not n:
                assert (
                    old["ar_overdue_cents"] - new["ar_overdue_cents"]
                    == new["early_cents"]
                )
    company_history.project(s.teams[0].records, "A")
    r["operating_value"]["routing"] += 0.1
    with pytest.raises(ValueError, match="routing"):
        company_history.project(s.teams[0].records, "A")
    with pytest.raises(ValueError, match="routing"):
        score_evidence.audit(
            s, s.teams[0], [(x["round"], x) for x in s.teams[0].records]
        )


@pytest.mark.parametrize("units,expected", [(0, 0.8), (100, 1.0)])
def test_no_recovery_without_service_failures(units, expected):
    previous = dict(
        payables=dict(
            sales=dict(
                opening_milli=0,
                ordered_milli=units,
                shipped_milli=units,
                returned_milli=0,
            )
        ),
        kpis=dict(on_time=1.0),
    )
    result = operating_value.experience(
        previous, dict(customer_360=1, customer_portal=1, service_case_mgmt=1)
    )
    assert result == dict(reliable=expected, recovered=0, experience=expected)
