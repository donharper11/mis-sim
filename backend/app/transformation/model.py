"""The transformation model engine (P2 S1).

Re-implements design/10-battery-case/market_model.py v2 with every constant read from pack
content (`<pack>/transformation.yaml`, written by scripts/build_transformation_content.py).
Pure and deterministic: no database, no randomness. `run_round` advances every team in a
section by one round together, because customer share and supplier capacity are shared.

The chain, per round t (design/10 section numbers):
  1. decisions: budget, capex instalments, audits/cleansing/governance/hires, buys (§7, §8.4, §10)
  2. data quality per entity (§9)
  3. effective use E per capability: Bass adoption, capacity ratio, data-quality factor (§8.1-8.6)
  4. unit KPIs: gap closure + legacy drift + AI risk (§8.2, §8.3, §9.3)
  5. customer attractiveness -> share of a growing seasonal market (§4.1)
  6. forecast, plan, material orders (§4.2)
  7. supplier allocation, supplier by supplier (§4.3, S25)
  8. production, sales, stock, P&L (§4.3, §5)

Parity with the reference is enforced by tests/test_transformation_golden.py.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CONTENT_FILE = "transformation.yaml"


class DecisionError(ValueError):
    """A decision the rules do not allow (unavailable option, over budget). Nothing is applied."""


def load_content(pack_dir: str | Path) -> dict[str, Any] | None:
    """The pack's transformation content, or None for a pack without the model."""
    path = Path(pack_dir) / CONTENT_FILE
    if not path.is_file():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    check_content(data)
    return data


def check_content(c: dict[str, Any]) -> None:
    """Cross-references a pack author can get wrong; raises ValueError naming the problem."""
    units = set(c["units"])
    caps = {cap for o in c["options"].values() for cap in o["caps"]}
    for key, o in c["options"].items():
        missing = set(o["units"]) - units
        if missing:
            raise ValueError(f"option {key} serves unknown units {sorted(missing)}")
    for key, rule in c["unlocks"].items():
        if key not in c["options"]:
            raise ValueError(f"unlock rule for unknown option {key}")
        for group in rule["requires"]:
            if set(group) - set(c["options"]):
                raise ValueError(f"unlock rule {key} names unknown options")
    kpis = c["kpis"]
    if set(kpis["order"]) != set(kpis["rules"]):
        raise ValueError("kpis.order must list every KPI rule once")
    seen: set[str] = set()
    for name in kpis["order"]:
        for ref in kpis["rules"][name]["weights"]:
            if ref.startswith("@") and ref != "@fit_avg" and ref[1:] not in seen:
                raise ValueError(f"KPI {name} links to {ref[1:]} before it is computed")
            if not ref.startswith("@") and ref not in caps:
                raise ValueError(f"KPI {name} uses capability {ref}, which no option provides")
        seen.add(name)
    for cap, entities in c["data"]["cap_entity"].items():
        if entities != ["ALL"] and set(entities) - set(c["data"]["entities"]):
            raise ValueError(f"capability {cap} depends on an unknown data entity")
    _check_display(c)


_FORMATS = {"money_millions", "percent", "number", "days", "quantity"}


