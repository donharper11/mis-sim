"""Strict, versioned P1 models.

The models in this module are intentionally independent of SQLAlchemy and of
the legacy round runner.  They are the typed seam consumed by the later
estate, organisation, consequence and service packets.
"""

from __future__ import annotations

import math
from app import scorecard_weights
import re
import copy
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Iterator, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, ValidationInfo, field_validator, model_validator


KEY_RE = re.compile(r"^[a-z][a-z0-9_]*$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
PLACEMENTS = {"on_prem", "cloud", "saas"}
COMMAND_CATEGORIES = {
    "buy_application": "application", "replace_application": "application",
    "buy_service": "platform_service", "replace_service": "platform_service",
    "connect": "integration", "disconnect": "integration",
    "cancel_order": "lifecycle", "retire_asset": "lifecycle", "project": "lifecycle",
    "train": "training", "set_process": "process_redesign", "communicate": "communication",
    "hire": "staffing", "set_support": "staffing", "assign": "governance",
    "set_primary": "governance", "declare_strategy": "governance", "set_policy": "policy",
    "respond": "event_response", "request_capital": "capital_request",
    # P2 transformation model (design/14): only packs that carry the model accept these.
    "model_buy": "transformation", "model_data": "transformation", "model_hire": "transformation",
    "model_bsc": "transformation", "model_training": "transformation", "model_objectives": "transformation", "model_strategy": "transformation",
    "model_governance": "transformation", "model_supply_chain": "transformation", "model_ap_policy": "transformation", "model_ap_transfer": "transformation", "model_ap_route": "transformation", "model_ap_parallel": "transformation", "model_ap_staff": "transformation", "model_stock_count": "transformation", "model_collections": "transformation", "model_guide_access": "transformation", "model_ap_lifecycle": "transformation", "model_implementation": "transformation",
    "model_request_response": "transformation", "model_program": "transformation",
    "model_lab": "transformation", "model_challenge_response": "transformation",
}
MODEL_OPS = {"model_bsc", "model_buy", "model_data", "model_hire", "model_training", "model_objectives", "model_strategy", "model_governance", "model_supply_chain", "model_ap_policy", "model_ap_transfer", "model_ap_route", "model_ap_parallel", "model_ap_staff", "model_stock_count", "model_collections", "model_guide_access", "model_ap_lifecycle", "model_implementation", "model_request_response", "model_program", "model_lab", "model_challenge_response"}
MODEL_LAB_ACTIONS = {"buy", "configure", "test", "deploy"}
MODEL_DATA_ACTIONS = {"audit", "cleanse", "govern"}
MODEL_TIERS = {"basic", "standard", "advanced", "premium"}
MODEL_TRAINING_FORMATS = {"class", "online", "vendor", "job"}
MODEL_TRAINING_PROVIDERS = {"hr", "vendor", "integrator"}
MODEL_BUY_OPTIONAL_FIELDS = {
    "tier", "addons",
    "training_format", "training_provider", "training_hours", "training_practice", "training_coach",
    "rollout_redesign", "rollout_rights", "rollout_project_team", "rollout_sponsor",
    "rollout_power_users", "rollout_incentives",
}
MODEL_TRAINING_OPTIONAL_FIELDS = {
    "training_format", "training_provider", "training_hours", "training_practice", "training_coach",
}
MODEL_SUPPLY_CHAIN_VALUES = {
    "signal_sharing": {"none", "forecast", "collaborative"},
}
MODEL_GOVERNANCE_VALUES = {
    "ownership": {"none", "assigned"},
    "access": {"open", "role_based", "least_privilege"},
    "quality_gate": {"none", "validation", "master_match"},
    "retention": {"none", "statutory"},
    "audit_cadence": {"none", "sample", "full"},
}
MODEL_ROLLOUT_SCORE_FIELDS = {
    "rollout_redesign", "rollout_rights", "rollout_project_team",
    "rollout_sponsor", "rollout_power_users", "rollout_incentives",
}
COMMAND_FIELDS: dict[str, tuple[str, ...]] = {
    "buy_application": ("catalog", "placement", "config", "primary_for", "tco_categories"),
    "replace_application": ("asset", "placement", "config"),
    "buy_service": ("service", "placement", "units"),
    "replace_service": ("asset", "placement", "units"),
    "connect": ("src", "dst", "kind", "entity", "tier"),
    "disconnect": ("connection",),
    "cancel_order": ("order",), "retire_asset": ("asset",),
    "project": ("order", "choice"), "train": ("asset", "option"),
    "set_process": ("asset", "choice"), "communicate": ("org_unit", "option"),
    "hire": ("option",), "set_support": ("tier", "covered_assets"),
    "assign": ("capability", "owner", "sponsor"),
    "set_primary": ("capability", "asset"), "declare_strategy": ("strategy",),
    "set_policy": ("policy", "selected"),
    "respond": ("event", "option", "rationale_tag", "note"),
    "request_capital": ("amount", "reason"),
    "model_buy": ("option", "rollout", "train", "licences", "cutover"),
    "model_data": ("action", "entity"),
    "model_hire": ("kind", "units"),
    "model_training": ("target", "train"),
    "model_bsc": ("weights",),
    "model_objectives": ("objectives",),
    "model_strategy": ("strategy",),
    "model_governance": ("ownership", "access", "quality_gate", "retention", "audit_cadence"),
    "model_supply_chain": ("signal_sharing",),
    "model_ap_policy": ("choice",),
    "model_ap_transfer": ("choice",),
    "model_ap_route": ("choice",),
    "model_guide_access": ("choice",),
    "model_collections": ("choice",),
    "model_stock_count": ("choice",),
    "model_ap_staff": ("choice",),
    "model_ap_parallel": ("choice",),
    "model_ap_lifecycle": ("choice",),
    "model_implementation": ("module", "choice", "target", "mapping"),
    "model_request_response": ("request", "choice", "note"),
    "model_program": ("program",),
    "model_lab": ("module", "action"),
    "model_challenge_response": ("challenge", "choice", "note"),
}
NULLABLE_COMMAND_FIELDS = {"primary_for", "entity", "tier", "owner", "sponsor", "asset", "note"}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, validate_assignment=True)


def _key(value: str, limit: int = 64) -> str:
    if not isinstance(value, str) or not KEY_RE.fullmatch(value) or len(value) > limit:
        raise ValueError(f"must be lower snake_case and at most {limit} characters")
    return value


def _machine_key(value: str, field: str = "key") -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= 64 or not KEY_RE.fullmatch(value):
        raise ValueError(f"{field} must be a bounded lower snake_case key")
    return value


