"""W19 premium connector retries only delayed windows."""

from types import SimpleNamespace

import pytest

from app.transformation import erp_routes, implementation, operations, receipt_delivery


def connection(
    *,
    tier="premium",
    level=100,
    active=True,
    live=True,
    stock="scm_suite",
    period=8,
    pending=(),
    **faults,
):
    state = implementation.initial()
    state.update(bindings={}, workloads={}, offline=[])
    state[operations.ERP_SHARING] = True
    state["books"]["orders"]["owner"] = "kingdee"
    state["books"]["inventory"]["owner"] = stock
    if active:
        state["services"]["integration"] = 4
    option = SimpleNamespace(
        key="integration", tier=tier, addons={"integration": level}
    )
    book = dict(
        owner="kingdee",
        implementations=state,
        delivery=dict(receipt_delivery.initial(), pending=list(pending)),
    )
    firm = SimpleNamespace(
        register=book, live_options=lambda t: [option] if live else []
    )
    overrides = dict.fromkeys(receipt_delivery.BASE_RISK, False)
    overrides.update(faults)
    return firm, period, None, overrides


def test_natural_delays_require_opt_in_and_failures_persist():
    assert receipt_delivery.Delivery(*connection()).issue(0) == "delayed"
    d = receipt_delivery.Delivery(*connection(), continuity=True)
    assert d.issue(0) is None and d.retries == [0]
    d = receipt_delivery.Delivery(*connection(period=6), continuity=True)
    assert d.issue(2) == "failed" and not d.retries


@pytest.mark.parametrize(
    "settings", [dict(tier="standard"), dict(tier="advanced"), dict(level=99)]
)
def test_full_premium_purchase_required(settings):
    d = receipt_delivery.Delivery(
        *connection(**settings, integration="delayed"), continuity=True
    )
    assert d.issue(0) == "delayed" and not d.retries


@pytest.mark.parametrize("settings", [dict(active=False), dict(live=False)])
def test_unavailable_service_never_retries(settings):
    d = receipt_delivery.Delivery(
        *connection(**settings, integration="delayed"), continuity=True
    )
    d.link_issue(0)
    assert d.path == "file" and not d.retries


def test_shared_window_across_dispatch_receipts_and_pending_replay():
    pending = [dict(ref="old", quantity=1, period=7, target="kingdee", reason="failed")]
    d = receipt_delivery.Delivery(
        *connection(integration="delayed", pending=pending), continuity=True
    )
    assert erp_routes.dispatch_status(d.modules, d) == (True, None)
    rows = [d.route(i, str(i), 1, False) for i in range(1, 12)]
    assert all(row["receipt_path"] == "integration" for row in rows)
    report = d.finish(rows)
    assert d.retries == [0, 1, 2]
    assert not report["pending"] and "retries" not in report
    assert report["recovered"] == [dict(pending[0], via="integration")]
    assert report["retry_minutes"] == 2


@pytest.mark.parametrize("issue", ["failed", "stock_database", "kingdee"])
def test_other_outages_remain_blocking(issue):
    faults = {"integration": "failed"} if issue == "failed" else {issue: True}
    d = receipt_delivery.Delivery(
        *connection(**{"integration": "delayed", **faults}), continuity=True
    )
    assert erp_routes.dispatch_status(d.modules, d) == (True, issue)
    assert d.issue(0) == issue and not d.retries


def test_native_routes_do_not_consume_retries():
    d = receipt_delivery.Delivery(
        *connection(stock="kingdee", integration="delayed"), continuity=True
    )
    assert d.path == "native"
    assert erp_routes.dispatch_status(d.modules, d) == (True, None)
    assert d.issue(0) is None and not d.retries
