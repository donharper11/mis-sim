"""Quarter-close evidence, compatibility and deadline acceptance for v7."""

import asyncio
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.simulation.content import load_runtime_pack
from app.scheduling.service import Scheduler
from app.transformation import operations, score_evidence
from app.transformation.competition import new_section, run_round
from test_operations_pilot import buy
from test_workforce_pilot import _section


@pytest.fixture(scope="module")
def closed():
    content = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation
    s = new_section(
        operations.configure(content, operations.PEOPLE_PROFILE)["competition"],
        [dict(key="1", name="A", strategy="cost_leadership")],
    )
    run_round(
        s,
        {"1": [dict(buy="knowledge")]},
        {"1": {"kpi_deltas": {"nps": 1, "ap_match": 0.02}}},
    )
    return s


def view(s):
    team = s.teams[0]
    return score_evidence.project(s, team, list(enumerate(team.records, 1)))[
        "score_evidence"
    ]


def test_score_sources_and_carry_forward(closed):
    s = deepcopy(closed)
    r = s.teams[0].records[-1]
    rows = {x["key"]: x for x in view(s)["rows"]}
    assert len(rows) == 21
    assert sum(x["points"] for x in rows.values()) == pytest.approx(
        100 * r["firm_score"]
    )
    assert "adjustment" in rows["nps"]["status"]
    assert rows["ap_match"]["status"] == "Current quarter"
    assert rows["inventory_accuracy"]["kind"] == rows["on_time"]["kind"] == "Estimate"
    assert rows["op_margin"]["numerator"] == pytest.approx(r["operating_profit"])
    s.pack["constants"]["plant"]["capacity0"] = 0
    for _ in range(2):
        run_round(s, {})
        latest = {x["key"]: x for x in view(s)["rows"]}
        match = latest["ap_match"]
        assert match["raw"] == rows["ap_match"]["raw"]
        assert match["denominator"] == 0 and "carried" in match["status"]
    assert latest["cost_kwh"]["raw"] == 90 and latest["op_margin"]["raw"] == 0


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate",
        "wrong_team",
        "stale",
        "missing",
        "proxy",
        "adjusted",
        "grade",
        "threshold",
        "journal",
        "shipment",
        "sales",
        "weight",
    ],
)
def test_unreconciled_evidence_withheld(closed, fault):
    s = deepcopy(closed)
    r = s.teams[0].records[-1]
    if fault == "duplicate":
        r["payables"]["rows"].append(r["payables"]["rows"][0])
    elif fault == "wrong_team":
        r["firm"] = "2"
    elif fault == "stale":
        s.round_no += 1
    elif fault == "missing":
        del r["kpi_indices"]["trained"]
    elif fault == "proxy":
        r["kpi_contributions"]["ap_match"]["ai_invoice_matching"] = 0.1
    elif fault == "adjusted":
        r["kpis"]["inventory_accuracy"] += 0.01
    elif fault == "grade":
        r["firm_score"] += 0.001
    elif fault == "threshold":
        s.pack["kpis"]["op_margin"]["high"] = 0.2
    elif fault == "journal":
        r["ledger_entries"] = []
    elif fault == "shipment":
        r["payables"]["sales"]["rows"][0]["shipped_milli"] += 1
    elif fault == "sales":
        r["payables"]["sales"]["invoices"][0]["gross_cents"] += 1
    elif fault == "weight":
        s.pack["perspectives"]["internal"] += 0.01
    assert view(s) == dict(round_no=1, unavailable=True)


def test_late_save_before_scheduler_tick(tmp_path, monkeypatch):
    async def attempt():
        async with _section(tmp_path, monkeypatch, people=True) as (
            client,
            service,
            iid,
            headers,
        ):
            url = f"/api/instances/{iid}/transformation"
            auth = next(iter(headers.values()))
            plan = dict(expected_revision=0, commands=[buy("knowledge")])
            saved = await client.patch(url, headers=auth, json=plan)
            assert saved.status_code == 200
            before = service.read(iid, next(iter(headers))).sheet
            now = datetime.now(timezone.utc)
            with Session(service.engine) as session:
                Scheduler(session).set_schedule(
                    iid,
                    1,
                    now - timedelta(hours=1),
                    now - timedelta(seconds=1),
                    auto_advance=True,
                    grace_period_minutes=5,
                )
                session.commit()
            late = await client.patch(
                url, headers=auth, json=dict(expected_revision=1, commands=[])
            )
            assert late.status_code == 409, late.text
            after = await client.get(url, headers=auth)
            assert after.json()["revision"] == 1
            assert service.read(iid, next(iter(headers))).sheet == before

    asyncio.run(attempt())


def test_closed_team_weighted_round_keeps_its_basis_on_upgrade(closed):
    s = deepcopy(closed)
    team = s.teams[0]
    team.bsc = dict(financial=40, customer=15, internal=30, learning=15)
    old = team.records[-1]
    previous = {k: v / 100 for k, v in team.bsc.items()}
    old["perspective_weights"] = previous
    old["firm_score"] = sum(previous[k] * v for k, v in old["perspectives"].items())
    assert view(s)["weights"] == previous
    original = deepcopy(old)
    run_round(s, {})
    old, new = s.teams[0].records
    assert old == original
    assert view(s)["weights"] == dict.fromkeys(previous, 0.25)
    assert new["company_scorecard"]["weights"] == previous
    assert new["bridges"]["score"]["check"] < 1e-9
    assert new["cumulative_score"] == pytest.approx(
        (old["firm_score"] + new["firm_score"]) / 2
    )
    new["company_scorecard"]["score"] += 0.1
    assert view(s)["unavailable"]
