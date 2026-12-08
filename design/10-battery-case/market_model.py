"""P1 paper calibration model for the battery-maker case (design/10).

NOT engine code. A deterministic, dependency-free check that the market chain in
design/10-battery-case.md (customer pool -> adoption share -> demand -> forecast-driven
plan -> supplier allocation -> production -> sales) can hit the user's calibration
targets with 6 to 10 teams:

  * start at about $15M revenue per team per round (S28)
  * cumulative 10-round revenue: negligent ~ $100M, median ~ $150M, competent ~ $200M
  * competent > median > negligent on every headline KPI
  * the ordering holds at N = 6 and N = 10 (pools scale with N, S27)

Team play is represented by capability trajectories E_c(t) in [0, 1]: the *effective*
use of each capability (level x fit x adoption x data quality). Deriving E from decisions
is the inner chain (T1-T4) and is P2's job; this model checks the outer chain only.

Run:  python3 -I design/10-battery-case/market_model.py
"""
from __future__ import annotations

import sys

ROUNDS = 10

# ---- market and supply (section 4 of design/10) ----------------------------------
PRICE0 = 0.100           # $M per MWh  (= $100 per kWh)
PRICE_DECLINE = 0.015    # per round
VOLUME_GROWTH = 0.025    # per round, whole market
TEAM_BASE_MWH = 150.0    # each team's equal-share demand in round 1
INCUMBENT_SLOTS = 2.0    # incumbents weigh as 2 slots per team -> teams hold 1/3 at start
INCUMBENT_GAIN = 0.015   # incumbents' attractiveness improves per round
SHARE_K = 2.0            # attractiveness sensitivity (Markstrat-style exponent)
SUPPLY_PER_TEAM = 182.0  # MWh of material per team slot in round 1 (S25)
SUPPLY_K = 2.0
PLANT_CAP0 = 260.0       # MWh good output per round at full uptime
MATERIAL_COST = 0.050    # $M per MWh of material input
CONVERSION_FIXED = 2.4  # $M per round: plant labour, energy, depreciation (section 5 P&L)
CARRY_RATE = 0.03        # inventory carrying cost per round, of value at cost

# ---- KPI gap-closure rules (T4): base, best, {capability: weight} -----------------
KPI_RULES = {
    "yield":         (0.88, 0.96, {"production_execution": .40, "quality_spc": .35, "ai_vision_quality": .25}),
    "on_time":       (0.82, 0.98, {"mrp_planning": .40, "inventory_tracking": .30, "transport_management": .30}),
    "forecast_q":    (0.20, 0.90, {"demand_forecasting": .60, "sales_pipeline": .25, "reporting_olap": .15}),
    "ap_match":      (0.70, 0.97, {"ap_three_way_match": .60, "supplier_collaboration": .20, "ai_invoice_matching": .20}),
    "visibility":    (0.10, 0.95, {"supplier_collaboration": .70, "demand_forecasting": .30}),
    "service":       (0.45, 0.90, {"service_case_mgmt": .40, "customer_360": .35, "customer_portal": .25}),
    "order_ease":    (0.40, 0.90, {"customer_portal": .60, "edi_customer": .40}),
    "uptime":        (0.93, 0.995, {"it_monitoring": .50, "platform_redundancy": .50}),
}


# Legacy drift: the status quo decays each round (aging on-prem ERP, spreadsheets, manual
# workarounds). Doing nothing is not neutral. Base value falls by this much per round.
LEGACY_DRIFT = {"on_time": 0.012, "uptime": 0.004, "service": 0.012, "yield": 0.003}


def kpi(name: str, E: dict[str, float], t: int = 1) -> float:
    base, best, w = KPI_RULES[name]
    base -= LEGACY_DRIFT.get(name, 0.0) * (t - 1)
    closed = sum(wt * E.get(c, 0.0) for c, wt in w.items())
    return base + (best - base) * min(1.0, closed)


