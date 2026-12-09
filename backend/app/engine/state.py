"""Runtime team state consumed by the pure scorer.

This is the second input to the engine, alongside the parsed `Casepack`. It is a
plain-data snapshot of one team at one round: the architecture graph they have
built, what they funded, who they assigned, and the signal ledger. The engine
takes it in and returns results out; it never mutates it, reads a clock, or
touches a database (invariant I2).

The evolution of this state between rounds -- training decay, the adoption
simulation, the change-volume resistance shock -- is round orchestration and
belongs to module 1.6. 1.4 scores a given snapshot. Where a field here is the
*output* of a 1.6 simulation (adoption, resistance), the traceability matrix
(design/02 section B) already lists it as persisted in a runtime table
(`round_result.adoption`, `org_unit.resistance`); 1.4 reads it, it does not
invent the formula that produced it.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from math import isfinite
from types import MappingProxyType
from typing import Literal


EdgeKind = Literal["network", "integration", "failover"]
ProcessState = Literal["redesigned", "partial", "unchanged"]


@dataclass(frozen=True)
class ArchNode:
    """One placed thing in the team's architecture graph.

    `throughput` preserves the historical scalar capacity input. A present
    `capacity_by_capability` instead supplies ceilings in each capability's demand
    unit; absent entries and `None` impose no ceiling. `serves` lists the capability
    keys this node participates in. One node retains one physical failure identity.
    """

    key: str
    roles_filled: tuple[str, ...]
    availability: float
    installed_round: int
    service_life_rounds: int
    serves: tuple[str, ...] = ()
    throughput: float | None = None
    owns_entities: tuple[tuple[str, str], ...] = ()  # (entity_key, level_of_detail)
    #: Runtime placement of the deployed item behind this node, one of on_prem/cloud/saas
    #: (never the derived `hybrid`, CONTRACTS.md placement). The `placement_count`
    #: precondition reads it; it is a 1.6 round-evolution field the pure 1.5 engine only
    #: reads. `None` means the round runner has not populated it (unused by the reference pack).
    placement: str | None = None
    capacity_by_capability: Mapping[str, float | None] | None = None
    base_rto_hours: float | None = None

    def __post_init__(self) -> None:
        capacities = self.capacity_by_capability
        if capacities is not None:
            if not isinstance(capacities, Mapping):
                raise ValueError("capacity_by_capability must be a mapping or None")
            if self.throughput is not None:
                raise ValueError("capacity_by_capability and throughput cannot both be supplied")
            copied = dict(capacities)
            for key, value in copied.items():
                if not isinstance(key, str) or not key.strip():
                    raise ValueError("capacity_by_capability keys must be nonempty strings")
                if value is not None:
                    _validate_numeric_input(value, f"capacity_by_capability[{key!r}]", positive=False)
            object.__setattr__(self, "capacity_by_capability", MappingProxyType(copied))
        if self.base_rto_hours is not None:
            _validate_numeric_input(self.base_rto_hours, "base_rto_hours", positive=True)

    @property
    def is_client_access(self) -> bool:
        return "client_access" in self.roles_filled


def _validate_numeric_input(value: float, name: str, *, positive: bool) -> None:
    """Validate only the additive inputs, leaving legacy scalar behavior unchanged."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        finite = isfinite(value)
    except OverflowError as exc:
        raise ValueError(f"{name} must be finitely representable") from exc
    if not finite or value < 0 or (positive and value == 0):
        bound = "positive" if positive else "nonnegative"
        raise ValueError(f"{name} must be finite and {bound}")


@dataclass(frozen=True)
class ArchEdge:
    src: str
    dst: str
    kind: EdgeKind = "network"


