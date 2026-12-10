"""UX-03 / launch clean-up: no raw keys, no leaked exception text, no demo users in production."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.api import instructor, platform
from app.api.runtime_controls import _policies, _security_items, _strategy_option
from app.api.runtime_debrief import _asset_names
from app.api.runtime_review import _warning_text
from app.api.words import humanize, placement, unit_label, word
from app.seed.demo import _local_database
from app.simulation.content import load_runtime_pack

QUELLIS = Path(__file__).parents[1] / "packs" / "quellis_energy"


def test_humanize_is_sentence_case_with_acronyms():
    assert humanize("it_generalist") == "IT generalist"
    assert humanize("change_champions") == "Change champions"
    assert humanize("supplier_edi") == "Supplier EDI"
    assert humanize("saas") == "SaaS"
    assert placement("on_prem") == "On premises"


def test_pack_labels_win_over_fallbacks():
    pack = load_runtime_pack(QUELLIS)
    assert word(pack, "customer_supplier_intimacy", "strategies") == "Customer and Supplier Intimacy"
    assert unit_label(pack, "human_resources") == "Human resources"
    assert unit_label(pack, "finance") == "Firm infrastructure (finance)"


def test_controls_use_pack_wording_and_show_the_strategy_change_cost():
    pack = load_runtime_pack(QUELLIS)
    strategy = next(item for item in pack.casepack.strategies if item.key == "cost_leadership")
    option = _strategy_option(pack, strategy)
    assert option.label == pack.casepack.labels.strategies["cost_leadership"]
    assert option.cost == strategy.reopen_cost
    assert pack.casepack.labels.capabilities["order_to_cash"] in option.detail and "_" not in option.detail
    policies = {p.key: p for p in _policies(pack, {})}
    assert policies["data_collection"].label == pack.casepack.labels.policies["data_collection"]
    assert all("_" not in label for p in policies.values() for label in p.option_labels)
    assert [item.key for item in _security_items(pack)] == ["perimeter_firewall"]


def test_unexpected_errors_never_reach_the_user():
    leaked = RuntimeError('(psycopg) duplicate key: INSERT INTO "user" (password_hash) VALUES (...)')
    for helper in (platform._error, instructor._error):
        response = helper(leaked)
        assert response.status_code == 500
        assert "INSERT" not in response.detail and "password" not in response.detail


def test_demo_users_never_target_the_compose_database_without_opt_in(monkeypatch):
    monkeypatch.delenv("MIS_SIM_ALLOW_DEMO_USERS", raising=False)
    assert _local_database("postgresql+asyncpg://u:p@db:5432/mis_sim") is False
    assert _local_database("sqlite+aiosqlite:////tmp/x.db") is True
    assert _local_database("postgresql+asyncpg://u:p@localhost:5432/mis_sim") is True
    monkeypatch.setenv("MIS_SIM_ALLOW_DEMO_USERS", "1")
    assert _local_database("postgresql+asyncpg://u:p@db:5432/mis_sim") is True


def test_debrief_and_review_speak_in_sentences():
    pack = load_runtime_pack(QUELLIS)
    names = _asset_names({"assets": {"r1_hr": {"source_key": "workday_hcm"}}}, pack)
    assert names == {"r1_hr": "Workday HCM (SW-132)"}
    text = _warning_text({"code": "operating_deficit", "keys": ["3", "4"]})
    assert text.startswith("At this run-rate the operating budget goes below zero in rounds 3 and 4")


@pytest.mark.parametrize("field", ["capacity_multiplier_by_config", "opex_multiplier_by_config"])
def test_quellis_has_no_grocery_tier(field):
    pack = load_runtime_pack(QUELLIS)
    portal = next(item for item in pack.casepack.catalog if item.key == "supplier_portal")
    assert set(portal.config_tiers) == {"core", "supplier_edi"}
    assert set(getattr(pack.runtime.catalog["supplier_portal"], field)) == {"core", "supplier_edi"}


def test_seed_users_refuses_a_session_on_the_compose_database(monkeypatch):
    import asyncio
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from app.seed.demo import seed_users

    monkeypatch.delenv("MIS_SIM_ALLOW_DEMO_USERS", raising=False)
    engine = create_async_engine("postgresql+asyncpg://u:p@db:5432/mis_sim")  # never connected

    async def run():
        async with AsyncSession(engine) as session:
            with pytest.raises(RuntimeError, match="non-local"):
                await seed_users(session, cohort={})
        await engine.dispose()
    asyncio.run(run())
