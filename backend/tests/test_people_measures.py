"""Quellis v8 people measures use the original v7 operational evidence."""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from app.transformation import ap_capacity, people_measures, productivity


def _observe(
    options=(), training=None, report=None, load=0, capacity=20, t=2, prior=0.7
):
    groups = {
        "technology": dict(name="Technology", users=16),
        "finance": dict(name="Finance", users=35),
        "other": dict(name="Other", users=222),
    }
    pack = dict(
        unit_groups=groups,
        baseline_targets={"server_room": ["technology"], "erp": ["finance"]},
        options={o.key: dict(name=o.key.title()) for o in options},
    )
    firm = SimpleNamespace(
        train_existing=1,
        train_existing_targets=training or {},
        ap_last_rate=prior,
        live_options=lambda t: [o for o in options if o.go_live <= t],
    )
    units = {
        k: dict(
            users=u["users"],
            change_load=load if k == "technology" else 0,
            change_capacity=capacity,
        )
        for k, u in groups.items()
    }
    if report is None:
        report = _report(t=t)
    return people_measures.observe(pack, firm, units, report, t)


def _system(
    key="cloud", train=1, licences=1, rollout="role", go_live=2, unit="technology"
):
    return SimpleNamespace(
        key=key,
        train=train,
        licences=licences,
        rollout=rollout,
        go_live=go_live,
        unit_scope={unit: 1},
    )


def _report(rows=(), t=2, retry=0, project=0, policy="standard"):
    work = ap_capacity.allocate(policy, project, retry, list(rows))
    work.update(
        completed_count=len(work["completed"]), backlog_count=len(work["remaining"])
    )
    n = sum(x["first"] for x in rows)
    p = dict(
        period=t,
        policy="strict",
        rows=list(rows),
        workforce=work,
        people={"tasks": []},
        matched=n,
        rate=n / len(rows) if rows else None,
    )
    productivity.finish(p)
    return p


def _invoice(i, minutes=15, clear=True, clean=True):
    return dict(
        ref=f"A-02-{i:03}",
        actor="AI",
        confidence=100 if clear else 70,
        billed=1000,
        received=1000,
        amount=100 if clean else 102,
        accepted=100,
        cleared=clear,
        first=clear and clean,
        minutes=minutes,
    )


def test_owned_training_reaches_only_named_users():
    opts = [_system(train=0.2)]
    before = _observe(opts)["trained"]
    after = _observe(opts, {"cloud": 1})["trained"]
    assert before["numerator"] == 3.2
    assert after["numerator"] == 16 and after["denominator"] == 273
    assert after["value"] == pytest.approx(16 / 273)
    assert _observe(training={"erp": 0.5})["trained"]["numerator"] == 17.5


@pytest.mark.parametrize(
    "options,training,expected",
    [
        ([_system(go_live=3)], {"cloud": 1}, 0),
        ([_system(rollout="none")], {}, 0),
        ([_system(rollout="none", licences=0.5)], {"cloud": 1}, 8),
        ([_system(licences=0.25, train=0.8)], {}, 3.2),
        ([_system(licences=0.25)], {"cloud": 1}, 4),
        ([_system(train=0.75), _system("onprem", train=0.5)], {"server_room": 0.5}, 12),
        ([_system(train=0.5), _system("kingdee", unit="finance", train=0.5)], {}, 25.5),
    ],
)
def test_pending_rollout_licences_and_overlapping_trainees(options, training, expected):
    m = _observe(options, training)["trained"]
    assert m["numerator"] == pytest.approx(expected)


def test_load_before_saturation_and_backlog_after_processing():
    assert _observe()["change_health"]["value"] == 1
    half = _observe(load=10)["change_health"]
    full = _observe(load=20)["change_health"]
    assert half["value"] == pytest.approx((257 + 16 * 2 / 3) / 273)
    assert full["value"] == pytest.approx((257 + 8) / 273)
    assert _observe(load=20, capacity=0)["change_health"]["value"] == pytest.approx(
        257 / 273
    )
    rows = [_invoice(i, 40) for i in range(60)]
    report = _report(rows, policy="lean")
    health = _observe(report=report)["change_health"]
    assert health["value"] == pytest.approx((238 + 35 * 0.8) / 273)
    finance = next(x for x in health["details"] if x["Unit"] == "Finance")
    assert finance["Unfinished minutes"] == 480
    assert finance["Waiting invoices"] == 12
    assert finance["Invoices per verification hour"] == 1.5
    overtime = _report(rows)
    assert overtime["workforce"]["overtime_minutes"] == 480
    assert _observe(report=overtime)["change_health"]["value"] == 1
    assert (
        _observe(report=_report(rows, policy="support"))["change_health"]["value"] == 1
    )