def _finite(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("must be a finite number")
    return float(value)


class SimulationError(ValueError):
    """Closed, machine-readable error at the P1 boundary."""

    CODES = {
        "not_found", "invalid_input", "invalid_reference", "conflicting_commands",
        "unaffordable", "revision_conflict", "locked", "round_state", "pack_mismatch",
        "scope_exists", "unsupported_operation", "arrival_after_game_end", "invalid_output",
        "schedule_claim_lost",
    }

    def __init__(self, code: str, field: str = "", details: dict[str, Any] | None = None):
        if code not in self.CODES:
            raise ValueError(f"unknown simulation error code: {code}")
        self.code, self.field, self.details = code, field, details or {}
        super().__init__(f"{code}{(': ' + field) if field else ''}")


class CommandV1(StrictModel):
    key: StrictStr = Field(min_length=1, max_length=48)
    op: StrictStr
    # The union of the frozen operation fields.  The validator below supplies
    # the closed discriminated vocabulary while keeping a convenient public DTO.
    catalog: str | None = None
    host: str | None = None
    placement: str | None = None
    config: str | None = None
    primary_for: str | None = None
    tco_categories: list[str] | None = None
    service: str | None = None
    units: StrictInt | None = None
    asset: str | None = None
    src: str | None = None
    dst: str | None = None
    kind: str | None = None
    entity: str | None = None
    tier: str | None = None
    connection: str | None = None
    order: str | None = None
    choice: str | None = None
    option: str | None = None
    org_unit: str | None = None
    covered_assets: list[str] | None = None
    capability: str | None = None
    owner: str | None = None
    sponsor: str | None = None
    strategy: str | None = None
    policy: str | None = None
    selected: str | None = None
    event: str | None = None
    rationale_tag: str | None = None
    note: str | None = None
    amount: StrictInt | None = None
    reason: str | None = None
    # P2 transformation model fields
    target: str | None = None
    rollout: str | None = None
    train: float | None = None
    licences: float | None = None
    cutover: str | None = None
    action: str | None = None
    weights: dict[str, StrictInt] | None = None
    objectives: list[StrictStr] | None = None
    ownership: str | None = None
    access: str | None = None
    quality_gate: str | None = None
    retention: str | None = None
    audit_cadence: str | None = None
    signal_sharing: str | None = None
    request: str | None = None
    program: str | None = None
    module: str | None = None
    action: str | None = None
    mapping: dict[StrictStr, StrictStr] | None = None
    lab_config: dict[str, Any] | None = None
    challenge: str | None = None
    # P2 transformation rich decision fields (optional on model_buy; absent = calibrated default).
    addons: dict[str, StrictInt] | None = None
    training_format: str | None = None
    training_provider: str | None = None
    training_hours: StrictInt | None = None
    training_practice: StrictInt | None = None
    training_coach: StrictInt | None = None
    rollout_redesign: StrictInt | None = None
    rollout_rights: StrictInt | None = None
    rollout_project_team: StrictInt | None = None
    rollout_sponsor: StrictInt | None = None
    rollout_power_users: StrictInt | None = None
    rollout_incentives: StrictInt | None = None

    @field_validator("key")
    @classmethod
    def valid_command_key(cls, value: str) -> str:
        return _key(value, 48)

    @model_validator(mode="after")
    def validate_operation(self) -> "CommandV1":
        if self.op not in COMMAND_CATEGORIES:
            raise ValueError("unknown command operation")
        fields = COMMAND_FIELDS[self.op]
        extra = (MODEL_BUY_OPTIONAL_FIELDS if self.op == "model_buy"
                 else MODEL_TRAINING_OPTIONAL_FIELDS if self.op == "model_training"
                 else {"target"} if self.op in {"model_program", "model_ap_transfer", "model_ap_parallel"}
                 else {"host"} if self.op == "model_implementation"
                 else {"lab_config"} if self.op == "model_lab" else set())
        unexpected = self.model_fields_set - (set(fields) | {"key", "op"} | extra)
        if unexpected:
            raise ValueError(f"fields not allowed for {self.op}: {sorted(unexpected)}")
        nullable = {"primary_for", "entity", "tier", "owner", "sponsor", "note"}
        if self.op == "set_primary":
            nullable.add("asset")
        for field in fields:
            if field == "note" and field not in self.model_fields_set:
                continue
            if field not in self.model_fields_set:
                raise ValueError(f"{self.op} requires {field}")
            value = getattr(self, field)
            if value is None and field not in nullable:
                raise ValueError(f"{self.op}.{field} cannot be null")
        if self.placement is not None and self.placement not in PLACEMENTS:
            raise ValueError("invalid placement")
        if self.units is not None and self.units <= 0:
            raise ValueError("units must be positive")
        if self.amount is not None and self.amount <= 0:
            raise ValueError("amount must be positive")
        if self.reason is not None and (not self.reason.strip() or len(self.reason) > 1000):
            raise ValueError("reason must be nonempty and at most 1000 characters")
        if self.note is not None and len(self.note) > 2000:
            raise ValueError("note must be at most 2000 characters")
        if self.op == "connect" and self.kind not in {"network", "integration", "failover"}:
            raise ValueError("invalid connection kind")
        if self.op == "project" and self.choice not in {"continue", "pause", "kill"}:
            raise ValueError("invalid project choice")
        if self.op == "set_process" and self.choice not in {"unchanged", "partial", "redesigned"}:
            raise ValueError("invalid process choice")
        if self.op == "set_support" and self.tier is None and self.covered_assets is None:
            raise ValueError("set_support requires tier or covered_assets")
        if self.op in MODEL_OPS:
            if self.op == "model_implementation" and (
                self.choice not in {"test", "deploy", "cancel", "rollback", "retire", "activate"}
                or len(self.mapping) > 12 or not self.target or not self.module
            ):
                raise ValueError("Invalid implementation request")
            if self.op == "model_bsc" and not scorecard_weights.valid(self.weights):
                raise ValueError("Use four whole percentages totaling 100.")
            if self.op == "model_strategy":
                if self.strategy is None:
                    raise ValueError("model_strategy needs a strategy")
            if self.op == "model_data" and (self.entity is None or self.action not in MODEL_DATA_ACTIONS):
                raise ValueError("model_data needs an entity and an action of audit, cleanse or govern")
            if self.op == "model_objectives":
                if self.objectives is None or not 1 <= len(self.objectives) <= 3:
                    raise ValueError("model_objectives must select between 1 and 3 objectives")
                if len(set(self.objectives)) != len(self.objectives):
                    raise ValueError("model_objectives cannot repeat an objective")
            if self.op == "model_governance":
                for field, allowed in MODEL_GOVERNANCE_VALUES.items():
                    value = getattr(self, field)
                    if value not in allowed:
                        raise ValueError(f"{field} must be one of {', '.join(sorted(allowed))}")
            if self.op == "model_ap_route" and self.choice not in {"auto", "manual"}:
                raise ValueError("invalid receipt route")
            if self.op == "model_guide_access" and self.choice not in {"shared", "limited", "offline"}:
                raise ValueError("invalid guide access")
            if self.op == "model_collections" and self.choice not in {"standard", "followup"}:
                raise ValueError("invalid collection policy")
            if self.op == "model_stock_count" and self.choice != "count":
                raise ValueError("invalid stock count")
            if self.op == "model_ap_staff" and self.choice not in {"lean", "standard", "support"}:
                raise ValueError("invalid staffing policy")
            if self.op == "model_ap_lifecycle" and self.choice not in {"cancel", "rollback", "retire"}:
                raise ValueError("invalid migration action")
            if self.op in {"model_ap_transfer", "model_ap_parallel"} and self.choice not in {"kingdee", "custom_erp", "sap", "netsuite"}:
                raise ValueError("invalid invoice destination")
            if self.op == "model_ap_policy" and self.choice not in {"review", "strict", "delegated"}:
                raise ValueError("invalid invoice policy")
            if self.op == "model_supply_chain":
                for field, allowed in MODEL_SUPPLY_CHAIN_VALUES.items():
                    value = getattr(self, field)
                    if value not in allowed:
                        raise ValueError(f"{field} must be one of {', '.join(sorted(allowed))}")
            if self.op == "model_request_response" and (self.request is None or self.choice is None):
                raise ValueError("model_request_response needs a request and a choice")
            if self.op == "model_program" and self.program is None:
                raise ValueError("model_program needs a program")
            if self.op == "model_lab":
                if self.module is None or self.action is None:
                    raise ValueError("model_lab needs a module and an action")
                if self.action not in MODEL_LAB_ACTIONS:
                    raise ValueError("model_lab action must be buy, configure, test or deploy")
                if self.lab_config is not None and not isinstance(self.lab_config, dict):
                    raise ValueError("model_lab lab_config must be an object")
                if self.lab_config is not None and len(self.lab_config) > 20:
                    raise ValueError("model_lab lab_config has too many fields")
            if self.op == "model_challenge_response":
                if self.challenge is None or self.choice is None:
                    raise ValueError("model_challenge_response needs a challenge and a choice")
            for share in (self.train, self.licences):
                if share is not None and (isinstance(share, bool) or not math.isfinite(share) or not 0 <= share <= 1):
                    raise ValueError("train and licences are shares between 0 and 1")
        if self.op in {"model_buy", "model_training"}:
            if self.training_format is not None and self.training_format not in MODEL_TRAINING_FORMATS:
                raise ValueError("training_format must be class, online, vendor or job")
            if self.training_provider is not None and self.training_provider not in MODEL_TRAINING_PROVIDERS:
                raise ValueError("training_provider must be hr, vendor or integrator")
            if self.training_hours is not None and not 2 <= self.training_hours <= 40:
                raise ValueError("training_hours must be between 2 and 40")
            for name in ("training_practice", "training_coach"):
                value = getattr(self, name)
                if value is not None and not 0 <= value <= 100:
                    raise ValueError(f"{name} must be between 0 and 100")
        if self.op == "model_buy":
            if self.tier is not None and self.tier not in MODEL_TIERS:
                raise ValueError("tier must be basic, standard, advanced or premium")
            if self.addons is not None:
                if len(self.addons) > 10:
                    raise ValueError("addons must map up to 10 add-on keys")
                for key, level in self.addons.items():
                    _key(key)
                    if not 0 <= level <= 100:
                        raise ValueError("addon levels must be between 0 and 100")
            for name in MODEL_ROLLOUT_SCORE_FIELDS:
                value = getattr(self, name)
                if value is not None and not 0 <= value <= 100:
                    raise ValueError(f"{name} must be between 0 and 100")
        if self.tco_categories is not None:
            if len(set(self.tco_categories)) != len(self.tco_categories):
                raise ValueError("duplicate tco category")
        for name, value in self.__dict__.items():
            if name in {"key", "op", "reason", "note"} or value is None:
                continue
            if isinstance(value, str):
                _key(value)
            elif isinstance(value, list):
                for item in value:
                    _key(item)
        return self


class SheetPatchV1(StrictModel):
    version: Literal[1]
    replace_categories: dict[str, list[CommandV1]]

    @model_validator(mode="after")
    def validate_categories(self) -> "SheetPatchV1":
        keys: set[str] = set()
        for category, commands in self.replace_categories.items():
            if category not in set(COMMAND_CATEGORIES.values()):
                raise ValueError("unknown command category")
            for command in commands:
                if COMMAND_CATEGORIES[command.op] != category:
                    raise ValueError("command category does not match operation")
                if command.key in keys:
                    raise ValueError("duplicate command key")
                keys.add(command.key)
        return self


class CatalogRuntimeV1(StrictModel):
    purchasable_placements: list[str]
    capacity_by_capability: dict[str, float | None]
    capacity_multiplier_by_config: dict[str, float]
    opex_multiplier_by_config: dict[str, float]

    @model_validator(mode="after")
    def unique_placements(self) -> "CatalogRuntimeV1":
        if len(set(self.purchasable_placements)) != len(self.purchasable_placements):
            raise ValueError("duplicate purchasable placement")
        return self


class SupplyV1(StrictModel):
    compute: float
    storage_gb: float


class ServiceRuntimeV1(StrictModel):
    serves: list[str]
    availability: float
    service_life_rounds: StrictInt
    capacity_by_capability: dict[str, float | None]
    supply_by_placement: dict[str, SupplyV1]
    max_units: StrictInt

    @model_validator(mode="after")
    def unique_serves(self) -> "ServiceRuntimeV1":
        if len(set(self.serves)) != len(self.serves):
            raise ValueError("duplicate service capability")
        if isinstance(self.availability, bool) or not math.isfinite(self.availability) or not 0 <= self.availability <= 1:
            raise ValueError("availability must be finite and within 0..1")
        if any(value is not None and (not math.isfinite(value) or value <= 0) for value in self.capacity_by_capability.values()):
            raise ValueError("service capacity must be positive or null")
        return self


class CaptureStorageSettingsV1(StrictModel):
    """Authored data-capture and retention behavior for a platform service."""

    capture_enabled: bool = True
    storage_rounds: StrictInt = Field(default=1, ge=1)


class HiringOptionV1(StrictModel):
    fte: float
    wage_per_round: StrictInt
    lead_time_rounds: StrictInt


class CommunicationOptionV1(StrictModel):
    cost: StrictInt
    resistance_reduction: float


class UnitV1(StrictModel):
    label: StrictStr
    initial_resistance: float

    @field_validator("initial_resistance")
    @classmethod
    def valid_resistance(cls, value: float) -> float:
        if isinstance(value, bool) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("initial resistance must be finite and within 0..1")
        return value


class PeopleV1(StrictModel):
    training_retention: float
    resistance_retention: float
    arrival_shock: float
    strategy_shock: float
    resistance_ceiling: float
    adoption_adjustment: float
    sponsor_present: float
    sponsor_absent: float
    staff_floor: float
    starting_wage_per_fte: StrictInt
    placement_staff_multiplier: dict[str, float]
    hiring_options: dict[str, HiringOptionV1]
    communication_options: dict[str, CommunicationOptionV1]
    units: dict[str, UnitV1]


class InitialAssetV1(StrictModel):
    id: str
    source_kind: Literal["catalog", "service"]
    source_key: str
    placement: str
    config: str | None
    units: StrictInt
    installed_round: StrictInt


class InitialConnectionV1(StrictModel):
    id: str
    src: str
    dst: str
    kind: Literal["network", "integration", "failover"]
    entity: str | None
    tier: str | None


class GovernanceV1(StrictModel):
    owner: str | None
    sponsor: str | None


class InitialV1(StrictModel):
    assets: list[InitialAssetV1]
    connections: list[InitialConnectionV1]
    training_fraction: float
    adoption: float
    process_with_option: Literal["partial", "redesigned"]
    process_without_option: Literal["unchanged"]
    primary: dict[str, str | None]
    governance: dict[str, GovernanceV1]


class ConnectionTermsV1(StrictModel):
    capex_source: Literal["none", "integration_tier"]
    opex: StrictInt
    staff_load: float


class CapitalRequestRulesV1(StrictModel):
    """Pack-authored CFO approval contract for ``request_capital``."""

    max_amount: StrictInt = Field(gt=0)
    minimum_reason_length: StrictInt = Field(ge=1, le=1000)
    approval_rounds: list[StrictInt]

    @model_validator(mode="after")
    def valid_rounds(self) -> "CapitalRequestRulesV1":
        if len(self.approval_rounds) != len(set(self.approval_rounds)):
            raise ValueError("capital request approval rounds must be unique")
        if any(round_number < 1 for round_number in self.approval_rounds):
            raise ValueError("capital request approval rounds must be positive")
        return self


class AccountingV1(StrictModel):
    opening_capital: StrictInt
    opening_operating: StrictInt
    operating_allowances: list[StrictInt]
    connection_terms: dict[str, ConnectionTermsV1]
    cancellation: Literal["sunk"]
    platform_capability: str
    decision_attribution_version: Literal[1]
    action_attribution_version: Literal[1]
    capital_request: CapitalRequestRulesV1
    tco_estimators: dict[str, Literal["full_training", "basic_integration", "full_process", "compute_unit", "backup_unit", "capex_fraction", "max_policy", "one_round_opex"]]
    tco_capex_fraction: float
    process_partial_fraction: float

    @model_validator(mode="after")
    def exact_tco_estimators(self) -> "AccountingV1":
        expected = {
            "training": "full_training", "integration": "basic_integration",
            "process_redesign": "full_process", "capacity": "compute_unit",
            "backup": "backup_unit", "lifecycle": "capex_fraction",
            "policy": "max_policy", "maintenance": "one_round_opex",
            "data_migration": "capex_fraction",
        }
        if self.tco_estimators != expected:
            raise ValueError("tco_estimators must equal the closed P1 estimator map")
        return self


class PreferenceViewV1(StrictModel):
    metric: str
    ideal: float | str
    weight: float
    source_note: str


class PreferenceRuleV1(StrictModel):
    stakeholder: str
    cares_about: list[str]
    views: list[PreferenceViewV1]


class PreferenceDispositionV1(StrictModel):
    source_path: str
    disposition: Literal["live_v1", "context_m4", "no_preference"]
    runtime_views: list[str]
    reason: str


class PreferencesV1(StrictModel):
    rules: list[PreferenceRuleV1]
    dispositions: list[PreferenceDispositionV1]

    @model_validator(mode="after")
    def unique_sources(self) -> "PreferencesV1":
        paths = [item.source_path for item in self.dispositions]
        if len(paths) != len(set(paths)):
            raise ValueError("duplicate preference disposition")
        for rule in self.rules:
            if len(rule.cares_about) != len(set(rule.cares_about)):
                raise ValueError("duplicate caring capability")
        return self


class ResponseDispositionV1(StrictModel):
    fund_effect: Literal["prevent_current_round"]
    explanation: str


class ProvenanceEntryV1(StrictModel):
    source: Literal["AUTHORED", "HARVESTED", "PINNED"]
    note: str


class RuntimeContentV1(StrictModel):
    version: Literal[1]
    catalog: dict[str, CatalogRuntimeV1]
    services: dict[str, ServiceRuntimeV1]
    capture_storage: dict[str, CaptureStorageSettingsV1] = Field(default_factory=dict)
    drivers: dict[str, list[float]]
    people: PeopleV1
    initial: InitialV1
    accounting: AccountingV1
    preferences: PreferencesV1
    response_disposition: dict[str, ResponseDispositionV1]
    provenance: dict[str, ProvenanceEntryV1]
    units: dict[str, StrictStr]

    @model_validator(mode="after")
    def validate_numbers(self) -> "RuntimeContentV1":
        def walk(value: Any, path: str = ""):
            if isinstance(value, bool):
                if path.endswith("/capture_enabled"):
                    return
                raise ValueError(f"boolean is not a numeric/content value at {path}")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"non-finite numeric value at {path}")
            if isinstance(value, dict):
                for k, v in value.items(): walk(v, f"{path}/{k}")
            elif isinstance(value, list):
                for i, v in enumerate(value): walk(v, f"{path}/{i}")
        walk(self.model_dump())
        return self


