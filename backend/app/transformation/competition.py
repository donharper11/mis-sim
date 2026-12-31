"""Competitive causal model engine (0.9.0 packs with a `competition:` block).

Implements design/17-competitive-causal-model-spec.md:
strategy/objective coherence -> capability offers -> internal unit adoption (closed work share,
Bass, change credits, support) -> evidence -> closed customer share clearing -> deterministic
commercial/supply/operations agents -> ±flex band (no spillover) -> double-entry statements ->
common-yardstick BSC with attribution bridges.
"""
from __future__ import annotations

from app import scorecard_weights
import copy
import math
from dataclasses import asdict, dataclass, field
from typing import Any

from app.transformation.ledger import Ledger
from app.transformation import market_evidence, hosting, measured, training_audience, implementation, operating_value, economics
from app.transformation import payables, operations, invoice_register, receipt_delivery, ap_migration, purchasing, physical_stock, sales, receivables, productivity
from app.transformation import competition_scoring as scoring, strategic_alignment, family_priorities, process_rules, customer_value
from app.transformation.model import DecisionError

EPS = 1e-9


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
    licences: float = 1.0
    tier: str = "standard"
    project_team: int = 0
    tier_effect: float = 1.0
    training_cost_multiplier: float = 1.0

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
    bsc: dict[str, int] = field(default_factory=dict)
    focus_segment: str | None = None
    assurance_launch: str = "full"
    budget_left: float = 0.0
    ledger: Ledger = field(default_factory=Ledger)
    options: dict[str, OptionState] = field(default_factory=dict)
    attributes: dict[str, float] = field(default_factory=dict)
    opening_profile: str = ""
    brand_offsets: dict[str, float] = field(default_factory=dict)
    segment_offers: dict[str, dict[str, Any]] = field(default_factory=dict)
    cost_multiplier: float = 1.0
    incumbent_drift: dict[str, float] = field(default_factory=dict)
    err: dict[str, float] = field(default_factory=dict)
    governed: set[str] = field(default_factory=set)
    cleansing: set[str] = field(default_factory=set)
    audited: set[str] = field(default_factory=set)
    train_existing: float = 0.0
    train_existing_targets: dict[str, float] = field(default_factory=dict)
    support_hires: int = 0
    hires: dict[str, int] = field(default_factory=dict)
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
    start_shares: dict[str, float] = field(default_factory=dict)
    start_demand_by_segment: dict[str, float] = field(default_factory=dict)
    baseline_kpis: dict[str, float] = field(default_factory=dict)
    baseline_score: dict[str, Any] = field(default_factory=dict)
    baseline_snapshot: dict[str, Any] = field(default_factory=dict)
    share_history: dict[str, list[float]] = field(default_factory=dict)
    unit_state: dict[str, dict[str, Any]] = field(default_factory=dict)
    records: list[dict[str, Any]] = field(default_factory=list)
    survival_warning: bool = False
    # Old serialized firms lack this field and keep their original scoring.
    ap_version: int = 0
    register: dict[str, Any] | None = None
    ap_policy: str = "review"
    ap_last_rate: float = 0.70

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
    incumbent_opening_scale: float = 1.0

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


def segment_utility(seg: dict[str, Any], attrs: dict[str, float], service_target=False) -> float:
    # Service beyond a buyer's requirement earns no further preference or penalty.
    if service_target:
        attrs = dict(attrs, service=min(attrs.get("service", 0.0), seg["ideals"]["service"]))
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


# Authored opening portfolios for the six Quellis rival companies. Each firm starts with
# distinct segment presence, price posture, product exclusivity and cost base. Generic
# and calibration teams without one of these names keep the neutral baseline.
COMPANY_OPENING_PROFILES: dict[str, dict[str, Any]] = {
    "Ampfield Energy": {
        "cost_multiplier": 0.90,
        "label": "Volume cost leader",
        "segments": {
            "volume_oem": {"presence": 1.15, "price_offset": -0.06, "exclusive": False,
                           "attrs": {"availability": 0.08, "quality": -0.02, "ease": -0.02,
                                     "service": -0.02, "innovation": -0.05}},
            "premium_ess": {"presence": 0.50, "price_offset": -0.02, "exclusive": False,
                            "attrs": {"quality": -0.04, "service": -0.03, "innovation": -0.04}},
            "service_industrial": {"presence": 0.45, "price_offset": -0.02, "exclusive": False,
                                   "attrs": {"ease": -0.02, "service": -0.02, "innovation": -0.03}},
            "innovation_ev": {"presence": 0.15, "price_offset": 0.00, "exclusive": False,
                              "attrs": {"innovation": -0.08, "quality": -0.02}},
        },
    },
    "Cellmark Power": {
        "cost_multiplier": 1.05,
        "label": "Premium ESS specialist",
        "segments": {
            "volume_oem": {"presence": 0.35, "price_offset": 0.07, "exclusive": False,
                           "attrs": {"availability": -0.03, "quality": 0.05, "service": 0.02}},
            "premium_ess": {"presence": 1.18, "price_offset": 0.14, "exclusive": False,
                            "attrs": {"quality": 0.08, "service": 0.06, "ease": 0.02}},
            "service_industrial": {"presence": 0.55, "price_offset": 0.09, "exclusive": False,
                                   "attrs": {"service": 0.05, "ease": 0.03}},
            "innovation_ev": {"presence": 0.45, "price_offset": 0.06, "exclusive": False,
                              "attrs": {"innovation": 0.02, "quality": 0.04}},
        },
    },
    "Northstar Cell Works": {
        "cost_multiplier": 1.04,
        "label": "Innovation and exclusive-product specialist",
        "segments": {
            "volume_oem": {"presence": 0.20, "price_offset": 0.06, "exclusive": False,
                           "attrs": {"availability": -0.05, "quality": 0.03}},
            "premium_ess": {"presence": 0.65, "price_offset": 0.12, "exclusive": False,
                            "attrs": {"quality": 0.06, "innovation": 0.06}},
            "service_industrial": {"presence": 0.10, "price_offset": 0.05, "exclusive": False,
                                   "attrs": {"service": -0.04, "ease": -0.04}},
            "innovation_ev": {"presence": 1.18, "price_offset": 0.15, "exclusive": True,
                              "attrs": {"innovation": 0.12, "quality": 0.05, "ease": 0.02}},
        },
    },
    "Kestrel Batteries": {
        "cost_multiplier": 0.91,
        "label": "High-volume value producer",
        "segments": {
            "volume_oem": {"presence": 1.20, "price_offset": -0.09, "exclusive": False,
                           "attrs": {"availability": 0.09, "quality": -0.02, "ease": -0.02,
                                     "service": -0.02, "innovation": -0.05}},
            "premium_ess": {"presence": 0.35, "price_offset": -0.05, "exclusive": False,
                            "attrs": {"quality": -0.03, "service": -0.03}},
            "service_industrial": {"presence": 0.25, "price_offset": -0.04, "exclusive": False,
                                   "attrs": {"service": -0.04, "ease": -0.02}},
            "innovation_ev": {"presence": 0.10, "price_offset": -0.02, "exclusive": False,
                              "attrs": {"innovation": -0.06}},
        },
    },
    "Helio Storage": {
        "cost_multiplier": 1.01,
        "label": "Service and industrial specialist",
        "segments": {
            "volume_oem": {"presence": 0.30, "price_offset": 0.04, "exclusive": False,
                           "attrs": {"availability": -0.02, "quality": 0.02}},
            "premium_ess": {"presence": 0.65, "price_offset": 0.10, "exclusive": False,
                            "attrs": {"quality": 0.04, "service": 0.06}},
            "service_industrial": {"presence": 1.18, "price_offset": 0.13, "exclusive": False,
                                   "attrs": {"service": 0.10, "ease": 0.08, "availability": 0.02}},
            "innovation_ev": {"presence": 0.30, "price_offset": 0.04, "exclusive": False,
                              "attrs": {"innovation": 0.02, "service": 0.04}},
        },
    },
    "Brimstone Cells": {
        "cost_multiplier": 0.96,
        "label": "Mid-market generalist",
        "segments": {
            "volume_oem": {"presence": 0.90, "price_offset": -0.02, "exclusive": False,
                           "attrs": {"availability": 0.04, "quality": -0.02}},
            "premium_ess": {"presence": 0.80, "price_offset": 0.00, "exclusive": False,
                            "attrs": {"quality": -0.01, "service": 0.02}},
            "service_industrial": {"presence": 0.75, "price_offset": 0.00, "exclusive": False,
                                   "attrs": {"ease": 0.02, "service": -0.02}},
            "innovation_ev": {"presence": 0.35, "price_offset": 0.00, "exclusive": False,
                              "attrs": {"innovation": -0.02, "quality": -0.02}},
        },
    },
}

# Ordered company display names used by Instructor Setup when creating teams in a
# competitive section. Each name attaches its authored opening portfolio.
OPENING_COMPANY_NAMES = tuple(COMPANY_OPENING_PROFILES)

# Compress raw authored presence scores into a balanced competitive range: leaders stay
# strong, middles stay present, niche/weak offers remain viable rather than crushed.
for _firm_profile in COMPANY_OPENING_PROFILES.values():
    for _offer in (_firm_profile.get("segments") or {}).values():
        _raw_presence = float(_offer.get("presence", 1.0))
        _offer["presence"] = round(min(1.25, 0.20 + 0.85 * (_raw_presence ** 0.7)), 4)

# Incumbents begin with strong segment/product attributes, but not structural dominance.
# Profiled sections calibrate the opening incumbent utility scale so the two incumbents
# hold the same target combined share regardless of how many student teams contest the
# section. Generic/calibration sections keep scale 1.0.
INCUMBENT_OPENING_TARGET_SHARE = 0.40
INCUMBENT_OPENING_SCALE = 0.78  # legacy fallback for persisted pre-remediation 0.9 states


def opening_profile_for(name: str) -> dict[str, Any] | None:
    return COMPANY_OPENING_PROFILES.get(str(name))


def _segment_offer(firm: FirmState, segment_key: str) -> dict[str, Any]:
    offer = (firm.segment_offers or {}).get(segment_key)
    if offer:
        return offer
    return {"presence": 1.0, "price_offset": 0.0, "exclusive": False, "attrs": {}}


def _segment_capability_signal(pack: dict[str, Any], segment_key: str, E: dict[str, float]) -> float:
    """How strongly a firm's IS capabilities support a given segment."""
    weights_by_segment = {
        "volume_oem": {"production_execution": 0.35, "mrp_planning": 0.25,
                       "process_automation": 0.20, "inventory_tracking": 0.20},
        "premium_ess": {"quality_spc": 0.35, "ai_vision_quality": 0.20,
                        "production_execution": 0.20, "customer_360": 0.15, "digital_twin": 0.10},
        "service_industrial": {"service_case_mgmt": 0.30, "customer_360": 0.20,
                               "servitization": 0.20, "enterprise_collaboration": 0.15,
                               "knowledge_mgmt": 0.15},
        "innovation_ev": {"innovation_pipeline": 0.35, "digital_twin": 0.25,
                          "data_mining": 0.20, "customer_analytics": 0.20},
    }
    weights = weights_by_segment.get(segment_key, {})
    if pack.get("module_implementation") in (2, 3, 4):
        # Customer records support recovery. They are not a second sales channel.
        weights={k:w for k,w in weights.items() if k not in ("customer_360","service_case_mgmt","customer_analytics")}
    return clamp(sum(float(w) * float(E.get(cap, 0.0) or 0.0) for cap, w in weights.items()), 0.0, 1.0)


def strategy_affinity(pack: dict[str, Any], team: FirmState, segment_key: str) -> float:
    """Strategy affinity multiplier for one customer segment (applied once)."""
    strategy = pack["strategies"][team.strategy]
    return 0.85 + 0.30 * float(strategy["segment_affinity"].get(segment_key, 0.5))


def _effective_segment_presence(pack: dict[str, Any], team: FirmState, segment_key: str,
                                base_presence: float, E: dict[str, float]) -> float:
    signal = _segment_capability_signal(pack, segment_key, E)
    return clamp(base_presence * (1.0 + 0.25 * signal), 0.0, 1.40)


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
        "ap_match": 0.50 if pack.get(operations.SETTING) == operations.CONTROL_PROFILE else 0.70,
        "close_days": 12.0,
        "forecast_accuracy": 0.35,
        "uptime": 0.93,
        "inventory_turns": 30.0,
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