def _check_display(c: dict[str, Any]) -> None:
    """The decision screens print the pack's words. Refuse a pack that would show a raw key."""
    display = c.get("display")
    if not isinstance(display, dict):
        raise ValueError("transformation content needs a display block for the decision screens")
    needs = display.get("needs")
    if not isinstance(needs, list) or not needs:
        raise ValueError("display.needs must list each catalog need")
    ids = [item.get("id") for item in needs]
    if len(ids) != len(set(ids)) or any(not isinstance(item.get("name"), str) or not item["name"].strip() for item in needs):
        raise ValueError("each catalog need needs one id and a student name")
    named = {item["id"]: item["name"] for item in needs}
    if c["scoring"]["needs"] != len(needs):
        raise ValueError("scoring.needs must equal the number of catalog needs")
    for key, option in c["options"].items():
        if option.get("need") not in named:
            raise ValueError(f"option {key} need is not in display.needs")
        name = option.get("name")
        if not isinstance(name, str) or not name.strip() or "_" in name or name == key:
            raise ValueError(f"option {key} needs a student name")
        if option["kind"] not in display.get("kinds", {}):
            raise ValueError(f"option {key} kind has no student word")
        if option["risk"] not in display.get("risks", {}):
            raise ValueError(f"option {key} risk has no student word")
    for family in ("rollout", "cutover", "hires"):
        for key, row in c[family].items():
            label = row.get("name")
            if not isinstance(label, str) or not label.strip() or "_" in label:
                raise ValueError(f"{family} {key} needs a student name")
    entities = display.get("entities") or {}
    for key in c["data"]["entities"]:
        row = entities.get(key)
        if not isinstance(row, dict) or not str(row.get("name") or "").strip() or not str(row.get("symptom") or "").strip():
            raise ValueError(f"data entity {key} needs a name and a symptom")
        if "_" in row["name"]:
            raise ValueError(f"data entity {key} name still contains a raw key")
    for key in c["scoring"]["perspectives"]:
        label = (display.get("perspectives") or {}).get(key)
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"perspective {key} needs a student name")
    measures = display.get("measures") or {}
    for key in list(c["scoring"]["kpis"]) + list(display.get("market") or []):
        row = measures.get(key)
        if not isinstance(row, dict) or not str(row.get("name") or "").strip() or row.get("format") not in _FORMATS:
            raise ValueError(f"measure {key} needs a name and a format")
        if row["format"] == "quantity" and not str(row.get("unit") or "").strip():
            raise ValueError(f"measure {key} needs a unit")
        if "_" in row["name"]:
            raise ValueError(f"measure {key} name still contains a raw key")
    for key in ("legacy", "cloud", "onprem", "hybrid"):
        if not str((display.get("platforms") or {}).get(key) or "").strip():
            raise ValueError(f"platform {key} needs a student name")
    rivals = display.get("rival_companies")
    incumbents = display.get("incumbents")
    if not isinstance(rivals, list) or len(rivals) < 10 or any(not isinstance(name, str) or not name.strip() for name in rivals) or len(set(rivals)) != len(rivals):
        raise ValueError("display.rival_companies must list at least ten distinct fictional company names")
    if not isinstance(incumbents, list) or len(incumbents) != 2 or any(not isinstance(name, str) or not name.strip() for name in incumbents):
        raise ValueError("display.incumbents must name the two non-player market leaders")
    if set(rivals) & set(incumbents):
        raise ValueError("a rival company cannot also be a non-player incumbent")
    if not str(display.get("industry_label") or "").strip():
        raise ValueError("display.industry_label is required")
    notes = display.get("strategy_notes")
    if not isinstance(notes, dict) or not notes:
        raise ValueError("display.strategy_notes must describe each strategy for the Strategy screen")
    for key, note in notes.items():
        if not isinstance(note, dict) or not str(note.get("summary") or "").strip():
            raise ValueError(f"display.strategy_notes.{key} needs a summary")
        focus = note.get("focus")
        if not isinstance(focus, list) or not focus:
            raise ValueError(f"display.strategy_notes.{key} needs at least one focus KPI")
        for kpi in focus:
            if kpi not in c["scoring"]["kpis"]:
                raise ValueError(f"display.strategy_notes.{key} names an unknown KPI: {kpi}")
    unit_codes = display.get("unit_codes")
    if not isinstance(unit_codes, dict) or any(key not in unit_codes for key in c["units"]):
        raise ValueError("display.unit_codes must give a short code for every unit")
    kpi_units = display.get("kpi_units")
    if not isinstance(kpi_units, dict):
        raise ValueError("display.kpi_units must map each scorecard KPI to a unit")
    for key in c["scoring"]["kpis"]:
        if kpi_units.get(key) not in c["units"]:
            raise ValueError(f"display.kpi_units needs a valid unit for {key}")
    for key, unit in kpi_units.items():
        if key not in c["scoring"]["kpis"]:
            raise ValueError(f"display.kpi_units names an unknown KPI: {key}")
        if unit not in c["units"]:
            raise ValueError(f"display.kpi_units maps {key} to an unknown unit: {unit}")
    baseline = c.get("baseline")
    if not isinstance(baseline, dict):
        raise ValueError("transformation content needs a baseline block for the starting estate")
    for field in ("headline", "platform_note"):
        if not str(baseline.get(field) or "").strip():
            raise ValueError(f"baseline.{field} is required")
    if not isinstance(baseline.get("summary"), list) or not baseline["summary"] or any(not isinstance(line, str) or not line.strip() for line in baseline["summary"]):
        raise ValueError("baseline.summary must list the starting company facts")
    assets = baseline.get("assets")
    if not isinstance(assets, list) or not assets:
        raise ValueError("baseline.assets must list the inherited estate")
    for item in assets:
        for field in ("key", "name", "category", "vendor", "used_for", "implemented", "rating"):
            if not str(item.get(field) or "").strip():
                raise ValueError(f"baseline asset {item.get('key') or '?'} needs {field}")
        if "_" in item["name"]:
            raise ValueError(f"baseline asset {item['key']} name still contains a raw key")
    for unit, row in c["units"].items():
        if int(row.get("headcount") or 0) < int(row.get("pool") or 0):
            raise ValueError(f"unit {unit} needs a headcount at least as large as its system-user pool")