# Detached views shared within one scope: {id(pack): (pack, {"casepack": copy, "runtime": copy})}.
_SHARED_PACK_VIEWS: ContextVar[dict[int, tuple[Any, dict[str, Any]]] | None] = ContextVar("_SHARED_PACK_VIEWS", default=None)


@contextmanager
def pack_view_scope() -> Iterator[None]:
    """Within this scope each RuntimePackV1 hands out one detached copy.

    Used per service operation and per API request.  Nested scopes reuse the
    outer one.  Copies are taken lazily on first access and discarded on exit.
    """
    if _SHARED_PACK_VIEWS.get() is not None:
        yield
        return
    token = _SHARED_PACK_VIEWS.set({})
    try:
        yield
    finally:
        _SHARED_PACK_VIEWS.reset(token)


class RuntimePackV1(StrictModel):
    """Bound immutable semantic bundle (the constructor copies its inputs)."""

    casepack: Any
    runtime: RuntimeContentV1
    pack_digest: StrictStr = Field(pattern=HEX64_RE.pattern)
    canonical_bytes: bytes
    #: P2 transformation model content (design/14), or None for packs without the model.
    transformation: Any = None

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    def validate_state(self, value: Any) -> CheckpointStateV1:
        """Validate a checkpoint against this pack's capability vocabulary.

        Capability keys are content references, so a state cannot use the
        module-level Riverside vocabulary as its authority.  The explicit
        helper keeps the binding at the loaded ``RuntimePackV1`` boundary while
        allowing the DTO itself to remain usable for structural validation.
        """
        capabilities = tuple(item.key for item in self.casepack.capabilities)
        return CheckpointStateV1.model_validate(value, context={"capabilities": capabilities})

    @contextmanager
    def shared_view(self) -> Iterator[None]:
        """Share one detached copy of the semantic inputs for one operation.

        Outside a sharing scope every access to ``casepack``/``runtime``
        returns a fresh deep copy.  Inside one, accesses from the same context
        return one copy taken on first use, so a single read no longer
        deep-copies the whole pack hundreds of times.  The bound content and
        digest stay unreachable: the shared object is itself a detached copy
        and is dropped when the scope exits.
        """
        with pack_view_scope():
            yield

    def __getattribute__(self, name: str):
        # Do not expose mutable aliases to the bound semantic inputs.  Later
        # packets receive detached copies; the digest and bound content remain
        # unchanged if a caller mutates a returned view.
        value = super().__getattribute__(name)
        if name in {"casepack", "runtime"}:
            views = _SHARED_PACK_VIEWS.get()
            if views is None:
                return copy.deepcopy(value)
            entry = views.get(id(self))
            if entry is None or entry[0] is not self:
                entry = (self, {})
                views[id(self)] = entry
            detached = entry[1]
            if name not in detached:
                detached[name] = copy.deepcopy(value)
            return detached[name]
        return value