def ramp(start: int, full: int, top: float):
    """E rises linearly from round `start` to `top` at round `full`; 0 before start."""
    def f(t: int) -> float:
        if t < start:
            return 0.0
        if t >= full:
            return top
        return top * (t - start + 1) / (full - start + 1)
    return f


CAPS = ["production_execution", "quality_spc", "ai_vision_quality", "mrp_planning",
        "inventory_tracking", "transport_management", "demand_forecasting", "sales_pipeline",
        "reporting_olap", "ap_three_way_match", "supplier_collaboration", "ai_invoice_matching",
        "service_case_mgmt", "customer_360", "customer_portal", "edi_customer",
        "it_monitoring", "platform_redundancy"]

# Archetypes: (start round, round at full, ceiling) per capability family.
# AI tops out lower when data foundations are skipped (negligent) - S12.
ARCHETYPES = {
    "competent": {"core": (3, 6, 0.85), "scm": (4, 7, 0.85), "crm": (4, 7, 0.80),
                  "data": (5, 8, 0.85), "ai": (8, 10, 0.80), "it": (2, 4, 0.85)},
    "median":    {"core": (4, 7, 0.60), "scm": (5, 8, 0.55), "crm": (5, 8, 0.55),
                  "data": (6, 9, 0.50), "ai": (9, 10, 0.40), "it": (3, 5, 0.60)},
    "negligent": {"core": (5, 9, 0.30), "scm": (7, 10, 0.20), "crm": (6, 9, 0.25),
                  "data": (11, 11, 0.0), "ai": (9, 10, 0.10), "it": (6, 9, 0.30)},
}
FAMILY = {"production_execution": "core", "quality_spc": "core", "mrp_planning": "core",
          "inventory_tracking": "core", "ap_three_way_match": "core", "transport_management": "scm",
          "supplier_collaboration": "scm", "edi_customer": "scm", "demand_forecasting": "data",
          "reporting_olap": "data", "sales_pipeline": "crm", "service_case_mgmt": "crm",
          "customer_360": "crm", "customer_portal": "crm", "ai_vision_quality": "ai",
          "ai_invoice_matching": "ai", "it_monitoring": "it", "platform_redundancy": "it"}


def E_at(archetype: str, t: int) -> dict[str, float]:
    fam = ARCHETYPES[archetype]
    return {c: ramp(*fam[FAMILY[c]])(t) for c in CAPS}


