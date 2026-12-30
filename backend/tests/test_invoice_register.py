"""Credit, import controls and replay at real quarter boundaries."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from app.simulation.content import load_runtime_pack
from app.transformation import invoice_register as ap, operations as ops
from app.transformation.competition import (
    new_section,
    run_round,
    section_to_state,
    section_from_state,
    DecisionError,
)
from app.transformation.competition_runtime import find_firm
from app.transformation.ledger import Ledger


@pytest.fixture(scope="module")
def content():
    return load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation


def fixture():
    book = ap.start(dict(suppliers=dict(list=[dict(key="V001", name="Vendor")])))
    row = ap.recognize(
        book,
        dict(
            ref="0001",
            supplier="V001",
            ordered=1_000_000,
            received=980_000,
            amount=2_000_000,
            accepted=1_960_000,
        ),
        1,
    )
    book["items"].append(row)
    book["period"] = 1
    return book


@pytest.mark.parametrize("migrate", [True, False])
def test_partial_payment_late_change_and_replay(migrate):
    book = fixture()
    ledger = Ledger()
    ap.post(ledger, 1, ap.balance(book), 0)
    before = deepcopy(book)
    assert "blocked" in ap.trial(book, "kingdee", False)
    check = ap.trial(book, "kingdee", True)
    assert check["balance"] == 1_960_000
    assert before == book
    assert len(ledger.entries) == 2
    assert ledger.balance("receipt_accrual") == 0
    assert ledger.balance("inventory") == pytest.approx(0.0196)
    row = book["items"][0]
    ap.allocate(row, 2, 500_000, "erp")
    with pytest.raises(ValueError, match="Duplicate"):
        ap.allocate(row, 2, 500_000, "erp")
    ap.post(ledger, 2, 0, 500_000)
    assert ap.balance(book) == 1_460_000
    if migrate:
        book, totals = ap.transfer(book, "kingdee", True)
        assert ap.transfer(book, "kingdee", True) == (book, totals)
        assert book["items"][0]["local"]["SupplierCode"] == "0001"
        assert totals["V001"]["balance"] == 1_460_000
        assert len(ledger.entries) == 3
    last = ap.allocate(book["items"][0], 3, 1_460_000, book["owner"])
    ap.post(ledger, 3, 0, last["amount"])
    assert ledger.balance("cash") == pytest.approx(-0.0196)
    assert ledger.balance("trade_payable") == pytest.approx(0)
    assert ledger.trial_balance_sum() == pytest.approx(0)
    assert ledger.balance_sheet()["balanced"]


@pytest.mark.parametrize(
    "error",
    [
        "supplier",
        "terms",
        "unit",
        "receipt",
        "duplicate",
        "amount",
        "field",
        "currency",
    ],
)
def test_trial_holds_bad_source(error):
    book = fixture()
    row = book["items"][0]
    if error == "supplier":
        book["suppliers"][1]["alias"] = book["suppliers"][0]["alias"]
    elif error == "terms":
        book["suppliers"][0]["terms"] = "unknown"
    elif error == "unit":
        row["unit"] = "pack"
    elif error == "receipt":
        del row["receipt"]
    elif error == "duplicate":
        book["items"].append(deepcopy(row))
    elif error == "amount":
        row["local"]["AmountUSD"] = "20000.00"
    elif error == "currency":
        row["currency"] = "CNY"
    else:
        del row["local"]["Vendor"]
    before = deepcopy(book)
    assert ap.trial(book, "kingdee", True)["blocked"]
    assert book == before


def specs():
    return [dict(key=k, name=k, strategy="cost_leadership") for k in ("A", "B")]


def test_reload_cutover_retry_and_isolation(content, monkeypatch):
    profile = ops.configure(content, ops.PROFILE)
    block = profile["competition"]
    s = new_section(block, specs())
    plan = {"A": [dict(buy="kingdee")], "B": [dict(buy="kingdee")]}
    reports = []
    for t in (1, 2):
        result = run_round(s, plan if t == 1 else {})
        reports.append(result["A"]["payables"])
        state = json.loads(json.dumps(section_to_state(s)))
        s = section_from_state(block, state)
        for team in s.teams:
            assert team.register["suppliers"][0]["alias"] == "V0001"
            assert all(
                r["ref"].startswith(team.key + "-") for r in team.register["items"]
            )
            assert ap.balance(team.register) == round(
                -team.ledger.balance("trade_payable") * ap.SCALE
            )
    with pytest.raises(DecisionError):
        find_firm(profile, state, "other")
    change = {"A": [dict(ap_transfer="kingdee")]}
    checkpoint = section_to_state(s)

    def fail(*args):
        raise ValueError("interrupted after switch")

    with monkeypatch.context() as m:
        m.setattr(ap, "close", fail)
        with pytest.raises(ValueError, match="interrupted"):
            run_round(s, change)
    assert checkpoint == section_to_state(s)
    result = run_round(s, change)
    again = run_round(section_from_state(block, checkpoint), change)
    assert result["A"]["payables"] == again["A"]["payables"]
    assert not result["B"]["payables"]["sources"]
    assert s.teams[1].register["owner"] == "erp"
    report = result["A"]["payables"]
    credit = report["credit"]
    move = credit["transfer"]
    assert move["balance"] == reports[-1]["credit"]["closing"]
    assert move["imported"] == move["balance"] - report["settled"] > 0
    assert all("-02-" in ref for ref in move["references"])
    assert (
        len(
            [e for e in result["A"]["ledger_entries"] if e["category"] == "ap_transfer"]
        )
        == 1
    )
    assert all(p["owner"] == "erp" for p in credit["payments"])
    assert credit["closing"] == move["imported"] + credit["recognized"]
    before = section_to_state(s)
    with pytest.raises(DecisionError):
        run_round(s, change)
    assert before == section_to_state(s)
    next_report = run_round(s, {})["A"]["payables"]
    assert (
        sum(
            p["amount"]
            for p in next_report["credit"]["payments"]
            if "-02-" in p["invoice"]
        )
        == move["imported"]
    )
    assert all(p["owner"] == "kingdee" for p in next_report["credit"]["payments"])


@pytest.mark.parametrize("version", [None, ops.OLD_PROFILE])
def test_immediate_settlement_retained(content, version):
    block = ops.configure(content, version)["competition"]
    section = new_section(block, specs())
    with pytest.raises(DecisionError):
        run_round(section, {"A": [dict(ap_transfer="kingdee")]})
    r = run_round(section, {})["A"]
    if version is None:
        assert "payables" not in r
        assert r["kpis"]["ap_match"] == pytest.approx(0.7)
    else:
        assert "credit" not in r["payables"]
        assert r["payables"]["settled"] == round(r["ops"]["production_cost"] * 1e8)
    assert "trade_payable" not in r["balance_sheet"]
    assert "register" not in section_to_state(section)["teams"][0]


def test_untagged_saved_prototype_keeps_existing_invoice_engine(content):
    # Prototype checkpoints recorded ap_version before section profiles existed.
    section = new_section(
        ops.configure(content, ops.OLD_PROFILE)["competition"], specs()
    )
    run_round(section, {})
    saved = section_to_state(section)
    del saved[ops.SETTING]
    restored = section_from_state(content["competition"], saved)
    assert run_round(restored, {})["A"]["payables"]["version"] == 1