class PackIdentityV1(StrictModel):
    key: str
    version: str
    digest: StrictStr = Field(pattern=HEX64_RE.pattern)


class OperatingForecastV1(StrictModel):
    round: StrictInt; opening: StrictInt; allowance: StrictInt; recurring: StrictInt; closing: StrictInt

    @model_validator(mode="after")
    def valid_forecast(self) -> "OperatingForecastV1":
        if min(self.round, self.opening, self.allowance, self.recurring, self.closing) < 0:
            raise ValueError("operating forecast rounds and money must be nonnegative")
        return self


class WarningV1(StrictModel):
    code: Literal["operating_deficit", "unpriced_repair"]
    keys: list[str]


class PreviewV1(StrictModel):
    version: Literal[1]
    round: StrictInt
    normalized_commands: list[CommandV1]
    arrivals: list[str]; retirements: list[str]; expiries: list[str]
    capital_available: StrictInt; capital_spend: StrictInt; capital_remaining: StrictInt
    operating_runrate: StrictInt
    operating_forecast: list[OperatingForecastV1]
    challenges: list[dict[str, Any]]
    repair_assessments: list[dict[str, Any]]
    prevented_events: list[str]; would_fire: list[str]
    cost_entries: list[dict[str, Any]]; warnings: list[WarningV1]