@dataclass
class Team:
    """One team's model state. Mirrors market_model.new_team."""

    name: str
    golive: dict[str, int] = field(default_factory=dict)
    promised: dict[str, int] = field(default_factory=dict)
    buy: dict[str, dict] = field(default_factory=dict)
    adopt: dict[str, float] = field(default_factory=dict)
    err: dict[str, float] = field(default_factory=dict)
    governed: set[str] = field(default_factory=set)
    cleansing: set[str] = field(default_factory=set)
    audited: set[str] = field(default_factory=set)
    hires: dict[str, int] = field(default_factory=dict)
    platform: str = "legacy"
    platform_pending: tuple[str, int] | None = None
    budget_left: float = 0.0
    spend: float = 0.0
    spend_lines: dict[str, float] = field(default_factory=dict)
    pending_capex: list[list] = field(default_factory=list)
    inv: float = 0.0
    last_demand: float = 0.0
    fill: float = 1.0
    rev: float = 0.0
    gm: float = 0.0
    op: float = 0.0
    churn_prev: float = 0.0
    last_order: float = 0.0
    rows: list[tuple] = field(default_factory=list)
    kpi_hist: list[dict] = field(default_factory=list)
    E: dict[str, float] = field(default_factory=dict)


def new_team(c: dict[str, Any], name: str) -> Team:
    m = c["market"]
    opening_yield = c["kpis"]["rules"]["K11_yield"]["base"]
    return Team(name=name, err=dict(c["data"]["entities"]), last_demand=m["team_base_mwh"],
                churn_prev=m["churn_base"], last_order=m["team_base_mwh"] / opening_yield)


def _spend(team: Team, line: str, amount: float) -> None:
    team.spend += amount
    team.budget_left -= amount
    team.spend_lines[line] = team.spend_lines.get(line, 0.0) + amount


def unlock_ok(c: dict[str, Any], key: str, team: Team, t: int) -> tuple[bool, str]:
    rule = c["unlocks"].get(key)
    if rule is None:
        return True, ""
    live = lambda k: team.golive.get(k, 99) <= t  # noqa: E731
    ok = all(any(live(k) for k in group) for group in rule["requires"])
    ok = ok and all(team.err[e] <= ceiling for e, ceiling in rule["max_error"].items())
    return ok, rule["why"]


def _pool(c: dict[str, Any], units: list[str]) -> float:
    return sum(c["units"][u]["pool"] for u in units)


def delivery_lead(c: dict[str, Any], key: str, hires: dict[str, int]) -> tuple[int, int, list[str]]:
    """Catalog lead, lead after a skill slip, and the hire keys still missing (§8.4).

    The promised date uses the catalog lead. A risky option (risk H, or risk M and build)
    slips when a required skill is missing: build or hybrid needs a developer, and hybrid
    or risk H needs an integration specialist. The missing list is empty when nothing slips.
    """
    option = c["options"][key]
    risk = c["delivery_risk"]
    lead = int(option["lead"])
    risky = option["risk"] == "H" or (option["risk"] == "M" and option["kind"] == "build")
    missing: list[str] = []
    if option["kind"] != "buy" and hires.get(risk["developer_hire"], 0) < 1:
        missing.append(risk["developer_hire"])
    if (option["kind"] == "hybrid" or option["risk"] == "H") and hires.get(risk["integration_hire"], 0) < 1:
        missing.append(risk["integration_hire"])
    if not risky:
        missing = []
    extra = int(risk["slip_rounds"]) if missing else 0
    return lead, lead + extra, missing


