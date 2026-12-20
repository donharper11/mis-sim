"""Competitive causal model prototype engine.

Not wired into production. Implements the design in design/17-competitive-causal-model-spec.md:
strategy/objective coherence -> capability offers -> internal unit adoption (closed work share,
Bass, change credits, support) -> evidence -> closed customer share clearing -> deterministic
commercial/supply/operations agents -> ±flex band (no spillover) -> double-entry statements ->
common-yardstick BSC with attribution bridges.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field
from typing import Any

from .ledger import Ledger
from .loader import load_pack, options_by_key
from . import scoring

EPS = 1e-9


class DecisionError(ValueError):
    """A saved decision that the prototype rules refuse."""


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------

@dataclass
class OptionState:
    key: str
    decision: dict[str, Any]
    purchased_round: int
    go_live: int
    gross_cost: float
    pending_installment: float
    pending_rounds: int
    it_opex: float
    addon_caps: dict[str, float]
    rollout: str
    cutover: str
    train: float
    redesign: int
    rights: int
    sponsor: int
    power_users: int
    incentives: int
    addons: dict[str, float]
    service_life: int
    family_mix: dict[str, float]
    caps: dict[str, float]
    change_load: float
    unit_scope: dict[str, float]
    depreciation_per_round: float
    depreciation_accum: float = 0.0

    def live_age(self, round_no: int) -> int | None:
        if round_no < self.go_live:
            return None
        return round_no - self.go_live


@dataclass
class FirmState:
    key: str
    name: str
    is_incumbent: bool = False
    strategy: str = "cost_leadership"
    objectives: list[str] = field(default_factory=list)
    budget_left: float = 0.0
    ledger: Ledger = field(default_factory=Ledger)
    options: dict[str, OptionState] = field(default_factory=dict)
    attributes: dict[str, float] = field(default_factory=dict)
    incumbent_drift: dict[str, float] = field(default_factory=dict)
    err: dict[str, float] = field(default_factory=dict)
    governed: set[str] = field(default_factory=set)
    cleansing: set[str] = field(default_factory=set)
    audited: set[str] = field(default_factory=set)
    train_existing: float = 0.0
    support_hires: int = 0
    programs: list[dict[str, Any]] = field(default_factory=list)
    strategy_changed_after: bool = False
    objective_changed_after: bool = False
    strategy_disruption_until: int = 0
    objective_disruption_until: int = 0
    trust_extra: float = 0.0
    inventory_units: float = 0.0
    inventory_value: float = 0.0
    last_demand: float = 0.0
    start_share: float = 0.0
    start_revenue: float = 0.0
    baseline_kpis: dict[str, float] = field(default_factory=dict)
    baseline_score: dict[str, Any] = field(default_factory=dict)
    share_history: dict[str, list[float]] = field(default_factory=dict)
    unit_state: dict[str, dict[str, Any]] = field(default_factory=dict)
    records: list[dict[str, Any]] = field(default_factory=list)
    survival_warning: bool = False

    def live_options(self, round_no: int) -> list[OptionState]:
        return [opt for opt in self.options.values() if opt.go_live <= round_no]


@dataclass
class SectionState:
    pack: dict[str, Any]
    teams: list[FirmState]
    incumbents: list[FirmState]
    round_no: int = 0
    prev_utilities: dict[str, dict[str, float]] = field(default_factory=dict)
    prev_choices: dict[str, dict[str, float]] = field(default_factory=dict)
    prev_shares: dict[str, dict[str, float]] = field(default_factory=dict)
    prev_potential: dict[str, float] = field(default_factory=dict)

    def all_actors(self) -> list[FirmState]:
        return [*self.teams, *self.incumbents]


# ---------------------------------------------------------------------------
# Helpers: Bass, clearing, formulas
# ---------------------------------------------------------------------------

def bass_cumulative(t: float, p: float, q: float) -> float:
    if t <= 0:
        return 0.0
    e = math.exp(-(p + q) * t)
    return (1.0 - e) / (1.0 + (q / p) * e)


def bass_factor(t: int, p: float, q: float) -> float:
    f1 = bass_cumulative(1, p, q)
    return (bass_cumulative(t, p, q) - bass_cumulative(t - 1, p, q)) / f1 if f1 else 1.0


def segment_potential(pack: dict[str, Any], seg: dict[str, Any], round_no: int) -> float:
    """Segment demand potential: Bass-shaped cumulative market growth, not incremental adoption.

    Bass shapes how the segment's active market expands toward its long-run size; it does not
    collapse after the adoption peak (the market buys every round). Growth is normalised so
    round 1 potential equals base_units, and saturates at base_units x (1 + market_growth_max).
    """
    season = pack["constants"]["market"]["season"]
    p, q = float(seg["bass_p"]), float(seg["bass_q"])
    f1 = bass_cumulative(1, p, q)
    ft = bass_cumulative(round_no, p, q)
    progress = max(0.0, (ft - f1) / (1.0 - f1)) if f1 < 1.0 else 0.0
    growth = 1.0 + float(seg.get("market_growth_max", 0.40)) * progress
    return float(seg["base_units"]) * growth * season[(round_no - 1) % len(season)]


def segment_utility(seg: dict[str, Any], attrs: dict[str, float]) -> float:
    return sum(float(w) * (1.0 - abs(float(attrs.get(f, 0.0)) - float(seg["ideals"][f])))
               for f, w in seg["weights"].items())


def normalize_utilities(utils: dict[str, float], beta: float) -> dict[str, float]:
    powers = {}
    for key, value in utils.items():
        base = max(0.0, float(value))
        powers[key] = base ** beta if base > 0 else 0.0
    total = sum(powers.values())
    if total <= EPS:
        return {key: 1.0 / max(1, len(utils)) for key in utils}
    return {key: value / total for key, value in powers.items()}


def closed_capacity_clear(wants: dict[str, float], standings: dict[str, float],
                          capacity: float, power: float) -> dict[str, float]:
    """Allocate finite capacity across firms by standing^power, capped by want."""
    if capacity <= 0:
        return {key: 0.0 for key in wants}
    total_want = sum(wants.values())
    if total_want <= capacity + 1e-9:
        return dict(wants)
    remaining_cap = capacity
    remaining_want = {key: max(0.0, value) for key, value in wants.items()}
    alloc = {key: 0.0 for key in wants}
    for _ in range(len(wants) + 1):
        active = {key: w for key, w in remaining_want.items() if w > 1e-9}
        if not active or remaining_cap <= 1e-9:
            break
        weights = {key: max(0.0, standings.get(key, 0.05)) ** power for key in active}
        weight_sum = sum(weights.values())
        if weight_sum <= 1e-12:
            weights = {key: 1.0 for key in active}
            weight_sum = float(len(active))
        gave_any = False
        capped: list[str] = []
        # Freeze each firm's pro-rata share for this iteration before deducting anything,
        # so the allocation is order-independent and closed.
        shares = {key: remaining_cap * weights[key] / weight_sum for key in active}
        for key in active:
            amount = min(remaining_want[key], shares[key])
            alloc[key] += amount
            remaining_want[key] -= amount
            remaining_cap -= amount
            gave_any = True
            if remaining_want[key] <= 1e-12:
                capped.append(key)
        if not gave_any:
            break
        for key in capped:
            remaining_want.pop(key, None)
    return alloc


def baseline_team_attributes() -> dict[str, float]:
    return {"price_value": 0.50, "quality": 0.42, "availability": 0.40,
            "ease": 0.30, "service": 0.30, "innovation": 0.15}


def baseline_team_kpis(pack: dict[str, Any], firm: FirmState, initial_dq: float) -> dict[str, float]:
    c = pack["constants"]
    price = float(c["market"]["reference_price"])
    demand = firm.start_share * 1000.0  # overwritten below by caller-provided demand
    return {
        "revenue_growth": firm.start_revenue,
        "op_margin": 0.052,
        "cost_kwh": 74.7,
        "share": firm.start_share,
        "fill": 1.0,
        "on_time": 0.82,
        "nps": 12.0,
        "churn": 0.06,
        "yield": 0.88,
        "ap_match": 0.70,
        "close_days": 12.0,
        "forecast_accuracy": 0.35,
        "uptime": 0.93,
        "inventory_turns": 12.0,
        "supplier_fill": 1.0,
        "inventory_accuracy": 0.85,
        "trained": 0.0,
        "turnover": 0.045,
        "trust": 0.50,
        "dq_index": initial_dq,
        "change_health": 1.0,
    }


# ---------------------------------------------------------------------------
# Construction / baseline
# ---------------------------------------------------------------------------

DEFAULT_TEAM_SPECS = [
    {"key": "ampfield", "name": "Ampfield Energy", "strategy": "cost_leadership",
     "objectives": ["operational_excellence", "improved_decision_making"]},
    {"key": "northstar", "name": "Northstar Cell Works", "strategy": "differentiation",
     "objectives": ["innovation", "customer_supplier_intimacy"]},
    {"key": "cellmark", "name": "Cellmark Power", "strategy": "customer_supplier_intimacy",
     "objectives": ["customer_supplier_intimacy", "operational_excellence"]},
    {"key": "helio", "name": "Helio Storage", "strategy": "cost_leadership",
     "objectives": ["operational_excellence"]},
]


def new_section(pack: dict[str, Any] | None = None,
                team_specs: list[dict[str, Any]] | None = None) -> SectionState:
    pack = pack or load_pack()
    specs = team_specs if team_specs is not None else copy.deepcopy(DEFAULT_TEAM_SPECS)
    initial_err = {entity: float(value) for entity, value in pack["data"]["entities"].items()}
    teams: list[FirmState] = []
    for spec in specs:
        key = spec["key"]
        strategy = spec.get("strategy", "cost_leadership")
        if strategy not in pack["strategies"]:
            raise DecisionError(f"unknown strategy {strategy}")
        objectives = list(spec.get("objectives") or [])
        for objective in objectives:
            if objective not in pack["objectives"]:
                raise DecisionError(f"unknown objective {objective}")
        firm = FirmState(
            key=key, name=spec.get("name", key.title()), strategy=strategy,
            objectives=objectives, err=dict(initial_err),
            attributes=baseline_team_attributes(),
        )
        # Initial unit state: no adoption, neutral trust, starts from workaround.
        for unit_key in pack["unit_groups"]:
            firm.unit_state[unit_key] = {
                "adoption": 0.0, "trust": 0.50, "choice_available": 0.0,
            }
        teams.append(firm)
    incumbents: list[FirmState] = []
    for row in pack.get("incumbents", []):
        inc = FirmState(
            key=row["key"], name=row["name"], is_incumbent=True,
            attributes={k: float(v) for k, v in row["attributes"].items()},
            incumbent_drift={k: float(v) for k, v in row.get("drift", {}).items()},
        )
        for unit_key in pack["unit_groups"]:
            inc.unit_state[unit_key] = {"adoption": 0.0, "trust": 0.50}
        incumbents.append(inc)
    section = SectionState(pack=pack, teams=teams, incumbents=incumbents)
    _initialize_baseline(section)
    return section


def _initialize_baseline(section: SectionState) -> None:
    pack = section.pack
    actors = section.all_actors()
    total_potential = 0.0
    potential_by_seg: dict[str, float] = {}
    for seg in pack["segments"]:
        potential = segment_potential(pack, seg, 1)
        potential_by_seg[seg["key"]] = potential
        total_potential += potential
    # Baseline utilities use neutral team attributes and no strategy affinity boost, so
    # every team starts from the same baseline index; incumbents carry their offer.
    raw_utils: dict[str, dict[str, float]] = {}
    choices: dict[str, dict[str, float]] = {}
    for seg in pack["segments"]:
        u = {actor.key: segment_utility(seg, actor.attributes) for actor in actors}
        raw_utils[seg["key"]] = u
        c = normalize_utilities(u, float(seg["beta"]))
        for actor in actors:
            choices.setdefault(actor.key, {})[seg["key"]] = c[actor.key]
    section.prev_potential = dict(potential_by_seg)
    section.prev_utilities = {actor.key: {seg["key"]: raw_utils[seg["key"]][actor.key]
                                          for seg in pack["segments"]} for actor in actors}
    section.prev_choices = {actor.key: {seg["key"]: choices[actor.key][seg["key"]]
                                        for seg in pack["segments"]} for actor in actors}
    section.prev_shares = {key: dict(v) for key, v in section.prev_choices.items()}
    for actor in actors:
        actor.share_history = {seg["key"]: [section.prev_shares[actor.key][seg["key"]]]
                               for seg in pack["segments"]}
    for team in section.teams:
        start_share = sum(potential_by_seg[seg["key"]] * section.prev_shares[team.key][seg["key"]]
                          for seg in pack["segments"]) / total_potential
        baseline_demand = start_share * total_potential
        team.start_share = start_share
        team.start_revenue = baseline_demand * float(pack["constants"]["market"]["reference_price"])
        team.last_demand = baseline_demand
        initial_dq = sum(max(0.3, 1.0 - 2.0 * value) for value in team.err.values()) / len(team.err)
        team.baseline_kpis = baseline_team_kpis(pack, team, initial_dq)
        # Recompute baseline margin / cost_kwh from baseline demand so the BSC starts near 0.4.
        demand = max(1.0, baseline_demand)
        c = pack["constants"]["plant"]
        revenue = demand * float(pack["constants"]["market"]["reference_price"])
        materials = demand * float(c["base_material_cost"]) / float(c["yield_base"])
        conversion = float(c["conversion_fixed"]) + float(c["downtime_cost"]) * (1.0 - 0.93)
        op = revenue - materials - conversion - float(c["unit_run_base"])
        team.baseline_kpis["op_margin"] = op / revenue if revenue else 0.0
        team.baseline_kpis["cost_kwh"] = (materials + conversion) / demand * 1000.0
        team.baseline_score = scoring.score_record(pack, team.baseline_kpis, _firm_start(team))


def _firm_start(firm: FirmState) -> dict[str, float]:
    return {"share": firm.start_share, "revenue": firm.start_revenue}


# ---------------------------------------------------------------------------
# Decision application
# ---------------------------------------------------------------------------

def _post(firm: FirmState, round_no: int, description: str, lines: list[tuple[str, float]],
          flow: str, category: str = "other") -> None:
    firm.ledger.post(round_no, description, lines, flow, category)


def _option_by_key(pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return options_by_key(pack)


def _check_unlock(pack: dict[str, Any], firm: FirmState, option: dict[str, Any], round_no: int) -> None:
    gate = option.get("objective_gate")
    if gate and gate not in firm.objectives:
        raise DecisionError(f"{firm.name} R{round_no}: {option['name']} needs IS objective {gate}")
    opt_map = _option_by_key(pack)
    for group in option.get("requires_live") or []:
        if not any(firm.options.get(key) and firm.options[key].go_live <= round_no for key in group):
            names = ", ".join(opt_map[key]["name"] for key in group if key in opt_map)
            raise DecisionError(f"{firm.name} R{round_no}: {option['name']} needs {names} live")
    for entity, ceiling in (option.get("max_error") or {}).items():
        if firm.err.get(entity, 0.0) > float(ceiling) + 1e-12:
            raise DecisionError(
                f"{firm.name} R{round_no}: {option['name']} needs {entity} error <= {float(ceiling):.0%}"
            )


def _active_programs(firm: FirmState, round_no: int) -> dict[str, bool]:
    out: dict[str, bool] = {}
    for row in firm.programs:
        if int(row["active_from"]) <= round_no <= int(row["active_to"]):
            out[row["program"]] = True
    return out


def _apply_team_decisions(pack: dict[str, Any], firm: FirmState, round_no: int,
                          decisions: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply one team's round decisions. Returns trace information and program flags."""
    c = pack["constants"]
    opt_map = _option_by_key(pack)
    trace: dict[str, Any] = {"spent": 0.0, "buys": [], "data_actions": [], "programs": [],
                             "strategy_change_cost": 0.0, "objective_change_cost": 0.0,
                             "training_existing_cost": 0.0, "cleanse_cost": 0.0, "audit_cost": 0.0}
    spent = 0.0
    grant = float(c["finance"]["transformation_budget_per_round"])
    firm.budget_left += grant
    _post(firm, round_no, "Board transformation grant", [("cash", grant), ("contributed_capital", -grant)],
          "financing", "transformation_grant")

    # Extract actions by kind. Strategy and objectives apply first so gates and coherence
    # are active for this round's purchases.
    strategies = [d for d in decisions if d.get("op") == "strategy"]
    objectives_dec = [d for d in decisions if d.get("op") == "objectives"]
    data_decisions = [d for d in decisions if d.get("op") == "data"]
    train_decisions = [d for d in decisions if d.get("op") == "train_existing"]
    hire_decisions = [d for d in decisions if d.get("op") == "hire"]
    program_decisions = [d for d in decisions if d.get("op") == "program"]
    buy_decisions = [d for d in decisions if d.get("op") == "buy"]
    unknown = {d.get("op") for d in decisions} - {"strategy", "objectives", "data", "train_existing",
                                                  "hire", "program", "buy"}
    if unknown:
        raise DecisionError(f"{firm.name} R{round_no}: unknown decision op(s) {sorted(unknown)}")
    if len(strategies) > 1 or len(objectives_dec) > 1 or len(train_decisions) > 1:
        raise DecisionError(f"{firm.name} R{round_no}: save at most one strategy/objectives/training decision")

    rule_s = c["strategy"]
    rule_o = c["objectives"]

    for dec in strategies:
        new_strategy = dec.get("strategy")
        if new_strategy not in pack["strategies"]:
            raise DecisionError(f"{firm.name} R{round_no}: unknown strategy {new_strategy}")
        if new_strategy != firm.strategy:
            free_until = int(rule_s["free_through_round"])
            if round_no > free_until:
                if (round_no >= int(rule_s["lock_round"]) or round_no > int(rule_s["change_until_round"])
                        or firm.strategy_changed_after):
                    raise DecisionError(f"{firm.name} R{round_no}: strategy cannot be changed now")
                cost = float(rule_s["change_cost_after_free"])
                spent += cost
                trace["strategy_change_cost"] = cost
                _post(firm, round_no, "Strategy change charge", [("change_expense", cost), ("cash", -cost)],
                      "operating", "strategy_change")
                firm.strategy_changed_after = True
                firm.strategy_disruption_until = round_no + int(rule_s["disruption_rounds"]) - 1
            firm.strategy = new_strategy
            trace["strategy"] = new_strategy

    for dec in objectives_dec:
        chosen = list(dec.get("objectives") or [])
        if any(obj not in pack["objectives"] for obj in chosen):
            raise DecisionError(f"{firm.name} R{round_no}: unknown IS objective")
        if len(set(chosen)) != len(chosen) or not (int(rule_o["min_selected"]) <= len(chosen) <= int(rule_o["max_selected"])):
            raise DecisionError(f"{firm.name} R{round_no}: choose 1–3 distinct IS objectives")
        if chosen != firm.objectives:
            free_until = int(rule_o["free_through_round"])
            if round_no > free_until:
                if (round_no >= int(rule_o["lock_round"]) or round_no > int(rule_o["change_until_round"])
                        or firm.objective_changed_after):
                    raise DecisionError(f"{firm.name} R{round_no}: IS objectives cannot be changed now")
                cost = float(rule_o["change_cost"])
                spent += cost
                trace["objective_change_cost"] = cost
                _post(firm, round_no, "IS objective change charge",
                      [("change_expense", cost), ("cash", -cost)], "operating", "objective_change")
                firm.objective_changed_after = True
                firm.objective_disruption_until = round_no + int(rule_s["disruption_rounds"]) - 1
            firm.objectives = chosen
            trace["objectives"] = chosen

    # Data actions
    for dec in data_decisions:
        action = dec.get("action")
        entity = dec.get("entity")
        if entity not in pack["data"]["entities"] or action not in {"govern", "cleanse", "audit"}:
            raise DecisionError(f"{firm.name} R{round_no}: invalid data action {action}/{entity}")
        if action == "govern":
            firm.governed.add(entity)
        elif action == "cleanse":
            firm.cleansing.add(entity)
        elif action == "audit":
            if entity in firm.audited:
                raise DecisionError(f"{firm.name} R{round_no}: {entity} was already audited")
            cost = float(c["data"]["audit_cost"])
            spent += cost
            trace["audit_cost"] += cost
            _post(firm, round_no, f"Audit {entity}", [("change_expense", cost), ("cash", -cost)],
                  "operating", "audit")
            firm.audited.add(entity)
            firm.trust_extra += 0.01
        trace["data_actions"].append({"action": action, "entity": entity})

    # Cleanse charge: persists while the entity error is above the stop threshold.
    cleanse_cost = 0.0
    for entity in sorted(firm.cleansing):
        if firm.err.get(entity, 0.0) > float(c["data"]["cleanse_stop"]):
            cleanse_cost += float(c["data"]["cleanse_cost"])
    if cleanse_cost:
        spent += cleanse_cost
        trace["cleanse_cost"] = cleanse_cost
        _post(firm, round_no, "Data cleansing", [("change_expense", cleanse_cost), ("cash", -cleanse_cost)],
              "operating", "cleanse")

    # Existing-system training
    for dec in train_decisions:
        target = dec.get("target")
        if target != "email":
            raise DecisionError(f"{firm.name} R{round_no}: prototype supports existing training on email only")
        train_share = clamp(float(dec.get("train", 1.0)))
        if train_share <= 0:
            raise DecisionError(f"{firm.name} R{round_no}: training share must be positive")
        total_users = sum(float(u["users"]) for u in pack["unit_groups"].values())
        cost = float(c["training"]["existing_per_user"]) * total_users * train_share
        spent += cost
        trace["training_existing_cost"] = cost
        firm.train_existing = max(firm.train_existing, train_share)
        _post(firm, round_no, "Train existing systems",
              [("change_expense", cost), ("cash", -cost)], "operating", "training_existing")

    # Support hires (recurring cost charged in recurring step)
    for dec in hire_decisions:
        kind = dec.get("kind")
        units = int(dec.get("units", 1))
        if kind != "support" or units <= 0:
            raise DecisionError(f"{firm.name} R{round_no}: prototype supports positive support hires only")
        firm.support_hires += units

    # Programs start next round
    for dec in program_decisions:
        program = dec.get("program")
        spec = c["programs"].get(program)
        if not spec:
            raise DecisionError(f"{firm.name} R{round_no}: unknown program {program}")
        cost = float(spec["cost"])
        spent += cost
        trace["programs"].append(program)
        _post(firm, round_no, f"Program {program}", [("change_expense", cost), ("cash", -cost)],
              "operating", "program")
        active_from = round_no + 1
        active_to = active_from + int(spec["active_rounds"]) - 1
        firm.programs.append({"program": program, "active_from": active_from,
                              "active_to": active_to, "cost": cost})

    active_programs = _active_programs(firm, round_no)
    tech_college_active = bool(active_programs.get("technical_college_partnership"))
    change_sprint_active = bool(active_programs.get("change_sprint"))

    # Buys
    bought_now = set()
    for dec in buy_decisions:
        key = dec.get("option")
        if key not in opt_map:
            raise DecisionError(f"{firm.name} R{round_no}: unknown option {key}")
        if key in firm.options or key in bought_now:
            raise DecisionError(f"{firm.name} R{round_no}: {key} is already bought")
        option = opt_map[key]
        _check_unlock(pack, firm, option, round_no)
        rollout = dec.get("rollout", "role")
        cutover = dec.get("cutover", "phased")
        if rollout not in c["training"]["rollout_cost_per_user"]:
            raise DecisionError(f"{firm.name} R{round_no}: invalid rollout {rollout}")
        if cutover not in c["training"]["cutover_capex_multiplier"]:
            raise DecisionError(f"{firm.name} R{round_no}: invalid cutover {cutover}")
        train_share = clamp(float(dec.get("train", 1.0)))
        if train_share <= 0:
            raise DecisionError(f"{firm.name} R{round_no}: buy training share must be positive")
        redesign = int(clamp(dec.get("redesign", 0), 0, 100))
        rights = int(clamp(dec.get("rights", 0), 0, 100))
        sponsor = int(clamp(dec.get("sponsor", 0), 0, 100))
        power_users = int(clamp(dec.get("power_users", 0), 0, 100))
        incentives = int(clamp(dec.get("incentives", 0), 0, 100))
        addons_req = {k: float(clamp(v, 0, 100)) for k, v in (dec.get("addons") or {}).items()}
        for addon_key in addons_req:
            if addon_key not in pack["addons"]:
                raise DecisionError(f"{firm.name} R{round_no}: unknown add-on {addon_key}")
        addon_capex = sum(float(pack["addons"][k]["capex"]) * v / 100.0 for k, v in addons_req.items())
        addon_opex = sum(float(pack["addons"][k]["opex"]) * v / 100.0 for k, v in addons_req.items())
        addon_caps: dict[str, float] = {}
        for addon_key, level in addons_req.items():
            for cap, value in pack["addons"][addon_key]["caps"].items():
                addon_caps[cap] = addon_caps.get(cap, 0.0) + float(value) * level / 100.0
        gross = float(option["capex"]) * float(c["training"]["cutover_capex_multiplier"][cutover]) + addon_capex
        n_installments = max(1, int(option["lead"]))
        installment = gross / n_installments
        units_scope = {k: float(v) for k, v in option["unit_scope"].items()}
        pool_users = sum(units_scope.get(u, 0.0) * float(pack["unit_groups"][u]["users"])
                         for u in pack["unit_groups"])
        training_cost = float(c["training"]["rollout_cost_per_user"][rollout]) * pool_users * train_share
        rollout_assets = c["rollout_assets"]
        rollout_cost = (redesign / 100.0 * float(rollout_assets["redesign"])
                        + rights / 100.0 * float(rollout_assets["rights"])
                        + sponsor / 100.0 * float(rollout_assets["sponsor"])
                        + power_users / 100.0 * float(rollout_assets["power_users"])
                        + incentives / 100.0 * float(rollout_assets["incentives"]))
        lead = max(1, int(option["lead"]) - (int(c["programs"]["technical_college_partnership"]["lead_reduction"])
                                             if tech_college_active else 0))
        go_live = round_no + lead
        spent += installment + training_cost + rollout_cost
        # Ledger: capitalise gross, pay first installment, expense training and rollout assets.
        _post(firm, round_no, f"Capitalise {key}",
              [("systems_gross", gross), ("capex_payable", -gross)], "noncash", "capex_commit")
        _post(firm, round_no, f"Capex installment {key}",
              [("capex_payable", installment), ("cash", -installment)], "investing", "capex_payment")
        if training_cost:
            _post(firm, round_no, f"Training {key}",
                  [("change_expense", training_cost), ("cash", -training_cost)],
                  "operating", "training")
        if rollout_cost:
            _post(firm, round_no, f"Rollout assets {key}",
                  [("change_expense", rollout_cost), ("cash", -rollout_cost)],
                  "operating", "rollout_assets")
        option_state = OptionState(
            key=key, decision=dict(dec), purchased_round=round_no, go_live=go_live,
            gross_cost=gross, pending_installment=installment, pending_rounds=max(0, n_installments - 1),
            it_opex=float(option["opex"]) + addon_opex, addon_caps=addon_caps,
            rollout=rollout, cutover=cutover, train=train_share,
            redesign=redesign, rights=rights, sponsor=sponsor,
            power_users=power_users, incentives=incentives, addons=addons_req,
            service_life=int(option.get("service_life", c["finance"]["service_life_default"])),
            family_mix={k: float(v) for k, v in option["family_mix"].items()},
            caps={k: float(v) for k, v in option["caps"].items()},
            change_load=float(option["change_load"]), unit_scope=units_scope,
            depreciation_per_round=gross / int(option.get("service_life", c["finance"]["service_life_default"])),
        )
        firm.options[key] = option_state
        bought_now.add(key)
        trace["buys"].append({
            "option": key, "go_live": go_live, "gross_cost": gross, "first_installment": installment,
            "training_cost": training_cost, "rollout_cost": rollout_cost, "it_opex": option_state.it_opex,
            "rollout": rollout, "cutover": cutover, "train": train_share,
            "redesign": redesign, "rights": rights, "sponsor": sponsor,
            "power_users": power_users, "incentives": incentives, "addons": addons_req,
        })
    # Cleanse actions are recorded and charged above; add to trace if they were just added.
    # Recurring costs: pending capex, support hires, live IT opex.
    for option in firm.options.values():
        if option.purchased_round < round_no and option.pending_rounds > 0:
            amount = option.pending_installment
            spent += amount
            _post(firm, round_no, f"Capex installment {option.key}",
                  [("capex_payable", amount), ("cash", -amount)], "investing", "capex_payment")
            option.pending_rounds -= 1
    support_cost = float(c["support"]["support_hire_cost_per_round"]) * firm.support_hires
    if support_cost:
        spent += support_cost
        _post(firm, round_no, "Support hires",
              [("it_opex", support_cost), ("cash", -support_cost)], "operating", "support_hire")
    live_option_opex = 0.0
    for option in firm.live_options(round_no):
        live_option_opex += option.it_opex
    if live_option_opex:
        spent += live_option_opex
        _post(firm, round_no, "IT operating costs",
              [("it_opex", live_option_opex), ("cash", -live_option_opex)],
              "operating", "it_opex")
    # Depreciation for live systems
    dep_total = 0.0
    for option in firm.options.values():
        age = option.live_age(round_no)
        if age is not None and age < option.service_life:
            dep = option.depreciation_per_round
            dep_total += dep
            option.depreciation_accum += dep
    if dep_total:
        _post(firm, round_no, "Depreciation", [("depreciation", dep_total), ("accum_depreciation", -dep_total)],
              "noncash", "depreciation")
    if firm.budget_left - spent < -1e-7:
        raise DecisionError(
            f"{firm.name} R{round_no}: over transformation budget by ${-(firm.budget_left - spent):.3f}M"
        )
    firm.budget_left -= spent
    trace["spent"] = spent
    trace["tech_college_active"] = tech_college_active
    trace["change_sprint_active"] = change_sprint_active
    trace["depreciation"] = dep_total
    trace["live_option_opex"] = live_option_opex
    trace["support_cost"] = support_cost
    return trace