def new_section(pack: dict[str, Any],
                team_specs: list[dict[str, Any]] | None = None) -> SectionState:
    """Create a section from a `competition:` content block and team specs."""
    specs = team_specs if team_specs is not None else copy.deepcopy(DEFAULT_TEAM_SPECS)
    if pack.get(operations.SETTING) == operations.CONTROL_PROFILE:
        from .single_market import calibrate
        pack = calibrate(pack, len(specs))
    initial_err = {entity: float(value) for entity, value in pack["data"]["entities"].items()}
    teams: list[FirmState] = []
    seen_keys: set[str] = set()
    incumbent_keys = {str(row.get("key")) for row in (pack.get("incumbents") or [])}
    for spec in specs:
        key = str(spec["key"])
        if key in seen_keys:
            raise DecisionError(f"duplicate team key {key}")
        if key in incumbent_keys:
            raise DecisionError(f"team key {key} collides with an incumbent key")
        seen_keys.add(key)
        strategy = spec.get("strategy", "cost_leadership")
        if strategy not in pack["strategies"]:
            raise DecisionError(f"unknown strategy {strategy}")
        objectives = list(spec.get("objectives") or [])
        for objective in objectives:
            if objective not in pack["objectives"]:
                raise DecisionError(f"unknown objective {objective}")
        team_name = str(spec.get("name", key.title()))
        profile = opening_profile_for(team_name)
        start_attrs = baseline_team_attributes()
        segment_offers: dict[str, dict[str, Any]] = {}
        if profile:
            segment_offers = {
                str(seg_key): {
                    "presence": float(row.get("presence", 1.0)),
                    "price_offset": float(row.get("price_offset", 0.0)),
                    "exclusive": bool(row.get("exclusive", False)),
                    "attrs": {str(attr): float(val) for attr, val in (row.get("attrs") or {}).items()},
                }
                for seg_key, row in (profile.get("segments") or {}).items()
            }
        firm = FirmState(
            key=key, name=team_name, strategy=strategy,
            ap_version=int(pack.get(operations.SETTING) in operations.PROFILES),
            register=invoice_register.start(pack) if pack.get(operations.SETTING) in operations.CREDIT_PROFILES else None,
            objectives=objectives, err=dict(initial_err),
            attributes=start_attrs,
            opening_profile=str(team_name) if profile else "",
            brand_offsets={},
            segment_offers=segment_offers,
            cost_multiplier=float((profile or {}).get("cost_multiplier", 0.98)),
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


def _baseline_score(pack: dict[str, Any], kpis: dict[str, float],
                    firm_start: dict[str, float]) -> dict[str, Any]:
    """Score the opening position with the same scorecard used for every round.

    There is no separate baseline-only index shift. Teams with identical starting profiles
    receive identical opening indices; distinct opening portfolios can score differently on
    the common scorecard scales and weights.
    """
    return scoring.score_record(pack, kpis, firm_start)


def _baseline_segment_attrs(pack: dict[str, Any], firm: FirmState, segment_key: str) -> tuple[dict[str, float], dict[str, Any]]:
    attrs = dict(firm.attributes or baseline_team_attributes())
    offer = _segment_offer(firm, segment_key)
    for attr, delta in (offer.get("attrs") or {}).items():
        attrs[attr] = clamp(attrs.get(attr, 0.0) + float(delta), 0.0, 1.0)
    price_offset = float(offer.get("price_offset", 0.0))
    if price_offset:
        market = pack["constants"]["market"]
        pf = clamp(1.0 + price_offset, float(market["price_factor_min"]), float(market["price_factor_max"]))
        attrs["price_value"] = clamp(0.50 + (1.0 - pf) * float(market["price_sensitivity"]), 0.0, 1.0)
    return attrs, offer


def _opening_actor_utility(pack: dict[str, Any], seg: dict[str, Any], actor: FirmState,
                           incumbent_scale: float) -> float:
    market = pack["constants"]["market"]
    if actor.is_incumbent:
        return max(0.0, float(market["incumbent_affinity"]) * float(incumbent_scale)
                   * segment_utility(seg, actor.attributes))
    sk = seg["key"]
    if actor.segment_offers:
        offer = _segment_offer(actor, sk)
        presence = float(offer.get("presence", 1.0))
        if presence <= 1e-9:
            return 0.0
        attrs, _ = _baseline_segment_attrs(pack, actor, sk)
        affinity = strategy_affinity(pack, actor, sk)
        return max(0.0, affinity * segment_utility(seg, attrs) * presence
                   + (0.10 if offer.get("exclusive") else 0.0))
    affinity = strategy_affinity(pack, actor, sk)
    return max(0.0, affinity * segment_utility(seg, actor.attributes))


def _initialize_baseline(section: SectionState) -> None:
    pack = section.pack
    actors = section.all_actors()
    market = pack["constants"]["market"]
    total_potential = 0.0
    potential_by_seg: dict[str, float] = {}
    for seg in pack["segments"]:
        potential = segment_potential(pack, seg, 1)
        potential_by_seg[seg["key"]] = potential
        total_potential += potential
    profiled = any(team.opening_profile for team in section.teams)
    if profiled:
        def _incumbent_share(scale: float) -> float:
            combined = 0.0
            for seg in pack["segments"]:
                utils = {actor.key: _opening_actor_utility(pack, seg, actor, scale) for actor in actors}
                choices_seg = normalize_utilities(utils, float(seg["beta"]))
                combined += potential_by_seg[seg["key"]] * sum(
                    choices_seg.get(inc.key, 0.0) for inc in section.incumbents)
            return combined / total_potential if total_potential else 0.0

        lo, hi = 0.0, 2.0
        for _ in range(60):
            mid = (lo + hi) / 2.0
            if _incumbent_share(mid) < INCUMBENT_OPENING_TARGET_SHARE:
                lo = mid
            else:
                hi = mid
        section.incumbent_opening_scale = (lo + hi) / 2.0
    else:
        section.incumbent_opening_scale = 1.0
    raw_utils: dict[str, dict[str, float]] = {actor.key: {} for actor in actors}
    choices: dict[str, dict[str, float]] = {actor.key: {} for actor in actors}
    for seg in pack["segments"]:
        sk = seg["key"]
        present_utils: dict[str, float] = {}
        for actor in actors:
            u = _opening_actor_utility(pack, seg, actor, section.incumbent_opening_scale)
            raw_utils[actor.key][sk] = u
            present_utils[actor.key] = u
        normalized = normalize_utilities(present_utils, float(seg["beta"]))
        for actor in actors:
            choices[actor.key][sk] = float(normalized.get(actor.key, 0.0))
    section.prev_potential = dict(potential_by_seg)
    section.prev_utilities = {actor.key: {seg["key"]: raw_utils[actor.key].get(seg["key"], 0.0)
                                          for seg in pack["segments"]} for actor in actors}
    section.prev_choices = {actor.key: {seg["key"]: choices[actor.key].get(seg["key"], 0.0)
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
        team.start_shares = {seg["key"]: float(section.prev_shares[team.key][seg["key"]])
                             for seg in pack["segments"]}
        team.start_demand_by_segment = {
            seg["key"]: float(potential_by_seg[seg["key"]] * section.prev_shares[team.key][seg["key"]])
            for seg in pack["segments"]
        }
        price_factors = {}
        for seg in pack["segments"]:
            offer = _segment_offer(team, seg["key"]) if team.segment_offers else {}
            price_factors[seg["key"]] = clamp(
                1.0 + float(offer.get("price_offset", 0.0)),
                float(market["price_factor_min"]), float(market["price_factor_max"]),
            ) if team.segment_offers else 1.0
        avg_price_factor = (
            sum(team.start_demand_by_segment[seg["key"]] * price_factors[seg["key"]]
                for seg in pack["segments"]) / baseline_demand
            if baseline_demand > 1e-9 else 1.0
        )
        team.start_revenue = baseline_demand * float(market["reference_price"]) * avg_price_factor
        team.last_demand = baseline_demand
        initial_dq = sum(max(0.3, 1.0 - 2.0 * value) for value in team.err.values()) / len(team.err)
        team.baseline_kpis = baseline_team_kpis(pack, team, initial_dq)
        demand = max(1.0, baseline_demand)
        c = pack["constants"]["plant"]
        cm = float(team.cost_multiplier)
        revenue = demand * float(market["reference_price"]) * avg_price_factor
        materials = demand * float(c["base_material_cost"]) / float(c["yield_base"]) * cm
        conversion = (float(c["conversion_fixed"]) + float(c["downtime_cost"]) * (1.0 - 0.93)) * cm
        unit_run_base = float(c["unit_run_base"]) * cm
        op = revenue - materials - conversion - unit_run_base
        team.baseline_kpis["op_margin"] = op / revenue if revenue else 0.0
        team.baseline_kpis["cost_kwh"] = (materials + conversion) / demand * 1000.0
        team.baseline_score = _baseline_score(pack, team.baseline_kpis, _firm_start(team))
    # Align the opening baseline with the deterministic no-decision opening round for
    # every section. Teams with identical starting profiles receive the same index, and
    # an empty first close uses the same scoring basis without a baseline-only shift.
    probe = copy.deepcopy(section)
    opening_records = _run_round_impl(probe, {}, external_effects=None)
    for team in section.teams:
        record = opening_records[team.key]
        team.baseline_kpis = dict(record["kpis"])
        team.baseline_score = _baseline_score(pack, team.baseline_kpis, _firm_start(team))
        team.baseline_snapshot = _opening_snapshot(record)


_OPENING_SNAPSHOT_KEYS = (
    "firm_score", "perspectives", "kpis", "kpi_indices", "share", "shares",
    "demand_by_segment", "revenue", "operating_profit", "income_statement",
    "balance_sheet", "cash_flow", "units", "suppliers", "supplier_evidence",
    "rank", "competitive_advantage", "perspective_ranks", "ops", "budget_left",
    "kpi_contributions", "value_ledger",
)


def _opening_snapshot(record: dict[str, Any]) -> dict[str, Any]:
    """Compact opening-position record shown on the Dashboard before round 1 closes."""
    return copy.deepcopy({key: record[key] for key in _OPENING_SNAPSHOT_KEYS if key in record})


def _firm_start(firm: FirmState) -> dict[str, float]:
    return {"share": firm.start_share, "revenue": firm.start_revenue}


# ---------------------------------------------------------------------------
# Decision application
# ---------------------------------------------------------------------------

def _post(firm: FirmState, round_no: int, description: str, lines: list[tuple[str, float]],
          flow: str, category: str = "other") -> None:
    firm.ledger.post(round_no, description, lines, flow, category)


def _option_by_key(pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = pack["options"]
    if isinstance(raw, dict):
        return raw
    return {row["key"]: row for row in raw}


def gate_ok(gate: Any, objectives: list[str]) -> bool:
    """Objective gate supports the prototype string and the production all_of/any_of map."""
    if not gate:
        return True
    selected = set(objectives or [])
    if isinstance(gate, str):
        return gate in selected
    if isinstance(gate, dict):
        all_of = list(gate.get("all_of") or [])
        any_of = list(gate.get("any_of") or [])
        if all_of and not set(all_of) <= selected:
            return False
        if any_of and not (set(any_of) & selected):
            return False
        return True
    return False


def _gate_label(gate: Any) -> str:
    if isinstance(gate, str):
        return gate.replace("_", " ")
    if isinstance(gate, dict):
        keys = list(gate.get("any_of") or gate.get("all_of") or [])
        return " or ".join(key.replace("_", " ") for key in keys)
    return ""


def _check_unlock(pack: dict[str, Any], firm: FirmState, option: dict[str, Any], round_no: int) -> None:
    gate = option.get("objective_gate")
    if gate and not gate_ok(gate, firm.objectives):
        raise DecisionError(f"{firm.name} R{round_no}: {option['name']} needs IS objective {_gate_label(gate)}")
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


def _training_profile(pack: dict[str, Any], decision: dict[str, Any]) -> tuple[float, float]:
    """Return (cost_multiplier, effect_multiplier) for optional rich training fields."""
    names = ("training_format", "training_provider", "training_hours", "training_practice", "training_coach")
    if not any(name in decision for name in names):
        return 1.0, 1.0
    fields = pack.get("training_profile") or {}
    if not fields:
        return 1.0, 1.0
    base = fields["baseline"]
    fmt = fields["formats"][decision.get("training_format", base["format"])]
    provider = fields["providers"][decision.get("training_provider", base["provider"])]
    hours = decision.get("training_hours", base["hours"])
    practice = decision.get("training_practice", base["practice"])
    coach = decision.get("training_coach", base["coach"])
    weights = fields["weights"]
    depth_effect = (1.0 + weights["hours_effect"] * (hours - base["hours"])
                    + weights["practice_effect"] * (practice - base["practice"])
                    + weights["coach_effect"] * (coach - base["coach"]))
    depth_cost = (1.0 + weights["hours_cost"] * (hours - base["hours"])
                  + weights["practice_cost"] * (practice - base["practice"])
                  + weights["coach_cost"] * (coach - base["coach"]))
    effect = float(fmt["effect_multiplier"]) * float(provider["effect_multiplier"]) * depth_effect
    cost = float(fmt["cost_multiplier"]) * float(provider["cost_multiplier"]) * depth_cost
    effect = max(fields["effect_min"], min(fields["effect_cap"], effect))
    cost = max(fields["cost_min"], min(fields["cost_cap"], cost))
    return cost, effect


def _normalize_decision(decision: dict[str, Any]) -> dict[str, Any]:
    """Accept both the prototype op-style decisions and runtime.model_decisions output."""
    if "op" in decision:
        return dict(decision)
    d = decision
    if "implementation" in d:
        return dict(d["implementation"], op="implementation")
    for key in ("guide_access", "collections", "stock_count", "ap_staff", "ap_parallel", "ap_lifecycle"):
        if key in d:
            return {"op": key, "choice": d[key], "host": d.get("host")}
    if "ap_route" in d:
        return {"op": "ap_route", "choice": d["ap_route"]}
    if "ap_transfer" in d:
        return {"op": "ap_transfer", "choice": d["ap_transfer"], "host": d.get("host")}
    if "ap_policy" in d:
        return {"op": "ap_policy", "choice": d["ap_policy"]}
    if "buy" in d:
        item = {
            "op": "buy", "option": d["buy"],
            "rollout": d.get("rollout", "role"), "train": float(d.get("train", 1.0)),
            "licences": float(d.get("licences", 1.0)), "cutover": d.get("cutover", "phased"),
            "addons": dict(d.get("addons") or {}),
        }
        for src, dst in (("rollout_redesign", "redesign"), ("rollout_rights", "rights"),
                         ("rollout_sponsor", "sponsor"), ("rollout_power_users", "power_users"),
                         ("rollout_incentives", "incentives"), ("rollout_project_team", "project_team")):
            item[dst] = int(d.get(src, d.get(dst, 0)) or 0)
        if d.get("tier"):
            item["tier"] = d["tier"]
        for field in ("training_format", "training_provider", "training_hours", "training_practice", "training_coach"):
            if d.get(field) is not None:
                item[field] = d[field]
        return item
    if "strategy" in d:
        return dict(op="strategy", **{k: d[k] for k in ("strategy", "focus_segment", "assurance_launch") if k in d})
    if "bsc" in d:
        return {"op": "bsc", "bsc": d["bsc"]}
    if "objectives" in d:
        return {"op": "objectives", "objectives": list(d.get("objectives") or [])}
    if "hire" in d:
        return {"op": "hire", "kind": d["hire"], "units": int(d.get("n", d.get("units", 1)))}
    for action in ("govern", "cleanse", "audit"):
        if action in d:
            return {"op": "data", "action": action, "entity": d[action]}
    if "existing_training" in d:
        item = {"op": "train_existing", "target": d["existing_training"], "train": float(d.get("train", 1.0))}
        for field in ("training_format", "training_provider", "training_hours", "training_practice", "training_coach"):
            if d.get(field) is not None:
                item[field] = d[field]
        return item
    if "program" in d:
        item = {"op": "program", "program": d["program"]}
        if d.get("target"):
            item["target"] = d["target"]
        return item
    raise DecisionError(f"unknown decision shape: {sorted(d)}")


def _program_spec(pack: dict[str, Any], key: str) -> dict[str, Any] | None:
    if key in (pack.get("programs") or {}):
        return pack["programs"][key]
    return (pack["constants"].get("programs") or {}).get(key)


def _active_program_rows(pack: dict[str, Any], firm: FirmState, round_no: int) -> list[dict[str, Any]]:
    rows = []
    for row in firm.programs:
        if int(row["active_from"]) <= round_no <= int(row["active_to"]):
            spec = _program_spec(pack, row["program"]) or {}
            rows.append({**spec, **row})
    return rows


def _program_effect(pack: dict[str, Any], firm: FirmState, round_no: int, field: str,
                    target: str | None = None, target_kind: str | None = None) -> float:
    total = 0.0
    for row in _active_program_rows(pack, firm, round_no):
        if target_kind is not None and row.get("target_kind", "none") != target_kind:
            continue
        if target is not None and row.get("target") not in (None, target):
            continue
        total += float(row.get(field, 0.0) or 0.0)
    return total


def _active_programs(firm: FirmState, round_no: int) -> dict[str, bool]:
    out: dict[str, bool] = {}
    for row in firm.programs:
        if int(row["active_from"]) <= round_no <= int(row["active_to"]):
            out[row["program"]] = True
    return out


def _apply_team_decisions(pack: dict[str, Any], firm: FirmState, round_no: int,
                          decisions: list[dict[str, Any]]) -> dict[str, Any]:
    """Apply one team's round decisions of this round (atomic refusal)."""
    c = pack["constants"]
    opt_map = _option_by_key(pack)
    decisions = [_normalize_decision(d) for d in decisions]
    trace: dict[str, Any] = {"spent": 0.0, "buys": [], "data_actions": [], "programs": [],
                             "hires": [], "strategy_change_cost": 0.0, "objective_change_cost": 0.0,
                             "training_existing_cost": 0.0, "cleanse_cost": 0.0, "audit_cost": 0.0}
    spent = 0.0
    grant = float(c["finance"]["transformation_budget_per_round"]) if round_no > 0 else 0.0
    firm.budget_left += grant
    _post(firm, round_no, "Board transformation grant", [("cash", grant), ("contributed_capital", -grant)],
          "financing", "transformation_grant")

    cards = [d.get("bsc") for d in decisions if d.get("op") == "bsc"]
    if cards:
        if not 1 <= round_no < scorecard_weights.LOCK_ROUND:
            raise DecisionError("Scorecard weights are locked from round 3.")
        if len(cards) != 1:
            raise DecisionError("Choose one scorecard with four whole percentages totaling 100.")
        if not scorecard_weights.valid(cards[0]):
            raise DecisionError(scorecard_weights.ERROR)
        firm.bsc = dict(cards[0])
        trace["bsc"] = dict(firm.bsc)
    strategies = [d for d in decisions if d.get("op") == "strategy"]
    objectives_dec = [d for d in decisions if d.get("op") == "objectives"]
    data_decisions = [d for d in decisions if d.get("op") == "data"]
    train_decisions = [d for d in decisions if d.get("op") == "train_existing"]
    hire_decisions = [d for d in decisions if d.get("op") == "hire"]
    program_decisions = [d for d in decisions if d.get("op") == "program"]
    buy_decisions = [d for d in decisions if d.get("op") == "buy"]
    unknown = {d.get("op") for d in decisions} - {"bsc", "strategy", "objectives", "data", "train_existing",
                                                  "hire", "program", "buy", "ap_policy", "ap_transfer", "ap_route", "guide_access", "collections", "stock_count", "ap_staff", "ap_parallel", "ap_lifecycle", "implementation"}
    events = implementation.apply(firm, round_no, decisions, pack.get(implementation.SETTING))
    if events:
        trace["implementations"] = events
        cost = sum(e["fee_cents"] for e in events) / invoice_register.SCALE
        spent += cost
        _post(firm, round_no, "Application implementation", [("change_expense", cost), ("cash", -cost)],
              "operating", "implementation")
    access = [d.get("choice") for d in decisions if d.get("op") == "guide_access"]
    if access:
        if (pack.get(operations.SETTING) not in operations.PEOPLE_PROFILES or len(access) != 1
                or access[0] not in productivity.ACCESS):
            raise DecisionError("Choose one guide access policy in the productivity pilot.")
        firm.register["guide_access"] = access[0]
    policies = [d.get("choice") for d in decisions if d.get("op") == "collections"]
    if policies:
        if (pack.get(operations.SETTING) not in operations.SALES_PROFILES or len(policies) != 1
                or policies[0] not in ("standard", "followup")):
            raise DecisionError("Select one collection policy in the order to cash pilot.")
        firm.register["sales"]["policy"] = policies[0]
    counts = [d.get("choice") for d in decisions if d.get("op") == "stock_count"]
    if counts:
        if pack.get(operations.SETTING) not in operations.STOCK_PROFILES or counts != ["count"]:
            raise DecisionError("Choose one physical count in the inventory pilot.")
        trace["stock_count"] = True
    routes = [d.get("choice") for d in decisions if d.get("op") == "ap_route"]
    if routes:
        if pack.get(operations.SETTING) not in operations.DELIVERY_PROFILES or len(routes) != 1 or routes[0] not in ("auto", "manual"):
            raise DecisionError("Choose one supported receipt route")
        firm.register["delivery"]["route"] = routes[0]
    transfers = [d for d in decisions if d.get("op") == "ap_transfer"]
    if pack.get(operations.SETTING) in operations.WORKFORCE_PROFILES:
        plan, check = ap_migration.plan(firm, round_no, decisions)
        if plan:
            trace["ap_plan"] = plan
            if check:
                trace["ap_transfer"] = check
            cost = (plan["fee"] + plan["retention_cost"]) / invoice_register.SCALE
            spent += cost
            if cost:
                _post(firm, round_no, "AP migration and standby", [("change_expense", cost), ("cash", -cost)],
                      "operating", "ap_migration")
    elif any(d.get("op") in ("ap_staff", "ap_parallel", "ap_lifecycle") for d in decisions):
        raise DecisionError("These decisions require the Finance staffing pilot")
    elif transfers:
        if len(transfers) != 1 or pack.get(operations.SETTING) not in operations.CREDIT_PROFILES:
            raise DecisionError("Choose one invoice destination in the credit pilot")
        target, host = transfers[0].get("choice"), transfers[0].get("host")
        trace["ap_transfer"] = invoice_register.authorize(firm, round_no, target)
        if pack.get(operations.SETTING) in operations.DELIVERY_PROFILES:
            trace["ap_transfer"]["host"] = receipt_delivery.place(firm, round_no, target, host)
        elif host is not None:
            raise DecisionError("This section does not support host placement")
        cost = trace["ap_transfer"]["fee"] / invoice_register.SCALE
        spent += cost
        _post(firm, round_no, "Invoice migration", [("change_expense", cost), ("cash", -cost)],
              "operating", "ap_transfer")
    policies = [d.get("choice") for d in decisions if d.get("op") == "ap_policy"]
    if policies:
        if firm.ap_version != 1 or len(policies) != 1 or policies[0] not in payables.POLICIES:
            raise DecisionError("Choose one supported invoice policy")
        firm.ap_policy = policies[0]
    if unknown:
        raise DecisionError(f"{firm.name} R{round_no}: unknown decision op(s) {sorted(unknown)}")
    if len(strategies) > 1 or len(objectives_dec) > 1:
        raise DecisionError(f"{firm.name} R{round_no}: save at most one strategy/objectives decision")

    rule_s = c["strategy"]
    rule_o = c["objectives"]

    for dec in strategies:
        new_strategy = dec.get("strategy")
        if new_strategy not in pack["strategies"]:
            raise DecisionError(f"{firm.name} R{round_no}: unknown strategy {new_strategy}")
        target = firm.focus_segment if new_strategy == "focus_strategy" else None
        if "focus_segment" in dec:
            target = dec["focus_segment"]
            if (not pack.get(operations.COMMITMENTS) or new_strategy != "focus_strategy"
                    or target not in [s["key"] for s in pack["segments"]]
                    or firm.segment_offers.get(target, {}).get("presence", 1) <= 0):
                raise DecisionError("Select a reachable market segment under Focus.")
            trace["focus_segment"] = target
        launch = firm.assurance_launch if new_strategy == "differentiation" else "full"
        if "assurance_launch" in dec:
            launch = dec["assurance_launch"]
            if (not pack.get(operations.PLANNING) or new_strategy != "differentiation"
                    or launch not in ("full", "staged", "capacity")
                    or (launch == "capacity" and not pack.get(operations.COMMERCIAL))):
                raise DecisionError("Select an available assurance launch under Differentiation.")
            trace["assurance_launch"] = launch
        if new_strategy != firm.strategy or firm.focus_segment != target or firm.assurance_launch != launch:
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
            firm.assurance_launch = launch
            firm.focus_segment = target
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

    cleanse_cost = 0.0
    for entity in sorted(firm.cleansing):
        if firm.err.get(entity, 0.0) > float(c["data"]["cleanse_stop"]):
            cleanse_cost += float(c["data"]["cleanse_cost"])
    if cleanse_cost:
        spent += cleanse_cost
        trace["cleanse_cost"] = cleanse_cost
        _post(firm, round_no, "Data cleansing", [("change_expense", cleanse_cost), ("cash", -cleanse_cost)],
              "operating", "cleanse")

    # Existing-system / existing-application training (any baseline target or bought option).
    baseline_targets = pack.get("baseline_targets") or {}
    licensed_training = pack.get(operations.SETTING) == operations.CONTROL_PROFILE
    seen_training: set[str] = set()
    trace["training_targets"] = []
    for dec in train_decisions:
        target = dec.get("target")
        if target in opt_map:
            units = [u for u, w in opt_map[target]["unit_scope"].items() if float(w) > 0]
        elif target in baseline_targets:
            units = list(baseline_targets[target])
        else:
            raise DecisionError(f"{firm.name} R{round_no}: unknown existing training target {target}")
        if target in seen_training:
            raise DecisionError(f"{firm.name} R{round_no}: train {target} at most once per round")
        seen_training.add(target)
        train_share = clamp(float(dec.get("train", 1.0)))
        if train_share <= 0:
            raise DecisionError(f"{firm.name} R{round_no}: training share must be positive")
        cost_mult, effect_mult = _training_profile(pack, dec)
        effective_train = clamp(train_share * effect_mult)
        users = sum(float(pack["unit_groups"][u]["users"]) for u in units if u in pack["unit_groups"])
        if licensed_training and target in opt_map:
            option = firm.options.get(target)
            if option is None:
                raise DecisionError(f"{firm.name} R{round_no}: purchase {target} before retraining")
            users = training_audience.licensed_users(pack, option.unit_scope, option.licences)
        cost = float(c["training"]["existing_per_user"]) * users * train_share * cost_mult
        spent += cost
        trace["training_existing_cost"] += cost
        firm.train_existing_targets[target] = max(firm.train_existing_targets.get(target, 0.0), effective_train)
        firm.train_existing = max(firm.train_existing, effective_train)
        trace["training_targets"].append({"target": target, "train": effective_train, "cost": cost, "units": units})
        _post(firm, round_no, f"Train existing {target}",
              [("change_expense", cost), ("cash", -cost)], "operating", "training_existing")

    # Hires: every production role is accepted; recurring cost is charged in the recurring step.
    for dec in hire_decisions:
        kind = dec.get("kind")
        units = int(dec.get("units", 1))
        if kind not in pack["hires"] or units <= 0:
            raise DecisionError(f"{firm.name} R{round_no}: unknown hire role {kind} or invalid count")
        firm.hires[kind] = firm.hires.get(kind, 0) + units
        firm.support_hires = firm.hires.get("support", 0)
        trace["hires"].append({"kind": kind, "units": units})

    # Programmes: stored one round before their active window.
    max_programs = int(c.get("programs_max_per_round", 2))
    if len(program_decisions) > max_programs:
        raise DecisionError(f"{firm.name} R{round_no}: commit at most {max_programs} programs per round")
    seen_programs: set[str] = set()
    for dec in program_decisions:
        program_key = dec.get("program")
        if program_key in seen_programs:
            raise DecisionError(f"{firm.name} R{round_no}: buy the same program at most once per round")
        seen_programs.add(program_key)
    for dec in program_decisions:
        program = dec.get("program")
        spec = _program_spec(pack, program)
        if not spec:
            raise DecisionError(f"{firm.name} R{round_no}: unknown program {program}")
        target = dec.get("target")
        target_kind = spec.get("target_kind", "none")
        if target_kind == "none":
            target = None
        elif target_kind == "unit" and target not in pack["unit_groups"]:
            raise DecisionError(f"{firm.name} R{round_no}: program {program} needs a unit target")
        elif target_kind == "golive" and target not in opt_map:
            raise DecisionError(f"{firm.name} R{round_no}: program {program} needs an option target")
        cost = float(spec["cost"])
        spent += cost
        trace["programs"].append(program)
        _post(firm, round_no, f"Program {program}", [("change_expense", cost), ("cash", -cost)],
              "operating", "program")
        active_from = round_no + 1
        active_rounds = int(spec.get("active_rounds", spec.get("duration_rounds", 1)))
        firm.programs.append({"program": program, "target": target, "active_from": active_from,
                              "active_to": active_from + active_rounds - 1, "cost": cost})

    active_rows = _active_program_rows(pack, firm, round_no)
    lead_reduction = sum(int(row.get("lead_reduction", 0) or 0) for row in active_rows)
    tech_college_active = bool(lead_reduction) or any(row.get("program") == "technical_college_partnership" for row in active_rows)
    change_sprint_active = any(row.get("program") == "change_sprint" for row in active_rows)

    tiers = pack.get("tiers") or {}
    bought_now: set[str] = set()
    for dec in buy_decisions:
        key = dec.get("option")
        operations.check_purchase(pack, key, dec.get("addons", {}))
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
        tier = dec.get("tier", "standard")
        if tiers and tier not in tiers:
            raise DecisionError(f"{firm.name} R{round_no}: invalid tier {tier}")
        tier_cost = float(tiers.get(tier, {}).get("cost_multiplier", 1.0))
        tier_effect = float(tiers.get(tier, {}).get("effect_multiplier", 1.0))
        raw_train = clamp(float(dec.get("train", 1.0)))
        if raw_train <= 0:
            raise DecisionError(f"{firm.name} R{round_no}: buy training share must be positive")
        training_cost_mult, training_effect = _training_profile(pack, dec)
        effective_train = clamp(raw_train * training_effect)
        if licensed_training and rollout == "none":
            effective_train = 0.0
        licences = clamp(float(dec.get("licences", 1.0)))
        redesign = int(clamp(dec.get("redesign", 0), 0, 100))
        rights = int(clamp(dec.get("rights", 0), 0, 100))
        sponsor = int(clamp(dec.get("sponsor", 0), 0, 100))
        power_users = int(clamp(dec.get("power_users", 0), 0, 100))
        incentives = int(clamp(dec.get("incentives", 0), 0, 100))
        project_team = int(clamp(dec.get("project_team", 0), 0, 100))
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
        gross = (float(option["capex"]) * float(c["training"]["cutover_capex_multiplier"][cutover])
                 + addon_capex) * tier_cost
        n_installments = max(1, int(option["lead"]))
        installment = gross / n_installments
        units_scope = {k: float(v) for k, v in option["unit_scope"].items()}
        if licensed_training:
            pool_users = training_audience.licensed_users(pack, units_scope, licences)
        else:
            base_pool = sum(units_scope.get(u, 0.0) * float(pack["unit_groups"][u]["users"])
                            for u in pack["unit_groups"])
            pool_users = base_pool * licences
        training_cost = (float(c["training"]["rollout_cost_per_user"][rollout]) * pool_users
                         * raw_train * training_cost_mult)
        rollout_assets = c["rollout_assets"]
        project_cost_max = float((pack.get("rollout_asset_costs") or {}).get("project_team",
                                 rollout_assets.get("project_team", 0.25)))
        rollout_cost = (redesign / 100.0 * float(rollout_assets["redesign"])
                        + rights / 100.0 * float(rollout_assets["rights"])
                        + project_team / 100.0 * project_cost_max
                        + sponsor / 100.0 * float(rollout_assets["sponsor"])
                        + power_users / 100.0 * float(rollout_assets["power_users"])
                        + incentives / 100.0 * float(rollout_assets["incentives"]))
        lead = max(1, int(option["lead"]) - lead_reduction)
        go_live = round_no + lead
        spent += installment + training_cost + rollout_cost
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
            it_opex=(float(option["opex"]) + addon_opex) * tier_cost, addon_caps=addon_caps,
            rollout=rollout, cutover=cutover, train=effective_train,
            redesign=redesign, rights=rights, sponsor=sponsor,
            power_users=power_users, incentives=incentives, addons=addons_req,
            service_life=int(option.get("service_life", c["finance"]["service_life_default"])),
            family_mix={k: float(v) for k, v in option["family_mix"].items()},
            caps={k: float(v) for k, v in option["caps"].items()},
            change_load=float(option["change_load"]), unit_scope=units_scope,
            depreciation_per_round=gross / int(option.get("service_life", c["finance"]["service_life_default"])),
            licences=licences, tier=tier, project_team=project_team,
            tier_effect=tier_effect, training_cost_multiplier=training_cost_mult,
        )
        firm.options[key] = option_state
        bought_now.add(key)
        trace["buys"].append({
            "option": key, "go_live": go_live, "gross_cost": gross, "first_installment": installment,
            "training_cost": training_cost, "rollout_cost": rollout_cost, "it_opex": option_state.it_opex,
            "rollout": rollout, "cutover": cutover, "train": effective_train, "raw_train": raw_train,
            "tier": tier, "licences": licences, "project_team": project_team,
            "redesign": redesign, "rights": rights, "sponsor": sponsor,
            "power_users": power_users, "incentives": incentives, "addons": addons_req,
            "training_cost_multiplier": training_cost_mult, "training_effect_multiplier": training_effect,
        })

    for option in firm.options.values():
        if option.purchased_round < round_no and option.pending_rounds > 0:
            amount = option.pending_installment
            spent += amount
            _post(firm, round_no, f"Capex installment {option.key}",
                  [("capex_payable", amount), ("cash", -amount)], "investing", "capex_payment")
            option.pending_rounds -= 1
    staff_cost = 0.0
    for kind, count in firm.hires.items():
        row = pack["hires"].get(kind) or {}
        staff_cost += float(row.get("cost", 0.0)) * count
    if staff_cost:
        spent += staff_cost
        _post(firm, round_no, "Staff hires",
              [("it_opex", staff_cost), ("cash", -staff_cost)], "operating", "hires")
    live_option_opex = 0.0
    for option in firm.live_options(round_no):
        live_option_opex += option.it_opex
    if live_option_opex:
        spent += live_option_opex
        _post(firm, round_no, "IT operating costs",
              [("it_opex", live_option_opex), ("cash", -live_option_opex)],
              "operating", "it_opex")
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
    trace["support_cost"] = staff_cost
    return trace


# ---------------------------------------------------------------------------
# Data quality
# ---------------------------------------------------------------------------

def _apply_data_quality(pack: dict[str, Any], firm: FirmState, round_no: int,
                        audits_this_round: set[str], drift_multiplier: float = 1.0,
                        cleanse_factor: float | None = None) -> None:
    c = pack["constants"]["data"]
    drift = float(c["ungoverned_drift"]) * float(drift_multiplier)
    for row in _active_program_rows(pack, firm, round_no):
        multiplier = row.get("governance_drift_multiplier")
        if multiplier is not None:
            drift *= float(multiplier)
    effective_cleanse = float(c["cleanse_factor"]) if cleanse_factor is None else float(cleanse_factor)
    for entity, error in list(firm.err.items()):
        value = float(error)
        if entity in audits_this_round:
            value = max(float(c["cleanse_floor"]), value - float(c["audit_error_reduction"]))
        if entity in firm.cleansing and value > float(c["cleanse_stop"]):
            value = max(float(c["cleanse_floor"]), value * effective_cleanse)
        elif entity not in firm.governed and round_no > 1:
            value = min(float(c["error_ceiling"]), value + drift)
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
    alignment_bonus = 0.0
    for row in _active_program_rows(pack, firm, round_no):
        bonus = float(row.get("alignment_bonus", 0.0) or 0.0)
        target = row.get("alignment_objective")
        min_fit = float(row.get("alignment_min_fit", 0.0) or 0.0)
        if bonus and target in firm.objectives and float(strategy["objective_fit"].get(target, 0.0)) >= min_fit:
            alignment_bonus += bonus
    if round_no <= firm.objective_disruption_until:
        objective_mult = 1.0
    else:
        objective_mult = clamp(float(rules_o["objective_mult_base"])
                               + float(rules_o["objective_mult_span"]) * objective_coherence
                               + alignment_bonus, 0.75, 1.25)
    return {"objective_coherence": objective_coherence, "objective_mult": objective_mult,
            "alignment_bonus": alignment_bonus}


def _option_strategy_fit(pack: dict[str, Any], firm: FirmState, option: OptionState) -> float:
    strategy = pack["strategies"][firm.strategy]
    weights = {k: float(v) for k, v in strategy["family_weights"].items()}
    max_weight = max(weights.values()) if weights else 1.0
    fit = sum(option.family_mix.get(family, 0.0) * weight for family, weight in weights.items())
    return clamp(fit / max_weight if max_weight else 0.0, 0.0, 1.0)


def _combined_option_multiplier(pack: dict[str, Any], firm: FirmState, option: OptionState,
                                objective_mult: float, round_no: int) -> tuple[float, float]:
    if pack.get(operations.FAMILY_PRIORITIES):
        return family_priorities.multiplier(
            family_priorities.role(firm.strategy, option.key), objective_mult,
            round_no <= firm.strategy_disruption_until)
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


def _support_ratio(pack: dict[str, Any], firm: FirmState, round_no: int, project_minutes: int = 0) -> tuple[float, float, float]:
    c = pack["constants"]["support"]
    hours = float(c["base_hours"])
    for kind, count in firm.hires.items():
        row = pack["hires"].get(kind) or {}
        hours += float(row.get("support_hours", 0.0) or 0.0) * count
    if not firm.hires and firm.support_hires:
        hours += float(c.get("hours_per_support_hire", 400)) * firm.support_hires
    project_hours = float((pack["constants"].get("rollout_assets") or {}).get("project_team_support_hours", 80))
    for option in firm.live_options(round_no):
        if (pack.get(operations.WORKLOAD_HOSTS) and option.key in receipt_delivery.HOSTS
                and implementation.operating_age(firm, option, round_no) is None):
            continue
        if option.project_team:
            hours += option.project_team / 100.0 * project_hours
    need = project_minutes / 60
    for option in firm.live_options(round_no):
        age = implementation.operating_age(firm, option, round_no)
        if age is None:
            # Commissioned equipment and software still need maintenance.
            need += training_audience.licensed_users(pack, option.unit_scope, option.licences) * 0.05 * 0.30
            continue
        if pack.get(operations.SETTING) == operations.CONTROL_PROFILE:
            users = training_audience.support_users(pack, firm, option, 0.15 if age < 2 else 0.05)
            need += users * (1.0 if age < 2 else 0.30)
            continue
        pool = sum(option.unit_scope.get(u, 0.0) * float(pack["unit_groups"][u]["users"])
                   for u in option.unit_scope if u in pack["unit_groups"])
        prev_adoptions = [float(firm.unit_state[u].get("adoption", 0.0))
                          for u in option.unit_scope if option.unit_scope[u] > 0]
        avg_prev = sum(prev_adoptions) / len(prev_adoptions) if prev_adoptions else 0.0
        usage = max(avg_prev, 0.15 if age < 2 else 0.05)
        need += pool * usage * (1.0 if age < 2 else 0.30)
    ratio = min(1.0, hours / need) if need > 1e-9 else 1.0
    return ratio, hours, need


def _internal_market(pack: dict[str, Any], firm: FirmState, round_no: int,
                     cap_offer: dict[str, float], support_ratio: float,
                     program_flags: dict[str, bool] | None = None,
                     external_effects: dict[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, float]]:
    c = pack["constants"]["change"]
    effects = external_effects or {}
    active_rows = _active_program_rows(pack, firm, round_no)
    hire_capacity_bonus = sum(
        float((pack["hires"].get(kind) or {}).get("change_capacity_bonus", 0.0) or 0.0) * count
        for kind, count in firm.hires.items()
    )
    ext_capacity = effects.get("change_capacity_bonus", 0.0) or 0.0
    ext_trust = effects.get("unit_trust_delta", 0.0) or 0.0
    ext_adoption = effects.get("unit_adoption_delta", 0.0) or 0.0
    unit_records: dict[str, Any] = {}
    realized_by_unit: dict[str, float] = {}
    trained = {
        opt.key: training_audience.effective_share(opt, firm.train_existing_targets)
        if pack.get(operations.SETTING) == operations.CONTROL_PROFILE else opt.train
        for opt in firm.live_options(round_no)
    }
    ages = {o.key: implementation.operating_age(firm, o, round_no) for o in firm.live_options(round_no)}
    appeal_w = c.get("appeal_weights") or {"fit": 0.40, "ease": 0.25, "trust": 0.15, "switching": 0.20}
    for unit_key, unit in pack["unit_groups"].items():
        users = float(unit["users"])
        serving = [opt for opt in firm.live_options(round_no) if ages[opt.key] is not None and opt.unit_scope.get(unit_key, 0.0) > 0]
        change_load = 0.0
        for opt in serving:
            age = ages[opt.key]
            if age is not None and age <= 1:
                relief = min(0.35, 0.12 * opt.power_users / 100.0 + 0.08 * opt.sponsor / 100.0
                             + 0.05 * opt.incentives / 100.0 + 0.06 * opt.project_team / 100.0)
                change_load += opt.change_load * opt.unit_scope.get(unit_key, 0.0) * (1.0 - relief)
        program_wide_capacity = sum(float(row.get("change_capacity_bonus", 0.0) or 0.0)
                                    for row in active_rows if (row.get("target_kind") or "none") == "none")
        program_unit_capacity = sum(float(row.get("change_capacity_bonus", 0.0) or 0.0)
                                    for row in active_rows
                                    if row.get("target_kind") == "unit" and row.get("target") == unit_key)
        if isinstance(ext_capacity, dict):
            unit_ext_capacity = float(ext_capacity.get(unit_key, 0.0) or 0.0)
        else:
            unit_ext_capacity = float(ext_capacity)
        capacity = float(unit["change_capacity"]) * (
            1.0 + program_wide_capacity + program_unit_capacity + hire_capacity_bonus + unit_ext_capacity
        )
        fatigue = max(0.0, change_load / capacity - 1.0) if capacity else 0.0
        sponsor_avg = 0.0
        incentive_avg = 0.0
        if serving:
            weights_sum = sum(opt.unit_scope.get(unit_key, 0.0) for opt in serving)
            sponsor_avg = sum(opt.unit_scope.get(unit_key, 0.0) * opt.sponsor for opt in serving) / weights_sum
            incentive_avg = sum(opt.unit_scope.get(unit_key, 0.0) * opt.incentives for opt in serving) / weights_sum
        program_trust = sum(float(row.get("trust_bonus", 0.0) or 0.0) for row in active_rows
                            if (row.get("target_kind") or "none") == "none"
                            or (row.get("target_kind") == "unit" and row.get("target") == unit_key))
        trust_delta = (float(ext_trust.get(unit_key, 0.0) or 0.0)
                       if isinstance(ext_trust, dict) else float(ext_trust))
        trust = clamp(0.50 + program_trust + firm.trust_extra + trust_delta
                      + 0.06 * sponsor_avg / 100.0 + 0.02 * incentive_avg / 100.0
                      - float(c["fatigue_trust_slope"]) * fatigue, 0.10, 0.95)
        prefs = pack["unit_cap_prefs"][unit_key]
        fit = clamp(sum(float(w) * cap_offer.get(cap, 0.0) for cap, w in prefs.items()), 0.0, 1.0)
        if serving:
            scope_sum = sum(opt.unit_scope.get(unit_key, 0.0) for opt in serving)
            ease_vals = []
            switch_vals = []
            for opt in serving:
                promo = float(pack["constants"]["training"]["rollout_promotion"][opt.rollout])
                cut_score = float(pack["constants"]["training"]["cutover_price_score"][opt.cutover])
                option_ease = clamp(0.20 + 0.35 * trained[opt.key] + 0.25 * promo + 0.20 * cut_score
                                    + 0.05 * opt.power_users / 100.0 + 0.04 * opt.project_team / 100.0, 0.0, 1.0)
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
        appeal = clamp(
            float(appeal_w.get("fit", 0.40)) * fit
            + float(appeal_w.get("ease", 0.25)) * ease
            + float(appeal_w.get("trust", 0.15)) * trust
            + float(appeal_w.get("switching", 0.20)) * (1.0 - switching), 0.0, 1.0
        ) * has_product
        workaround = float(unit["workaround"])
        beta = float(c["workaround_beta"])
        if appeal > 0:
            target = (appeal ** beta) / (appeal ** beta + workaround ** beta)
        else:
            target = 0.0
        if serving:
            order = {"role": 2, "basic": 1, "none": 0}
            best_rollout = max((opt.rollout for opt in serving), key=lambda r: order.get(r, 0))
            bass_p = float(pack["constants"]["training"]["rollout_bass_p"][best_rollout])
            bass_q = float(pack["constants"]["training"]["rollout_bass_q"][best_rollout])
            scope_sum = sum(opt.unit_scope.get(unit_key, 0.0) for opt in serving)
            avg_train = sum(opt.unit_scope.get(unit_key, 0.0) * trained[opt.key] for opt in serving) / scope_sum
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
            adoption_bonus = sum(float(row.get("adoption_bonus", 0.0) or 0.0) for row in active_rows
                                 if (row.get("target_kind") or "none") == "none"
                                 or (row.get("target_kind") == "unit" and row.get("target") == unit_key))
            if adoption_bonus and target > a_new:
                a_new = min(target, a_new + adoption_bonus * (target - a_new))
        else:
            a_prev = float(firm.unit_state.get(unit_key, {}).get("adoption", 0.0))
            a_new = max(0.0, a_prev - 0.25 * a_prev)
        unit_adoption_delta = (float(ext_adoption.get(unit_key, 0.0) or 0.0)
                               if isinstance(ext_adoption, dict) else float(ext_adoption))
        if unit_adoption_delta:
            a_new = clamp(a_new + unit_adoption_delta, 0.0, 1.0)
        if serving:
            scope_sum = sum(opt.unit_scope.get(unit_key, 0.0) for opt in serving)
            licence_factor = sum(
                opt.unit_scope.get(unit_key, 0.0) * (0.50 + 0.50 * trained[opt.key]) * clamp(opt.licences, 0.0, 1.0)
                for opt in serving
            ) / scope_sum if scope_sum else 0.0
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

def _run_round_impl(section: SectionState, decisions: dict[str, list[dict[str, Any]]],
                    external_effects: dict[str, dict[str, Any]] | None = None) -> dict[str, dict[str, Any]]:
    pack = section.pack
    c = pack["constants"]
    measured_enabled = pack.get(operations.SETTING) in operations.MEASURED_PROFILES
    effects_by_team = external_effects or {}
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
    credit_events = {team.key: invoice_register.prepare(team, t, traces[team.key].get("ap_transfer"))
                     for team in section.teams if team.register}
    deliveries = {}
    if pack.get(operations.SETTING) in operations.DELIVERY_PROFILES:
        for team in section.teams:
            deliveries[team.key] = receipt_delivery.Delivery(
                team, t, traces[team.key].get("ap_transfer"),
                (effects_by_team.get(team.key) or {}).get("receipt_conditions"),
                continuity=pack.get(operations.CONTINUITY, False))
            if pack.get(operations.WORKLOAD_HOSTS) and implementation.STATE in team.register:
                hosting.at_close(team, deliveries[team.key])
    # External-effects hooks (existing 0.8 modules): budget debit, lead slips, cost events, notes.
    for team in section.teams:
        effects = effects_by_team.get(team.key) or {}
        trace = traces[team.key]
        if effects.get("notes"):
            trace["external_notes"] = list(effects["notes"])
        budget_debit = float(effects.get("budget_debit", 0.0) or 0.0)
        if budget_debit:
            if team.budget_left - budget_debit < -1e-7:
                raise DecisionError(
                    f"{team.name} R{t}: over transformation budget by ${-(team.budget_left - budget_debit):.3f}M"
                )
            team.budget_left -= budget_debit
            trace["spent"] = float(trace.get("spent", 0.0)) + budget_debit
            trace["external_budget_debit"] = budget_debit
            _post(team, t, "External transformation charge",
                  [("change_expense", budget_debit), ("cash", -budget_debit)], "operating", "external")
        for opt_key, slip in (effects.get("lead_slip") or {}).items():
            option = team.options.get(opt_key)
            if option is not None and option.go_live > t and int(slip):
                option.go_live += int(slip)
        for event in effects.get("cost_events") or []:
            amount = float(event.get("amount", 0.0) or 0.0)
            if amount <= 0:
                continue
            line = event.get("line", "change_expense")
            if line not in ("change_expense", "it_opex", "unit_run_cost", "fixed_conversion", "inventory_carry", "flex_cost"):
                raise DecisionError(f"unknown external cost line {line}")
            _post(team, t, str(event.get("description") or "External cost"),
                  [(line, amount), ("cash", -amount)], "operating", "external")

    # 2. Data quality update (audits applied this round; external error deltas first)
    for team in section.teams:
        effects = effects_by_team.get(team.key) or {}
        for entity, delta in (effects.get("error_deltas") or {}).items():
            if entity not in team.err:
                raise DecisionError(f"external effect names unknown data entity {entity}")
            team.err[entity] = clamp(team.err[entity] + float(delta), 0.0, float(c["data"]["error_ceiling"]))
        audit_entities = {row["entity"] for row in traces[team.key]["data_actions"] if row["action"] == "audit"}
        _apply_data_quality(
            pack, team, t, audit_entities,
            drift_multiplier=float(effects.get("data_drift_multiplier", 1.0) or 1.0),
            cleanse_factor=effects.get("data_cleanse_factor"),
        )

    # 3. Coherence and effective capability offers
    firmware: dict[str, dict[str, Any]] = {}
    for team in section.teams:
        coh = _coherence(pack, team, t)
        # Support ratio uses previous adoption (documented one-round lag in capacity planning)
        project_minutes = sum(e["minutes"] for e in traces[team.key].get("implementations", []))
        support_ratio, support_hours, support_need = _support_ratio(pack, team, t, project_minutes)
        option_offers: dict[str, dict[str, float]] = {}
        cap_offer: dict[str, float] = {}
        cap_sources: dict[str, str] = {}
        option_meta: dict[str, dict[str, Any]] = {}
        active_rows = _active_program_rows(pack, team, t)
        for opt in team.live_options(t):
            mult, strategy_fit = _combined_option_multiplier(pack, team, opt, coh["objective_mult"], t)
            program_capture = 0.0
            for prow in active_rows:
                bonus = float(prow.get("capture_bonus", 0.0) or 0.0)
                if not bonus:
                    continue
                target_kind = prow.get("target_kind") or "none"
                target = prow.get("target")
                if target_kind == "golive" and target == opt.key:
                    program_capture += bonus
                elif target_kind == "unit" and target in opt.unit_scope:
                    program_capture += bonus * float(opt.unit_scope.get(target, 0.0))
                elif target_kind == "none":
                    program_capture += bonus
            capture = min(1.5, (1.0 + 0.20 * opt.redesign / 100.0 + 0.05 * opt.rights / 100.0)
                          * opt.tier_effect * (1.0 + program_capture))
            offer = {}
            for cap in sorted(set(opt.caps) | set(opt.addon_caps)):
                if pack.get(implementation.SETTING) and not implementation.allowed(team.register, opt.key, cap):
                    continue
                if team.register and cap in operations.AP_ROLES and not (
                    pack.get("enterprise_catalogue") and cap == "supplier_collaboration"
                ):
                    owner = team.register["owner"]
                    if owner == invoice_register.LEGACY or (cap == "ap_three_way_match" and opt.key != owner):
                        continue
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
            if pack.get(operations.FAMILY_PRIORITIES):
                priority = family_priorities.role(team.strategy, opt.key)
                option_meta[opt.key].update(family=family_priorities.FAMILY[opt.key], priority=priority)
                if pack.get(operations.PROCESSES) and opt.key in (*process_rules.CRM, process_rules.MES):
                    # Actual case handling and scheduling replace the extra alignment gain.
                    continue
                if priority != "Primary":
                    continue
            if pack.get(operations.STRATEGIC_ALIGNMENT) and t > 0 and offer:
                match = strategic_alignment.match(pack, team, opt.key, strategy_fit, t, deliveries[team.key])
                if match:
                    option_meta[opt.key]["alignment"] = match
        cap_offer.pop("supplier_collaboration__max", None)
        # Hire capability bonuses add to the effective offer (non-cosmetic for every role).
        for kind, count in team.hires.items():
            row = pack["hires"].get(kind) or {}
            for cap, val in (row.get("capability_bonus") or {}).items():
                cap_offer[cap] = clamp(cap_offer.get(cap, 0.0) + float(val) * count, 0.0, 1.0)
                cap_sources.setdefault(cap, f"hire:{kind}")
        for cap, val in (effects_by_team.get(team.key, {}).get("capability_offer_bonus") or {}).items():
            cap_offer[cap] = clamp(cap_offer.get(cap, 0.0) + float(val), 0.0, 1.0)
            cap_sources.setdefault(cap, "external")
        live_keys = {opt.key for opt in team.live_options(t)}
        operations.restrict(pack, cap_offer, cap_sources, live_keys)
        # Internal unit market
        program_flags = {
            "change_sprint": bool(traces[team.key].get("change_sprint_active")),
            "technical_college_partnership": bool(traces[team.key].get("tech_college_active")),
            "active": [row.get("program") for row in active_rows],
        }
        unit_records, realized_by_unit = _internal_market(
            pack, team, t, cap_offer, support_ratio, program_flags, effects_by_team.get(team.key)
        )
        # Effective capability E = cap offer x adoption weight across units that value the cap
        E: dict[str, float] = {}
        total_users = sum(float(u["users"]) for u in pack["unit_groups"].values())
        avg_adoption = sum(realized_by_unit[u] * float(pack["unit_groups"][u]["users"])
                           for u in pack["unit_groups"]) / total_users if total_users else 0.0
        for cap, offer_value in cap_offer.items():
            source = cap_sources.get(cap)
            weights_sum = 0.0
            adoption_weighted = 0.0
            if source in team.options:
                scope = team.options[source].unit_scope
                for unit_key, scope_w in scope.items():
                    prefs = pack["unit_cap_prefs"].get(unit_key) or {}
                    w = float(scope_w) * (float(prefs.get(cap, 0.0)) + 0.10)
                    if w > 0:
                        weights_sum += w
                        adoption_weighted += w * realized_by_unit.get(unit_key, 0.0)
            if weights_sum <= 0:
                for unit_key, prefs in pack["unit_cap_prefs"].items():
                    w = float(prefs.get(cap, 0.0))
                    if w > 0:
                        weights_sum += w
                        adoption_weighted += w * realized_by_unit.get(unit_key, 0.0)
            adoption_weight = adoption_weighted / weights_sum if weights_sum > 0 else avg_adoption
            E[cap] = clamp(offer_value * adoption_weight, 0.0, 1.0)
            match = option_meta.get(source, {}).get("alignment")
            if match:
                own = option_offers[source].get(cap, 0.0) * adoption_weight
                E[cap] = strategic_alignment.apply(match, cap, E[cap], own)
        derived_caps: dict[str, float] = {}
        for cap, level in (effects_by_team.get(team.key, {}).get("derived_caps") or {}).items():
            lvl = clamp(float(level or 0.0), 0.0, 1.0)
            if lvl > 0:
                E[cap] = max(E.get(cap, 0.0), lvl)
                cap_sources.setdefault(cap, "derived")
                derived_caps[cap] = lvl
        for cap, level in derived_caps.items():
            meta = option_meta.get(cap_sources.get(cap), {}).get("alignment")
            if meta and cap in meta["gains"]:
                # Independent capabilities can supply a higher baseline.
                meta["gains"][cap] = min(meta["gains"][cap], E[cap] - level)
                if not meta["gains"][cap]:
                    del meta["gains"][cap]
        operations.restrict(pack, E, cap_sources, live_keys)
        operations.restrict(pack, derived_caps, cap_sources, live_keys)
        avg_unit_fit = sum(unit_records[u]["fit"] * float(pack["unit_groups"][u]["users"])
                           for u in pack["unit_groups"]) / total_users if total_users else 0.0
        avg_fatigue = sum(unit_records[u]["fatigue"] * float(pack["unit_groups"][u]["users"])
                          for u in pack["unit_groups"]) / total_users if total_users else 0.0
        trust_index = sum(unit_records[u]["trust"] * float(pack["unit_groups"][u]["users"])
                          for u in pack["unit_groups"]) / total_users if total_users else 0.5
        firmware[team.key] = {
            "coherence": coh, "support_ratio": support_ratio, "support_hours": support_hours,
            "support_need": support_need, "option_meta": option_meta, "option_offers": option_offers,
            "cap_offer": cap_offer, "cap_sources": cap_sources, "E": E, "derived_caps": derived_caps,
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
                        + 0.34 * E.get("quality_spc", 0.0)
                        + 0.15 * E.get("ai_vision_quality", 0.0)
                        + 0.08 * E.get("digital_twin", 0.0), 0.0, 1.0)
        availability = clamp(0.40 + 0.18 * E.get("inventory_tracking", 0.0)
                             + 0.20 * E.get("mrp_planning", 0.0)
                             + 0.14 * E.get("transport_management", 0.0)
                             + 0.12 * E.get("platform_redundancy", 0.0)
                             + 0.10 * E.get("supplier_visibility", 0.0)
                             + 0.08 * E.get("big_data_processing", 0.0)
                             + 0.05 * E.get("visual_analytics", 0.0), 0.0, 1.0)
        calibrated = operating_value.enabled(pack, t) and bool(team.records)
        portal_weight = 0.10 if calibrated else 0.32
        ease = clamp(0.30 + portal_weight * E.get("customer_portal", 0.0)
                     + 0.26 * E.get("edi_customer", 0.0)
                     + 0.12 * E.get("process_automation", 0.0)
                     + 0.10 * E.get("enterprise_collaboration", 0.0)
                     + 0.08 * E.get("knowledge_mgmt", 0.0), 0.0, 1.0)
        service_weights = {
            "service_case_mgmt": 0.32 / 0.60, "customer_360": 0.26 / 0.60,
            "customer_portal": 0.16 / 0.60, "customer_analytics": 0.10 / 0.60,
            "servitization": 0.08 / 0.60, "enterprise_collaboration": 0.10 / 0.60,
            "knowledge_mgmt": 0.06 / 0.60,
        }
        service_closure, service_contrib = _frac_and_contrib(service_weights, E)
        service_attr = clamp(0.30 + 0.60 * service_closure, 0.0, 1.0)
        if calibrated:
            value = fw["operating_value"] = operating_value.experience(team.records[-1], E)
            value.update(operating_value.work(E))
            if pack.get(operations.PROCESSES):
                processes = fw["processes"] = process_rules.plan(team, deliveries[team.key], fw["units"], E, cohort=pack.get(operations.COMMERCIAL, False))
                if pack.get(operations.CUSTOMERS):
                    customer_value.prioritize(processes["renewals"], team.records[-1])
                if pack.get(operations.SPECIALISTS):
                    from . import specialist_workflows
                    value["specialist"] = specialist_workflows.plan(
                        team, deliveries[team.key], fw["units"], pack["strategies"][team.strategy],
                        commitments=pack.get(operations.COMMITMENTS, False),
                    )
                if pack.get(operations.PLANNING):
                    from . import joint_planning
                    value["planning"] = joint_planning.prepare(
                        pack, team, deliveries[team.key], fw["units"], value["specialist"], processes
                    )
                if pack.get(operations.COMMERCIAL):
                    from .commercial import service
                    value.update(service(processes))
                else:
                    process_rules.recover(value, processes, team.records[-1])
            service_closure = clamp(value["experience"] - .50, 0, 1)
            service_contrib = {}
            if pack.get(operations.OPERATING_RETURNS):
                # Match the NPS baseline. Experiences from 50% to 100% span the market scale.
                service_attr = 2 * service_closure
            else:
                service_attr = clamp(.30 + .60*(value["experience"]-.80),0,1)
        innovation = clamp(0.15 + 0.36 * E.get("digital_twin", 0.0)
                           + 0.30 * E.get("innovation_pipeline", 0.0)
                           + 0.24 * E.get("servitization", 0.0)
                           + 0.10 * E.get("customer_analytics", 0.0)
                           + 0.08 * E.get("data_mining", 0.0)
                           + 0.06 * E.get("big_data_processing", 0.0)
                           + 0.04 * E.get("knowledge_mgmt", 0.0), 0.0, 1.0)
        # --- yield
        frac_y, contrib_y = _frac_and_contrib(
            {"production_execution": 0.45, "quality_spc": 0.35, "ai_vision_quality": 0.15,
             "process_automation": 0.08, "digital_twin": 0.05}, E)
        execution = E.get("production_execution", 0.0)
        drift_y = -0.003 * max(0, t - 1)
        if pack.get(operations.OPERATING_RETURNS):
            drift_y *= 1 - execution
        elif execution >= 0.15:
            drift_y = 0.0
        yield_v = clamp(0.88 + 0.08 * frac_y + drift_y, 0.70, 0.97)
        if "processes" in fw:
            schedule = fw["processes"]["schedule"]
            schedule["yield_gain"] = (0.97 - yield_v) * schedule["scrap_recovery"]
            yield_v += schedule["yield_gain"]
        kpis["yield"] = yield_v
        contribs["yield"] = {cap: 0.08 * val for cap, val in contrib_y.items()}
        # --- uptime
        frac_u, contrib_u = _frac_and_contrib({"it_monitoring": 0.5, "platform_redundancy": 0.5}, E)
        drift_u = -0.004 * (t - 1) if (t > 1 and E.get("platform_redundancy", 0.0) < 0.15) else 0.0
        kpis["uptime"] = clamp(0.93 + 0.065 * frac_u + drift_u, 0.85, 0.998)
        contribs["uptime"] = {cap: 0.065 * val for cap, val in contrib_u.items()}
        # Old sections retain the calibrated proxy. New ones score reconciled receipts below.
        if not team.ap_version:
            frac_ap, contrib_ap = _frac_and_contrib(
                {"ap_three_way_match": 0.6, "supplier_collaboration": 0.2, "ai_invoice_matching": 0.2,
                 "budgeting_planning": 0.05}, E)
            kpis["ap_match"] = clamp(0.70 + 0.27 * frac_ap, 0.50, 0.97)
            contribs["ap_match"] = {cap: 0.27 * val for cap, val in contrib_ap.items()}
        # --- close days
        frac_close, contrib_close = _frac_and_contrib(
            {"gl_consolidation": 0.55, "data_integration": 0.20, "reporting_olap": 0.25,
             "ess_executive": 0.08, "visual_analytics": 0.10, "budgeting_planning": 0.08,
             "data_mining": 0.05}, E)
        drift_close = 0.3 * (t - 1) if (t > 1 and E.get("gl_consolidation", 0.0) < 0.15) else 0.0
        kpis["close_days"] = clamp(12.0 - 8.0 * frac_close + drift_close, 4.0, 16.0)
        contribs["close_days"] = {cap: -8.0 * val for cap, val in contrib_close.items()}
        # --- forecast accuracy
        frac_fc, contrib_fc = _frac_and_contrib(
            {"demand_forecasting": 0.50, "sales_pipeline": 0.20, "reporting_olap": 0.12,
             "data_store": 0.10, "dss_decision_support": 0.08, "visual_analytics": 0.10,
             "data_mining": 0.10, "big_data_processing": 0.08, "budgeting_planning": 0.06,
             "nosql_store": 0.05, "enterprise_collaboration": 0.04, "knowledge_mgmt": 0.03}, E)
        kpis["forecast_accuracy"] = clamp(0.35 + 0.55 * frac_fc, 0.30, 0.95)
        contribs["forecast_accuracy"] = {cap: 0.55 * val for cap, val in contrib_fc.items()}
        # --- inventory accuracy
        inv_weights = {"inventory_tracking": 0.60, "master_data_mgmt": 0.25, "mrp_planning": 0.15,
                       "dss_decision_support": 0.10, "data_store": 0.05,
                       "nosql_store": 0.05, "big_data_processing": 0.04}
        frac_inv, contrib_inv = _frac_and_contrib(inv_weights, E)
        drift_inv = -0.005 * (t - 1) if (t > 1 and E.get("inventory_tracking", 0.0) < 0.15) else 0.0
        kpis["inventory_accuracy"] = clamp(0.85 + 0.14 * frac_inv + drift_inv, 0.70, 0.99)
        contribs["inventory_accuracy"] = {cap: 0.14 * val for cap, val in contrib_inv.items()}
        # --- NPS and churn base (churn updated after fill/fatigue)
        nps_raw = 12.0 + 60.0 * service_closure
        if "processes" in fw:
            satisfied = fw["operating_value"]["experience"]
            nps_raw = 100 * (0.72 * satisfied - (1 - satisfied))
            kpis["nps"] = clamp(nps_raw, -100.0, 100.0)
        else:
            kpis["nps"] = clamp(nps_raw, 0.0, 100.0)
        contribs["nps"] = {cap: 60.0 * val for cap, val in service_contrib.items()}
        # --- trained coverage
        coverage = {}
        baseline_targets = pack.get("baseline_targets") or {}
        target_cover: dict[str, float] = {}
        for target, share in team.train_existing_targets.items():
            if target in opt_map:
                t_units = [u for u, w in opt_map[target]["unit_scope"].items() if float(w) > 0]
            else:
                t_units = list(baseline_targets.get(target) or [])
            for u in t_units:
                target_cover[u] = max(target_cover.get(u, 0.0), float(share))
        for unit_key, unit in pack["unit_groups"].items():
            best = max(float(team.train_existing), target_cover.get(unit_key, 0.0))
            for opt in team.options.values():
                if opt.unit_scope.get(unit_key, 0.0) > 0:
                    best = max(best, float(opt.train))
            coverage[unit_key] = clamp(best, 0.0, 1.0)
        total_users = sum(float(u["users"]) for u in pack["unit_groups"].values())
        coverage_share = sum(float(pack["unit_groups"][u]["users"]) * coverage[u]
                             for u in pack["unit_groups"]) / total_users if total_users else 0.0
        learning_bonus = (0.10 * E.get("learning_mgmt", 0.0) + 0.05 * E.get("knowledge_mgmt", 0.0)
                          + 0.05 * E.get("hr_core", 0.0))
        kpis["trained"] = clamp(coverage_share + learning_bonus, 0.0, 1.0)
        # --- dq index
        kpis["dq_index"] = sum(max(0.30, 1.0 - 2.0 * value) for value in team.err.values()) / len(team.err)
        kpis["trust"] = fw["trust_index"]
        kpis["change_health"] = clamp(1.0 - 0.5 * fw["avg_fatigue"], 0.0, 1.0)
        # --- turnover
        trust_gain = max(0.0, fw["trust_index"] - 0.50) / 0.50
        fit_gain = fw["avg_unit_fit"]
        fatigue = fw["avg_fatigue"]
        program_turnover = sum(float(row.get("turnover_bonus", 0.0) or 0.0)
                               for row in _active_program_rows(pack, team, t))
        hr_bonus = (0.008 * E.get("hr_core", 0.0) + 0.006 * E.get("recruiting", 0.0)
                    + 0.006 * E.get("learning_mgmt", 0.0) + 0.003 * E.get("knowledge_mgmt", 0.0)
                    + 0.003 * E.get("enterprise_collaboration", 0.0))
        kpis["turnover"] = clamp(0.045 - 0.020 * trust_gain - 0.020 * fit_gain
                                 + 0.008 * fatigue - program_turnover - hr_bonus, 0.02, 0.09)
        # Programme KPI effects (e.g. technical college turnover, industry standards visibility).
        for prow in _active_program_rows(pack, team, t):
            for kpi_key, delta in (prow.get("kpi_effects") or {}).items():
                if kpi_key in kpis:
                    kpis[kpi_key] = kpis[kpi_key] + float(delta)
        team._round_kpis = kpis  # type: ignore[attr-defined]
        team._round_contribs = contribs  # type: ignore[attr-defined]
        round_attrs = {
            "price_value": 0.50, "quality": quality, "availability": availability,
            "ease": ease, "service": service_attr, "innovation": innovation,
        }
        for attr, offset in team.brand_offsets.items():
            if attr in round_attrs and attr != "price_value":
                round_attrs[attr] = clamp(round_attrs[attr] + float(offset), 0.0, 1.0)
        team._round_attrs = round_attrs  # type: ignore[attr-defined]
        team.attributes = dict(team._round_attrs)
        team._round_service = (service_closure, service_contrib, service_attr)  # type: ignore[attr-defined]

    # 5. Supplier evidence and provisional material price; commercial agent pricing
    for team in section.teams:
        fw = firmware[team.key]
        E = fw["E"]
        kpis = team._round_kpis  # type: ignore[attr-defined]
        gov_ratio = len(team.governed) / len(pack["data"]["entities"])
        audit_ratio = len(team.audited) / len(pack["data"]["entities"])
        program_visibility = sum(
            float(delta) for prow in _active_program_rows(pack, team, t)
            for key, delta in (prow.get("kpi_effects") or {}).items() if key == "visibility"
        )
        if measured_enabled:
            # The last closed forecast is the only evidence available to suppliers.
            kpis["forecast_accuracy"] = team.records[-1]["kpis"]["forecast_accuracy"] if team.records else 0.35
        supplier_evidence = {
            "visibility": clamp(0.05 + 0.35 * E.get("supplier_collaboration", 0.0)
                                + 0.25 * E.get("supplier_visibility", 0.0)
                                + 0.20 * E.get("demand_forecasting", 0.0)
                                + 0.10 * E.get("edi_customer", 0.0)
                                + 0.05 * E.get("inventory_tracking", 0.0)
                                + 0.06 * E.get("visual_analytics", 0.0)
                                + 0.04 * E.get("enterprise_collaboration", 0.0)
                                + program_visibility, 0.0, 1.0),
            "payment": clamp(0.25 + 0.50 * E.get("ap_three_way_match", 0.0)
                             + 0.15 * E.get("ai_invoice_matching", 0.0)
                             + 0.10 * E.get("gl_consolidation", 0.0)
                             + 0.05 * E.get("budgeting_planning", 0.0), 0.0, 1.0),
            "stability": clamp(0.10 + 0.50 * kpis["forecast_accuracy"]
                               + 0.20 * E.get("inventory_tracking", 0.0)
                               + 0.20 * E.get("mrp_planning", 0.0), 0.0, 1.0),
            "compliance": clamp(0.20 + 0.40 * gov_ratio + 0.25 * E.get("master_data_mgmt", 0.0)
                                + 0.15 * audit_ratio + 0.05 * E.get("budgeting_planning", 0.0)
                                + 0.05 * E.get("knowledge_mgmt", 0.0), 0.0, 1.0),
        }
        if pack.get(operations.SETTING) == operations.CONTROL_PROFILE:
            supplier_evidence["payment"] = purchasing.payment_standing(team.records)
        for attr, delta in (effects_by_team.get(team.key, {}).get("supplier_evidence_deltas") or {}).items():
            if attr in supplier_evidence:
                supplier_evidence[attr] = clamp(supplier_evidence[attr] + float(delta), 0.0, 1.0)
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
                             + fixed_conv_est / denom) * float(team.cost_multiplier)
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
        min_factor = float(market["price_factor_min"])
        if calibrated and pack.get(implementation.SETTING) in (3, 4):
            quote = fw["economics"] = economics.quote(
                team.records, policy["min_margin"], market_price, price_factor, market)
            if pack.get(market_evidence.SETTING):
                proof = fw["market_evidence"] = market_evidence.evidence(
                    team.records, strategy, quote,
                    cohort=pack.get(operations.COMMERCIAL, False),
                    coverage=strategic_alignment.follow_up(fw["option_meta"]))
                price_factor = clamp(1 + proof["premium"] - proof["discount"],
                                     float(market["price_factor_min"]), float(market["price_factor_max"]))
                quote["proposed"] = price_factor * market_price
            min_factor = quote["floor"]
            price_factor = max(price_factor, min_factor)
        price = market_price * price_factor
        price_value = clamp(0.50 + (1.0 - price_factor) * float(market["price_sensitivity"]), 0.0, 1.0)
        attrs["price_value"] = price_value
        for attr, delta in (effects_by_team.get(team.key, {}).get("customer_attr_deltas") or {}).items():
            if attr not in attrs:
                raise DecisionError(f"external effect names unknown customer attribute {attr}")
            attrs[attr] = clamp(attrs[attr] + float(delta), 0.0, 1.0)
        team.attributes = dict(attrs)
        segment_offers_runtime: dict[str, dict[str, Any]] = {}
        for seg in pack["segments"]:
            sk = seg["key"]
            offer = _segment_offer(team, sk) if team.segment_offers else None
            if offer:
                base_presence = float(offer.get("presence", 1.0))
                if base_presence <= 1e-9:
                    segment_offers_runtime[sk] = {
                        "presence": 0.0, "base_presence": 0.0, "price_factor": price_factor,
                        "price_offset": float(offer.get("price_offset", 0.0)), "exclusive": False,
                        "exclusive_bonus": 0.0, "attrs": dict(attrs), "capability_signal": 0.0,
                    }
                    continue
                seg_attrs = dict(attrs)
                for attr, delta in (offer.get("attrs") or {}).items():
                    seg_attrs[attr] = clamp(seg_attrs.get(attr, 0.0) + float(delta), 0.0, 1.0)
                seg_pf = clamp(price_factor + float(offer.get("price_offset", 0.0)),
                               min_factor, float(market["price_factor_max"]))
                seg_attrs["price_value"] = clamp(
                    0.50 + (1.0 - seg_pf) * float(market["price_sensitivity"]), 0.0, 1.0)
                presence = _effective_segment_presence(pack, team, sk, base_presence, E)
                signal = _segment_capability_signal(pack, sk, E)
                exclusive = bool(offer.get("exclusive", False))
                segment_offers_runtime[sk] = {
                    "presence": presence, "base_presence": base_presence,
                    "price_factor": seg_pf, "price_offset": float(offer.get("price_offset", 0.0)),
                    "exclusive": exclusive, "exclusive_bonus": 0.10 if exclusive else 0.0,
                    "attrs": seg_attrs, "capability_signal": signal,
                }
            else:
                segment_offers_runtime[sk] = {
                    "presence": 1.0, "base_presence": 1.0, "price_factor": price_factor,
                    "price_offset": 0.0, "exclusive": False, "exclusive_bonus": 0.0,
                    "attrs": dict(attrs), "capability_signal": 0.0,
                }
            if pack.get(operations.COMMITMENTS) and t > 0:
                from .specialist_workflows import apply_terms
                apply_terms(segment_offers_runtime[sk], fw["operating_value"]["specialist"],
                            team.records, seg, strategy, market)
        fw["segment_offers"] = segment_offers_runtime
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
        sk = seg["key"]
        service_target = bool(pack.get(operations.OPERATING_RETURNS) and t > 0)
        for actor in actors:
            if actor.is_incumbent:
                affinity = float(c["market"]["incumbent_affinity"]) * float(section.incumbent_opening_scale)
                u_cur[actor.key][sk] = affinity * segment_utility(seg, actor.attributes, service_target)
            else:
                runtime_offer = firmware[actor.key]["segment_offers"][sk]
                if float(runtime_offer.get("presence", 0.0)) <= 1e-9:
                    u_cur[actor.key][sk] = 0.0
                    continue
                proof = firmware[actor.key].get("market_evidence")
                affinity = proof["affinity"][sk] if proof else strategy_affinity(pack, actor, sk)
                u_cur[actor.key][sk] = (
                    affinity * segment_utility(seg, runtime_offer["attrs"], service_target) * float(runtime_offer["presence"])
                    + float(runtime_offer.get("exclusive_bonus", 0.0))
                )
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
        switching = {}
        if pack.get(operations.PROCESSES) and t > 0:
            prior = {a.key: section.prev_shares[a.key][sk] for a in actors}
            if pack.get(operations.CUSTOMERS):
                switching = customer_value.clear(
                    seg,
                    potential,
                    prior,
                    c_all,
                    firmware,
                    section.teams,
                    t,
                    c["market"]["price_factor_max"],
                )
            else:
                switching = process_rules.clear(sk, lam, prior, c_all, firmware)
        for actor in actors:
            choice_cur[actor.key][sk] = c_all[actor.key]
            prev_share = float(section.prev_shares[actor.key][sk])
            share_new = lam * prev_share + (1.0 - lam) * c_all[actor.key]
            share_cur[actor.key][sk] = share_new + switching.get(actor.key, 0)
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
            if switching:
                # Previous share includes last period's re-contested orders.
                inertia_term = (1 - lam) * (c_prev_stored[i] - prev_share)
                own_effect += switching[i]
            actual_delta = share_cur[i][sk] - prev_share
            residual = actual_delta - (own_effect + rival_teams_effect + incumbent_effect + inertia_term)
            seg_bridges[i][sk] = {
                **({"renewal_net": switching[i]} if switching else {}),
                "own": own_effect, "rival_teams": rival_teams_effect, "incumbents": incumbent_effect,
                "inertia": inertia_term, "residual": residual, "actual_delta": actual_delta,
                "choice": c_cur_norm[i], "choice_prev": c_prev_stored[i],
                "share": share_cur[i][sk], "share_prev": prev_share,
            }
        for actor in actors:
            demand_cur[actor.key][sk] = potential * share_cur[actor.key][sk]

    for team in section.teams:
        fw = firmware[team.key]
        offers_runtime = fw.get("segment_offers") or {}
        total_demand_cur = sum(demand_cur[team.key][sk] for sk in seg_keys)
        if total_demand_cur > 1e-9 and offers_runtime:
            avg_pf = sum(demand_cur[team.key][sk] * float(offers_runtime[sk]["price_factor"])
                         for sk in seg_keys) / total_demand_cur
            fw["price_factor"] = avg_pf
            fw["price"] = float(fw["market_price"]) * avg_pf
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

    people_enabled = pack.get(operations.SETTING) in operations.PEOPLE_PROFILES
    sales_enabled = pack.get(operations.SETTING) in operations.SALES_PROFILES
    stock_enabled = pack.get(operations.SETTING) in operations.STOCK_PROFILES
    # 7. Production plan and supplier clearing
    # First compute forecast/plan per team (depends on potential sales + forecast accuracy)
    plant = c["plant"]
    for team in section.teams:
        fw = firmware[team.key]
        kpis = team._round_kpis  # type: ignore[attr-defined]
        market = team._round_market  # type: ignore[attr-defined]
        forecast_q = kpis["forecast_accuracy"]
        if measured_enabled:
            forecast = measured.commitment(team, team.records, t, enterprise=pack.get("enterprise_catalogue", False), joint=pack.get(operations.PLANNING, False)) / 1000
        else:
            forecast = forecast_q * market["potential_sales"] + (1.0 - forecast_q) * team.last_demand
        capacity_eff = float(plant["capacity0"]) * kpis["uptime"]
        if "processes" in fw:
            capacity_eff = min(float(plant["capacity0"]), capacity_eff * (1 + fw["processes"]["schedule"]["capacity_gain"]))
        target_stock = float(plant["safety_stock"]) * forecast
        if pack.get(operations.COMMITMENTS) and t > 0:
            policy = fw["operating_value"]["specialist"] or {}
            reserve = fw["operating_value"].get("planning", {}).get("reserve_milli", policy.get("buffer_milli", 0))
            target_stock += reserve / 1000
        fw["backorders"] = 0.0
        if sales_enabled:
            sales.validate(team)
            fw["backorders"] = sales.view(team.register, [])["open_milli"] / 1000
        p0 = max(0.0, forecast + target_stock + fw["backorders"] - team.inventory_units)
        p0 = min(p0, capacity_eff)
        fw["forecast"] = forecast
        fw["capacity_eff"] = capacity_eff
        fw["p0_planned"] = p0
        fw["materials_order"] = p0 / kpis["yield"] if kpis["yield"] > 0 else 0.0

        if stock_enabled:
            purchasing.verify(team)
            # Target the case safety margin on inputs. Only the warehouse record is visible to planning.
            target = fw["materials_order"] * (1 + float(plant["safety_stock"]))
            fw["materials_order"] = max(0.0, target - team.register["stock"]["recorded_milli"] / 1000)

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
        contribs = team._round_contribs  # type: ignore[attr-defined]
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
        if stock_enabled:
            raw_price = float(plant["base_material_cost"]) * float(team.cost_multiplier)
            goods = purchasing.dispatch(alloc_rows, t, raw_price)
            receipts = sum(g[2] for g in goods)
            supply_fill = min(1.0, receipts / (1000 * ordered)) if ordered else 1.0
            physical = (team.register["stock"]["raw_milli"] + receipts) / 1000
            p0_limited = min(p0_planned, physical * yield_eff, capacity_eff)
        demand_potential = market["potential_sales"]
        begin_inv = float(team.inventory_units)
        band = min(float(plant["flex_band_cap"]),
                   float(plant["flex_band_base"])
                   + float(plant["flex_band_extra_per_cap"])
                   * (0.5 * fw["E"].get("process_automation", 0.0)
                      + 0.5 * fw["E"].get("mrp_planning", 0.0)))
        flex = flex_operations(p0_planned, p0_limited, demand_potential + fw["backorders"],
                               begin_inv, capacity_eff, band)
        if team.ap_version:
            ap_inputs = dict(
                period=t, firm=team.key, suppliers=alloc_rows, required=flex["production"] / yield_eff if yield_eff else 0,
                caps=fw["E"], sources=fw["cap_sources"], uptime=kpis["uptime"],
                quality=kpis["dq_index"], policy=team.ap_policy, delivery=deliveries.get(team.key),
                controls=pack.get(operations.SETTING) == operations.CONTROL_PROFILE,
                adjustment=(effects_by_team.get(team.key, {}).get("kpi_deltas") or {}).get("ap_match", 0))
            if stock_enabled:
                # New customer orders lock their segment quote. The dashboard retains
                # the demand-weighted average and carried orders keep their old price.
                order_price = fw["price"]
                if pack.get(operations.SETTING) == operations.CONTROL_PROFILE:
                    order_price = {sk: fw["market_price"] * row["price_factor"]
                                   for sk, row in fw["segment_offers"].items()}
                report = purchasing.settle(team, t, goods, flex, p0_planned, yield_eff, demand_potential,
                                           raw_price * material_mult_actual,
                                           traces[team.key].get("stock_count", False), ap_inputs,
                                           customer_demand=market["demand"] if sales_enabled else None,
                                           price=order_price, value=fw.get("operating_value"))
        available_base = flex["available_base"]
        flex_up, flex_down = flex["flex_up"], flex["flex_down"]
        production, available = flex["production"], flex["available"]
        sold, lost, end_inv, fill = flex["sold"], flex["lost"], flex["end_inventory"], flex["fill"]
        material_per_unit = (float(plant["base_material_cost"]) * material_mult_actual / yield_eff
                             * float(team.cost_multiplier) if yield_eff > 0 else 0.0)
        total_units_avail = begin_inv + production
        if stock_enabled:
            stock_result = report["stock"]
            scale = invoice_register.SCALE
            production_cost = stock_result["issued_cents"] / scale
            cogs = stock_result["cogs_cents"] / scale
            end_inv_value = (stock_result["raw_cents"] + stock_result["finished_cents"]) / scale
            finished_pool = (stock_result["finished_cents"] + stock_result["cogs_cents"]) / scale
            avg_unit_cost = finished_pool / total_units_avail if total_units_avail else material_per_unit
            # Spot principal is already accrued on the invoice. Expense only the surcharge and labor.
            spot = sum(row["accepted"] for row in report["rows"] if row["supplier"] == "flex")
            flex_cost = (round(spot * float(plant["flex_material_premium"]))
                         + round(flex_up * float(plant["flex_overtime_per_unit"]) * scale)) / scale
        else:
            production_cost = production * material_per_unit
            flex_cost = flex_up * (material_per_unit * float(plant["flex_material_premium"])
                                   + float(plant["flex_overtime_per_unit"]))
            total_cost_avail = float(team.inventory_value) + production_cost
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
             "dss_decision_support": 0.10, "data_store": 0.05,
             "nosql_store": 0.05, "big_data_processing": 0.04}, fw["E"])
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
        if "processes" in fw:
            report["advance_days"] = process_rules.dispatch_days(
                fw["processes"]["schedule"], capacity_eff, production,
                float(plant["capacity0"]) * kpis["uptime"])
        fw["contribs_on_time"] = {cap: 0.16 * val * scale_on for cap, val in on_terms.items()
                                  if abs(val) > 1e-12}
        # churn
        service_closure, service_contrib, _service_attr = team._round_service  # type: ignore[attr-defined]
        churn_terms: dict[str, float] = {
            "ai_churn_prediction": 0.40 * fw["E"].get("ai_churn_prediction", 0.0),
        }
        if "operating_value" not in fw:
            churn_terms["customer_360"] = 0.30 * fw["E"].get("customer_360", 0.0)
            for cap, val in service_contrib.items():
                churn_terms[cap] = churn_terms.get(cap, 0.0) + 0.30 * val
        raw_churn = sum(churn_terms.values())
        frac_churn = min(1.0, raw_churn)
        scale_churn = frac_churn / raw_churn if raw_churn > 1e-12 else 0.0
        if "operating_value" in fw:
            churn_penalty = 0.04 * (0.80 - fw["operating_value"]["experience"]) + 0.008 * fw["avg_fatigue"]
        else:
            churn_penalty = 0.02 * (1.0 - fill) + 0.008 * fw["avg_fatigue"]
        kpis["churn"] = clamp(0.06 - 0.04 * frac_churn + churn_penalty, 0.02, 0.12)
        if "processes" in fw:
            kpis["churn"] = process_rules.churn(fw["processes"], kpis["churn"])
            churn_terms = {}
        fw["contribs_churn"] = {cap: -0.04 * val * scale_churn for cap, val in churn_terms.items()
                                if abs(val) > 1e-12}
        # shares and flows
        kpis["share"] = market["share_total"]
        kpis["fill"] = fill
        kpis["supplier_fill"] = supply_fill
        kpis["inventory_turns"] = inv_turns
        if team.ap_version:
            if not stock_enabled:
                report = payables.process(**ap_inputs, cost=production_cost)
            if report["rate"] is not None:
                team.ap_last_rate = report["rate"]
            kpis["ap_match"] = team.ap_last_rate
            contribs["ap_match"] = {}
            if pack.get(operations.SETTING) in operations.WORKFORCE_PROFILES:
                if people_enabled:
                    productivity.prepare(team, report, fw["E"], fw["cap_sources"])
                ap_migration.close(team, report, credit_events[team.key], traces[team.key].get("ap_plan"))
                if pack.get(operations.SETTING) == operations.CONTROL_PROFILE:
                    report["it_support"] = dict(
                        available=fw["support_hours"], required=fw["support_need"], coverage=fw["support_ratio"]
                    )
                    plan = report["migration"]
                    shadow = team.register["migration"]["shadow"]
                    if shadow and shadow["period"] == t:
                        probe = receipt_delivery.probe(team, t, shadow, deliveries[team.key].overrides)
                        shadow["probe"] = plan["probe"] = probe
                if stock_enabled:
                    report["version"] = 6 if sales_enabled else 5
                if people_enabled:
                    productivity.finish(report)
            elif team.register:
                invoice_register.close(team, report, credit_events[team.key])
            fw["payables"] = report
        # postings for operations and period costs
        cm = float(team.cost_multiplier)
        fixed_conversion = (float(plant["conversion_fixed"]) + float(plant["downtime_cost"]) * (1.0 - kpis["uptime"])) * cm
        unit_run = float(plant["unit_run_base"])
        if not team.ap_version:
            unit_run -= 0.50 * (kpis["ap_match"] - 0.70)
        unit_run += 0.015 * (kpis["close_days"] - 12.0)
        if not measured_enabled:
            unit_run -= 2.00 * (kpis["inventory_accuracy"] - 0.85)
        unit_run += 4.912 * (kpis["turnover"] - 0.045)
        unit_run = max(0.5, unit_run) * cm
        overtime = fw.get("payables", {}).get("overtime", 0) / 100_000_000
        # revenue posting (price known)
        price = fw["price"]
        revenue = sold * price
        if sales_enabled:
            customer = report["sales"]
            revenue = customer["revenue_cents"] / invoice_register.SCALE
            receivables.post(team.ledger, t, dict(customer, items=team.register["sales"]["items"]))
        elif revenue:
            _post(team, t, "Sales revenue", [("cash", revenue), ("revenue", -revenue)], "operating", "revenue")
        if production_cost and not team.register:
            _post(team, t, "Production materials", [("inventory", production_cost), ("cash", -production_cost)],
                  "operating", "production")
        if cogs:
            _post(team, t, "Cost of goods sold", [("materials_cogs", cogs), ("inventory", -cogs)],
                  "noncash", "cogs")
        if team.register and "personnel" in team.register:
            from . import administration

            if pack.get(operations.CUSTOMERS) and t > 0:
                fees = customer_value.costs(
                    report["sales"],
                    fw["operating_value"]["agreements"],
                    fw["processes"]["renewals"],
                    t,
                )
                fw["operating_value"]["account_service"] = sum(fees.values())
            fw["administration"], unit_run, fixed_conversion = administration.close(
                team, pack, t, kpis, production, report["workforce"], fw.get("operating_value"), report, fw["E"])
        elif fixed_conversion:
            _post(team, t, "Fixed conversion and downtime",
                  [("fixed_conversion", fixed_conversion), ("cash", -fixed_conversion)],
                  "operating", "fixed_conversion")
        if unit_run and "administration" not in fw:
            _post(team, t, "Unit run cost", [("unit_run_cost", unit_run), ("cash", -unit_run)],
                  "operating", "unit_run")
        if overtime:
            _post(team, t, "Accounts payable overtime", [("unit_run_cost", overtime), ("cash", -overtime)],
                  "operating", "ap_overtime")
            unit_run += overtime
        unit_run += fw.get("payables", {}).get("workforce", {}).get("staff_cost", 0) / invoice_register.SCALE
        if stock_enabled:
            physical_stock.check_ledger(team, t, team.register["stock"], stock_result["received_cents"], stock_result["cogs_cents"])
            count_cost = stock_result["count_cost"] / invoice_register.SCALE
            if count_cost:
                _post(team, t, "Warehouse count", [("unit_run_cost", count_cost), ("cash", -count_cost)],
                      "operating", "stock_count")
                unit_run += count_cost
        if sales_enabled:
            unit_run += customer["fee_cents"] / invoice_register.SCALE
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
        if "administration" in fw:
            tax = round(tax * invoice_register.SCALE) / invoice_register.SCALE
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
        for kpi_key, delta in (effects_by_team.get(team.key, {}).get("kpi_deltas") or {}).items():
            if kpi_key == "ap_match" and team.ap_version:
                continue
            if kpi_key in kpis:
                kpis[kpi_key] = kpis[kpi_key] + float(delta)
            else:
                raise DecisionError(f"external effect names unknown KPI {kpi_key}")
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
        if measured_enabled:
            evidence, outlook = measured.calculate(
                pack, team, team.records, fw["units"], fw["payables"], fw["E"], t,
                planning=fw.get("operating_value", {}).get("planning"))
            if pack.get(operations.SETTING) == operations.CONTROL_PROFILE:
                fw["payables"]["controls"] = evidence["ap_match"]["controls"]
            if "processes" in fw:
                fw["processes"]["assessed"] = process_rules.assessed(evidence["on_time"]["details"])
            for metric, observation in evidence.items():
                kpis[metric] = observation["value"]
                contribs.pop(metric, None)
            contribs["ap_match"] = {}
        if t == 0 and pack.get("legacy_year"):
            # Denominators of student growth and share measures are the actual
            # handover quarter. Keep the initial demand seed for forecast replay.
            team.start_share = kpis["share"]
            team.start_revenue = kpis["revenue_growth"]
        defaults = pack["perspectives"]
        # Rankings, grading and score evidence always use the shared pack rubric.
        weights = defaults
        score = scoring.score_record(pack, kpis, _firm_start(team))
        prev = team.records[-1] if team.records else None
        prev_score = prev["firm_score"] if prev else team.baseline_score["firm_score"]
        prev_indices = prev["kpi_indices"] if prev else team.baseline_score["kpi_indices"]
        previous_weights = (prev or {}).get("perspective_weights", defaults)
        # Score bridge includes the change of basis at the previous KPI levels.
        kpi_contrib_score: list[dict[str, Any]] = []
        weight_effect = 0.0
        perspective_contrib = {name: 0.0 for name in pack["perspectives"]}
        for kpi_key, idx in score["kpi_indices"].items():
            idx_prev = float(prev_indices.get(kpi_key, 0.0))
            delta_idx = idx - idx_prev
            spec = pack["kpis"][kpi_key]
            group = spec["perspective"]
            contribution = weights[group] * float(spec["weight"]) * delta_idx
            revalued = (weights[group] - previous_weights[group]) * float(spec["weight"]) * idx_prev
            weight_effect += revalued
            contribution += revalued
            perspective_contrib[spec["perspective"]] += contribution
            kpi_contrib_score.append({
                "kpi": kpi_key, "perspective": spec["perspective"], "delta_index": delta_idx,
                "contribution": contribution, "raw": kpis[kpi_key],
                "previous_index": idx_prev, "index": idx,
            })
        kpi_contrib_score.sort(key=lambda row: -abs(row["contribution"]))
        score_bridge = {
            **({"weight_effect": weight_effect} if weights != previous_weights else {}),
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
            **({"assurance_launch": team.assurance_launch} if pack.get(operations.PLANNING) else {}),
            **({"focus_segment": team.focus_segment} if pack.get(operations.COMMITMENTS) else {}),
            "kpis": kpis, "kpi_indices": score["kpi_indices"],

            "perspectives": score["perspectives"], "firm_score": score["firm_score"],
            "rank": None, "competitive_advantage": None,
            **({"outlook": outlook} if measured_enabled else {}),
            **({"training_summary": evidence["trained"]["summary"]} if pack.get(operations.TRAINED_USE) else {}),
            **({"payables": fw["payables"]} if team.ap_version else {}),
            "kpi_contributions": contribs,
            "capabilities": fw["E"], "cap_offer": fw["cap_offer"], "cap_sources": fw["cap_sources"],
            "derived_caps": fw.get("derived_caps", {}),
            "segment_offers": {
                sk: {
                    "presence": row["presence"], "base_presence": row["base_presence"],
                    **({"commitment": row["commitment"]} if "commitment" in row else {}),
                    "price_factor": row["price_factor"], "price_offset": row["price_offset"],
                    "price_position": ("value" if row["price_offset"] < -0.02
                                       else "premium" if row["price_offset"] > 0.02 else "mid"),
                    "price": float(fw.get("market_price", 0.0)) * float(row["price_factor"]),
                    "exclusive": row["exclusive"], "capability_signal": row["capability_signal"],
                }
                for sk, row in (fw.get("segment_offers") or {}).items()
            },
            "strategy_coherence": fw["coherence"],
            "option_meta": fw["option_meta"],
            "customer_attributes": team._round_attrs,  # type: ignore[attr-defined]
            "supplier_evidence": fw["supplier_evidence"],
            "shares": market["shares"], "choices": market["choices"],
            "demand_by_segment": market["demand"],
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
            "explanations": {
                "share": share_bridge,
                "demand": demand_bridge,
                "pl": pl_bridge,
                "score": score_bridge,
            },
            **({"market_evidence": fw["market_evidence"]} if "market_evidence" in fw else {}),
            **({"economics": fw["economics"]} if "economics" in fw else {}),
            **({"processes": fw["processes"]} if "processes" in fw else {}),
            **({"operating_value":fw["operating_value"]} if "operating_value" in fw else {}),
            **({"administration": fw["administration"]} if "administration" in fw else {}),
            "ledger_entries": team.ledger.round_entries_json(t),
            "external_effects": effects_by_team.get(team.key, {}),
            "programs_active": [row.get("program") for row in _active_program_rows(pack, team, t)],
            # Compatibility aliases read by shared presenters/debrief code.
            "revenue": team._round_ops["revenue"],  # type: ignore[attr-defined]
            "operating_profit": income_statement["operating_profit"],
            "op_margin": kpis["op_margin"],
            "gross_margin": team._round_ops["revenue"] - income_statement["materials_cogs"] - income_statement["fixed_conversion"],  # type: ignore[attr-defined]
            "demand": team._round_ops["demand_potential"],  # type: ignore[attr-defined]
            "sold": team._round_ops["sold"],  # type: ignore[attr-defined]
            # Legacy measure aliases so shared presenters/debriefs can render 0.9 rounds.
            "K3_cost_kwh": kpis["cost_kwh"], "K5_share": kpis["share"], "K6_churn": kpis["churn"],
            "NPS": kpis["nps"], "K8_on_time": kpis["on_time"], "K9_fill": kpis["fill"],
            "K11_yield": kpis["yield"], "K12_inv_acc": kpis["inventory_accuracy"],
            "K14_supply_fill": kpis["supplier_fill"], "K15_ap_match": kpis["ap_match"],
            "K16_close_days": kpis["close_days"], "K17_fc_acc": kpis["forecast_accuracy"],
            "K18_uptime": kpis["uptime"], "K19_trained": kpis["trained"],
            "K20_turnover": kpis["turnover"], "DQ_index": kpis["dq_index"],
            "budget_left": team.budget_left,
            "survival_warning": team.survival_warning,
        }
        if team.bsc:
            chosen = scorecard_weights.fractions(team.bsc, defaults)
            record["company_scorecard"] = {
                "weights": chosen,
                "score": sum(chosen[g] * score["perspectives"][g] for g in chosen),
            }
        if pack.get(operations.COMMITMENTS) and t > 0:
            connector = deliveries[team.key]
            issue = connector.link_issue(0) if "integration" in connector.modules["services"] else None
            record["connector"] = dict(issue=issue, retries=sorted(connector.retries))
        if pack.get(implementation.SETTING):
            implementation.close(team, record, traces[team.key].get("implementations", []), workload_hosts=pack.get(operations.WORKLOAD_HOSTS, False),
                                 erp_sharing=pack.get(operations.ERP_SHARING, False))
        if pack.get(operations.CUSTOMERS) and t > 0:
            record["customers"] = customer_value.close(team.records[-1], record)
            if pack.get(operations.COMMERCIAL):
                from .commercial import close
                record["commercial"] = close(record, pack)
                if pack.get(operations.SHADOW):
                    from . import shadow_score
                    record["shadow_score"] = shadow_score.close([*team.records, record])
        records_by_team[team.key] = record

    team_records = [records_by_team[team.key] for team in section.teams]
    scoring.rank_teams(pack, team_records)
    if t > 0:
        histories = {
            team.key: [r for r in team.records if r["round"] > 0] + [records_by_team[team.key]]
            for team in section.teams
        }
        if any([r["round"] for r in rows] != list(range(1, t + 1)) for rows in histories.values()):
            raise DecisionError("Incomplete competitive score history")
        for key, standing in scoring.standings(histories).items():
            records_by_team[key].update(standing)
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
    if measured_enabled:
        # Reconcile the candidate before the caller can publish a grade or checkpoint.
        from .score_evidence import audit
        for team in section.teams:
            audit(section, team, list(enumerate(team.records, -3 if section.pack.get("legacy_year") else 1)))
            if team.register and "personnel" in team.register:
                from . import administration
                administration.tables(team.records, team.key)
    return records_by_team