def apply_decisions(c: dict[str, Any], team: Team, t: int, decisions: list[dict]) -> None:
    """Step 1. `decisions` are this round's: audit/cleanse/govern (entity), hire (kind, n),
    buy (option, rollout, train, licences, cutover)."""
    team.budget_left += c["budget_per_round"]
    for item in list(team.pending_capex):
        key, amount, left = item
        _spend(team, f"capex {key}", amount)
        if left - 1 == 0:
            team.pending_capex.remove(item)
        else:
            item[2] = left - 1
    data = c["data"]
    for d in decisions:
        if "audit" in d:
            team.audited.add(d["audit"]); _spend(team, "audits", data["audit_cost"])
        if "cleanse" in d:
            team.cleansing.add(d["cleanse"])
        if "govern" in d:
            team.governed.add(d["govern"])
        if "hire" in d:
            team.hires[d["hire"]] = team.hires.get(d["hire"], 0) + d.get("n", 1)
        if "buy" in d:
            key = d["buy"]; o = c["options"][key]
            ok, why = unlock_ok(c, key, team, t)
            if not ok:
                raise DecisionError(f"{team.name} R{t}: {key} not available yet: {why}")
            promised, lead, _missing = delivery_lead(c, key, team.hires)
            team.promised[key] = t + promised  # the date promised before a skill slip
            capex = o["capex"] * c["cutover"][d.get("cutover")]["capex_multiplier"] if d.get("cutover") in c["cutover"] else o["capex"]
            n = max(1, o["lead"])
            team.pending_capex.append([key, capex / n, n])
            item = team.pending_capex[-1]
            _spend(team, f"capex {key}", item[1]); item[2] -= 1
            if item[2] == 0:
                team.pending_capex.remove(item)
            team.golive[key] = t + lead
            team.buy[key] = d
            if o.get("platform"):
                team.platform_pending = (o["platform"], t + lead)
            pool = _pool(c, o["units"])
            _spend(team, "training", c["rollout"][d["rollout"]]["training_per_user"] * pool * d["train"])
    for kind, n in team.hires.items():
        _spend(team, f"staff {kind}", c["hires"][kind]["cost"] * n)
    for e in team.cleansing:
        if team.err[e] > data["cleanse_stop"]:
            _spend(team, "cleansing", data["cleanse_cost"])
    for key, g in team.golive.items():
        if g <= t:
            _spend(team, f"opex {key}", c["options"][key]["opex"] * team.buy[key]["licences"])
    if team.budget_left < -1e-9:
        raise DecisionError(f"{team.name} R{t}: over budget by ${-team.budget_left:.2f}M")
    if team.platform_pending and team.platform_pending[1] <= t:
        team.platform = team.platform_pending[0]


def update_data_quality(c: dict[str, Any], team: Team, t: int) -> None:
    """Step 2: cleansing cuts errors, ungoverned entities decay, source systems cap errors."""
    data = c["data"]
    for e in team.err:
        if e in team.cleansing:
            team.err[e] = max(data["cleanse_floor"], team.err[e] * data["cleanse_factor"])
        elif e not in team.governed:
            team.err[e] = min(data["error_ceiling"], team.err[e] + data["ungoverned_drift"] * (t > 1))
    for writer in data["source_writers"]:
        live = [k for k in writer["options"] if team.golive.get(k, 99) <= t]
        if live and team.adopt.get(live[0], 0) > writer["min_adoption"]:
            team.err[writer["entity"]] = min(team.err[writer["entity"]], writer["cap"])


def dq_factor(c: dict[str, Any], team: Team, cap: str) -> float:
    dep = c["data"]["cap_entity"].get(cap)
    if dep is None:
        return 1.0
    errs = list(team.err.values()) if dep == ["ALL"] else [team.err[e] for e in dep]
    return max(c["data"]["dq_floor"], 1 - c["data"]["dq_slope"] * sum(errs) / len(errs))


def unit_fit(c: dict[str, Any], team: Team, key: str, unit: str) -> float:
    """§8.1: the unit's 4P-weighted fit of a bought option."""
    o, d = c["options"][key], team.buy[key]
    w = c["units"][unit]["w4p"]
    product = o["fit"] if o["fit"] is not None else c["no_fit_product"]
    price = c["cutover"][d["cutover"]]["price_score"]
    place = c["place"].get(unit, c["place"]["_default"])[team.platform]
    promo = c["rollout"][d["rollout"]]["promotion"]
    return w[0] * product + w[1] * price + w[2] * place + w[3] * promo