# ---------------------------------------------------------------------------
# Data quality
# ---------------------------------------------------------------------------

def _apply_data_quality(pack: dict[str, Any], firm: FirmState, round_no: int,
                        audits_this_round: set[str]) -> None:
    c = pack["constants"]["data"]
    for entity, error in list(firm.err.items()):
        value = float(error)
        if entity in audits_this_round:
            value = max(float(c["cleanse_floor"]), value - float(c["audit_error_reduction"]))
        if entity in firm.cleansing and value > float(c["cleanse_stop"]):
            value = max(float(c["cleanse_floor"]), value * float(c["cleanse_factor"]))
        elif entity not in firm.governed and round_no > 1:
            value = min(float(c["error_ceiling"]), value + float(c["ungoverned_drift"]))
        firm.err[entity] = value


# ---------------------------------------------------------------------------
# Capability / unit market / evidence / KPI helpers
# ---------------------------------------------------------------------------

def _coherence(pack: dict[str, Any], firm: FirmState, round_no: int) -> dict[str, float]:
    c = pack["constants"]["coherence"]
    rules_o = pack["constants"]["objectives"]
    strategy = pack["strategies"][firm.strategy]
    fits = [float(strategy["objective_fit"].get(obj, 0.0)) for obj in firm.objectives]
    if fits:
        mean_fit = sum(fits) / len(fits)
        distraction = float(rules_o["distraction_per_extra"]) * (len(fits) - 1)
        objective_coherence = clamp(mean_fit * (1.0 - distraction), 0.0, 1.0)
    else:
        objective_coherence = 0.0
    if round_no <= firm.objective_disruption_until:
        objective_mult = 1.0
    else:
        objective_mult = float(rules_o["objective_mult_base"]) + float(rules_o["objective_mult_span"]) * objective_coherence
    return {"objective_coherence": objective_coherence, "objective_mult": objective_mult}