class SheetViewV1(StrictModel):
    version: Literal[1]
    round: StrictInt; revision: StrictInt; locked_revision: StrictInt | None
    commands: list[CommandV1]; preview: PreviewV1


class RunViewV1(StrictModel):
    version: Literal[1]
    pack_identity: PackIdentityV1
    current_round: StrictInt
    status: Literal["draft", "locked", "completed"]
    checkpoint_round: StrictInt
    checkpoint_digest: StrictStr = Field(pattern=HEX64_RE.pattern)
    state: CheckpointStateV1
    sheet: SheetViewV1 | None


class CostEntryV1(StrictModel):
    round: StrictInt; kind: str; source: str
    asset: str | None = None; capability: str | None = None; category: str | None = None
    capital_delta: StrictInt; operating_delta: StrictInt

    @model_validator(mode="after")
    def valid_cost_keys(self) -> "CostEntryV1":
        for value, field in ((self.kind, "kind"), (self.source, "source"), (self.asset, "asset"), (self.capability, "capability"), (self.category, "category")):
            if value is not None: _machine_key(value, field)
        return self


class EffectCandidateV1(StrictModel):
    effect_kind: Literal["arrival", "replacement", "training", "process", "integration", "support", "retirement", "policy"]
    source_round: StrictInt; source_command: str; effect_round: StrictInt
    asset_id: str | None; target_key: str | None; capabilities: list[str]
    cost: StrictInt
    action_type: Literal["add_node", "scale_node", "move_to_cloud", "upgrade_component", "add_training", "redesign_process", "add_service_tier", "retire_component", "add_policy"]


class ResourceViewV1(StrictModel):
    by_placement: dict[str, dict[str, float]]
    by_asset: dict[str, dict[str, Any]]
    integration_load: float; policy_load: float; total_load: float; total_opex: StrictInt


class StaffPoolV1(StrictModel):
    capacity: float; load: float; available: float


class StakeholderDecisionAlignmentV1(StrictModel):
    stakeholder: str; value: float; cares_about: list[str]


class EstateDeltaV1(StrictModel):
    assets: dict[str, AssetV1]; connections: dict[str, ConnectionV1]; projects: dict[str, ProjectV1]
    hiring_orders: dict[str, dict[str, Any]]; staff_hires: list[dict[str, Any]]; rollouts: dict[str, RolloutV1]; primary: dict[str, str | None]
    charge_entries: list[CostEntryV1]; arrived_ids: list[str]; retired_ids: list[str]; expired_ids: list[str]; effect_candidates: list[EffectCandidateV1]


class OrgDeltaV1(StrictModel):
    rollouts: dict[str, RolloutV1]; unit_resistance: dict[str, float]; governance: dict[str, GovernanceStateV1]
    primary: dict[str, str | None]; policies: dict[str, PolicyStateV1]; support: SupportV1
    hiring_orders: dict[str, HiringOrderV1]; staff_hires: list[StaffHireV1]
    strategy: str; strategy_declared_round: StrictInt; staff: StaffPoolV1
    communication: dict[str, str]; charge_entries: list[CostEntryV1]; stakeholder_alignments: list[StakeholderDecisionAlignmentV1]
    effect_candidates: list[EffectCandidateV1]


class TransitionV1(StrictModel):
    state: CheckpointStateV1; result: dict[str, Any]; preview: PreviewV1


class AssetV1(StrictModel):
    id: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    source_kind: Literal["catalog", "service"]; source_key: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    placement: str; config: str | None; units: StrictInt
    installed_round: StrictInt; retired_round: StrictInt | None

    @model_validator(mode="after")
    def valid_asset_numbers(self) -> "AssetV1":
        if self.units <= 0 or self.installed_round < 0 or (self.retired_round is not None and self.retired_round < self.installed_round):
            raise ValueError("invalid asset units or rounds")
        if self.placement not in PLACEMENTS: raise ValueError("invalid asset placement")
        if self.config is not None: _machine_key(self.config, "config")
        return self


class ProjectV1(StrictModel):
    id: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    asset_id: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    source_kind: Literal["catalog", "service"]; source_key: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    placement: str; config: str | None; units: StrictInt; ordered_round: StrictInt
    paid_capex: StrictInt; remaining_lead: StrictInt
    status: Literal["pending", "paused", "arrived", "cancelled", "abandoned"]
    replacement_target: str | None; tco_categories: list[str]

    @model_validator(mode="after")
    def valid_project_numbers(self) -> "ProjectV1":
        if self.units <= 0 or self.ordered_round < 0 or self.paid_capex < 0 or self.remaining_lead < 0:
            raise ValueError("invalid project units, money or rounds")
        if self.placement not in PLACEMENTS:
            raise ValueError("invalid project placement")
        for value, field in ((self.config, "config"), (self.replacement_target, "replacement_target")):
            if value is not None: _machine_key(value, field)
        if any(not isinstance(value, str) or not 1 <= len(value) <= 64 or not KEY_RE.fullmatch(value) for value in self.tco_categories):
            raise ValueError("invalid TCO category key")
        return self


class ConnectionV1(StrictModel):
    id: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    src: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    dst: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    kind: Literal["network", "integration", "failover"]
    entity: str | None; tier: str | None; created_round: StrictInt; retired_round: StrictInt | None

    @model_validator(mode="after")
    def valid_connection_rounds(self) -> "ConnectionV1":
        if self.created_round < 0 or (self.retired_round is not None and self.retired_round < self.created_round):
            raise ValueError("invalid connection rounds")
        if self.entity is not None: _machine_key(self.entity, "entity")
        if self.tier is not None: _machine_key(self.tier, "tier")
        return self


class RolloutV1(StrictModel):
    trained_count: StrictInt; adoption: float
    process: Literal["unchanged", "partial", "redesigned"]
    ever_trained: bool; lifecycle: Literal["active", "retired", "abandoned"]

    @model_validator(mode="after")
    def valid_rollout(self) -> "RolloutV1":
        if self.trained_count < 0 or isinstance(self.adoption, bool) or not math.isfinite(self.adoption) or not 0 <= self.adoption <= 1:
            raise ValueError("invalid rollout count or adoption")
        return self


