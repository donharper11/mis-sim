"""Finance workload and single-writer register lifecycle for the v4 pilot."""

from . import ap_capacity, ap_finance, periods, receipt_delivery
from . import invoice_register as ap
from .model import DecisionError

STANDBY = 150_000
ACTIONS = {"ap_parallel": "parallel", "ap_transfer": "switch"}


def validate(firm, t):
    book = firm.register
    queue = book["unverified"]
    state = book["migration"]
    staff = book["workforce"]
    if (
        staff["policy"] not in ap_capacity.settings()
        or type(staff["retry_remaining"]) is not int
        or staff["retry_remaining"] < 0
    ):
        raise ValueError("Invalid Finance staffing state")
    refs = {r["ref"] for r in book["items"]}
    period = book.get("first_period", 1)
    for r in queue:
        if (
            r["ref"] in refs
            or not r["ref"].startswith(f"{firm.key}-{periods.code(r['period'])}-")
            or not period <= r["period"] < t
            or not 0 < r["received"] <= r["ordered"]
            or type(r["accepted"]) is not int
            or r["accepted"] < 0
            or type(r["minutes"]) is not int
            or r["minutes"] <= 0
            or r["supplier"] not in {v["id"] for v in book["suppliers"]}
        ):
            raise ValueError("Invalid Finance backlog")
        refs.add(r["ref"])
        period = r["period"]
    if sum(r["accepted"] for r in queue) != round(
        -firm.ledger.balance("receipt_accrual") * ap.SCALE
    ):
        raise ValueError("Unverified receipts differ from opening accrual")
    shadow, reserve = state["shadow"], state["reserve"]
    names = [book["owner"], *state["retired"]]
    if shadow and reserve:
        raise ValueError("Only one secondary invoice system is allowed")
    if shadow or reserve:
        other = shadow or reserve
        key = other["target" if shadow else "owner"]
        names.append(key)
        if (
            not book.get("first_period", 1) <= other["period"] < t
            or (
                key != ap.LEGACY
                and key not in {o.key for o in firm.live_options(t - 1)}
            )
            or (shadow and key == ap.LEGACY)
            or other["host"] != receipt_delivery.place(firm, t - 1, key, other["host"])
        ):
            raise ValueError("Invalid secondary invoice system")
    if len(set(names)) != len(names) or not set(names) <= ap.FIELDS.keys():
        raise ValueError("Invalid AP register ownership")


def terms(firm):
    book = firm.register
    state = book["migration"]
    n = len(book["items"])
    cleaned = "vendor" in firm.cleansing
    effort = dict(
        parallel=min(1800, (120 if cleaned else 240) + 3 * n),
        switch=min(1800, 120 + 2 * n),
        rollback=min(1800, 240 + 2 * n),
        retire=90,
        cancel=30,
    )
    costs = dict(
        parallel=ap.price(firm) // 2,
        switch=ap.price(firm),
        rollback=1_000_000,
        retire=200_000,
        cancel=0,
    )
    blockers = {}
    if state["shadow"] or state["reserve"]:
        blockers["parallel"] = (
            "End the current parallel run or retire the standby register first."
        )
    if not state["shadow"]:
        blockers["switch"] = blockers["cancel"] = "Complete a parallel run first."
    if not state["reserve"]:
        blockers["rollback"] = blockers["retire"] = (
            "No previous register is on standby."
        )
    else:
        cut = state["reserve"]["period"]
        inherited = sum(
            r["period"] < cut
            for r in book["items"] + book["unverified"] + book["delivery"]["pending"]
        )
        if inherited:
            blockers["retire"] = (
                "Clear pre-switch invoices and recover outstanding receipt copies before retirement."
            )
    return dict(costs=costs, effort=effort, retention_cost=STANDBY, blockers=blockers)