def run_round(section: SectionState, decisions: dict[str, list[dict[str, Any]]],
              external_effects: dict[str, dict[str, Any]] | None = None) -> dict[str, dict[str, Any]]:
    """Run one round atomically: a refused decision leaves the section unchanged."""
    work = copy.deepcopy(section)
    records = _run_round_impl(work, decisions, external_effects=external_effects)
    section.__dict__.update(work.__dict__)
    return records


def run_section(section: SectionState, script: dict[int, dict[str, list[dict[str, Any]]]],
                rounds: int | None = None,
                external_effects: dict[int, dict[str, dict[str, Any]]] | None = None) -> list[dict[str, dict[str, Any]]]:
    total = rounds or int(section.pack["meta"]["rounds"])
    out: list[dict[str, dict[str, Any]]] = []
    for _ in range(total):
        t = section.round_no + 1
        out.append(run_round(section, script.get(t, {}), (external_effects or {}).get(t)))
    return out


def _firm_to_state(firm: FirmState) -> dict[str, Any]:
    """Serialise one firm (teams or incumbents) to JSON-safe compact state."""
    data = asdict(firm)
    data["ledger"] = firm.ledger.to_state()
    for name in ("governed", "cleansing", "audited"):
        data[name] = sorted(firm.__dict__[name])
    if firm.register is None:
        data.pop("register", None)
    if firm.assurance_launch == "full":
        data.pop("assurance_launch", None)
    if firm.focus_segment is None:
        data.pop("focus_segment", None)
    if not firm.bsc:
        data.pop("bsc", None)
    data.pop("records", None)
    return data