def _option_strategy_fit(pack: dict[str, Any], firm: FirmState, option: OptionState) -> float:
    strategy = pack["strategies"][firm.strategy]
    weights = {k: float(v) for k, v in strategy["family_weights"].items()}
    max_weight = max(weights.values()) if weights else 1.0
    fit = sum(option.family_mix.get(family, 0.0) * weight for family, weight in weights.items())
    return clamp(fit / max_weight if max_weight else 0.0, 0.0, 1.0)


def _combined_option_multiplier(pack: dict[str, Any], firm: FirmState, option: OptionState,
                                objective_mult: float, round_no: int) -> tuple[float, float]:
    c = pack["constants"]["coherence"]
    strategy_fit = _option_strategy_fit(pack, firm, option)
    option_mult = float(c["option_mult_base"]) + float(c["option_mult_span"]) * strategy_fit
    if round_no <= firm.strategy_disruption_until:
        return 1.0, strategy_fit
    return clamp(option_mult * objective_mult, float(c["combined_floor"]), float(c["combined_cap"])), strategy_fit


def _dq_factor(pack: dict[str, Any], firm: FirmState, cap: str) -> float:
    mapping = pack["data"]["cap_entity"].get(cap)
    if not mapping:
        return 1.0
    if mapping == "ALL" or mapping == ["ALL"]:
        errors = list(firm.err.values())
    else:
        errors = [firm.err[e] for e in mapping if e in firm.err]
    if not errors:
        return 1.0
    mean_err = sum(errors) / len(errors)
    return max(0.30, 1.0 - 2.0 * mean_err)