def view(firm, commands):
    book = firm.register
    q = book["unverified"]
    w = dict(
        book["workforce"],
        settings=ap_capacity.settings(),
        backlog_count=len(q),
        backlog_minutes=sum(r["minutes"] for r in q),
        unverified_cents=sum(r["accepted"] for r in q),
    )
    m = dict(book["migration"], planned=None, **terms(firm))
    for cmd in commands:
        op = cmd["op"].removeprefix("model_")
        if op == "ap_staff":
            w["policy"] = cmd["choice"]
        if op in ACTIONS or op == "ap_lifecycle":
            m["planned"] = ACTIONS.get(op, cmd["choice"])
    return dict(workforce=w, migration=m)


def plan(firm, t, decisions):
    book = firm.register
    state = book["migration"]
    staff = [d["choice"] for d in decisions if d["op"] == "ap_staff"]
    if staff:
        if len(staff) != 1 or staff[0] not in ap_capacity.settings():
            raise DecisionError("Choose one Finance staffing policy.")
        book["workforce"]["policy"] = staff[0]
    changes = [d for d in decisions if d["op"] in ACTIONS or d["op"] == "ap_lifecycle"]
    if len(changes) > 1:
        raise DecisionError("Choose only one migration action per quarter.")
    shadow, reserve = state["shadow"], state["reserve"]
    if not changes and not (shadow or reserve):
        return None, None
    cmd = changes[0] if changes else {}
    action = ACTIONS.get(cmd.get("op"), cmd.get("choice"))
    if (
        cmd
        and cmd["op"] == "ap_lifecycle"
        and action not in ("rollback", "retire", "cancel")
    ):
        raise DecisionError("Unknown register action.")
    rules = terms(firm)
    if action in rules["blockers"]:
        raise DecisionError(rules["blockers"][action])
    check = None
    other = shadow or reserve or {}
    target = other.get("target", other.get("owner"))
    host = other.get("host")
    if action in ("parallel", "switch"):
        target = cmd["choice"]
        if target in state["retired"]:
            raise DecisionError("This AP register was retired.")
        check = ap.authorize(firm, t, target)
        host = receipt_delivery.place(firm, t, target, cmd.get("host"))
        if action == "parallel":
            check = None
        elif (target, host) != (shadow["target"], shadow["host"]):
            raise DecisionError("Use the same ERP and host as the parallel run.")
    if action == "rollback":
        check = ap.trial(book, target, True)
        if "blocked" in check:
            raise DecisionError(check["blocked"])
    fee = rules["costs"].get(action, 0)
    if check:
        check.update(host=host, fee=fee)
    return dict(
        action=action,
        source=book["owner"],
        source_host=book["delivery"]["host"],
        target=target,
        host=host,
        fee=fee,
        minutes=rules["effort"].get(action, 0),
        retention_cost=STANDBY
        if action in ("switch", "rollback") or (reserve and not action)
        else 0,
        compared=0,
        comparison_cents=0,
    ), check


def close(firm, report, event, plan):
    t = report["period"]
    book = firm.register
    staff = book["workforce"]
    state = book["migration"]
    work = ap_capacity.allocate(
        staff["policy"],
        plan["minutes"] if plan else 0,
        staff["retry_remaining"] + report["delivery"]["retry_minutes"],
        book["unverified"] + report["rows"],
    )
    staff["retry_remaining"] = work["retry_remaining"]
    work.update(
        policy=staff["policy"],
        completed_count=len(work["completed"]),
        backlog_count=len(work["remaining"]),
    )
    report.update(
        workforce=work,
        migration=plan,
        minutes=work["used"],
        allowance=work["regular"],
        overtime=work["overtime_cents"],
    )
    ap_finance.close(firm, report, event, work)
    if not plan:
        return
    action = plan["action"]
    if action == "parallel" or (state["shadow"] and not action):
        # Convert today's actual closing register, without duplicating any postings.
        candidate, _ = ap.transfer(book, plan["target"], True)
        plan.update(
            compared=len(candidate["items"]), comparison_cents=ap.balance(candidate)
        )
        state["shadow"] = dict(target=plan["target"], host=plan["host"], period=t)
    elif action in ("switch", "rollback"):
        state.update(
            shadow=None,
            reserve=dict(owner=plan["source"], host=plan["source_host"], period=t),
        )
    elif action == "retire":
        state["retired"].append(plan["target"])
        state["reserve"] = None
    elif action == "cancel":
        state["shadow"] = None
