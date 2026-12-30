"""Limited rollout support, migration evidence and grade cohorts."""

from types import SimpleNamespace

import pytest

from app.services.grading import comparison_group
from app.transformation import operations as ops
from test_ap_migration import DecisionError, new_section, reload, section, step
from test_operations_pilot import PACK
from app.simulation.content import load_runtime_pack


@pytest.fixture(scope="module")
def content():
    return load_runtime_pack(PACK).transformation


def test_support_is_opt_in_and_changes_actual_adoption(content):
    with pytest.raises(DecisionError, match="requires"):
        ops.configure(content, ops.MEASURED_PROFILE, limited=True)
    instance = SimpleNamespace(
        settings={ops.SETTING: ops.CONTROL_PROFILE, ops.LIMITED_SUPPORT: True}
    )
    limited = new_section(
        ops.for_instance(content, instance)["competition"],
        [dict(key="A", name="A", strategy="cost_leadership")],
    )
    standard = section(content, ops.CONTROL_PROFILE)
    for s in (limited, standard):
        step(
            s,
            [
                dict(buy=k, rollout="role", cutover="phased", train=1.0)
                for k in ("knowledge", "kingdee", "collab")
            ],
        )
        step(s)
        step(s)
    hired = step(reload(limited), [dict(hire="support")])
    constrained = step(limited)
    baseline = step(standard)
    assert baseline["support_hours"] == 2000
    assert constrained["support_hours"] == 60
    assert hired["support_hours"] == 460
    assert hired["support_need"] == constrained["support_need"] > 60
    assert constrained["payables"]["it_support"]["coverage"] < 1
    assert hired["budget_left"] == pytest.approx(constrained["budget_left"] - 0.020)
    assert (
        constrained["units"]["finance"]["adoption"]
        < hired["units"]["finance"]["adoption"]
    )
    assert (
        hired["units"]["finance"]["adoption"]
        == baseline["units"]["finance"]["adoption"]
    )


@pytest.mark.parametrize("fault", ["kingdee", "stock_database"])
def test_probe_can_fail_despite_balanced_conversion(content, fault):
    s = section(content, ops.CONTROL_PROFILE)
    step(s, [dict(buy="kingdee")])
    step(s)
    report = step(s, [dict(ap_parallel="kingdee")], **{fault: True})["payables"]
    m = report["migration"]
    assert m["comparison_cents"] == report["credit"]["closing"]
    assert m["probe"]["issue"] == fault
    assert s.teams[0].register["owner"] == "erp"
    if fault == "kingdee":
        assert not report["delivery"]["pending"]
    s = reload(s)
    assert s.teams[0].register["migration"]["shadow"]["probe"] == m["probe"]
    assert step(s)["payables"]["migration"]["probe"]["issue"] is None
    assert m["probe"]["issue"] == fault
    assert (
        step(s, [dict(ap_transfer="kingdee")])["payables"]["credit"]["owner"]
        == "kingdee"
    )


def test_probe_runs_on_selected_host_and_connector(content):
    s = section(content, ops.CONTROL_PROFILE)
    for product in ("onprem", "cloud", "custom_erp"):
        step(s, [dict(buy=product)])
    for _ in range(3):
        step(s)
    step(s, [dict(buy="integration")])
    report = step(s, [dict(ap_parallel="custom_erp", host="onprem")], onprem=True)
    assert report["payables"]["migration"]["probe"]["issue"] == "onprem"
    probe = step(s, integration="delayed")["payables"]["migration"]["probe"]
    assert probe["route"] == "integration" and probe["issue"] == "delayed"
    assert (
        step(s, [dict(ap_route="manual")], integration="failed")["payables"][
            "migration"
        ]["probe"]["issue"]
        is None
    )


def test_grading_labels_separate_profiles_markets_modes_and_rounds():
    instance = SimpleNamespace(pack_key="sim", pack_version="1", settings={})
    assert comparison_group(instance, 3, "final", 10) is None
    groups = set()
    for profile, limited in [
        (ops.MEASURED_PROFILE, False),
        (ops.CONTROL_PROFILE, False),
        (ops.CONTROL_PROFILE, True),
    ]:
        instance.settings = {ops.SETTING: profile, ops.LIMITED_SUPPORT: limited}
        for size in (1, 3, 10):
            for mode in ("average", "final"):
                for rounds in (9, 10):
                    groups.add(comparison_group(instance, size, mode, rounds))
    assert len(groups) == 36