def effective_use(c: dict[str, Any], team: Team, t: int) -> tuple[dict[str, float], float]:
    """Step 3: E per capability (max over options providing it), and average unit fit."""
    use = c["use"]
    E: dict[str, float] = {}
    fits: list[float] = []
    support_hours = use["support_hours_base"] + sum(per * team.hires.get(kind, 0) for kind, per in use["support_hours_per_hire"].items())
    support_need = 0.0
    live = [k for k, g in team.golive.items() if g <= t]
    for key in live:
        d = team.buy[key]
        units = c["options"][key]["units"]
        pool = _pool(c, units)
        fit = sum(unit_fit(c, team, key, u) * c["units"][u]["pool"] for u in units) / pool
        fits.append(fit)
        r = c["rollout"][d["rollout"]]
        if key not in team.adopt:
            team.adopt[key] = use["initial_adoption"] * d["train"] * fit
        else:
            A = team.adopt[key]
            team.adopt[key] = A + fit * (r["bass_p"] + r["bass_q"] * A) * (1 - A)
        rounds_live = t - team.golive[key]
        support_need += pool * team.adopt[key] * (use["support_need_new"] if rounds_live < use["settle_rounds"] else use["support_need_settled"])
    support_ratio = min(1.0, support_hours / support_need) if support_need else 1.0
    throughput = use["legacy_throughput"] if team.platform == use["legacy_platform"] else 1.0
    for key in live:
        d = team.buy[key]
        A = team.adopt[key]
        trained = d["train"] + (1 - d["train"]) * use["on_the_job"] * c["rollout"][d["rollout"]]["promotion"]
        cap_ratio = min(1.0, d["licences"] / max(A, 1e-9), trained / max(A, 1e-9), support_ratio, throughput)
        for cap, level in c["options"][key]["caps"].items():
            e = level * A * cap_ratio * dq_factor(c, team, cap)
            E[cap] = min(1.0, max(E.get(cap, 0.0), e) if cap not in use["additive_caps"] else E.get(cap, 0.0) + e)
    fit_avg = sum(fits) / len(fits) if fits else use["fit_default"]
    return E, fit_avg


def kpis(c: dict[str, Any], team: Team, t: int, E: dict[str, float], fit_avg: float) -> dict[str, float]:
    """Step 4: each KPI closes its gap from base to best by the weighted use of its capabilities."""
    K = c["kpis"]
    k: dict[str, float] = {}
    closed: dict[str, float] = {}
    for name in K["order"]:
        rule = K["rules"][name]
        base, best = rule["base"], rule["best"]
        drift = K["drift"].get(name)
        if drift and E.get(drift["stopped_by"], 0.0) < K["drift_stop_level"]:
            base += drift["per_round"] * (t - 1)
        frac = 0.0
        for ref, wt in rule["weights"].items():
            if ref == "@fit_avg":
                frac += wt * max(0.0, (fit_avg - K["fit_link"]["floor"]) / K["fit_link"]["span"])
            elif ref.startswith("@"):
                frac += wt * closed[ref[1:]]
            else:
                frac += wt * E.get(ref, 0.0)
        frac = min(1.0, frac)
        closed[name] = frac
        k[name] = base + (best - base) * frac
    for risk in K["ai_risk"]:
        if E.get(risk["cap"], 0) > 0 and team.err[risk["entity"]] > risk["threshold"]:
            k[risk["kpi"]] -= risk["factor"] * team.err[risk["entity"]] * team.adopt.get(risk["adoption_option"], 0)
    nps = K["nps"]
    k["NPS"] = round(nps["scale"] * k[nps["from"]] + nps["offset"])
    data = c["data"]
    k["DQ_index"] = sum(max(data["dq_floor"], 1 - data["dq_slope"] * e) for e in team.err.values()) / len(team.err)
    return k


@dataclass
class Section:
    """All teams of one section, advanced together."""

    content: dict[str, Any]
    teams: list[Team]
    a0: float | None = None


def new_section(c: dict[str, Any], names: list[str]) -> Section:
    return Section(content=c, teams=[new_team(c, n) for n in names])


