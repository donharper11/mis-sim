"""W14M family policy, deployment, host neutrality and saved rules."""

import json
from copy import deepcopy

import pytest

from app.transformation import competition, operations, portfolio
from app.transformation import family_priorities as policy
from scripts.w14_diagnostics import opening, plan
from scripts.w14e_stacks import OBJECTIVE, STRATEGY, technology


def section():
    return competition.section_from_state(
        *json.loads(opening(True, True, True, True, True))
    )


def choices(i):
    return [dict(strategy=STRATEGY[i]), dict(objectives=[OBJECTIVE[i]])]


def test_complete_catalogue_and_inherited_year():
    block, state, history = json.loads(opening(True, True, True, True, True))
    _, prior, records = json.loads(opening(True, True, True, True))
    assert state.pop(operations.FAMILY_PRIORITIES) is True
    assert prior == state and history == records
    with pytest.raises(competition.DecisionError, match="Family priorities"):
        competition.section_from_state(block, state, history)
    assert set(policy.FAMILY) == set(portfolio.MODULES)
    assert set(policy.PRIMARY) == set(block["strategies"])
    for strategy in block["strategies"]:
        for host in portfolio.HOSTS:
            assert policy.role(strategy, host) == "Shared"
        assert policy.PRIMARY[strategy].isdisjoint(policy.MISMATCH.get(strategy, set()))
    for crm in ("hubspot", "salesforce"):
        assert policy.role(STRATEGY[0], crm) == "Mismatch"
        assert policy.role(STRATEGY[2], crm) == "Primary"


@pytest.mark.parametrize("security", [0, 100])
def test_same_host_same_workload_same_configuration(security):
    base = section()
    offers = []
    for i in (0, 2):
        s = deepcopy(base)
        for t in range(1, 9):
            actions = plan("host_inventory", t)
            if t == 1:
                actions = choices(i) + [x for x in actions if "buy" in x]
                actions[-1]["addons"]["security"] = security
            if t == 8:
                outage = competition.run_round(
                    deepcopy(s),
                    {"1": actions},
                    {"1": {"receipt_conditions": {"cloud": True}}},
                )["1"]
                assert "cloud" not in outage["cap_sources"].values()
            r = competition.run_round(
                s, {"1": actions}, {"1": {"receipt_conditions": {"cloud": False}}}
            )["1"]
        assert r["implementations"]["workloads"]["inventory"] == "cloud"
        meta = r["option_meta"]["cloud"]
        assert meta["priority"] == "Shared" and meta["combined_mult"] == 1
        assert "alignment" not in meta
        assert r["cap_sources"]["platform_redundancy"] == "cloud"
        assert r["kpis"]["uptime"] > outage["kpis"]["uptime"]
        offers.append(
            (
                meta["offer"],
                r["capabilities"]["platform_redundancy"],
                r["kpis"]["uptime"],
            )
        )
    assert offers[0] == offers[1]


def test_application_family_reverses_with_strategy():
    s = section()
    cases = [("crm", 0), ("crm", 2), ("mes", 0), ("mes", 2)]
    for t in range(1, 7):
        decisions = {
            str(j): (choices(i) if t == 1 else []) + technology(stack, t)
            for j, (stack, i) in enumerate(cases, 1)
        }
        results = competition.run_round(
            s,
            decisions,
            {
                key: dict(
                    receipt_conditions=dict(
                        integration=None, kingdee=False, stock_database=False
                    )
                )
                for key in decisions
            },
        )
    for j, (stack, i) in enumerate(cases, 1):
        record = results[str(j)]
        product = "salesforce" if stack == "crm" else "siemens_mes"
        primary = (stack == "crm") == (i == 2)
        meta = record["option_meta"][product]
        assert meta["priority"] == ("Primary" if primary else "Mismatch")
        assert meta["combined_mult"] == pytest.approx(1.25 if primary else 0.56)
        assert record["option_meta"]["kingdee"]["combined_mult"] == 1
        if primary:
            assert meta["alignment"]["gains"]
        else:
            assert "alignment" not in meta
            assert any(record["capabilities"].get(cap, 0) > 0 for cap in meta["offer"])
