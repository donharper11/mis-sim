"""Read-only pre-release checks. Run from backend with PYTHONPATH=.:tests python3 scripts/audit_v9.py."""

import asyncio
import json
from copy import deepcopy
from pathlib import Path
import tempfile
import pytest
import conftest  # noqa: F401  isolated backend test settings
from test_workforce_pilot import _section
from scripts.review_measures import profile
from scripts.e6_calibration import ACTIONS, OPENING_COMPANY_NAMES, PACK, STRATEGIES
from app.simulation.content import load_runtime_pack
from app.transformation import operations, payables, receipt_delivery
from app.transformation.competition import section_to_state, section_from_state
from app.transformation.company_history import project
from app.transformation.competition import new_section, run_round

issues = []


def check(name, passed, evidence):
    print("PASS" if passed else "REVIEW", name, evidence, flush=True)
    if not passed:
        issues.append(name)


def company(pack, n=2):
    return new_section(
        pack,
        [
            dict(key=str(i), name=OPENING_COMPANY_NAMES[i], strategy=STRATEGIES[i % 4])
            for i in range(n)
        ],
    )


def engine():
    content = load_runtime_pack(PACK).transformation
    legacy = new_section(
        content["competition"],
        [
            dict(key=str(i), name="Firm " + str(i), strategy="cost_leadership")
            for i in [1, 2, 3]
        ],
    )
    r = run_round(legacy, {})["1"]
    check(
        "Full catalogue Q1 vs 28b956f",
        abs(r["firm_score"] * 100 - 50.6008) < 0.00005,
        r["firm_score"] * 100,
    )
    pack = operations.configure(content, operations.CONTROL_PROFILE)["competition"]
    # Compare identical Q3 checkpoints, with only source error levels varied.
    market = profile(pack, 10)
    for _ in range(2):
        run_round(market, {})
    observations = []
    for delta in (0, -1):
        effects = {
            f.key: dict(error_deltas=dict.fromkeys(f.err, delta)) for f in market.teams
        }
        controls = run_round(deepcopy(market), {}, effects)["3"]["payables"]["controls"]
        observations.append(
            (
                controls["detected"],
                controls["exceptions"],
                controls["required_minutes"],
                3 * controls["score"],
            )
        )
    before, after = observations
    check(
        "Clean data with perfect detection preserves AP credit",
        before[0] == before[1]
        and after[0] == after[1]
        and after[2] < before[2]
        and after[3] >= before[3],
        observations,
    )
    rollout = company(pack)
    run_round(rollout, {"0": [dict(buy="knowledge", rollout="role", train=1)]})
    firm = rollout.teams[0]
    paid = -sum(
        e["cash_effect"]
        for e in firm.ledger.round_entries(1)
        if e["category"] == "training"
    )
    population = sum(
        pack["unit_groups"][u]["users"]
        for u, weight in firm.options["knowledge"].unit_scope.items()
        if weight > 0
    )
    billed = paid / pack["constants"]["training"]["rollout_cost_per_user"]["role"]
    check(
        "Training billed to named audience",
        abs(billed - population) < 0.001,
        (billed, population),
    )
    s = company(pack)
    for t in range(1, 4):
        cmds = [dict(ap_staff="lean"), *ACTIONS.get(t, [])]
        r = run_round(s, {f.key: cmds for f in s.teams})["0"]
    p = r["payables"]
    pending = {x["ref"]: x["minutes"] for x in p["workforce"]["remaining"]}
    flags = [
        x
        for x in p["rows"]
        if x["actor"] == "Finance"
        and x["reason"] == "Discrepancy"
        and x["online"]
        and pending.get(x["ref"]) == x["minutes"]
    ]
    eligible = sum(
        x["verified"] or x["actor"] != "Finance" for x in p["rows"] if x["issue"]
    )
    check(
        "Detection limited to observable work",
        p["controls"]["detected"] <= eligible,
        dict(
            detected=p["controls"]["detected"], untouched=len(flags), eligible=eligible
        ),
    )
    s = company(pack)
    run_round(s, {"0": [dict(buy="knowledge", rollout="basic", train=0.1)]})
    other = deepcopy(s)
    changed = False
    for t in range(2, 8):
        a = run_round(s, {})["0"]
        b = run_round(
            other,
            {"0": [dict(existing_training="knowledge", train=1)]} if t == 2 else {},
        )["0"]
        changed |= any(a[k] != b[k] for k in ("units", "capabilities", "payables"))
    check(
        "Retraining affects operations or adoption",
        changed,
        (a["kpis"]["trained"], b["kpis"]["trained"]),
    )
    capabilities = []
    for training in (0.1, 1):
        case = company(pack)
        run_round(case, {"0": [dict(buy="knowledge", rollout="none", train=training)]})
        for _ in range(3):
            outcome = run_round(case, {})["0"]
        capabilities.append(outcome["capabilities"]["knowledge_mgmt"])
    check(
        "Announcement-only coverage cannot simulate extra training",
        capabilities[0] == capabilities[1],
        capabilities,
    )
    supply = []
    for staffing in ("lean", "support"):
        case = company(pack, 3)
        for quarter in range(1, 5):
            moves = [dict(ap_staff=staffing), *ACTIONS.get(quarter, [])]
            result = run_round(case, {f.key: moves for f in case.teams})
        supply.append(
            [
                (
                    f.records[2]["payables"]["credit"]["late_cents"],
                    result[f.key]["supplier_evidence"]["payment"],
                )
                for f in case.teams
            ]
        )
    pairs = [(a, b) for a, b in zip(*supply, strict=True) if a[0] > b[0]]
    check(
        "Worse payment history affects supplier payment standing",
        bool(pairs) and all(a[1] < b[1] for a, b in pairs),
        pairs[:1],
    )
    clean = {
        0,
        payables.compare(100, 100, 100, 10000, 10000),
        payables.compare(110, 100, 100, 10000, 10000),
    }
    check(
        "Delegation can clear additional clean invoices",
        any(
            payables.CONTROL_POLICIES["delegated"] <= c < payables.CONTROL_POLICIES["strict"]
            for c in clean
        ),
        sorted(clean),
    )