def _validate_key(value: str, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty string")


def _validate_count(value: int, name: str, *, positive: bool) -> None:
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer")
    _validate_numeric_input(value, name, positive=positive)


def _record_tuple(values, record_type: type, name: str) -> tuple:
    """Copy the two supported containers; never retain a caller-owned list."""
    if type(values) not in (tuple, list) or any(type(v) is not record_type for v in values):
        raise ValueError(f"{name} must be a tuple or list of {record_type.__name__}")
    return tuple(values)


@dataclass(frozen=True)
class EntityAccess:
    """One producer-authorized, one-hop grant of original source-owned data."""

    connection: str
    source: str
    receiver: str
    capability: str
    entity: str

    def __post_init__(self) -> None:
        for name in ("connection", "source", "receiver", "capability", "entity"):
            _validate_key(getattr(self, name), name)
        if self.source == self.receiver:
            raise ValueError("entity access source and receiver must differ")


@dataclass(frozen=True)
class DataFreshnessState:
    """Current-round freshness evidence supplied by the runtime producer."""

    coverage: float
    statuses: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        _validate_numeric_input(self.coverage, "data_freshness.coverage", positive=False)
        if self.coverage > 1:
            raise ValueError("data_freshness.coverage must be within 0..1")
        if len({entity for entity, _status in self.statuses}) != len(self.statuses):
            raise ValueError("duplicate data freshness entity")
        allowed = {"fresh", "produced_unserved", "unavailable"}
        if any(not entity or status not in allowed for entity, status in self.statuses):
            raise ValueError("invalid data freshness status")


@dataclass(frozen=True)
class FinancialModelState:
    """Round financial model produced from the runtime accounting ledger."""

    revenue: float
    capex_spend: int
    operating_cost: int
    event_loss: int
    technical_debt: int
    closing_capital: int
    closing_operating: int
    operating_margin: float
    capex_efficiency: float
    debt_burden: float
    score: float
    # Business P&L (pack economics). profit_margin may be negative; operating_margin
    # keeps its 0..1 meaning for packs without economics.
    profit_margin: float | None = None
    benefit: int = 0
    margin_target: float | None = None

    def __post_init__(self) -> None:
        if self.revenue <= 0 or any(value < 0 for value in (self.capex_spend, self.operating_cost, self.event_loss, self.technical_debt)):
            raise ValueError("invalid financial model amounts")
        for name in ("operating_margin", "capex_efficiency", "debt_burden", "score"):
            value = getattr(self, name)
            _validate_numeric_input(value, f"financial_model.{name}", positive=False)
            if value > 1:
                raise ValueError(f"financial_model.{name} must be within 0..1")


@dataclass(frozen=True)
class RepairCandidate:
    """Compact P4 attestation of a verified, credit-eligible repair witness."""

    candidate_key: str
    capital_cost: int
    effective_round: int
    affordable: bool

    def __post_init__(self) -> None:
        _validate_key(self.candidate_key, "candidate_key")
        if len(self.candidate_key) != 64 or any(c not in "0123456789abcdef" for c in self.candidate_key):
            raise ValueError("candidate_key must be a lowercase SHA256 hex digest")
        _validate_count(self.capital_cost, "capital_cost", positive=False)
        _validate_count(self.effective_round, "effective_round", positive=True)
        if type(self.affordable) is not bool:
            raise ValueError("affordable must be a bool")


@dataclass(frozen=True)
class RepairAssessment:
    """One watch's bounded assessment; empty candidates means unassessed."""

    signal: str
    checked_round: int
    candidates: tuple[RepairCandidate, ...]

    def __post_init__(self) -> None:
        _validate_key(self.signal, "signal")
        _validate_count(self.checked_round, "checked_round", positive=True)
        copied = _record_tuple(self.candidates, RepairCandidate, "candidates")
        if len({c.candidate_key for c in copied}) != len(copied):
            raise ValueError("duplicate repair candidate_key")
        object.__setattr__(self, "candidates", copied)


@dataclass(frozen=True)
class DeploymentState:
    """A catalog item placed into an org unit, with its rollout state.

    `is_primary_for` names the capability this deployment is the primary rollout
    of (the application whose adoption defines the capability's Organisation
    term). A deployment can serve several capabilities but is primary for at most
    one.
    """

    key: str
    catalog_key: str
    org_unit: str
    people_affected: int
    trained_count: int
    process: ProcessState
    adoption: float
    ever_trained: bool
    serves: tuple[str, ...] = ()
    is_primary_for: str | None = None
    initiated: bool = True
    abandoned: bool = False


@dataclass(frozen=True)
class OrgUnitState:
    key: str
    resistance: float  # persisted; design/02 org_unit.resistance


@dataclass(frozen=True)
class GovernanceState:
    capability: str
    owner_assigned: bool
    sponsor_assigned: bool


@dataclass(frozen=True)
class StaffPool:
    """The IT capacity pool (G1). `load_fte` is the operational load of everything
    the firm runs; `staff_fte` is the capacity available to carry it."""

    staff_fte: float
    load_fte: float


@dataclass(frozen=True)
class SignalState:
    key: str
    capability: str
    actionable: bool
    acted_before_fire: bool


@dataclass(frozen=True)
class ActionRecord:
    """One committed team action, as the immutable snapshot the 1.5 engine reads to decide
    which action cleared which signal (1.5 contract-spec section 5.5.1).

    Append-only history produced by 1.6 round evolution; the pure 1.5 engine never writes it.
    `action_type` is one of the closed ten-key `checks.ACTION_TYPES` set; `locked_round` is the
    round the team committed the action (the responsiveness clock); `capability` is the
    capability it targets (`None` = firm-wide, e.g. `add_policy`); `target_key` is the exact
    catalog item / platform tier / policy / node acted on; `cost` is the capex actually
    committed for it.
    """

    action_type: str
    locked_round: int
    capability: str | None = None
    target_key: str | None = None
    cost: int = 0


@dataclass(frozen=True)
class DecisionState:
    """One line of committed spend, keyed to a capability and an R/G/T tag.

    Feeds strategic alignment, portfolio concentration, the R/G/T mix and the
    maintenance floor (design/02 section C, all firm-wide).
    """

    key: str
    category: str
    capability: str | None
    capex: int
    rgt_tag: str  # run | grow | transform
    is_maintenance: bool = False


@dataclass(frozen=True)
class StakeholderDecisionAlignment:
    """Pre-resolved alignment of the team's decisions to one stakeholder's
    preferences, in [0, 1], and the capabilities that stakeholder cares about.

    Resolving a stakeholder's archetype-default-plus-override preference block
    against the decision state is the preference-model half of the two engines
    (design/01 section 5). 1.4 consumes the alignment scalar and the caring set;
    it does not re-run the preference resolution, which is authored content plus
    1.3's harvest, not scoring.
    """

    stakeholder: str
    alignment: float
    cares_about: tuple[str, ...]


@dataclass(frozen=True)
class PolicyDecisionState:
    """One information-policy switch as the team currently holds it (1.4 closeout).

    `policy` is a `PolicyOption.key`; `selected` is one of that policy's declared
    `options` (a machine key, never prose). `actively_decided` records whether the
    team committed a choice this round -- including deliberately RETAINING the
    authored default, which is a managed decision and distinct from never opening
    the screen.

    This is scorer input only. The runtime table that PRODUCES it round to round is
    1.6/2.x's, and that table carries `instance_id`; the pure scorer receives an
    immutable snapshot and performs no I/O (invariant I2). Interface FROZEN by the
    1.4 closeout packet; producer/consumer contract in `CONTRACTS.md`.
    """

    policy: str
    selected: str
    actively_decided: bool


@dataclass(frozen=True)
class TeamState:
    round: int
    declared_strategy: str
    nodes: tuple[ArchNode, ...]
    edges: tuple[ArchEdge, ...]
    deployments: tuple[DeploymentState, ...]
    org_units: tuple[OrgUnitState, ...]
    governance: tuple[GovernanceState, ...]
    staff: StaffPool
    signals: tuple[SignalState, ...]
    decisions: tuple[DecisionState, ...]
    stakeholder_alignments: tuple[StakeholderDecisionAlignment, ...] = ()
    #: The team's current information-policy switch selections. Empty means no
    #: switch was touched: every pack policy resolves to its authored `default`
    #: with `actively_decided=False` (1.4 closeout decision 6), which keeps the
    #: null path deterministic and backward-compatible with existing callers while
    #: still charging the information-policy discipline factor.
    policy_decisions: tuple[PolicyDecisionState, ...] = ()
    #: Immutable action history (1.6 output, 1.5 contract-spec section 5.5.1). The empty-tuple
    #: default preserves every existing constructor and the 1.4 pin; the 1.5 signal engine
    #: reads it to match a committed action to the signal it clears.
    action_history: tuple[ActionRecord, ...] = ()
    #: Remaining capital available for NEW commitments per round, index r-1 for round r, AFTER
    #: that round's already-committed spend is subtracted (1.6 output, contract-spec 5.5.2).
    #: The affordability test (`was_actionable`, O1) reads it; committed spend is already
    #: deducted, so it never double-counts. Empty default preserves existing constructors.
    available_funds_by_round: tuple[int, ...] = ()
    #: Per-capability debt ratio (1.6 output, contract-spec S5). `None` means the round runner
    #: did not supply it; the `debt_above` precondition then raises `MissingRoundInputError`
    #: rather than silently reading FALSE. Unreachable in v1 (no reference-pack event uses it).
    debt_ratio_by_capability: dict[str, float] | None = None
    #: None preserves historical ownership/routes; a tuple enables scoped production access.
    entity_access: tuple[EntityAccess, ...] | None = None
    #: P4 supplies complete current-round assessments; None retains generic legacy quotes.
    repair_assessments: tuple[RepairAssessment, ...] | None = None
    #: Optional M4 producer output. None preserves the historical scorer contract.
    data_freshness: DataFreshnessState | None = None
    financial_model: FinancialModelState | None = None

    def __post_init__(self) -> None:
        if self.entity_access is not None:
            copied = _record_tuple(self.entity_access, EntityAccess, "entity_access")
            if len(set(copied)) != len(copied):
                raise ValueError("duplicate entity access grant")
            object.__setattr__(self, "entity_access", copied)
        if self.repair_assessments is not None:
            copied = _record_tuple(self.repair_assessments, RepairAssessment, "repair_assessments")
            if len({a.signal for a in copied}) != len(copied):
                raise ValueError("duplicate repair assessment signal")
            object.__setattr__(self, "repair_assessments", copied)

    # -- convenience indexes, all pure ------------------------------------------
    def node(self, key: str) -> ArchNode | None:
        for n in self.nodes:
            if n.key == key:
                return n
        return None

    def nodes_serving(self, capability: str) -> tuple[ArchNode, ...]:
        return tuple(n for n in self.nodes if capability in n.serves)

    def deployments_serving(self, capability: str) -> tuple[DeploymentState, ...]:
        return tuple(d for d in self.deployments if capability in d.serves)

    def primary_deployment(self, capability: str) -> DeploymentState | None:
        for d in self.deployments:
            if d.is_primary_for == capability:
                return d
        return None

    def org_unit(self, key: str) -> OrgUnitState | None:
        for u in self.org_units:
            if u.key == key:
                return u
        return None

    def governance_for(self, capability: str) -> GovernanceState | None:
        for g in self.governance:
            if g.capability == capability:
                return g
        return None