def test_recovery_counts_once_and_project_time_cannot_pad_completion():
    report = _report(retry=240, project=1800, policy="lean")
    assert _observe(report=report)["change_health"]["value"] == pytest.approx(
        (238 + 17.5) / 273
    )


def test_incorrect_approval_is_reversed_without_credit():
    docs = [_invoice(i, clear=i < 12, clean=i != 11) for i in range(20)]
    report = _report(docs)
    before = deepcopy(report)
    metrics = _observe(report=report)
    result = metrics["ap_match"]
    assert result["numerator"] == 11 and result["denominator"] == 20
    assert result["value"] == 0.55
    info = result["details"][0]
    assert info["AI approvals"] == 12 and info["Incorrect approvals reversed"] == 1
    assert info["AI approval error (%)"] == 8.33
    assert result["details"][1]["Invoice"] == "INV_A_02_011"
    assert result["details"][1]["Outcome"] == "Incorrect approval reversed"
    assert info["Firm points at 60% floor"] == 0
    assert info["Trial points at 50% floor"] == pytest.approx(0.3191)
    for m in metrics.values():
        assert m["value"] == pytest.approx(m["numerator"] / m["denominator"])
        assert all(
            value is None or type(value) in (str, int, float)
            for row in m["details"]
            for value in row.values()
        )
    assert report == before


def test_no_invoices_carry_prior_without_claiming_observations():
    for t, prior in [(1, 0.70), (3, 0.81)]:
        ap = _observe(t=t, prior=prior)["ap_match"]
        assert ap["value"] == prior and ap["numerator"] == ap["denominator"] == 0
        assert "No new invoices" in ap["status"]
        assert ap["details"][0]["AI approval error (%)"] is None


@pytest.mark.parametrize(
    "fault", ["duplicate", "approval", "classification", "backlog", "savings", "period"]
)
def test_invalid_controls(fault):
    report = _report([_invoice(1), _invoice(2)])
    if fault == "duplicate":
        report["rows"][0]["ref"] = report["rows"][1]["ref"]
    elif fault == "approval":
        report["rows"][0]["confidence"] = 50
    elif fault == "classification":
        report["rows"][0]["amount"] += 1
    elif fault == "backlog":
        report["workforce"]["backlog_minutes"] += 1
    elif fault == "savings":
        report["people"]["saved_minutes"] += 1
    else:
        report["period"] = 3
    with pytest.raises(ValueError):
        _observe(report=report)


def test_quellis_v8_retains_named_training_in_score_evidence():
    from scripts.review_measures import (
        PACK,
        load_runtime_pack,
        operations,
        profile,
        run_round,
        score_evidence,
        student_catalogue,
    )

    pack = operations.configure(
        student_catalogue(load_runtime_pack(PACK)), operations.MEASURED_PROFILE
    )["competition"]
    section = profile(pack, 2)
    run_round(
        section, {team.key: [dict(buy="cloud", train=0.2)] for team in section.teams}
    )
    run_round(section, {"1": [dict(existing_training="cloud")]})
    for team, covered in zip(section.teams, (16, 3.2), strict=True):
        evidence = score_evidence.audit(section, team, list(enumerate(team.records, 1)))
        training = next(x for x in evidence["rows"] if x["key"] == "trained")
        assert training["numerator"] == pytest.approx(covered)
        assert training["denominator"] == 273
        assert training["points"] == pytest.approx(5 * covered / 273)
        touched = [x for x in training["details"] if x["Estimated users trained"]]
        assert [x["Unit"] for x in touched] == ["Technology"]
