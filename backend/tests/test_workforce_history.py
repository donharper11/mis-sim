"""Versioned Finance history keeps the distinction between receipt and recognition."""

import csv
import io
from copy import deepcopy

import pytest

from app.transformation import ap_capacity, ap_finance, company_snapshot
from app.transformation.company_history import WORKFORCE_COLUMNS, project
from test_ap_finance import inputs, firm  # noqa: F401


def _snapshot(records):
    return company_snapshot.snapshot(
        records,
        team_id="F",
        instance_id=1,
        section_id=1,
        started_at=None,
        pack_digest="fixture",
        workforce=True,
    )


@pytest.fixture
def history(firm):  # noqa: F811
    records = []
    retry = 0
    for t, new_retry in enumerate((1915, 1930, 0), 1):
        p, event, _ = inputs(firm, t, [101] if t == 1 else [])
        for r in p["rows"]:
            r.update(
                ref="F-01-001",
                actor="Finance",
                first=False,
                cleared=False,
                amount=101,
                receipt_path="direct",
                billed=r["received"],
                interruption=None,
            )
        work = ap_capacity.allocate(
            "lean", 0, retry + new_retry, firm.register["unverified"] + p["rows"]
        )
        retry = work["retry_remaining"]
        ap_finance.close(firm, p, event, work)
        p.update(
            delivery=dict(
                route="direct",
                host="cloud",
                pending=[],
                recovered=[],
                opening=0,
                retry_minutes=new_retry,
            ),
            workforce=dict(
                **work,
                policy="lean",
                completed_count=len(work["completed"]),
                backlog_count=len(work["remaining"]),
            ),
            migration=None,
            minutes=work["used"],
            overtime=0,
            unfilled=[],
            matched=0,
        )
        records.append(
            dict(
                firm="F",
                round=t,
                payables=p,
                kpis={"ap_match": 0},
                kpi_indices={"ap_match": 0},
                perspectives={"internal": 0},
                firm_score=0,
                balance_sheet={
                    a: -firm.ledger.balance(a)
                    for a in ("trade_payable", "receipt_accrual")
                },
            )
        )
    return records


def test_snapshot_ageing_prefix_and_download(history):
    before = deepcopy(history)
    assert _snapshot([])["schema_version"] == 2
    prefix = _snapshot(history[:2])
    assert prefix["controls"]["late_cents"] == 50
    assert prefix["controls"]["accrual_closing_cents"] == 101
    assert prefix["controls"]["backlog_count"] == 1
    payload, _, _ = company_snapshot.download(prefix, "invoices")
    (row,) = csv.DictReader(io.StringIO(payload.decode()))
    assert row["verified_round"] == ""
    assert row["recognized_cents"] == "0"
    assert row["staff_minutes"] == "5" and row["remaining_minutes"] == "10"
    tables = project(history, "F")
    assert all(
        tuple(row) == WORKFORCE_COLUMNS[key]
        for key, rows in tables.items()
        for row in rows
    )
    (final,) = tables["invoices"]
    assert final["verified_round"] == 3
    assert final["recognized_cents"] == 101
    assert final["staff_minutes"] == 15 and final["remaining_minutes"] == 0
    (event,) = [e for e in tables["events"] if e["event_type"] == "invoice"]
    assert (event["round_no"], event["source_round"]) == (3, 1)
    assert [r["retry_minutes"] for r in tables["round_results"]] == [1915, 1920, 10]
    assert _snapshot(history)["controls"]["late_cents"] == 101
    assert history == before and _snapshot(history[:2]) == prefix


@pytest.mark.parametrize(
    "field", ["late_cents", "accrual_closing", "recognized_refs", "open_count"]
)
def test_snapshot_rejects_inconsistent_credit(history, field):
    history[1]["payables"]["credit"][field] = 999
    with pytest.raises(ValueError):
        _snapshot(history)


def test_snapshot_rejects_inconsistent_staffing(history):
    history[1]["payables"]["workforce"]["remaining"][0]["minutes"] = 1
    with pytest.raises(ValueError):
        _snapshot(history)