def _firm_from_state(data: dict[str, Any], keep_records: bool = True) -> FirmState:
    values = copy.deepcopy(data)
    values.pop("records", None)
    for name in ("governed", "cleansing", "audited"):
        values[name] = set(values.get(name, []))
    values["ledger"] = Ledger.from_state(values.get("ledger"))
    raw_options = values.get("options") or {}
    values["options"] = {key: OptionState(**row) for key, row in raw_options.items()}
    if "bsc" in values and not scorecard_weights.valid(values["bsc"]):
        raise ValueError("Invalid saved scorecard weights")
    firm = FirmState(**values)
    if keep_records:
        firm.records = copy.deepcopy(data.get("records") or [])
    return firm


def validate_team_round(pack: dict[str, Any], firm: FirmState, round_no: int,
                        decisions: list[dict[str, Any]],
                        external_effects: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate one team's sheet decisions without mutating the supplied state.

    Applies the same decision rules as a round (gates, unlocks, budget, programme/hire/lab
    costs) and checks any external budget debit; raises DecisionError on refusal.
    """
    work = copy.deepcopy(firm)
    trace = _apply_team_decisions(pack, work, round_no, decisions)
    effects = external_effects or {}
    for event in effects.get("cost_events") or []:
        line = event.get("line", "change_expense")
        if line not in ("change_expense", "it_opex", "unit_run_cost", "fixed_conversion",
                        "inventory_carry", "flex_cost"):
            raise DecisionError(f"unknown external cost line {line}")
    debit = float(effects.get("budget_debit", 0.0) or 0.0)
    budget_left = work.budget_left - debit
    if debit and budget_left < -1e-7:
        raise DecisionError(
            f"{work.name} R{round_no}: over transformation budget by ${-budget_left:.3f}M"
        )
    trace["budget_left"] = budget_left
    trace["external_budget_debit"] = debit
    return trace


def section_to_state(section: SectionState) -> dict[str, Any]:
    """Compact JSON state for one section (ledger balances only; entries live in records)."""
    return {
        **({operations.SHADOW: True} if section.pack.get(operations.SHADOW) else {}),
        **({operations.COMMERCIAL: True} if section.pack.get(operations.COMMERCIAL) else {}),
        **({operations.PLANNING: True} if section.pack.get(operations.PLANNING) else {}),
        **({operations.CONTINUITY: True} if section.pack.get(operations.CONTINUITY) else {}),
        **({operations.COMMITMENTS: True} if section.pack.get(operations.COMMITMENTS) else {}),
        **({operations.SPECIALISTS: True} if section.pack.get(operations.SPECIALISTS) else {}),
        **({operations.CUSTOMERS: True} if section.pack.get(operations.CUSTOMERS) else {}),
        **({operations.PROCESSES: True} if section.pack.get(operations.PROCESSES) else {}),
        **({operations.FAMILY_PRIORITIES: True} if section.pack.get(operations.FAMILY_PRIORITIES) else {}),
        **({operations.STRATEGIC_ALIGNMENT: True} if section.pack.get(operations.STRATEGIC_ALIGNMENT) else {}),
        **({operations.OPERATING_RETURNS: True} if section.pack.get(operations.OPERATING_RETURNS) else {}),
        **({operations.ERP_SHARING: True} if section.pack.get(operations.ERP_SHARING) else {}),
        **({market_evidence.SETTING: True} if section.pack.get(market_evidence.SETTING) else {}),
        **({operations.WORKLOAD_HOSTS: True} if section.pack.get(operations.WORKLOAD_HOSTS) else {}),
        **({operations.TRAINED_USE: True} if section.pack.get(operations.TRAINED_USE) else {}),
        **({"operating_value_version": section.pack[implementation.SETTING]}
           if section.pack.get(implementation.SETTING) in (2, 3, 4) else {}),
        **({operations.SETTING: section.pack[operations.SETTING]} if operations.SETTING in section.pack else {}),
        "round_no": section.round_no,
        "prev_utilities": section.prev_utilities,
        "prev_choices": section.prev_choices,
        "prev_shares": section.prev_shares,
        "prev_potential": section.prev_potential,
        "incumbent_opening_scale": section.incumbent_opening_scale,
        "teams": [_firm_to_state(team) for team in section.teams],
        "incumbents": [_firm_to_state(inc) for inc in section.incumbents],
    }


def section_from_state(pack: dict[str, Any], state: dict[str, Any], records_by_team: dict[str, Any] | None = None) -> SectionState:
    """Rebuild a section from compact JSON state plus optional per-team history records."""
    if state.get(operations.SHADOW) != pack.get(operations.SHADOW):
        raise DecisionError("Outcome scorecard cannot change during a simulation.")
    if state.get(operations.COMMERCIAL) != pack.get(operations.COMMERCIAL):
        raise DecisionError("Commercial execution cannot change during a simulation.")
    if state.get(operations.PLANNING) != pack.get(operations.PLANNING):
        raise DecisionError("Joint planning cannot change during a simulation.")
    if state.get(operations.CONTINUITY) != pack.get(operations.CONTINUITY):
        raise DecisionError("Connector recovery cannot change during a simulation.")
    if state.get(operations.COMMITMENTS) != pack.get(operations.COMMITMENTS):
        raise DecisionError("Segment commitments cannot change during a simulation.")
    if state.get(operations.SPECIALISTS) != pack.get(operations.SPECIALISTS):
        raise DecisionError("Specialist workflows cannot change during a simulation.")
    if state.get(operations.CUSTOMERS) != pack.get(operations.CUSTOMERS):
        raise DecisionError("Customer agreements cannot change during a simulation.")
    if state.get(operations.PROCESSES) != pack.get(operations.PROCESSES):
        raise DecisionError("Operating processes cannot change during a simulation.")
    if state.get(operations.FAMILY_PRIORITIES) != pack.get(operations.FAMILY_PRIORITIES):
        raise DecisionError("Family priorities cannot change during a simulation.")
    if state.get(operations.STRATEGIC_ALIGNMENT) != pack.get(operations.STRATEGIC_ALIGNMENT):
        raise DecisionError("Strategic alignment cannot change during a simulation.")
    if state.get(operations.OPERATING_RETURNS) != pack.get(operations.OPERATING_RETURNS):
        raise DecisionError("Operating returns cannot change during a simulation.")
    if state.get(operations.ERP_SHARING) != pack.get(operations.ERP_SHARING):
        raise DecisionError("ERP sharing cannot change during a simulation.")
    if state.get(market_evidence.SETTING) != pack.get(market_evidence.SETTING):
        raise DecisionError("Market rules cannot change during a simulation.")
    if state.get(operations.WORKLOAD_HOSTS) != pack.get(operations.WORKLOAD_HOSTS):
        raise DecisionError("Host rules cannot change during a simulation.")
    if state.get(operations.TRAINED_USE) != pack.get(operations.TRAINED_USE):
        raise DecisionError("Training scoring cannot change during a simulation.")
    if state.get("operating_value_version") != (pack.get(implementation.SETTING) if pack.get(implementation.SETTING) in (2, 3, 4) else None):
        raise DecisionError("The operating value model cannot change during a simulation.")
    if state.get(operations.SETTING) != pack.get(operations.SETTING):
        raise DecisionError("The invoice exercise must stay the same throughout this section.")
    if pack.get(operations.SETTING) == operations.CONTROL_PROFILE:
        from .single_market import calibrate
        pack = calibrate(pack, len(state.get("teams") or []))
    teams = []
    for row in state.get("teams") or []:
        firm = _firm_from_state(row)
        if bool(firm.register) != (pack.get(operations.SETTING) in operations.CREDIT_PROFILES):
            raise DecisionError("Invoice register missing or unexpected")
        if firm.register:
            if ("guide_access" in firm.register) != (pack.get(operations.SETTING) in operations.PEOPLE_PROFILES):
                raise DecisionError("Productivity profile mismatch")
            if "guide_access" in firm.register and firm.register["guide_access"] not in productivity.ACCESS:
                raise DecisionError("Invalid guide access policy")
            if ("sales" in firm.register) != (pack.get(operations.SETTING) in operations.SALES_PROFILES):
                raise DecisionError("Customer credit profile mismatch")
            if "sales" in firm.register:
                sales.validate(firm)
            if ("stock" in firm.register) != (pack.get(operations.SETTING) in operations.STOCK_PROFILES):
                raise DecisionError("Physical stock profile mismatch")
            if "stock" in firm.register:
                purchasing.verify(firm)
            if ("workforce" in firm.register) != (pack.get(operations.SETTING) in operations.WORKFORCE_PROFILES):
                raise DecisionError("Finance staffing profile mismatch")
            if pack.get(implementation.SETTING) and int(state["round_no"]) >= 0:
                if implementation.STATE not in firm.register:
                    raise DecisionError("Missing module history.")
                if bool(pack.get(operations.WORKLOAD_HOSTS)) != (hosting.FIELD in firm.register[implementation.STATE]):
                    raise DecisionError("Missing or unexpected host assignments.")
                if pack.get(operations.ERP_SHARING) != firm.register[implementation.STATE].get(operations.ERP_SHARING):
                    raise DecisionError("Inconsistent ERP sharing rules.")
                implementation.verify(firm)
            elif implementation.STATE in firm.register:
                raise DecisionError("Unexpected module history.")
            invoice_register.verify_opening(firm, int(state.get("round_no", 0)) + 1)
            if ("delivery" in firm.register) != (pack.get(operations.SETTING) in operations.DELIVERY_PROFILES):
                raise DecisionError("Receipt delivery profile mismatch")
            if "delivery" in firm.register:
                receipt_delivery.validate(firm, int(state.get("round_no", 0)))
        if records_by_team is not None:
            firm.records = list(records_by_team.get(firm.key) or [])
            if pack.get(operations.SHADOW) and firm.records:
                from . import shadow_score
                for i, saved in enumerate(firm.records):
                    if saved["round"] > 0 and saved.get("shadow_score") != shadow_score.close(firm.records[:i+1]):
                        raise DecisionError("Saved outcome scorecard differs from operating records.")
        if firm.focus_segment is not None and (
            not pack.get(operations.COMMITMENTS) or firm.strategy != "focus_strategy"
            or firm.focus_segment not in [s["key"] for s in pack["segments"]]
            or firm.segment_offers.get(firm.focus_segment, {}).get("presence", 1) <= 0
        ):
            raise DecisionError("Invalid saved Focus segment.")
        if pack.get(operations.COMMITMENTS) and firm.records and firm.records[-1].get("focus_segment") != firm.focus_segment:
            raise DecisionError("Saved Focus segment differs from last close.")
        if firm.assurance_launch != "full" and (
                not pack.get(operations.PLANNING) or firm.strategy != "differentiation"
                or firm.assurance_launch not in ("staged", "capacity")
                or (firm.assurance_launch == "capacity" and not pack.get(operations.COMMERCIAL))):
            raise DecisionError("Invalid saved assurance launch.")
        if pack.get(operations.PLANNING) and firm.records and firm.records[-1].get("assurance_launch", "full") != firm.assurance_launch:
            raise DecisionError("Saved assurance launch differs from last close.")
        teams.append(firm)
    incumbents = [_firm_from_state(row, keep_records=False) for row in (state.get("incumbents") or [])]
    if "incumbent_opening_scale" in state:
        scale = float(state["incumbent_opening_scale"])
    elif any(team.opening_profile for team in teams):
        scale = INCUMBENT_OPENING_SCALE
    else:
        scale = 1.0
    return SectionState(
        pack=pack,
        teams=teams,
        incumbents=incumbents,
        round_no=int(state.get("round_no", 0)),
        prev_utilities=copy.deepcopy(state.get("prev_utilities") or {}),
        prev_choices=copy.deepcopy(state.get("prev_choices") or {}),
        prev_shares=copy.deepcopy(state.get("prev_shares") or {}),
        prev_potential=copy.deepcopy(state.get("prev_potential") or {}),
        incumbent_opening_scale=scale,
    )
