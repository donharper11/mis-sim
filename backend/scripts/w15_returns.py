"""W15A. Run isolated Customer Intimacy comparisons. No saved section writes."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import isclose
from unittest.mock import patch

from app.transformation import market_evidence as market, process_rules as rules
from app.transformation.invoice_register import SCALE
from app.transformation.ledger import OPERATING_COST_LINES
from scripts.w15_processes import (
    NAMES,
    STRATEGIES,
    competition,
    decisions,
    opening,
    plan,
)

CASES = (
    "crm",
    "mes",
    "core",
    "no_followup",
    "no_repeat_effect",
    "no_service_price",
    "closed_experience",
    "crm_mes",
    "crm_link",
    "mes_link",
    *(f"delay_{t}" for t in range(5, 11)),
)


def trial(job):
    case, seat = job
    stack = case if case in ("mes", "core") else "crm"
    stack = {"crm_mes": "quality", "mes_link": "mes"}.get(case, stack)
    key = str(seat)
    s = competition.section_from_state(
        *json.loads(opening(True, True, True, True, True, True))
    )
    original_plan, original_clear = rules.plan, rules.clear
    original_evidence, original_experience = market.evidence, market.experience

    def work(firm, delivery, units, caps):
        if firm.key == key and case == "no_followup":
            units = dict(units, service=dict(units["service"], users=0))
        return original_plan(firm, delivery, units, caps)

    def clear(segment, inertia, previous, choices, firmware):
        changes = original_clear(segment, inertia, previous, choices, firmware)
        if case == "no_repeat_effect":
            cohort = firmware[key]["processes"]["renewals"]["segments"].get(segment)
            if cohort:
                # Keep case experience and churn reporting. Re-contest the original
                # share of demand as if the recovered cases had stayed unresolved.
                extra = (
                    inertia
                    * previous[key]
                    * (
                        rules.attrition(cohort["ordered"], cohort["exposed"])
                        - cohort["release"]
                    )
                )
                for i in changes:
                    changes[i] += extra * (choices[i] - int(i == key))
        return changes

    def quote(history, strategy, terms, **kwargs):
        if (
            case == "no_service_price"
            and history[-1]["firm"] == key
            and history[-1]["round"] >= 4
        ):
            strategy = dict(
                strategy, price_policy=dict(strategy["price_policy"], service_premium=0)
            )
        return original_evidence(history, strategy, terms, **kwargs)

    def experience(record, caps):
        if (
            case == "closed_experience"
            and record["firm"] == key
            and record["round"] >= 5
        ):
            return record["operating_value"]
        return original_experience(record, caps)

    rows = []
    with (
        patch.object(rules, "plan", work),
        patch.object(rules, "clear", clear),
        patch.object(market, "experience", experience),
        patch.object(market, "evidence", quote),
    ):
        for t in range(1, 11):
            plans = {f.key: plan(STRATEGIES[(int(f.key) - 1) % 4], t) for f in s.teams}
            plans[key] = decisions(stack, 2, t, "full")
            effects = (
                {key: {"receipt_conditions": {"integration": None}}}
                if case.endswith("_link") and t >= 5
                else None
            )
            if case.startswith("delay_") and t >= 5:
                issue = "delayed" if case == f"delay_{t}" else None
                effects = {key: {"receipt_conditions": {"integration": issue}}}
            r = competition.run_round(s, plans, effects)[key]
            p = r["payables"]["sales"]
            ledger = r["income_statement"]
            assert isclose(ledger["revenue"], p["revenue_cents"] / SCALE, abs_tol=1e-8)
            assert (
                p["collected_cents"] + p["closing_cents"]
                == p["opening_cents"] + p["revenue_cents"]
            )
            assert (
                p["opening_milli"] + p["ordered_milli"]
                == p["shipped_milli"] + p["cancelled_milli"] + p["open_milli"]
            )
            assert isclose(
                ledger["revenue"] - sum(ledger[k] for k in OPERATING_COST_LINES),
                ledger["operating_profit"],
                abs_tol=1e-8,
            )
            assert abs(r["trial_balance_sum"]) < 1e-6
            assert all(
                abs(b["residual"]) < 1e-8
                for b in r["bridges"]["share"]["segments"].values()
            )
            renewal = r["processes"]["renewals"]
            potential = 0
            for seg in s.pack["segments"]:
                k = seg["key"]
                c = renewal["segments"].get(k)
                if c:
                    b = r["bridges"]["share"]["segments"][k]
                    potential += (
                        competition.segment_potential(s.pack, seg, t)
                        * seg["inertia"]
                        * b["share_prev"]
                        * (rules.attrition(c["ordered"], c["exposed"]) - c["release"])
                        * (1 - b["choice"])
                    )
            q = r["economics"]
            m = r["market_evidence"]
            rows.append(
                dict(
                    case=case,
                    firm=NAMES[seat - 1],
                    period=t,
                    index=r["cumulative_score"] * 100,
                    score=r["firm_score"] * 100,
                    financial=r["perspectives"]["financial"] * 100,
                    **{
                        k: r["kpis"][k]
                        for k in (
                            "churn",
                            "nps",
                            "op_margin",
                            "fill",
                            "on_time",
                            "supplier_fill",
                            "share",
                        )
                    },
                    resolved=sum(x["resolved"] for x in renewal["queue"]) / 1000,
                    direct_repeat_units=potential if case != "no_repeat_effect" else 0,
                    **{
                        k: p[k + "_milli"] / 1000
                        for k in (
                            "opening",
                            "ordered",
                            "shipped",
                            "returned",
                            "cancelled",
                            "open",
                        )
                    },
                    collected=p["collected_cents"] / SCALE,
                    receivable=p["closing_cents"] / SCALE,
                    quoted=r["price"],
                    premium=m["premium"],
                    discount=m["discount"],
                    floor_binding=int(
                        q["floor"] * q["reference"] > q["proposed"] + 1e-10
                    ),
                    service_proof=m["service"],
                    experience=r["operating_value"]["experience"],
                    **ledger,
                )
            )
    return rows


if __name__ == "__main__":
    opening(True, True, True, True, True, True)
    with ProcessPoolExecutor(10) as pool:
        for i, rows in enumerate(pool.map(trial, product(CASES, range(1, 7)))):
            if not i:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=rows[0], lineterminator="\n"
                )
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