def _frac_and_contrib(weights: dict[str, float], E: dict[str, float]) -> tuple[float, dict[str, float]]:
    terms = {cap: float(w) * float(E.get(cap, 0.0)) for cap, w in weights.items() if w}
    raw = sum(terms.values())
    frac = min(1.0, raw)
    scale = frac / raw if raw > 1e-12 else 0.0
    contrib = {cap: value * scale for cap, value in terms.items() if abs(value) > 1e-12}
    return frac, contrib


def _merge_contrib(dest: dict[str, float], source: dict[str, float], factor: float) -> None:
    for key, value in source.items():
        dest[key] = dest.get(key, 0.0) + factor * value


def _support_ratio(pack: dict[str, Any], firm: FirmState, round_no: int) -> tuple[float, float, float]:
    c = pack["constants"]["support"]
    hours = float(c["base_hours"]) + float(c["hours_per_support_hire"]) * firm.support_hires
    need = 0.0
    for option in firm.live_options(round_no):
        age = option.live_age(round_no) or 0
        pool = sum(option.unit_scope.get(u, 0.0) * float(pack["unit_groups"][u]["users"])
                   for u in option.unit_scope)
        prev_adoptions = [float(firm.unit_state[u].get("adoption", 0.0))
                          for u in option.unit_scope if option.unit_scope[u] > 0]
        avg_prev = sum(prev_adoptions) / len(prev_adoptions) if prev_adoptions else 0.0
        usage = max(avg_prev, 0.15 if age < 2 else 0.05)
        need += pool * usage * (1.0 if age < 2 else 0.30)
    ratio = min(1.0, hours / need) if need > 1e-9 else 1.0
    return ratio, hours, need


def _internal_market(pack: dict[str, Any], firm: FirmState, round_no: int,
                     cap_offer: dict[str, float], support_ratio: float,
                     program_flags: dict[str, bool]) -> tuple[dict[str, Any], dict[str, float]]:
    c = pack["constants"]["change"]
    change_active = bool(program_flags.get("change_sprint"))
    unit_records: dict[str, Any] = {}
    realized_by_unit: dict[str, float] = {}
    for unit_key, unit in pack["unit_groups"].items():
        users = float(unit["users"])
        serving = [opt for opt in firm.live_options(round_no) if opt.unit_scope.get(unit_key, 0.0) > 0]
        # Change load for the unit (first two live rounds only)
        change_load = 0.0
        for opt in serving:
            age = opt.live_age(round_no)
            if age is not None and age <= 1:
                relief = min(0.30, 0.12 * opt.power_users / 100.0 + 0.08 * opt.sponsor / 100.0
                             + 0.05 * opt.incentives / 100.0)
                change_load += opt.change_load * opt.unit_scope.get(unit_key, 0.0) * (1.0 - relief)
        capacity = float(unit["change_capacity"]) * (1.25 if change_active else 1.0)
        fatigue = max(0.0, change_load / capacity - 1.0) if capacity else 0.0
        # Trust
        sponsor_avg = 0.0
        incentive_avg = 0.0
        if serving:
            weights_sum = sum(opt.unit_scope.get(unit_key, 0.0) for opt in serving)
            sponsor_avg = sum(opt.unit_scope.get(unit_key, 0.0) * opt.sponsor for opt in serving) / weights_sum
            incentive_avg = sum(opt.unit_scope.get(unit_key, 0.0) * opt.incentives for opt in serving) / weights_sum
        trust = clamp(0.50 + (0.03 if change_active else 0.0) + firm.trust_extra
                      + 0.06 * sponsor_avg / 100.0 + 0.02 * incentive_avg / 100.0
                      - float(c["fatigue_trust_slope"]) * fatigue, 0.10, 0.95)
        # Fit: unit capability preferences over firm cap_offer
        prefs = pack["unit_cap_prefs"][unit_key]
        fit = clamp(sum(float(w) * cap_offer.get(cap, 0.0) for cap, w in prefs.items()), 0.0, 1.0)
        # Ease and switching from live serving options
        if serving:
            scope_sum = sum(opt.unit_scope.get(unit_key, 0.0) for opt in serving)
            ease_vals = []
            switch_vals = []
            for opt in serving:
                promo = float(pack["constants"]["training"]["rollout_promotion"][opt.rollout])
                cut_score = float(pack["constants"]["training"]["cutover_price_score"][opt.cutover])
                option_ease = clamp(0.20 + 0.35 * opt.train + 0.25 * promo + 0.20 * cut_score
                                    + 0.05 * opt.power_users / 100.0, 0.0, 1.0)
                option_switch = clamp(0.55 * opt.redesign / 100.0
                                      + 0.20 * (0.40 if opt.cutover == "phased" else 0.80)
                                      + 0.15 * (1.0 - promo)
                                      + 0.10 * (1.0 - opt.rights / 100.0), 0.0, 1.0)
                weight = opt.unit_scope.get(unit_key, 0.0) / scope_sum if scope_sum else 0.0
                ease_vals.append((weight, option_ease))
                switch_vals.append((weight, option_switch))
            ease = sum(w * v for w, v in ease_vals)
            switching = sum(w * v for w, v in switch_vals)
            has_product = 1.0
        else:
            ease = 0.0
            switching = 1.0
            has_product = 0.0
        appeal = clamp(0.40 * fit + 0.25 * ease + 0.15 * trust + 0.20 * (1.0 - switching), 0.0, 1.0) * has_product
        workaround = float(unit["workaround"])
        beta = float(c["workaround_beta"])
        if appeal > 0:
            target = (appeal ** beta) / (appeal ** beta + workaround ** beta)
        else:
            target = 0.0
        # Bass p/q from best rollout serving the unit
        if serving:
            order = {"role": 2, "basic": 1, "none": 0}
            best_rollout = max((opt.rollout for opt in serving), key=lambda r: order.get(r, 0))
            bass_p = float(pack["constants"]["training"]["rollout_bass_p"][best_rollout])
            bass_q = float(pack["constants"]["training"]["rollout_bass_q"][best_rollout])
            scope_sum = sum(opt.unit_scope.get(unit_key, 0.0) for opt in serving)
            avg_train = sum(opt.unit_scope.get(unit_key, 0.0) * opt.train for opt in serving) / scope_sum
            avg_train = avg_train if scope_sum else 0.0
            diffusion_scale = (0.80 + 0.20 * avg_train) * max(
                float(c["fatigue_adoption_floor"]),
                1.0 - float(c["fatigue_adoption_slope"]) * fatigue,
            )
            a_prev = float(firm.unit_state.get(unit_key, {}).get("adoption", 0.0))
            if target > a_prev:
                a_new = min(target, a_prev + diffusion_scale * (bass_p + bass_q * a_prev) * (1.0 - a_prev))
            else:
                a_new = max(target, a_prev - 0.25 * (a_prev - target))
        else:
            a_prev = float(firm.unit_state.get(unit_key, {}).get("adoption", 0.0))
            a_new = max(0.0, a_prev - 0.25 * a_prev)
        # Available capacity: support ratio x licence/training factor
        if serving:
            scope_sum = sum(opt.unit_scope.get(unit_key, 0.0) for opt in serving)
            licence_factor = sum(opt.unit_scope.get(unit_key, 0.0) * (0.50 + 0.50 * opt.train)
                                 for opt in serving) / scope_sum if scope_sum else 0.0
            available = min(1.0, support_ratio * licence_factor)
        else:
            available = 0.0
        potential = a_new
        realized = min(potential, available)
        stalled = max(0.0, potential - realized)
        unused = max(0.0, available - potential)
        realized_by_unit[unit_key] = realized
        firm.unit_state[unit_key] = {
            "adoption": realized, "potential": potential, "target": target,
            "available": available, "stalled": stalled, "unused": unused,
            "trust": trust, "fatigue": fatigue, "change_load": change_load,
            "change_capacity": capacity, "appeal": appeal, "fit": fit, "ease": ease,
            "switching": switching, "workaround_share": 1.0 - realized,
            "support_ratio": support_ratio, "users": users,
        }
        unit_records[unit_key] = dict(firm.unit_state[unit_key])
    return unit_records, realized_by_unit


def flex_operations(p0_planned: float, p0_limited: float, demand: float,
                    begin_inventory: float, capacity_eff: float, band: float) -> dict[str, float]:
    """Deterministic ±flex band around planned production; no spillover.

    - Demand above available capacity: flex production up by band x p0_planned, limited by
      plant headroom and the shortfall; the remaining shortfall is lost sales.
    - Demand below available supply: flex production down by band x p0_planned, limited by
      the excess and base production; residual excess remains as ending inventory.
    """
    available_base = begin_inventory + p0_limited
    if demand > available_base + 1e-9:
        headroom = max(0.0, capacity_eff - p0_limited)
        flex_up = min(band * p0_planned, headroom, demand - available_base)
        flex_down = 0.0
        production = p0_limited + flex_up
    elif demand < available_base - 1e-9:
        excess = available_base - demand
        flex_up = 0.0
        flex_down = min(band * p0_planned, excess, p0_limited)
        production = max(0.0, p0_limited - flex_down)
    else:
        flex_up = flex_down = 0.0
        production = p0_limited
    available = begin_inventory + production
    sold = min(demand, available)
    lost = max(0.0, demand - sold)
    end_inventory = available - sold
    fill = sold / demand if demand > 1e-9 else 1.0
    return {
        "available_base": available_base, "flex_up": flex_up, "flex_down": flex_down,
        "production": production, "available": available, "sold": sold, "lost": lost,
        "end_inventory": end_inventory, "fill": fill,
    }


# ---------------------------------------------------------------------------
# Round execution
# ---------------------------------------------------------------------------