def migration():
    pack = operations.configure(
        load_runtime_pack(PACK).transformation, operations.CONTROL_PROFILE
    )["competition"]
    for path in ("managed", "custom"):
        s = new_section(
            pack,
            [
                dict(key=str(i), name=f"Firm {i}", strategy=STRATEGIES[i % 4])
                for i in range(3)
            ],
        )
        clear = {
            **dict.fromkeys(receipt_delivery.BASE_RISK, False),
            "integration": None,
        }
        host = "kingdee" if path == "managed" else "cloud"
        actions = (
            {
                1: [dict(buy="kingdee")],
                3: [dict(ap_parallel="kingdee"), dict(buy="integration")],
                4: [dict(ap_transfer="kingdee")],
                5: [dict(ap_lifecycle="rollback")],
                6: [dict(ap_lifecycle="rollback")],
                8: [dict(ap_lifecycle="retire")],
            }
            if path == "managed"
            else {
                1: [dict(buy="cloud")],
                2: [dict(buy="onprem")],
                3: [dict(buy="custom_erp")],
                7: [dict(ap_parallel="custom_erp", host="cloud")],
                8: [dict(ap_transfer="custom_erp", host="cloud")],
                9: [dict(ap_lifecycle="rollback")],
            }
        )
        outage = 4 if path == "managed" else 8
        for t in range(1, 11):
            fault = (
                {**clear, host: True}
                if t in ((3, 4) if path == "managed" else (7, 8))
                else clear
            )
            args = [
                {f.key: actions.get(t, []) for f in s.teams},
                {f.key: dict(receipt_conditions=fault) for f in s.teams},
            ]
            restored = section_from_state(
                pack,
                json.loads(json.dumps(section_to_state(s))),
                json.loads(json.dumps({f.key: f.records for f in s.teams})),
            )
            results = run_round(s, *args)
            if results != run_round(restored, *args):
                raise ValueError("Restored run diverged")
            for f in s.teams:
                project(f.records, f.key, control=True)
            delivery = results["0"]["payables"]["delivery"]
            if t == outage:
                pending = {x["ref"] for x in delivery["pending"]}
            if t == outage + 1:
                recovered = [x["ref"] for x in delivery["recovered"]]
                check(
                    path + " ERP rollback recovered all receipts once",
                    bool(pending)
                    and set(recovered) == pending
                    and len(recovered) == len(pending),
                    len(recovered),
                )
        check(path + " ERP checkpoint replay and history", True, "10 rounds, 3 firms")


async def terminal():
    with tempfile.TemporaryDirectory() as tmp, pytest.MonkeyPatch.context() as mp:
        async with _section(Path(tmp), mp, control=True) as (
            client,
            svc,
            iid,
            headers,
            _owner,
        ):
            team = next(iter(headers))
            url = f"/api/instances/{iid}/transformation"

            async def get(suffix=""):
                result = await client.get(url + suffix, headers=headers[team])
                result.raise_for_status()
                return result.json()

            view = await get()
            displayed = next(
                k["value"]
                for k in view["baseline"]["kpis"]
                if k["key"] == "K15_ap_match"
            )
            actual = view["competition"]["baseline"]["kpis"]["ap_match"]
            check(
                "Opening K15 consistent",
                displayed == f"{actual:.1%}",
                (displayed, actual),
            )
            for t in range(1, 11):
                for k in headers:
                    svc.lock(iid, k, t, 0)
                for k in headers:
                    svc.advance(iid, k, t, 0)
            comp = (await get())["competition"]
            history = await get("/company-history")
            periods = (
                comp["score_evidence"]["round_no"],
                len(comp["payables"]["periods"]),
                history["through_round"],
            )
            check(
                "Final evidence, invoice periods and history agree",
                periods == (10, 10, 10),
                periods,
            )


if __name__ == "__main__":
    engine()
    migration()
    asyncio.run(terminal())
    raise SystemExit(1 if issues else 0)
