"""Host sensitivity under the current W14M rules. No score changes."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from scripts.w14e_stacks import (
    NAMES,
    OBJECTIVE,
    STRATEGIES,
    STRATEGY,
    buy,
    command,
    competition,
    opening,
    plan,
)


def actions(t, i, host, app, security):
    if t == 1:
        return [
            dict(strategy=STRATEGY[i]),
            dict(objectives=[OBJECTIVE[i]]),
            buy(host, security=security),
        ]
    if t == 2:
        return [buy(app)]
    if t == 3:
        return [buy("custom_erp", automation=100)]
    if t == 7:
        return [
            buy("integration", integration=100),
            dict(ap_parallel="custom_erp", host=host),
            command(
                "orders", "salesforce" if app == "salesforce" else "custom_erp", "test"
            ),
            command("inventory", "custom_erp", "test"),
            command("receivables", "custom_erp", "test"),
        ]
    if t == 8:
        return [
            dict(ap_transfer="custom_erp", host=host),
            command("service", "integration"),
            command(
                "orders",
                "salesforce" if app == "salesforce" else "custom_erp",
                "deploy",
            ),
            command("inventory", "custom_erp", "deploy"),
            command("receivables", "custom_erp", "deploy"),
        ] + ([command("service", app)] if app == "siemens_mes" else [])
    return []


def replay(job):
    i, host, app, security, seat = job
    s = competition.section_from_state(
        *json.loads(opening(True, True, True, True, True))
    )
    key = str(seat)
    rows = []
    for t in range(1, 11):
        plans = {f.key: plan(STRATEGIES[(int(f.key) - 1) % 4], t) for f in s.teams}
        plans[key] = actions(t, i, host, app, security)
        r = competition.run_round(s, plans)[key]
        if t >= 8:
            assert r["implementations"]["workloads"]["inventory"] == host
            assert r["option_meta"][host]["combined_mult"] == 1
            assert r["option_meta"][app]["offer"]
        rows.append(r)
    index = mean(r["firm_score"] for r in rows)
    assert abs(index - rows[-1]["cumulative_score"]) < 1e-8
    return dict(
        strategy=STRATEGY[i],
        objective=OBJECTIVE[i],
        host=host,
        application=app,
        security_pct=security,
        firm=NAMES[seat - 1],
        index=index * 100,
        net_M=sum(r["income_statement"]["net_income"] for r in rows),
        uptime=mean(r["kpis"]["uptime"] for r in rows[7:]),
        offline=sum(host in r["implementations"]["offline"] for r in rows[7:]),
        dispatch_interruptions=sum(
            bool(r["payables"]["sales"]["interruption"]) for r in rows[7:]
        ),
    )


if __name__ == "__main__":
    jobs = product(
        range(4),
        ("onprem", "cloud", "hybrid_plat"),
        ("salesforce", "siemens_mes"),
        (0, 100),
        range(1, 7),
    )
    with ProcessPoolExecutor(10) as pool:
        for i, r in enumerate(pool.map(replay, jobs)):
            if not i:
                w = csv.DictWriter(sys.stdout, fieldnames=r, lineterminator="\n")
                w.writeheader()
            w.writerow(r)
            sys.stdout.flush()