class GovernanceStateV1(StrictModel):
    owner: str | None; sponsor: str | None

    @model_validator(mode="after")
    def valid_governance_keys(self) -> "GovernanceStateV1":
        if self.owner is not None: _machine_key(self.owner, "owner")
        if self.sponsor is not None: _machine_key(self.sponsor, "sponsor")
        return self


class PolicyStateV1(StrictModel):
    selected: str; actively_decided: bool

    @field_validator("selected")
    @classmethod
    def valid_selected(cls, value: str) -> str:
        return _machine_key(value, "selected")


class SupportV1(StrictModel):
    tier: str | None; covered_assets: list[str]

    @model_validator(mode="after")
    def valid_support_keys(self) -> "SupportV1":
        if self.tier is not None: _machine_key(self.tier, "tier")
        for value in self.covered_assets: _machine_key(value, "covered_assets")
        return self


class ActionRecordV1(StrictModel):
    action_type: str; locked_round: StrictInt; capability: str | None
    target_key: str | None; cost: StrictInt

    @model_validator(mode="after")
    def valid_action_record(self) -> "ActionRecordV1":
        if self.locked_round < 0 or self.cost < 0:
            raise ValueError("invalid action round or cost")
        _machine_key(self.action_type, "action_type")
        if self.capability is not None: _machine_key(self.capability, "capability")
        if self.target_key is not None: _machine_key(self.target_key, "target_key")
        return self


class ActionEnvelopeV1(StrictModel):
    id: StrictStr = Field(pattern=HEX64_RE.pattern)
    source_round: StrictInt; source_command: str; effect_round: StrictInt
    record: ActionRecordV1

    @model_validator(mode="after")
    def valid_action_rounds(self) -> "ActionEnvelopeV1":
        if self.source_round < 0 or self.effect_round < self.source_round:
            raise ValueError("invalid action envelope rounds")
        _machine_key(self.source_command, "source_command")
        return self


class HiringOrderV1(StrictModel):
    id: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    option: str; ordered_round: StrictInt; remaining_lead: StrictInt
    status: Literal["pending", "arrived", "cancelled"]; arrival_round: StrictInt | None

    @model_validator(mode="after")
    def valid_hiring_order(self) -> "HiringOrderV1":
        if self.ordered_round < 0 or self.remaining_lead < 0 or (self.arrival_round is not None and self.arrival_round < self.ordered_round):
            raise ValueError("invalid hiring order rounds")
        _machine_key(self.option, "option")
        return self


class StaffHireV1(StrictModel):
    order_id: str; option: str; arrival_round: StrictInt

    @field_validator("arrival_round")
    @classmethod
    def nonnegative_arrival(cls, value: int) -> int:
        if value < 0: raise ValueError("arrival round must be nonnegative")
        return value

    @model_validator(mode="after")
    def valid_staff_keys(self) -> "StaffHireV1":
        _machine_key(self.order_id, "order_id"); _machine_key(self.option, "option")
        return self


class DebtV1(StrictModel):
    signal: str; episode_id: StrictInt; capability: str; opened_round: StrictInt
    amount: StrictInt; settled_round: StrictInt | None

    @model_validator(mode="after")
    def valid_debt(self) -> "DebtV1":
        if self.episode_id < 0 or self.opened_round < 0 or self.amount < 0 or (self.settled_round is not None and self.settled_round < self.opened_round):
            raise ValueError("invalid debt money or rounds")
        _machine_key(self.signal, "signal"); _machine_key(self.capability, "capability")
        return self


class SignalV1(StrictModel):
    key: str; episode_id: StrictInt; capability: str; metric: str; metric_kind: str
    value: float; severity: Literal["warning", "critical"]
    status: Literal["open", "cleared", "fired"]
    first_shown_round: StrictInt; cleared_round: StrictInt | None; fire_round: StrictInt | None
    cleared_by: list[str]; was_actionable: bool; cheapest_fix_when_raised: StrictInt | None

    @model_validator(mode="after")
    def valid_signal(self) -> "SignalV1":
        rounds = (self.first_shown_round, self.cleared_round, self.fire_round)
        if self.episode_id < 0 or self.first_shown_round < 0 or any(value is not None and value < self.first_shown_round for value in rounds[1:]):
            raise ValueError("invalid signal rounds")
        if isinstance(self.value, bool) or not math.isfinite(self.value):
            raise ValueError("signal value must be finite")
        if self.cheapest_fix_when_raised is not None and self.cheapest_fix_when_raised < 0:
            raise ValueError("signal repair cost must be nonnegative")
        _machine_key(self.key, "key"); _machine_key(self.capability, "capability"); _machine_key(self.metric, "metric")
        if self.metric_kind not in {"threshold", "presence"}: raise ValueError("invalid signal metric kind")
        for value in self.cleared_by: _machine_key(value, "cleared_by")
        return self


class EventOutcomeV1(StrictModel):
    revenue_loss: StrictInt | None = Field(default=None, ge=0)
    scorecard: dict[Literal["financial", "customer", "internal_process", "learning_growth"], StrictInt]


class EventEvidenceV1(StrictModel):
    key: StrictStr; node: str | None; blast_radius: list[StrictStr]
    base_rto_hours: float | None = None; failover_exists: bool | None = None
    failover_factor: float | None = None; staffing_modifier: float | None = None
    duration_hours: float | None = None; outcomes: EventOutcomeV1 | None = None

    @model_validator(mode="after")
    def finite_outage(self) -> "EventEvidenceV1":
        for value in (self.base_rto_hours, self.failover_factor, self.staffing_modifier, self.duration_hours):
            if value is not None and (isinstance(value, bool) or not math.isfinite(value) or value < 0):
                raise ValueError("outage evidence values must be finite and nonnegative")
        _machine_key(self.key, "key")
        if self.node is not None: _machine_key(self.node, "node")
        for value in self.blast_radius: _machine_key(value, "blast_radius")
        return self


class SuppressionV1(StrictModel):
    event_key: StrictStr; round: StrictInt
    reason: Literal["cap", "already_fired"]; capability: str | None

    @model_validator(mode="after")
    def valid_suppression_keys(self) -> "SuppressionV1":
        _machine_key(self.event_key, "event_key")
        if self.capability is not None: _machine_key(self.capability, "capability")
        if self.round < 0: raise ValueError("suppression round must be nonnegative")
        return self


class SignalEpisodeV1(StrictModel):
    key: StrictStr; episode_id: StrictInt

    @model_validator(mode="after")
    def valid_episode(self) -> "SignalEpisodeV1":
        _machine_key(self.key, "key")
        if self.episode_id < 0: raise ValueError("episode id must be nonnegative")
        return self