def run(teams: list[str]) -> list[dict]:
    n = len(teams)
    st = [{"arch": a, "inv": 0.0, "last_demand": TEAM_BASE_MWH, "fill": 1.0,
           "rev": 0.0, "gm": 0.0, "rows": []} for a in teams]
    for t in range(1, ROUNDS + 1):
        price = PRICE0 * (1 - PRICE_DECLINE) ** (t - 1)
        market = n * TEAM_BASE_MWH * (1 + INCUMBENT_SLOTS) * (1 + VOLUME_GROWTH) ** (t - 1)
        supply = n * SUPPLY_PER_TEAM * (1 + VOLUME_GROWTH) ** (t - 1)
        k = [{name: kpi(name, E_at(s["arch"], t), t) for name in KPI_RULES} for s in st]
        # customer attractiveness: Product, Place, Price (ease), Promotion (service)
        A = []
        for s, m in zip(st, k):
            quality = (m["yield"] - 0.80) / (0.98 - 0.80)
            place = m["on_time"] * s["fill"]
            A.append(0.30 * quality + 0.30 * place + 0.15 * m["order_ease"] + 0.25 * m["service"])
        a0 = 0.30 * (0.88 - 0.80) / 0.18 + 0.30 * 0.82 + 0.15 * 0.40 + 0.25 * 0.45
        a_inc = a0 * (1 + INCUMBENT_GAIN) ** (t - 1)
        denom = sum(a ** SHARE_K for a in A) + INCUMBENT_SLOTS * n * a_inc ** SHARE_K
        demand = [market * a ** SHARE_K / denom for a in A]
        # plan = forecast blend of true demand and last round's demand (naive method)
        plan = [max(0.0, m["forecast_q"] * d + (1 - m["forecast_q"]) * s["last_demand"] - s["inv"])
                for s, m, d in zip(st, k, demand)]
        order = [p / m["yield"] for p, m in zip(plan, k)]
        # supplier allocation
        B = [0.5 * m["visibility"] + 0.25 * (m["ap_match"] - 0.6) / 0.4 + 0.25 * m["forecast_q"] for m in k]
        bsum = sum(b ** SUPPLY_K for b in B)
        alloc = [supply * b ** SUPPLY_K / bsum for b in B]
        got = [min(o, a) for o, a in zip(order, alloc)]
        spare = supply - sum(got)
        short = [o - g for o, g in zip(order, got)]
        if spare > 0 and sum(short) > 0:
            tot = sum(short)
            got = [g + min(sh, spare * sh / tot) for g, sh in zip(got, short)]
        for i, s in enumerate(st):
            m = k[i]
            cap = PLANT_CAP0 * (1 + VOLUME_GROWTH) ** (t - 1) * m["uptime"]
            made = min(got[i] * m["yield"], cap)
            avail = made + s["inv"]
            sold = min(demand[i], avail)
            s["inv"] = avail - sold
            s["fill"] = sold / demand[i] if demand[i] else 1.0
            s["last_demand"] = demand[i]
            rev = sold * price
            cogs = sold * MATERIAL_COST * (1 - PRICE_DECLINE) ** (t - 1) / m["yield"]
            carry = s["inv"] * MATERIAL_COST * CARRY_RATE
            s["rev"] += rev
            s["gm"] += rev - cogs - carry - CONVERSION_FIXED
            s["rows"].append((t, round(demand[i], 1), round(plan[i], 1), round(got[i], 1),
                              round(sold, 1), round(s["inv"], 1), round(rev, 2), round(m["yield"], 3),
                              round(m["on_time"], 3), round(m["forecast_q"], 2), round(m["ap_match"], 3)))
    return st


def main() -> int:
    ok = True
    scale = {}
    for teams in (["competent"] * 2 + ["median"] * 2 + ["negligent"] * 2,
                  ["competent"] * 3 + ["median"] * 4 + ["negligent"] * 3,
                  ["median"] * 10):
        res = run(teams)
        print(f"\n=== N={len(teams)}  mix={ {a: teams.count(a) for a in dict.fromkeys(teams)} } ===")
        by = {}
        for s in res:
            by.setdefault(s["arch"], s)
        for a, s in by.items():
            r1, r10 = s["rows"][0][6], s["rows"][-1][6]
            print(f"{a:10s} cumulative revenue ${s['rev']:6.1f}M  round1 ${r1:5.2f}M  round10 ${r10:5.2f}M"
                  f"  gross margin {100 * s['gm'] / s['rev']:4.1f}%")
        if len(by) == 3:
            scale.setdefault("c", []).append(by["competent"]["rev"])
            c, m, g = by["competent"]["rev"], by["median"]["rev"], by["negligent"]["rev"]
            ok &= c > m > g
            ok &= 175 <= c <= 225 and 130 <= m <= 170 and 85 <= g <= 125
        if len(by) == 1:
            m = by["median"]["rev"]
            print(f"all-median sanity: everyone ${m:.1f}M (market growth only, no winners)")
    lo, hi = min(scale["c"]), max(scale["c"])
    same = (hi - lo) / lo < 0.02
    print(f"\nS27 scaling check (competent at N=6 vs N=10 within 2%): {'pass' if same else 'FAIL'}")
    ok &= same
    print("\nTARGETS MET" if ok else "\nTARGETS MISSED")
    if "-v" in sys.argv:
        for a, s in {s["arch"]: s for s in run(["competent", "median", "negligent"] * 2)}.items():
            print("\n", a, "(t, demand, plan, material, sold, inv, rev, yield, on_time, fq, ap)")
            for row in s["rows"]:
                print("  ", row)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