def _run_round_impl(section: SectionState, decisions: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, Any]]:
    pack = section.pack
    c = pack["constants"]
    t = section.round_no + 1
    if t > int(pack["meta"]["rounds"]):
        raise DecisionError("game already complete")
    opt_map = _option_by_key(pack)

    # Incumbent drift before clearing (t > 1)
    if t > 1:
        for inc in section.incumbents:
            for attr, drift in inc.incumbent_drift.items():
                inc.attributes[attr] = clamp(inc.attributes.get(attr, 0.0) + drift, 0.0, 1.0)

    # 1. Apply decisions and recurring costs
    traces: dict[str, dict[str, Any]] = {}
    for team in section.teams:
        traces[team.key] = _apply_team_decisions(pack, team, t, decisions.get(team.key, []))

    # 2. Data quality update (audits applied this round)
    for team in section.teams:
        audit_entities = {row["entity"] for row in traces[team.key]["data_actions"] if row["action"] == "audit"}
        _apply_data_quality(pack, team, t, audit_entities)

    # 3. Coherence and effective capability offers
    firmware: dict[str, dict[str, Any]] = {}
    for team in section.teams:
        coh = _coherence(pack, team, t)
        # Support ratio uses previous adoption (documented one-round lag in capacity planning)
        support_ratio, support_hours, support_need = _support_ratio(pack, team, t)
        option_offers: dict[str, dict[str, float]] = {}
        cap_offer: dict[str, float] = {}
        cap_sources: dict[str, str] = {}
        option_meta: dict[str, dict[str, Any]] = {}
        for opt in team.live_options(t):
            mult, strategy_fit = _combined_option_multiplier(pack, team, opt, coh["objective_mult"], t)
            capture = min(1.25, 1.0 + 0.20 * opt.redesign / 100.0 + 0.05 * opt.rights / 100.0)
            offer = {}
            for cap in sorted(set(opt.caps) | set(opt.addon_caps)):
                base = float(opt.caps.get(cap, 0.0))
                level = min(1.0, base + float(opt.addon_caps.get(cap, 0.0)))
                if level <= 0:
                    continue
                value = level * mult * capture * _dq_factor(pack, team, cap)
                offer[cap] = value
                if cap == "supplier_collaboration":
                    cap_offer[cap] = min(1.0, cap_offer.get(cap, 0.0) + value)
                    if value >= cap_offer.get(cap + "__max", 0.0):
                        cap_offer[cap + "__max"] = value
                        cap_sources[cap] = opt.key
                elif value > cap_offer.get(cap, 0.0):
                    cap_offer[cap] = value
                    cap_sources[cap] = opt.key
            option_offers[opt.key] = offer
            option_meta[opt.key] = {"strategy_fit": strategy_fit, "combined_mult": mult,
                                    "capture": capture, "offer": offer}
        cap_offer.pop("supplier_collaboration__max", None)
        # Internal unit market
        program_flags = {
            "change_sprint": bool(traces[team.key].get("change_sprint_active")),
            "technical_college_partnership": bool(traces[team.key].get("tech_college_active")),
        }
        unit_records, realized_by_unit = _internal_market(pack, team, t, cap_offer, support_ratio, program_flags)
        # Effective capability E = cap offer x adoption weight across units that value the cap
        E: dict[str, float] = {}
        total_users = sum(float(u["users"]) for u in pack["unit_groups"].values())
        avg_adoption = sum(realized_by_unit[u] * float(pack["unit_groups"][u]["users"])
                           for u in pack["unit_groups"]) / total_users if total_users else 0.0
        for cap, offer_value in cap_offer.items():
            weights_sum = 0.0
            adoption_weighted = 0.0
            for unit_key, prefs in pack["unit_cap_prefs"].items():
                w = float(prefs.get(cap, 0.0))
                if w > 0:
                    weights_sum += w
                    adoption_weighted += w * realized_by_unit.get(unit_key, 0.0)
            adoption_weight = adoption_weighted / weights_sum if weights_sum > 0 else avg_adoption
            E[cap] = clamp(offer_value * adoption_weight, 0.0, 1.0)
        avg_unit_fit = sum(unit_records[u]["fit"] * float(pack["unit_groups"][u]["users"])
                           for u in pack["unit_groups"]) / total_users if total_users else 0.0
        avg_fatigue = sum(unit_records[u]["fatigue"] * float(pack["unit_groups"][u]["users"])
                          for u in pack["unit_groups"]) / total_users if total_users else 0.0
        trust_index = sum(unit_records[u]["trust"] * float(pack["unit_groups"][u]["users"])
                          for u in pack["unit_groups"]) / total_users if total_users else 0.5
        firmware[team.key] = {
            "coherence": coh, "support_ratio": support_ratio, "support_hours": support_hours,
            "support_need": support_need, "option_meta": option_meta, "option_offers": option_offers,
            "cap_offer": cap_offer, "cap_sources": cap_sources, "E": E,
            "units": unit_records, "realized_by_unit": realized_by_unit,
            "avg_unit_fit": avg_unit_fit, "avg_fatigue": avg_fatigue, "trust_index": trust_index,
            "program_flags": program_flags,
        }

    # 4. Evidence attributes and provisional KPIs
    for team in section.teams:
        fw = firmware[team.key]
        E = fw["E"]
        contribs: dict[str, dict[str, float]] = {}
        kpis: dict[str, float] = {}
        # --- evidence attributes
        quality = clamp(0.42 + 0.24 * E.get("production_execution", 0.0)
                        + 0.34 * E.get("quality_control", 0.0)
                        + 0.15 * E.get("ai_vision_quality", 0.0)
                        + 0.08 * E.get("digital_twin", 0.0), 0.0, 1.0)
        availability = clamp(0.40 + 0.18 * E.get("inventory_tracking", 0.0)
                             + 0.20 * E.get("mrp_planning", 0.0)
                             + 0.14 * E.get("transport_management", 0.0)
                             + 0.12 * E.get("platform_redundancy", 0.0)
                             + 0.10 * E.get("supplier_visibility", 0.0), 0.0, 1.0)
        ease = clamp(0.30 + 0.32 * E.get("customer_portal", 0.0)
                     + 0.26 * E.get("edi_customer", 0.0)
                     + 0.12 * E.get("process_automation", 0.0), 0.0, 1.0)
        service_weights = {
            "service_case_mgmt": 0.32 / 0.60, "customer_360": 0.26 / 0.60,
            "customer_portal": 0.16 / 0.60, "customer_analytics": 0.10 / 0.60,
            "servitization": 0.08 / 0.60,
        }
        service_closure, service_contrib = _frac_and_contrib(service_weights, E)
        service_attr = clamp(0.30 + 0.60 * service_closure, 0.0, 1.0)
        innovation = clamp(0.15 + 0.36 * E.get("digital_twin", 0.0)
                           + 0.30 * E.get("innovation_pipeline", 0.0)
                           + 0.24 * E.get("servitization", 0.0)
                           + 0.10 * E.get("customer_analytics", 0.0), 0.0, 1.0)
        # --- yield
        frac_y, contrib_y = _frac_and_contrib(
            {"production_execution": 0.45, "quality_control": 0.35, "ai_vision_quality": 0.15,
             "process_automation": 0.08, "digital_twin": 0.05}, E)
        drift_y = -0.003 * (t - 1) if (t > 1 and E.get("production_execution", 0.0) < 0.15) else 0.0
        yield_v = clamp(0.88 + 0.08 * frac_y + drift_y, 0.70, 0.97)
        kpis["yield"] = yield_v
        contribs["yield"] = {cap: 0.08 * val for cap, val in contrib_y.items()}
        # --- uptime
        frac_u, contrib_u = _frac_and_contrib({"it_monitoring": 0.5, "platform_redundancy": 0.5}, E)
        drift_u = -0.004 * (t - 1) if (t > 1 and E.get("platform_redundancy", 0.0) < 0.15) else 0.0
        kpis["uptime"] = clamp(0.93 + 0.065 * frac_u + drift_u, 0.85, 0.998)
        contribs["uptime"] = {cap: 0.065 * val for cap, val in contrib_u.items()}
        # --- AP match
        frac_ap, contrib_ap = _frac_and_contrib(
            {"ap_three_way_match": 0.6, "supplier_collaboration": 0.2, "ai_invoice_matching": 0.2}, E)
        kpis["ap_match"] = clamp(0.70 + 0.27 * frac_ap, 0.50, 0.97)
        contribs["ap_match"] = {cap: 0.27 * val for cap, val in contrib_ap.items()}
        # --- close days
        frac_close, contrib_close = _frac_and_contrib(
            {"gl_consolidation": 0.55, "data_integration": 0.20, "reporting_olap": 0.25,
             "ess_executive": 0.08}, E)
        drift_close = 0.3 * (t - 1) if (t > 1 and E.get("gl_consolidation", 0.0) < 0.15) else 0.0
        kpis["close_days"] = clamp(12.0 - 8.0 * frac_close + drift_close, 4.0, 16.0)
        contribs["close_days"] = {cap: -8.0 * val for cap, val in contrib_close.items()}
        # --- forecast accuracy
        frac_fc, contrib_fc = _frac_and_contrib(
            {"demand_forecasting": 0.50, "sales_pipeline": 0.20, "reporting_olap": 0.12,
             "data_store": 0.10, "dss_decision_support": 0.08}, E)
        kpis["forecast_accuracy"] = clamp(0.35 + 0.55 * frac_fc, 0.30, 0.95)
        contribs["forecast_accuracy"] = {cap: 0.55 * val for cap, val in contrib_fc.items()}
        # --- inventory accuracy
        frac_inv, contrib_inv = _frac_and_contrib(
            {"inventory_tracking": 0.60, "master_data_mgmt": 0.25, "mrp_planning": 0.15,
             "dss_decision_support": 0.10, "data_store": 0.05}, E)
        drift_inv = -0.005 * (t - 1) if (t > 1 and E.get("inventory_tracking", 0.0) < 0.15) else 0.0
        kpis["inventory_accuracy"] = clamp(0.85 + 0.14 * frac_inv + drift_inv, 0.70, 0.99)
        contribs["inventory_accuracy"] = {cap: 0.14 * val for cap, val in contrib_inv.items()}
        # --- NPS and churn base (churn updated after fill/fatigue)
        nps_raw = 12.0 + 60.0 * service_closure
        kpis["nps"] = clamp(nps_raw, 0.0, 100.0)
        contribs["nps"] = {cap: 60.0 * val for cap, val in service_contrib.items()}
        # --- trained coverage
        coverage = {}
        for unit_key, unit in pack["unit_groups"].items():
            best = float(team.train_existing)
            for opt in team.options.values():
                if opt.unit_scope.get(unit_key, 0.0) > 0:
                    best = max(best, float(opt.train))
            coverage[unit_key] = clamp(best, 0.0, 1.0)
        total_users = sum(float(u["users"]) for u in pack["unit_groups"].values())
        kpis["trained"] = sum(float(pack["unit_groups"][u]["users"]) * coverage[u]
                              for u in pack["unit_groups"]) / total_users if total_users else 0.0
        # --- dq index
        kpis["dq_index"] = sum(max(0.30, 1.0 - 2.0 * value) for value in team.err.values()) / len(team.err)
        kpis["trust"] = fw["trust_index"]
        kpis["change_health"] = clamp(1.0 - 0.5 * fw["avg_fatigue"], 0.0, 1.0)
        # --- turnover
        trust_gain = max(0.0, fw["trust_index"] - 0.50) / 0.50
        fit_gain = fw["avg_unit_fit"]
        fatigue = fw["avg_fatigue"]
        tech_bonus = float(c["programs"]["technical_college_partnership"]["turnover_bonus"]) \
            if fw["program_flags"].get("technical_college_partnership") else 0.0
        kpis["turnover"] = clamp(0.045 - 0.020 * trust_gain - 0.020 * fit_gain
                                 + 0.008 * fatigue - tech_bonus, 0.02, 0.09)
        team._round_kpis = kpis  # type: ignore[attr-defined]
        team._round_contribs = contribs  # type: ignore[attr-defined]
        team._round_attrs = {  # type: ignore[attr-defined]
            "price_value": 0.50, "quality": quality, "availability": availability,
            "ease": ease, "service": service_attr, "innovation": innovation,
        }
        team.attributes = dict(team._round_attrs)
        team._round_service = (service_closure, service_contrib, service_attr)  # type: ignore[attr-defined]

    # 5. Supplier evidence and provisional material price; commercial agent pricing
    for team in section.teams:
        fw = firmware[team.key]
        E = fw["E"]
        kpis = team._round_kpis  # type: ignore[attr-defined]
        gov_ratio = len(team.governed) / len(pack["data"]["entities"])
        audit_ratio = len(team.audited) / len(pack["data"]["entities"])
        supplier_evidence = {
            "visibility": clamp(0.05 + 0.35 * E.get("supplier_collaboration", 0.0)
                                + 0.25 * E.get("supplier_visibility", 0.0)
                                + 0.20 * E.get("demand_forecasting", 0.0)
                                + 0.10 * E.get("edi_customer", 0.0)
                                + 0.05 * E.get("inventory_tracking", 0.0), 0.0, 1.0),
            "payment": clamp(0.25 + 0.50 * E.get("ap_three_way_match", 0.0)
                             + 0.15 * E.get("ai_invoice_matching", 0.0)
                             + 0.10 * E.get("gl_consolidation", 0.0), 0.0, 1.0),
            "stability": clamp(0.10 + 0.50 * kpis["forecast_accuracy"]
                               + 0.20 * E.get("inventory_tracking", 0.0)
                               + 0.20 * E.get("mrp_planning", 0.0), 0.0, 1.0),
            "compliance": clamp(0.20 + 0.40 * gov_ratio + 0.25 * E.get("master_data_mgmt", 0.0)
                                + 0.15 * audit_ratio, 0.0, 1.0),
        }
        fw["supplier_evidence"] = supplier_evidence
        # Provisional material price from capacity shares and event premiums
        prov_mult = 0.0
        for supplier in pack["suppliers"]["list"]:
            event_prem = 0.0
            for ev in pack["suppliers"]["scarcity_events"]:
                if int(ev["round"]) == t and ev["supplier"] == supplier["key"]:
                    event_prem = float(ev.get("premium", 0.0))
            pref = sum(float(supplier["weights"][k]) * supplier_evidence[k]
                       for k in ("visibility", "payment", "stability"))
            price_mult = clamp(1.0 - 0.10 * pref + event_prem, 0.88, 1.15)
            prov_mult += float(supplier["capacity_share"]) * price_mult
        plant = c["plant"]
        yield_eff = kpis["yield"]
        fixed_conv_est = float(plant["conversion_fixed"]) + float(plant["downtime_cost"]) * (1.0 - kpis["uptime"])
        denom = max(1.0, team.last_demand)
        cost_per_unit_est = (float(plant["base_material_cost"]) * prov_mult / yield_eff
                             + fixed_conv_est / denom)
        market = c["market"]
        market_price = float(market["reference_price"]) * (1.0 - float(market["price_decline"])) ** (t - 1)
        industry_cost = float(market["industry_cost_per_unit"]) * (1.0 - float(market["industry_cost_decline"])) ** (t - 1)
        cost_advantage = clamp((industry_cost - cost_per_unit_est) / industry_cost, -0.25, 0.30)
        strategy = pack["strategies"][team.strategy]
        policy = strategy["price_policy"]
        attrs = team._round_attrs  # type: ignore[attr-defined]
        price_factor = (1.0
                        + float(policy["quality_premium"]) * attrs["quality"]
                        + float(policy["service_premium"]) * attrs["service"]
                        + float(policy["innovation_premium"]) * attrs["innovation"]
                        - float(policy["pass_through"]) * max(0.0, cost_advantage))
        price_factor = clamp(price_factor, float(market["price_factor_min"]), float(market["price_factor_max"]))
        price = market_price * price_factor
        price_value = clamp(0.50 + (1.0 - price_factor) * float(market["price_sensitivity"]), 0.0, 1.0)
        attrs["price_value"] = price_value
        team.attributes = dict(attrs)
        fw["price"] = price
        fw["price_factor"] = price_factor
        fw["cost_advantage"] = cost_advantage
        fw["cost_per_unit_est"] = cost_per_unit_est
        fw["provisional_material_mult"] = prov_mult
        fw["market_price"] = market_price

    # 6. Customer clearing
    actors = section.all_actors()
    seg_keys = [seg["key"] for seg in pack["segments"]]
    u_cur: dict[str, dict[str, float]] = {actor.key: {} for actor in actors}
    for seg in pack["segments"]:
        for actor in actors:
            if actor.is_incumbent:
                affinity = float(c["market"]["incumbent_affinity"])
                u_cur[actor.key][seg["key"]] = affinity * segment_utility(seg, actor.attributes)
            else:
                strategy = pack["strategies"][actor.strategy]
                affinity = 0.85 + 0.30 * float(strategy["segment_affinity"].get(seg["key"], 0.5))
                u_cur[actor.key][seg["key"]] = affinity * segment_utility(seg, actor.attributes)
    total_potential_cur = 0.0
    potential_cur: dict[str, float] = {}
    demand_cur: dict[str, dict[str, float]] = {actor.key: {} for actor in actors}
    share_cur: dict[str, dict[str, float]] = {actor.key: {} for actor in actors}
    choice_cur: dict[str, dict[str, float]] = {actor.key: {} for actor in actors}
    seg_bridges: dict[str, dict[str, dict[str, float]]] = {team.key: {} for team in section.teams}
    for seg in pack["segments"]:
        sk = seg["key"]
        beta = float(seg["beta"])
        lam = float(seg["inertia"])
        potential = segment_potential(pack, seg, t)
        potential_cur[sk] = potential
        total_potential_cur += potential
        u_prev_all = {actor.key: float(section.prev_utilities[actor.key][sk]) for actor in actors}
        c_prev_stored = {actor.key: float(section.prev_choices[actor.key][sk]) for actor in actors}
        c_all = normalize_utilities({actor.key: u_cur[actor.key][sk] for actor in actors}, beta)
        for actor in actors:
            choice_cur[actor.key][sk] = c_all[actor.key]
            prev_share = float(section.prev_shares[actor.key][sk])
            share_new = lam * prev_share + (1.0 - lam) * c_all[actor.key]
            share_cur[actor.key][sk] = share_new
        # Team-level exact share bridges
        team_keys = [team.key for team in section.teams]
        inc_keys = [inc.key for inc in section.incumbents]
        for team in section.teams:
            i = team.key
            others_teams = [k for k in team_keys if k != i]
            # Order: rivals move first, then incumbents, then this firm (exact decomposition)
            u_rivals_first = {k: (u_prev_all[k] if k == i or k in inc_keys else u_cur[k][sk])
                              for k in team_keys + inc_keys}
            u_incumbents = {**{k: u_prev_all[k] for k in team_keys},
                            **{k: u_cur[k][sk] for k in inc_keys}}
            u_incumbents[i] = u_prev_all[i]
            u_incumbents.update({k: u_cur[k][sk] for k in others_teams})
            c_rf = normalize_utilities(u_rivals_first, beta)
            c_inc = normalize_utilities(u_incumbents, beta)
            c_cur_map = {k: u_cur[k][sk] for k in team_keys + inc_keys}
            c_cur_norm = normalize_utilities(c_cur_map, beta)
            rival_teams_effect = (1.0 - lam) * (c_rf[i] - c_prev_stored[i])
            incumbent_effect = (1.0 - lam) * (c_inc[i] - c_rf[i])
            own_effect = (1.0 - lam) * (c_cur_norm[i] - c_inc[i])
            history = team.share_history[sk]
            prev_share = float(section.prev_shares[i][sk])
            prev_prev_share = float(history[-2]) if len(history) >= 2 else prev_share
            inertia_term = lam * (prev_share - prev_prev_share) if len(history) >= 2 else 0.0
            actual_delta = share_cur[i][sk] - prev_share
            residual = actual_delta - (own_effect + rival_teams_effect + incumbent_effect + inertia_term)
            seg_bridges[i][sk] = {
                "own": own_effect, "rival_teams": rival_teams_effect, "incumbents": incumbent_effect,
                "inertia": inertia_term, "residual": residual, "actual_delta": actual_delta,
                "choice": c_cur_norm[i], "choice_prev": c_prev_stored[i],
                "share": share_cur[i][sk], "share_prev": prev_share,
            }
        for actor in actors:
            demand_cur[actor.key][sk] = potential * share_cur[actor.key][sk]

    for team in section.teams:
        team._round_market = {  # type: ignore[attr-defined]
            "shares": {sk: share_cur[team.key][sk] for sk in seg_keys},
            "choices": {sk: choice_cur[team.key][sk] for sk in seg_keys},
            "demand": {sk: demand_cur[team.key][sk] for sk in seg_keys},
            "potential": {sk: potential_cur[sk] for sk in seg_keys},
            "potential_sales": sum(demand_cur[team.key][sk] for sk in seg_keys),
            "share_total": sum(demand_cur[team.key][sk] for sk in seg_keys) / total_potential_cur,
            "bridges": seg_bridges[team.key],
            "total_potential": total_potential_cur,
        }

    # 7. Production plan and supplier clearing
    # First compute forecast/plan per team (depends on potential sales + forecast accuracy)
    plant = c["plant"]
    for team in section.teams:
        fw = firmware[team.key]
        kpis = team._round_kpis  # type: ignore[attr-defined]
        market = team._round_market  # type: ignore[attr-defined]
        forecast_q = kpis["forecast_accuracy"]
        forecast = forecast_q * market["potential_sales"] + (1.0 - forecast_q) * team.last_demand
        capacity_eff = float(plant["capacity0"]) * kpis["uptime"]
        target_stock = float(plant["safety_stock"]) * forecast
        p0 = max(0.0, forecast + target_stock - team.inventory_units)
        p0 = min(p0, capacity_eff)
        fw["forecast"] = forecast
        fw["capacity_eff"] = capacity_eff
        fw["p0_planned"] = p0
        fw["materials_order"] = p0 / kpis["yield"] if kpis["yield"] > 0 else 0.0

    # Closed supplier clearing per supplier
    supplier_defs = pack["suppliers"]
    suppliers_allocation: dict[str, dict[str, dict[str, Any]]] = {team.key: {} for team in section.teams}
    for supplier in supplier_defs["list"]:
        skey = supplier["key"]
        base_cap = (float(supplier_defs["total_capacity_base"]) * float(supplier["capacity_share"])
                    * (1.0 + float(supplier_defs["capacity_growth"])) ** (t - 1))
        event_mult = 1.0
        event_prem = 0.0
        event_applied = None
        for ev in supplier_defs.get("scarcity_events", []):
            if int(ev["round"]) == t and ev["supplier"] == skey:
                event_mult = float(ev.get("multiplier", 1.0))
                event_prem = float(ev.get("premium", 0.0))
                event_applied = ev
        capacity = base_cap * event_mult
        wants = {team.key: firmware[team.key]["materials_order"] * float(supplier["capacity_share"])
                 for team in section.teams}
        standings = {}
        for team in section.teams:
            ev = firmware[team.key]["supplier_evidence"]
            standings[team.key] = 0.05 + sum(float(supplier["weights"][k]) * ev[k]
                                             for k in ("visibility", "payment", "stability"))
        alloc = closed_capacity_clear(wants, standings, capacity, float(supplier_defs["allocation_power"]))
        total_want = sum(wants.values())
        tight = total_want > capacity + 1e-9
        for team in section.teams:
            ev = firmware[team.key]["supplier_evidence"]
            pref = sum(float(supplier["weights"][k]) * ev[k] for k in ("visibility", "payment", "stability"))
            scarcity_premium = event_prem + (0.06 if tight else 0.0)
            price_mult = clamp(1.0 - 0.10 * pref + scarcity_premium, 0.88, 1.15)
            suppliers_allocation[team.key][skey] = {
                "supplier": skey, "capacity": capacity, "total_want": total_want, "tight": tight,
                "event": event_applied, "want": wants[team.key], "allocation": alloc[team.key],
                "allocation_share": alloc[team.key] / capacity if capacity else 0.0,
                "standing": standings[team.key], "standing_utility": pref,
                "price_multiplier": price_mult, "scarcity_premium": scarcity_premium,
            }

    # 8. Operations agent, flex band, inventory, supplier terms
    for team in section.teams:
        fw = firmware[team.key]
        kpis = team._round_kpis  # type: ignore[attr-defined]
        market = team._round_market  # type: ignore[attr-defined]
        alloc_rows = suppliers_allocation[team.key]
        got_materials = sum(row["allocation"] for row in alloc_rows.values())
        ordered = fw["materials_order"]
        supply_fill = got_materials / ordered if ordered > 1e-9 else 1.0
        if got_materials > 1e-9:
            material_mult_actual = sum(row["allocation"] * row["price_multiplier"]
                                       for row in alloc_rows.values()) / got_materials
        else:
            material_mult_actual = fw["provisional_material_mult"]
        yield_eff = kpis["yield"]
        capacity_eff = fw["capacity_eff"]
        p0_planned = fw["p0_planned"]
        p0_limited = min(p0_planned, got_materials * yield_eff, capacity_eff)
        demand_potential = market["potential_sales"]
        begin_inv = float(team.inventory_units)
        band = min(float(plant["flex_band_cap"]),
                   float(plant["flex_band_base"])
                   + float(plant["flex_band_extra_per_cap"])
                   * (0.5 * fw["E"].get("process_automation", 0.0)
                      + 0.5 * fw["E"].get("mrp_planning", 0.0)))
        flex = flex_operations(p0_planned, p0_limited, demand_potential, begin_inv, capacity_eff, band)
        available_base = flex["available_base"]
        flex_up, flex_down = flex["flex_up"], flex["flex_down"]
        production, available = flex["production"], flex["available"]
        sold, lost, end_inv, fill = flex["sold"], flex["lost"], flex["end_inventory"], flex["fill"]
        material_per_unit = (float(plant["base_material_cost"]) * material_mult_actual / yield_eff
                             if yield_eff > 0 else 0.0)
        production_cost = production * material_per_unit
        flex_cost = flex_up * (material_per_unit * float(plant["flex_material_premium"])
                               + float(plant["flex_overtime_per_unit"]))
        begin_inv_value = float(team.inventory_value)
        total_cost_avail = begin_inv_value + production_cost
        total_units_avail = begin_inv + production
        avg_unit_cost = total_cost_avail / total_units_avail if total_units_avail > 1e-9 else material_per_unit
        cogs = sold * avg_unit_cost
        end_inv_value = total_cost_avail - cogs
        avg_inventory = (begin_inv + end_inv) / 2.0
        inv_turns = (min(30.0, sold / avg_inventory) if avg_inventory > 1e-9 and sold > 0
                     else (30.0 if sold > 0 else 0.0))
        # Update provisional KPIs to final
        # inventory accuracy frac is already computed; recompute its frac from contributions
        inv_frac, inv_contrib = _frac_and_contrib(
            {"inventory_tracking": 0.60, "master_data_mgmt": 0.25, "mrp_planning": 0.15,
             "dss_decision_support": 0.10, "data_store": 0.05}, fw["E"])
        on_terms: dict[str, float] = {}
        for cap, w in {"mrp_planning": 0.35, "transport_management": 0.25,
                       "inventory_tracking": 0.20, "process_automation": 0.08,
                       "digital_twin": 0.05}.items():
            on_terms[cap] = on_terms.get(cap, 0.0) + w * fw["E"].get(cap, 0.0)
        for cap, val in inv_contrib.items():
            on_terms[cap] = on_terms.get(cap, 0.0) + 0.20 * val
        raw_on = sum(on_terms.values())
        frac_on = min(1.0, raw_on)
        scale_on = frac_on / raw_on if raw_on > 1e-12 else 0.0
        drift_on = -0.012 * (t - 1) if (t > 1 and fw["E"].get("mrp_planning", 0.0) < 0.15) else 0.0
        supply_penalty = 0.05 * max(0.0, 1.0 - supply_fill)
        kpis["on_time"] = clamp(0.82 + 0.16 * frac_on + drift_on - supply_penalty, 0.50, 0.995)
        fw["contribs_on_time"] = {cap: 0.16 * val * scale_on for cap, val in on_terms.items()
                                  if abs(val) > 1e-12}
        # churn
        service_closure, service_contrib, _service_attr = team._round_service  # type: ignore[attr-defined]
        churn_terms: dict[str, float] = {
            "ai_churn_prediction": 0.40 * fw["E"].get("ai_churn_prediction", 0.0),
            "customer_360": 0.30 * fw["E"].get("customer_360", 0.0),
        }
        for cap, val in service_contrib.items():
            churn_terms[cap] = churn_terms.get(cap, 0.0) + 0.30 * val
        raw_churn = sum(churn_terms.values())
        frac_churn = min(1.0, raw_churn)
        scale_churn = frac_churn / raw_churn if raw_churn > 1e-12 else 0.0
        churn_penalty = 0.02 * (1.0 - fill) + 0.008 * fw["avg_fatigue"]
        kpis["churn"] = clamp(0.06 - 0.04 * frac_churn + churn_penalty, 0.02, 0.12)
        fw["contribs_churn"] = {cap: -0.04 * val * scale_churn for cap, val in churn_terms.items()
                                if abs(val) > 1e-12}
        # shares and flows
        kpis["share"] = market["share_total"]
        kpis["fill"] = fill
        kpis["supplier_fill"] = supply_fill
        kpis["inventory_turns"] = inv_turns
        # postings for operations and period costs
        fixed_conversion = float(plant["conversion_fixed"]) + float(plant["downtime_cost"]) * (1.0 - kpis["uptime"])
        unit_run = float(plant["unit_run_base"])
        unit_run -= 0.50 * (kpis["ap_match"] - 0.70)
        unit_run += 0.015 * (kpis["close_days"] - 12.0)
        unit_run -= 2.00 * (kpis["inventory_accuracy"] - 0.85)
        unit_run += 4.912 * (kpis["turnover"] - 0.045)
        unit_run = max(0.5, unit_run)
        # revenue posting (price known)
        price = fw["price"]
        revenue = sold * price
        if revenue:
            _post(team, t, "Sales revenue", [("cash", revenue), ("revenue", -revenue)], "operating", "revenue")
        if production_cost:
            _post(team, t, "Production materials", [("inventory", production_cost), ("cash", -production_cost)],
                  "operating", "production")
        if cogs:
            _post(team, t, "Cost of goods sold", [("materials_cogs", cogs), ("inventory", -cogs)],
                  "noncash", "cogs")
        if fixed_conversion:
            _post(team, t, "Fixed conversion and downtime",
                  [("fixed_conversion", fixed_conversion), ("cash", -fixed_conversion)],
                  "operating", "fixed_conversion")
        if unit_run:
            _post(team, t, "Unit run cost", [("unit_run_cost", unit_run), ("cash", -unit_run)],
                  "operating", "unit_run")
        carry_cost = end_inv_value * float(plant["carry_rate"])
        if carry_cost:
            _post(team, t, "Inventory carrying cost",
                  [("inventory_carry", carry_cost), ("cash", -carry_cost)], "operating", "carry")
        if flex_cost:
            _post(team, t, "Flex band cost", [("flex_cost", flex_cost), ("cash", -flex_cost)],
                  "operating", "flex")
        # Interest on opening emergency debt
        opening_debt = -team.ledger.balance("emergency_debt")
        if opening_debt > 1e-9:
            interest = opening_debt * float(c["finance"]["emergency_debt_rate"])
            _post(team, t, "Emergency debt interest",
                  [("interest_expense", interest), ("cash", -interest)], "operating", "interest")
        # Tax on pre-tax profit before tax posting
        interim = team.ledger.income_statement(t)
        pretax = interim["pretax_income"]
        tax = max(0.0, pretax) * float(plant["base_net_income_tax_rate"])
        if tax:
            _post(team, t, "Income tax", [("tax_expense", tax), ("cash", -tax)], "operating", "tax")
        # Emergency borrowing if cash is negative
        if team.ledger.balance("cash") < -1e-9:
            shortfall = -team.ledger.balance("cash")
            _post(team, t, "Emergency liquidity borrowing",
                  [("cash", shortfall), ("emergency_debt", -shortfall)], "financing", "emergency_debt")
            team.survival_warning = True
        income_statement = team.ledger.income_statement(t)
        operating_profit = income_statement["operating_profit"]
        kpis["revenue_growth"] = revenue
        kpis["op_margin"] = operating_profit / revenue if revenue > 0 else 0.0
        kpis["cost_kwh"] = ((cogs + fixed_conversion) / sold * 1000.0) if sold > 0 else 90.0
        # record contributions for cost/on_time/churn
        contribs["on_time"] = dict(fw.get("contribs_on_time", {}))
        contribs["churn"] = dict(fw.get("contribs_churn", {}))
        # update inventory and demand state
        team.inventory_units = end_inv
        team.inventory_value = end_inv_value
        team.last_demand = demand_potential
        team._round_ops = {  # type: ignore[attr-defined]
            "forecast": fw["forecast"], "p0_planned": p0_planned, "p0_limited": p0_limited,
            "flex_band": band, "flex_up": flex_up, "flex_down": flex_down, "production": production,
            "begin_inventory": begin_inv, "available_base": available_base,
            "demand_potential": demand_potential, "available": available, "sold": sold,
            "lost": lost, "end_inventory": end_inv, "fill": fill, "inventory_turns": inv_turns,
            "supply_fill": supply_fill, "material_price_multiplier": material_mult_actual,
            "material_per_unit": material_per_unit, "production_cost": production_cost,
            "avg_unit_cost": avg_unit_cost, "cogs": cogs, "end_inventory_value": end_inv_value,
            "carry_cost": carry_cost, "flex_cost": flex_cost, "unit_run_cost": unit_run,
            "fixed_conversion": fixed_conversion, "price": price, "revenue": revenue,
            "capacity_effective": capacity_eff,
        }
        team._round_suppliers = alloc_rows  # type: ignore[attr-defined]
        team._round_kpis = kpis  # type: ignore[attr-defined]
        team._round_contribs = contribs  # type: ignore[attr-defined]

    # 9. Records, scoring, rank, bridges, diagnostics, value ledger
    new_prev_utilities = {actor.key: {sk: u_cur[actor.key][sk] for sk in seg_keys} for actor in actors}
    new_prev_choices = {actor.key: {sk: choice_cur[actor.key][sk] for sk in seg_keys} for actor in actors}
    new_prev_shares = {actor.key: {sk: share_cur[actor.key][sk] for sk in seg_keys} for actor in actors}

    records_by_team: dict[str, dict[str, Any]] = {}
    for team in section.teams:
        fw = firmware[team.key]
        kpis = team._round_kpis  # type: ignore[attr-defined]
        contribs = team._round_contribs  # type: ignore[attr-defined]
        score = scoring.score_record(pack, kpis, _firm_start(team))
        prev = team.records[-1] if team.records else None
        prev_score = prev["firm_score"] if prev else team.baseline_score["firm_score"]
        prev_indices = prev["kpi_indices"] if prev else team.baseline_score["kpi_indices"]
        # Score bridge (exact via KPI indices)
        kpi_contrib_score: list[dict[str, Any]] = []
        perspective_contrib = {name: 0.0 for name in pack["perspectives"]}
        for kpi_key, idx in score["kpi_indices"].items():
            idx_prev = float(prev_indices.get(kpi_key, 0.0))
            delta_idx = idx - idx_prev
            spec = pack["kpis"][kpi_key]
            contribution = float(pack["perspectives"][spec["perspective"]]) * float(spec["weight"]) * delta_idx
            perspective_contrib[spec["perspective"]] += contribution
            kpi_contrib_score.append({
                "kpi": kpi_key, "perspective": spec["perspective"], "delta_index": delta_idx,
                "contribution": contribution, "raw": kpis[kpi_key],
                "previous_index": idx_prev, "index": idx,
            })
        kpi_contrib_score.sort(key=lambda row: -abs(row["contribution"]))
        score_bridge = {
            "previous_score": prev_score, "current_score": score["firm_score"],
            "delta": score["firm_score"] - prev_score,
            "perspective_contributions": perspective_contrib,
            "kpi_contributions": kpi_contrib_score,
            "check": abs(sum(row["contribution"] for row in kpi_contrib_score)
                         - (score["firm_score"] - prev_score)),
        }
        # Share bridge total (potential-weighted current pool + pool mix residual)
        market = team._round_market  # type: ignore[attr-defined]
        total_pot = market["total_potential"]
        own_total = rival_total = incumbent_total = inertia_total = 0.0
        for sk in seg_keys:
            weight = market["potential"][sk] / total_pot if total_pot else 0.0
            bridge = market["bridges"][sk]
            own_total += weight * bridge["own"]
            rival_total += weight * bridge["rival_teams"]
            incumbent_total += weight * bridge["incumbents"]
            inertia_total += weight * bridge["inertia"]
        actual_share_delta = market["share_total"] - team.start_share if prev is None else \
            market["share_total"] - prev["kpis"]["share"]
        mix_residual = actual_share_delta - (own_total + rival_total + incumbent_total + inertia_total)
        share_bridge = {
            "segments": market["bridges"],
            "total": {"own": own_total, "rival_teams": rival_total, "incumbents": incumbent_total,
                      "inertia": inertia_total, "mix_residual": mix_residual,
                      "actual_delta": actual_share_delta,
                      "check": abs(actual_share_delta - (own_total + rival_total + incumbent_total
                                                          + inertia_total + mix_residual))},
        }
        # Demand bridge
        prev_demand_total = sum(section.prev_potential[sk] * section.prev_shares[team.key][sk]
                                for sk in seg_keys)
        pool_effect = sum((market["potential"][sk] - section.prev_potential[sk])
                          * section.prev_shares[team.key][sk] for sk in seg_keys)
        share_effect = sum(market["potential"][sk]
                           * (market["shares"][sk] - section.prev_shares[team.key][sk]) for sk in seg_keys)
        demand_bridge = {
            "previous_potential_sales": prev_demand_total,
            "potential_sales": market["potential_sales"],
            "delta": market["potential_sales"] - prev_demand_total,
            "pool_growth": pool_effect, "share_effect": share_effect,
            "check": abs((market["potential_sales"] - prev_demand_total) - (pool_effect + share_effect)),
        }
        # P&L bridge
        income_statement = team.ledger.income_statement(t)
        prev_is = prev["income_statement"] if prev else {line: 0.0 for line in income_statement}
        pl_bridge = {}
        for line in income_statement:
            if line in ("operating_profit", "operating_profit_after_change", "pretax_income", "net_income"):
                continue
            pl_bridge[line] = income_statement.get(line, 0.0) - prev_is.get(line, 0.0)
        pl_bridge["operating_profit_delta"] = (income_statement["operating_profit"]
                                               - prev_is.get("operating_profit", 0.0))
        op_cost_lines = ("materials_cogs", "fixed_conversion", "unit_run_cost", "it_opex",
                         "inventory_carry", "flex_cost", "depreciation")
        pl_bridge["check"] = abs(pl_bridge["operating_profit_delta"] - (
            pl_bridge["revenue"] - sum(pl_bridge.get(line, 0.0) for line in op_cost_lines)))
        # Live option costs / in-flight
        live_costs = {}
        in_flight = []
        for opt in team.options.values():
            if opt.go_live <= t:
                age = opt.live_age(t) or 0
                dep = opt.depreciation_per_round if age < opt.service_life else 0.0
                live_costs[opt.key] = {"depreciation": dep, "opex": opt.it_opex}
            else:
                in_flight.append({"option": opt.key, "go_live": opt.go_live,
                                  "rounds_remaining": opt.go_live - t})
        record = {
            "round": t, "firm": team.key, "firm_name": team.name, "strategy": team.strategy,
            "objectives": list(team.objectives),
            "kpis": kpis, "kpi_indices": score["kpi_indices"],
            "perspectives": score["perspectives"], "firm_score": score["firm_score"],
            "rank": None, "competitive_advantage": None,
            "kpi_contributions": contribs,
            "capabilities": fw["E"], "cap_offer": fw["cap_offer"], "cap_sources": fw["cap_sources"],
            "strategy_coherence": fw["coherence"],
            "option_meta": fw["option_meta"],
            "customer_attributes": team._round_attrs,  # type: ignore[attr-defined]
            "supplier_evidence": fw["supplier_evidence"],
            "shares": market["shares"], "choices": market["choices"], "demand": market["demand"],
            "share": market["share_total"], "potential_sales": market["potential_sales"],
            "price": fw["price"], "price_factor": fw["price_factor"],
            "cost_advantage": fw["cost_advantage"],
            "income_statement": income_statement,
            "balance_sheet": team.ledger.balance_sheet(),
            "cash_flow": team.ledger.cash_flow_statement(t),
            "trial_balance_sum": team.ledger.trial_balance_sum(),
            "ops": team._round_ops,  # type: ignore[attr-defined]
            "suppliers": team._round_suppliers,  # type: ignore[attr-defined]
            "units": fw["units"], "support_ratio": fw["support_ratio"],
            "support_hours": fw["support_hours"], "support_need": fw["support_need"],
            "coherence": fw["coherence"], "program_flags": fw["program_flags"],
            "traces": traces[team.key],
            "live_option_costs": live_costs,
            "in_flight": in_flight,
            "bridges": {"share": share_bridge, "demand": demand_bridge, "pl": pl_bridge,
                        "score": score_bridge},
            "decision_trace": traces[team.key],
            "budget_left": team.budget_left,
            "survival_warning": team.survival_warning,
        }
        records_by_team[team.key] = record

    team_records = [records_by_team[team.key] for team in section.teams]
    scoring.rank_teams(pack, team_records)
    for team in section.teams:
        record = records_by_team[team.key]
        record["value_ledger"] = scoring.capability_value_ledger(pack, record)
        team.records.append(record)
        # Update histories and previous-round market cache
        for sk in seg_keys:
            team.share_history[sk].append(share_cur[team.key][sk])
    for inc in section.incumbents:
        for sk in seg_keys:
            inc.share_history.setdefault(sk, []).append(share_cur[inc.key][sk])
    section.prev_utilities = new_prev_utilities
    section.prev_choices = new_prev_choices
    section.prev_shares = new_prev_shares
    section.prev_potential = potential_cur
    section.round_no = t
    return records_by_team


def run_round(section: SectionState, decisions: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, Any]]:
    """Run one round atomically: a refused decision leaves the section unchanged."""
    work = copy.deepcopy(section)
    records = _run_round_impl(work, decisions)
    section.__dict__.update(work.__dict__)
    return records


def run_section(section: SectionState, script: dict[int, dict[str, list[dict[str, Any]]]],
                rounds: int | None = None) -> list[dict[str, dict[str, Any]]]:
    total = rounds or int(section.pack["meta"]["rounds"])
    out: list[dict[str, dict[str, Any]]] = []
    for _ in range(total):
        t = section.round_no + 1
        out.append(run_round(section, script.get(t, {})))
    return out