class PreventionEvidenceV1(StrictModel):
    key: StrictStr; round: StrictInt; option: StrictStr; rationale_tag: StrictStr
    cost: StrictInt; effect: Literal["prevent_current_round"]
    signal_episodes: list[SignalEpisodeV1]

    @model_validator(mode="after")
    def valid_cost_and_round(self) -> "PreventionEvidenceV1":
        if self.round < 0 or self.cost < 0:
            raise ValueError("prevention round/cost out of range")
        _machine_key(self.key, "key"); _machine_key(self.option, "option"); _machine_key(self.rationale_tag, "rationale_tag")
        return self


class EventHistoryV1(StrictModel):
    round: StrictInt; fired: list[EventEvidenceV1]; suppressed: list[SuppressionV1]; prevented: list[PreventionEvidenceV1]


class RationaleReviewV1(StrictModel):
    """Instructor-visible rationale review metadata.

    The engine never applies this modifier to a score. A future approved evaluator
    may return a bounded review through the adapter; unavailable or disabled review
    always degrades to the neutral modifier.
    """

    status: Literal["not_scored", "scored", "unavailable"]
    quality: float | None = None
    modifier: float = 1.0
    provider: StrictStr
    model: StrictStr | None = None
    latency_ms: float | None = None
    cost_usd: float | None = None
    reason: StrictStr | None = None

    @model_validator(mode="after")
    def valid_review(self) -> "RationaleReviewV1":
        numeric = (
            (self.quality, "quality"), (self.modifier, "modifier"),
            (self.latency_ms, "latency_ms"), (self.cost_usd, "cost_usd"),
        )
        for value, name in numeric:
            if value is not None and (isinstance(value, bool) or not math.isfinite(value)):
                raise ValueError(f"rationale {name} must be finite")
        if self.quality is not None and not 0.0 <= self.quality <= 1.0:
            raise ValueError("rationale quality must be between 0 and 1")
        if not 0.9 <= self.modifier <= 1.1:
            raise ValueError("rationale modifier must be between 0.9 and 1.1")
        if self.latency_ms is not None and self.latency_ms < 0:
            raise ValueError("rationale latency cannot be negative")
        if self.cost_usd is not None and self.cost_usd < 0:
            raise ValueError("rationale cost cannot be negative")
        if self.status == "scored" and self.quality is None:
            raise ValueError("scored rationale review requires quality")
        if self.status != "scored" and self.modifier != 1.0:
            raise ValueError("unscored rationale review must remain neutral")
        return self


class ResponseV1(StrictModel):
    round: StrictInt; key: str; event: str; option: str; rationale_tag: str; note: str | None = None
    cost: StrictInt; effect: Literal["prevent_current_round", "none"]
    rationale_review: RationaleReviewV1 | None = None

    @model_validator(mode="after")
    def valid_response(self) -> "ResponseV1":
        if self.round < 0 or self.cost < 0:
            raise ValueError("response round and cost must be nonnegative")
        for value in (self.key, self.event, self.option, self.rationale_tag):
            if not isinstance(value, str) or not 1 <= len(value) <= 64 or not KEY_RE.fullmatch(value):
                raise ValueError("response identifiers must be bounded keys")
        if self.note is not None and len(self.note) > 2000:
            raise ValueError("response note must be at most 2000 characters")
        return self


class TcoV1(StrictModel):
    asset_id: str; ordered_round: StrictInt; selected_categories: list[str]
    forecast: StrictInt; forecast_horizon_round: StrictInt; estimates: dict[str, StrictInt]

    @model_validator(mode="after")
    def valid_tco(self) -> "TcoV1":
        if not 1 <= len(self.asset_id) <= 64 or not KEY_RE.fullmatch(self.asset_id):
            raise ValueError("TCO asset id must be a bounded key")
        if self.ordered_round < 0 or self.forecast < 0 or self.forecast_horizon_round < 0 or any(value < 0 for value in self.estimates.values()):
            raise ValueError("TCO rounds and money must be nonnegative")
        for value in self.selected_categories: _machine_key(value, "selected_categories")
        for value in self.estimates: _machine_key(value, "estimates")
        return self


class RepairWitnessV1(StrictModel):
    candidate_key: StrictStr = Field(pattern=HEX64_RE.pattern)
    commands: list[CommandV1]; capital_cost: StrictInt; effective_round: StrictInt
    affordable: bool; operating_forecast: list[OperatingForecastV1]
    baseline_metric: float | bool; candidate_metric: float | bool
    emitted_action_ids: list[StrictStr] = Field(default_factory=list)
    credit_eligible: bool; assumptions: Literal["empty_future_decisions"]

    @model_validator(mode="after")
    def valid_witness_numbers(self) -> "RepairWitnessV1":
        if self.capital_cost < 0 or self.effective_round < 0:
            raise ValueError("repair witness cost and round must be nonnegative")
        for value in (self.baseline_metric, self.candidate_metric):
            if not isinstance(value, bool) and (not isinstance(value, (int, float)) or not math.isfinite(value)):
                raise ValueError("repair witness metric must be finite")
        return self

    @field_validator("emitted_action_ids")
    @classmethod
    def valid_action_ids(cls, values: list[str]) -> list[str]:
        if any(not HEX64_RE.fullmatch(value) for value in values):
            raise ValueError("emitted action id must be sha256")
        if len(values) != len(set(values)):
            raise ValueError("duplicate emitted action id")
        return values


class RepairExcludedV1(StrictModel):
    candidate_key: StrictStr = Field(pattern=HEX64_RE.pattern)
    reason: Literal[
        "not_found", "invalid_input", "invalid_reference", "conflicting_commands", "unaffordable",
        "revision_conflict", "locked", "round_state", "pack_mismatch", "scope_exists",
        "unsupported_operation", "arrival_after_game_end", "invalid_output", "held_response_ineligible",
        "command_key_collision", "baseline_not_raised", "metric_not_repaired", "no_positive_path",
        "no_in_game_effect",
    ]


class RepairAssessmentV1(StrictModel):
    round: StrictInt; signal: str
    status: Literal["verified", "unassessed"]
    reason: Literal["bounded_catalogue_no_verified_repair"] | None
    initial_state_digest: StrictStr = Field(pattern=HEX64_RE.pattern)
    merged_sheet_digest: StrictStr = Field(pattern=HEX64_RE.pattern)
    candidates: list[RepairWitnessV1]
    repaired_but_uncredited: list[RepairWitnessV1]
    excluded: list[RepairExcludedV1]

    @model_validator(mode="after")
    def valid_status(self) -> "RepairAssessmentV1":
        if self.round < 0:
            raise ValueError("assessment round out of range")
        _machine_key(self.signal, "signal")
        if self.status == "verified" and self.reason is not None:
            raise ValueError("verified assessment cannot have an unassessed reason")
        if self.status == "unassessed" and self.reason is None:
            raise ValueError("unassessed assessment requires a reason")
        return self


class UnpricedSignalExposureV1(StrictModel):
    signal: StrictStr = Field(min_length=1, max_length=64, pattern=KEY_RE.pattern)
    episode_id: StrictInt; opened_round: StrictInt; settled_round: StrictInt | None
    reason: Literal["unassessed_initial_repair"]

    @model_validator(mode="after")
    def valid_exposure_keys(self) -> "UnpricedSignalExposureV1":
        if self.episode_id < 0 or self.opened_round < 0 or (self.settled_round is not None and self.settled_round < self.opened_round):
            raise ValueError("invalid unpriced exposure rounds")
        return self