def run_round(section: Section, t: int, decisions: list[list[dict]], perfect_forecast: bool = False) -> list[dict]:
    """Advance every team one round. `decisions[i]` are team i's decisions for round t.
    Returns each team's KPI record for the round (also appended to team.kpi_hist)."""
    from app.transformation.why import explain_outcomes, explain_step4

    c, st = section.content, section.teams
    n = len(st)
    mk, pl = c["market"], c["plant"]
    price = mk["price0"] * (1 - mk["price_decline"]) ** (t - 1)
    mat_cost = pl["material_cost0"] * (1 - pl["material_decline"]) ** (t - 1)
    season = mk["season"][(t - 1) % len(mk["season"])]
    market = n * mk["team_base_mwh"] * (1 + mk["incumbent_slots"]) * (1 + mk["volume_growth"]) ** (t - 1) * season
    ks = []
    for s, dec in zip(st, decisions):
        apply_decisions(c, s, t, dec)
        update_data_quality(c, s, t)
        E, fit_avg = effective_use(c, s, t)
        s.E = E
        record = kpis(c, s, t, E, fit_avg)
        record["why"] = explain_step4(c, s, t, E, fit_avg)
        ks.append(record)
    at = mk["attractiveness"]
    A = []
    for s, m in zip(st, ks):
        quality = (m[at["quality_kpi"]] - at["quality_floor"]) / at["quality_span"]
        place = m[at["place_kpi"]] * s.fill
        A.append(at["quality"] * quality + at["place"] * place + at["order_ease"] * m["order_ease"] + at["service"] * m["service"])
    if section.a0 is None:
        section.a0 = A[0]
    a_inc = section.a0 * (1 + mk["incumbent_gain"]) ** (t - 1)
    denom = sum(a ** mk["share_k"] for a in A) + mk["incumbent_slots"] * n * a_inc ** mk["share_k"]
    shares = [a ** mk["share_k"] / denom for a in A]  # K5, before the churn adjustment
    demand = [market * share * (1 + mk["churn_base"] - s.churn_prev) for share, s in zip(shares, st)]
    forecast = [d if perfect_forecast else m["forecast_q"] * d + (1 - m["forecast_q"]) * s.last_demand
                for s, m, d in zip(st, ks, demand)]
    plan = [max(0.0, f - s.inv) for f, s in zip(forecast, st)]
    order = [p / m["K11_yield"] for p, m in zip(plan, ks)]
    sup = c["suppliers"]
    pay = sup["payment"]
    got = [0.0] * n
    for supplier in sup["list"]:
        cap_share, w = supplier["share"], supplier["weights"]
        base_cap = n * sup["base_per_team"] * (1 + sup["growth"]) ** (t - 1) * cap_share
        B = [w["visibility"] * m["visibility"] + w["payment"] * (m[pay["kpi"]] - pay["floor"]) / pay["span"] + w["stability"] * m["forecast_q"]
             for m in ks]
        bsum = sum(b ** sup["k"] for b in B)
        want = [o * cap_share for o in order]
        dedicated = [sup["commit"] * m["visibility"] * s.last_order * cap_share for s, m in zip(st, ks)]
        alloc = [base_cap * b ** sup["k"] / bsum + dd for b, dd in zip(B, dedicated)]
        g = [min(w_, a) for w_, a in zip(want, alloc)]
        spare = base_cap + sum(dedicated) - sum(g)
        short = [w_ - x for w_, x in zip(want, g)]
        if spare > 0 and sum(short) > 0:
            tot = sum(short)
            g = [x + min(sh, spare * sh / tot) for x, sh in zip(g, short)]
        got = [a + b for a, b in zip(got, g)]
    uc = c["unit_costs"]
    for i, s in enumerate(st):
        m = ks[i]
        cap = pl["capacity0"] * (1 + mk["volume_growth"]) ** (t - 1) * m["K18_uptime"]
        made = min(got[i] * m["K11_yield"], cap)
        avail = made + s.inv
        sold = min(demand[i], avail)
        s.inv = avail - sold
        fill = sold / demand[i] if demand[i] else 1.0
        rev = sold * price
        materials = sold * mat_cost / m["K11_yield"]
        conversion = pl["conversion_fixed"] + pl["downtime_cost"] * (1 - m["K18_uptime"])
        unit_costs = uc["base"]
        for term in uc["savings"]:
            unit_costs -= term["coefficient"] * (m[term["kpi"]] - term["reference"])
        carry = s.inv * mat_cost * pl["carry_rate"]
        gm = rev - materials - conversion
        op = gm - unit_costs - carry
        m["K17_fc_acc"] = 1 - abs(forecast[i] - demand[i]) / demand[i]
        m["K3_cost_kwh"] = (materials + conversion) / sold * 1000 if sold else 0.0
        m["K9_fill"] = fill
        m["K14_supply_fill"] = got[i] / order[i] if order[i] else 1.0
        m["op_margin"] = op / rev if rev else 0.0
        m["revenue"], m["gross_margin"], m["operating_profit"] = rev, gm, op
        m["demand"], m["forecast"], m["ordered"], m["received"], m["sold"] = demand[i], forecast[i], order[i], got[i], sold
        s.rev += rev; s.gm += gm; s.op += op
        s.fill = fill
        s.churn_prev = m["K6_churn"]
        s.last_demand = demand[i]
        s.last_order = order[i]
        m["why"].update(explain_outcomes(
            revenue=rev, sold=sold, price=price, operating_profit=op,
            materials=materials, conversion=conversion, demand=demand[i], forecast=forecast[i],
            ordered=order[i], received=got[i], op_margin=m["op_margin"], k3=m["K3_cost_kwh"],
            k9=m["K9_fill"], k14=m["K14_supply_fill"], k17=m["K17_fc_acc"],
        ))
        history = [row["operating_profit"] for row in s.kpi_hist] + [op]
        opening = history[0]
        m["K4_value"] = sum(value - opening for value in history) - s.spend
        m["K5_share"] = shares[i]
        best_train: dict[str, float] = {}
        for key, decision in s.buy.items():
            share = float(decision["train"])
            for unit in c["options"][key]["units"]:
                best_train[unit] = max(best_train.get(unit, 0.0), share)
        users = sum(unit["pool"] for unit in c["units"].values())
        trained = sum(c["units"][unit]["pool"] * share for unit, share in best_train.items())
        m["K19_trained"] = trained / users
        covered = set()
        for key, promised in s.promised.items():
            if s.golive.get(key, 99) <= t and s.golive[key] == promised:
                covered.add(c["options"][key]["need"])
        m["K22_on_time"] = len(covered) / c["scoring"]["needs"]
        m["why"]["K4_value"] = {"value": m["K4_value"], "inputs": [
            {"name": "spend", "level": s.spend},
            {"name": "operating_profit_r1", "level": opening},
        ]}
        m["why"]["K5_share"] = {"value": m["K5_share"], "inputs": [
            {"name": "attractiveness", "level": A[i]},
            {"name": "share_k", "level": mk["share_k"]},
        ]}
        m["why"]["K19_trained"] = {"value": m["K19_trained"], "inputs": [
            {"name": unit, "level": share, "pool": c["units"][unit]["pool"]} for unit, share in sorted(best_train.items())
        ] or [{"name": "users", "level": users}]}
        m["why"]["K22_on_time"] = {"value": m["K22_on_time"], "inputs": [
            {"name": "needs", "level": c["scoring"]["needs"]},
            {"name": "on_time", "level": len(covered)},
        ]}
        from app.transformation.score import score_record
        scored = score_record(c, m)
        m["perspectives"] = scored["perspectives"]
        m["firm_score"] = scored["firm"]
        s.kpi_hist.append(m)
        s.rows.append((t, round(demand[i], 1), round(forecast[i], 1), round(order[i], 1),
                       round(got[i], 1), round(sold, 1), round(s.inv, 1), round(rev, 2),
                       round(m["K11_yield"], 3), round(m["K8_on_time"], 3),
                       round(m["forecast_q"], 2), round(m["K15_ap_match"], 3),
                       round(m["K17_fc_acc"], 3), round(s.budget_left, 2)))
    return ks


def script_decisions(c: dict[str, Any], script: str, t: int) -> list[dict]:
    """A pack archetype script's decisions for round t (decision dicts without 'round')."""
    return [{k: v for k, v in row.items() if k != "round"} for row in c["scripts"][script] if row["round"] == t]


def run_scripts(c: dict[str, Any], scripts: list[str], perfect_forecast: bool = False) -> Section:
    """Play whole games from the pack's archetype scripts (golden runs and rehearsals)."""
    section = new_section(c, scripts)
    for t in range(1, c["rounds"] + 1):
        run_round(section, t, [script_decisions(c, name, t) for name in scripts], perfect_forecast)
    return section


def fresh(c: dict[str, Any]) -> dict[str, Any]:
    """A deep copy, so a caller's experiments cannot change loaded content."""
    return copy.deepcopy(c)
