"""Run the inherited business before decisions open. Never create course rounds."""

from starlette.concurrency import run_in_threadpool

from . import administration, company_history, operations, periods
from . import competition as engine
from .model import DecisionError
from .models import CompanyHandover

SETTING = "operating_history"


def generate(content, specs):
    block = content["competition"]
    if block.get(operations.SETTING) != operations.CONTROL_PROFILE:
        raise DecisionError("Operating history requires invoice controls v9.")
    # The opening probe simulates R1 to seed the first historical score bridge.
    # Keep it on the same terms as the four inherited quarters.
    historical = dict(block)
    shadow = historical.pop(operations.SHADOW, False)
    commercial = historical.pop(operations.COMMERCIAL, False)
    planning = historical.pop(operations.PLANNING, False)
    continuity = historical.pop(operations.CONTINUITY, False)
    commitments = historical.pop(operations.COMMITMENTS, False)
    specialists = historical.pop(operations.SPECIALISTS, False)
    customers = historical.pop(operations.CUSTOMERS, False)
    processes = historical.pop(operations.PROCESSES, False)
    priorities = historical.pop(operations.FAMILY_PRIORITIES, False)
    alignment = historical.pop(operations.STRATEGIC_ALIGNMENT, False)
    returns = historical.pop(operations.OPERATING_RETURNS, False)
    section = engine.new_section(historical, specs)
    section.pack = dict(section.pack, legacy_year=True)
    section.round_no = periods.FIRST - 1
    for firm in section.teams:
        administration.initialize(firm)
        firm.register.update(period=section.round_no, first_period=periods.FIRST)
        firm.strategy_disruption_until = firm.objective_disruption_until = (
            section.round_no
        )
    for _ in range(periods.FIRST, 1):
        engine.run_round(section, {})
    records = {}
    for firm in section.teams:
        records[firm.key] = firm.records
        company_history.project(firm.records, firm.key)
        last = firm.records[-1]
        firm.start_shares = dict(last["shares"])
        firm.baseline_snapshot = engine._opening_snapshot(last)
        firm.baseline_kpis = dict(last["kpis"])
        firm.baseline_score = engine._baseline_score(
            section.pack, firm.baseline_kpis, engine._firm_start(firm)
        )
    for actor in section.teams + section.incumbents:
        actor.share_history = {k: [v[-1]] for k, v in actor.share_history.items()}
    if shadow:
        section.pack[operations.SHADOW] = True
    if commercial:
        section.pack[operations.COMMERCIAL] = True
    if planning:
        section.pack[operations.PLANNING] = True
    if continuity:
        section.pack[operations.CONTINUITY] = True
    if commitments:
        section.pack[operations.COMMITMENTS] = True
    if specialists:
        section.pack[operations.SPECIALISTS] = True
    if customers:
        section.pack[operations.CUSTOMERS] = True
    if processes:
        section.pack[operations.PROCESSES] = True
    if priorities:
        section.pack[operations.FAMILY_PRIORITIES] = True
    if alignment:
        section.pack[operations.STRATEGIC_ALIGNMENT] = True
    if returns:
        section.pack[operations.OPERATING_RETURNS] = True
    state = engine.section_to_state(section)
    engine.section_from_state(section.pack, state, records)
    return state, records


async def create(session, instance, pack, teams, strategies):
    specs = [
        dict(
            key=str(t["team_id"]),
            name=t["name"],
            strategy=strategies[t["team_id"]],
            objectives=[],
        )
        for t in sorted(teams, key=lambda team: team["team_id"])
    ]
    content = operations.for_instance(pack.transformation, instance)
    state, records = await run_in_threadpool(generate, content, specs)
    session.add(
        CompanyHandover(
            instance_id=instance.instance_id,
            pack_digest=instance.pack_digest,
            state=state,
            records=records,
        )
    )
    await session.flush()


def bind(session, instance, content):
    configured = operations.for_instance(content, instance)
    if not instance or not (instance.settings or {}).get(SETTING):
        return configured
    row = session.get(CompanyHandover, instance.instance_id)
    if (
        row is None
        or row.pack_digest != instance.pack_digest
        or row.state["round_no"] != 0
    ):
        raise DecisionError("Missing or incompatible company handover")
    if instance.settings.get("company_administration") and any(
        "personnel" not in team["register"] for team in row.state["teams"]
    ):
        raise DecisionError("Missing personnel register")
    return dict(
        configured,
        competition=dict(configured["competition"], legacy_year=True),
        _opening_state=row.state,
        _legacy_records=row.records,
    )