class CheckpointStateV1(StrictModel):
    # A state validated through RuntimePackV1 carries pack-bound capability
    # references.  Wrapping that already-validated instance in TransitionV1 or
    # RunViewV1 must not silently re-run the unbound legacy fallback.
    model_config = ConfigDict(extra="forbid", strict=True, validate_assignment=True, revalidate_instances="never")

    strategy: str; strategy_declared_round: StrictInt
    assets: dict[str, AssetV1]; connections: dict[str, ConnectionV1]
    projects: dict[str, ProjectV1]; hiring_orders: dict[str, HiringOrderV1]
    staff_hires: list[StaffHireV1]; support: SupportV1
    rollouts: dict[str, RolloutV1]; unit_resistance: dict[str, float]
    governance: dict[str, GovernanceStateV1]; primary: dict[str, str | None]
    policies: dict[str, PolicyStateV1]; capital_balance: StrictInt; operating_reserve: StrictInt
    cost_ledger: list[CostEntryV1]; technical_debt: list[DebtV1]
    signal_ledger: list[SignalV1]; action_history: list[ActionEnvelopeV1]
    available_funds_by_round: list[StrictInt]; event_history: list[EventHistoryV1]
    response_history: list[ResponseV1]; tco_forecasts: list[TcoV1]
    repair_assessment_history: list[RepairAssessmentV1]; unpriced_signal_exposures: list[UnpricedSignalExposureV1]

    @model_validator(mode="after")
    def validate_state(self, info: ValidationInfo) -> "CheckpointStateV1":
        if not KEY_RE.fullmatch(self.strategy) or len(self.strategy) > 64 or not self.strategy_declared_round >= 0:
            raise ValueError("invalid strategy or declared round")
        if any(k != v.id for k, v in self.assets.items()):
            raise ValueError("asset map key must equal asset id")
        if any(not KEY_RE.fullmatch(k) or len(k) > 64 for k in self.assets) or any(v.units <= 0 or v.installed_round < 0 for v in self.assets.values()):
            raise ValueError("invalid asset identity or units")
        if any(k != v.id for k, v in self.projects.items()):
            raise ValueError("project map key must equal project id")
        if any(not KEY_RE.fullmatch(k) or len(k) > 64 for k in self.projects):
            raise ValueError("invalid project identity")
        if any(v is not None and v not in self.assets for v in self.primary.values()):
            raise ValueError("primary references unknown asset")
        # Capability names belong to the bound casepack.  The state DTO keeps
        # only the structural key contract; callers that have a loaded pack
        # pass its capability keys as Pydantic validation context.
        # Without pack context only the key shape can be checked; a loaded
        # RuntimePackV1 supplies the current pack's capability vocabulary.
        allowed_capabilities = set(info.context["capabilities"]) if info.context and "capabilities" in info.context else None
        if allowed_capabilities is not None and set(self.primary) - allowed_capabilities:
            raise ValueError("primary references unknown capability")
        if any(not 0 <= value <= 1 or not math.isfinite(value) for value in self.unit_resistance.values()):
            raise ValueError("unit resistance out of range")
        if any(k != v.id for k, v in self.connections.items()):
            raise ValueError("connection map key must equal connection id")
        if any(k != v.id for k, v in self.hiring_orders.items()):
            raise ValueError("hiring order map key must equal order id")
        if any(not KEY_RE.fullmatch(k) or len(k) > 64 for k in self.connections | self.hiring_orders | self.rollouts | self.governance | self.policies | self.unit_resistance):
            raise ValueError("invalid checkpoint map key")
        if any(k not in self.assets for k in self.rollouts):
            raise ValueError("rollout references unknown asset")
        if any(self.assets[k].source_kind != "catalog" for k in self.rollouts):
            raise ValueError("rollouts are only valid for catalog assets")
        if allowed_capabilities is not None and any(k not in allowed_capabilities for k in self.governance | self.primary):
            raise ValueError("governance/primary capability key is unknown")
        if any(not KEY_RE.fullmatch(k) or len(k) > 64 for k in self.governance | self.primary):
            raise ValueError("invalid capability key")
        if len(self.staff_hires) != len({x.order_id for x in self.staff_hires}):
            raise ValueError("duplicate staff hire order")
        if any(hire.order_id not in self.hiring_orders for hire in self.staff_hires):
            raise ValueError("staff hire references unknown hiring order")
        primary_assets = [asset_id for asset_id in self.primary.values() if asset_id is not None]
        if len(primary_assets) != len(set(primary_assets)):
            raise ValueError("one capability may be primary for each physical asset")
        for connection in self.connections.values():
            if connection.src not in self.assets or connection.dst not in self.assets or connection.src == connection.dst:
                raise ValueError("connection endpoints must be distinct known assets")
            if connection.kind in {"network", "failover"} and (connection.entity is not None or connection.tier is not None):
                raise ValueError("network/failover connections cannot carry entity or tier")
            if connection.kind == "integration" and (connection.entity is None or connection.tier is None):
                raise ValueError("integration connections require entity and tier")
        topology = [(min(c.src, c.dst), max(c.src, c.dst), c.kind, c.entity) for c in self.connections.values()]
        if len(topology) != len(set(topology)):
            raise ValueError("duplicate physical connection topology/entity")
        covered = self.support.covered_assets
        if len(covered) != len(set(covered)) or any(x not in self.assets for x in covered):
            raise ValueError("support covered asset join invalid")
        if len(self.action_history) != len({x.id for x in self.action_history}):
            raise ValueError("duplicate action envelope")
        if any(x.effect_round < x.source_round or x.source_round < 0 for x in self.action_history):
            raise ValueError("action round ordering invalid")
        if len(self.event_history) != len({x.round for x in self.event_history}) or [x.round for x in self.event_history] != sorted(x.round for x in self.event_history):
            raise ValueError("event history must be unique and ascending")
        if len(self.response_history) != len({(x.round, x.key) for x in self.response_history}):
            raise ValueError("duplicate response history")
        if len(self.tco_forecasts) != len({x.asset_id for x in self.tco_forecasts}):
            raise ValueError("duplicate TCO forecast")
        if any(x.asset_id not in self.assets for x in self.tco_forecasts):
            raise ValueError("TCO references unknown asset")
        keys = [(x.round, x.signal) for x in self.repair_assessment_history]
        if len(keys) != len(set(keys)) or keys != sorted(keys):
            raise ValueError("repair assessment history must be canonical")
        if any(x.round < 0 for x in self.event_history + self.response_history + self.repair_assessment_history):
            raise ValueError("negative checkpoint round")
        for key, project in self.projects.items():
            if project.asset_id not in self.assets and project.status not in {"cancelled", "abandoned"}:
                raise ValueError("project references unknown asset")
        if any(x < 0 for x in self.available_funds_by_round):
            raise ValueError("available funds cannot be negative")
        return self


# A few inter-packet DTOs are declared before the detailed checkpoint records so
# their public order mirrors the contract.  Resolve those forward references once
# the complete P1 type graph exists.
for _model in (RunViewV1, EstateDeltaV1, OrgDeltaV1, TransitionV1):
    _model.model_rebuild()
