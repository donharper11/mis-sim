"""Runtime supplement loading, validation and semantic binding for P1."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml

from app.casepack.loader import load_casepack
from app.casepack.validate import validate_pack_dir
from app.casepack.models import Casepack
from .types import (
    COMMAND_CATEGORIES, PLACEMENTS, CheckpointStateV1, CommandV1, RuntimeContentV1, RuntimePackV1,
    SheetPatchV1, SimulationError,
)

class _UniqueLoader(yaml.SafeLoader):
    pass


def _construct_mapping(loader: _UniqueLoader, node: yaml.MappingNode, deep: bool = False):
    mapping: dict[Any, Any] = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise SimulationError("invalid_input", "runtime.yaml", {"reason": "duplicate key", "key": key})
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)


def canonical_json(value: Any) -> bytes:
    """Canonical semantic JSON used by all P1 digests."""
    def plain(item: Any) -> Any:
        if hasattr(item, "model_dump"):
            return plain(item.model_dump(mode="json", exclude_none=False))
        if isinstance(item, dict):
            return {str(key): plain(val) for key, val in item.items()}
        if isinstance(item, (list, tuple)):
            return [plain(val) for val in item]
        return item
    value = plain(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def semantic_digest(casepack: Casepack, runtime: RuntimeContentV1) -> str:
    return hashlib.sha256(canonical_json({"casepack": casepack, "runtime": runtime})).hexdigest()


def _source_maps(pack: Casepack) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    return (
        {item.key: item for item in pack.catalog},
        {service.key: service for service in pack.platform.services},
        {cap.key: cap for cap in pack.capabilities},
    )


# The original Riverside runtime generator (_default_runtime, _build_registries,
# _preference_content) was removed in Q0 of the Quellis swap (design/13): it was
# dead code full of Riverside literals. runtime.yaml is authored per pack.


def _numeric_paths(value: Any, path: str = "") -> list[str]:
    paths: list[str] = []
    if isinstance(value, bool): return paths
    if isinstance(value, (int, float)):
        return [path]
    if isinstance(value, dict):
        for key, item in value.items(): paths += _numeric_paths(item, f"{path}/{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value): paths += _numeric_paths(item, f"{path}/{index}")
    return paths


def _registries(raw: dict[str, Any], extra_units: set[str] = frozenset()) -> None:
    """Require complete numeric provenance and dimension registries.

    ``extra_units`` are the case's own demand units (capability ``demand_unit``).
    """
    numeric = set(_numeric_paths(raw)) - {"/version"}
    provenance = raw.get("provenance", {})
    units = raw.get("units", {})
    def all_paths(value: Any, path: str = "") -> set[str]:
        found = {path}
        if isinstance(value, dict):
            for key, child in value.items(): found |= all_paths(child, f"{path}/{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value): found |= all_paths(child, f"{path}/{index}")
        return found
    paths = all_paths(raw) - {"", "/provenance", "/units"}
    if "/" in provenance or "/" in units:
        raise SimulationError("invalid_input", "provenance", {"reason": "root catch-all pointer is forbidden"})
    for pointer in (*provenance.keys(), *units.keys()):
        if pointer not in paths:
            raise SimulationError("invalid_input", pointer, {"reason": "unknown registry pointer"})
    # Generic dimensions plus any per-round rate.  Case-specific demand units
    # (orders, packs, work orders) are allowed when the casepack declares them.
    allowed_units = {"fraction", "FTE", "GB", "compute_units", "dollars", "rounds", "count"} | set(extra_units)
    if any(not isinstance(unit, str) or not unit.strip() or (unit not in allowed_units and not re.fullmatch(r"[a-z][a-z0-9_]*/round", unit)) for unit in units.values()):
        raise SimulationError("invalid_input", "units", {"reason": "invalid numeric dimension"})
    for path in numeric:
        if not any(path == pointer or path.startswith(pointer.rstrip("/") + "/") for pointer in provenance):
            raise SimulationError("invalid_input", path, {"reason": "missing provenance"})
        if not any(path == pointer or path.startswith(pointer.rstrip("/") + "/") for pointer in units):
            raise SimulationError("invalid_input", path, {"reason": "missing unit"})


def _validate_against_casepack(pack: Casepack, runtime: RuntimeContentV1) -> None:
    catalogs, services, capabilities = _source_maps(pack)
    if set(runtime.catalog) != set(catalogs) or set(runtime.services) != set(services):
        raise SimulationError("invalid_input", "runtime", {"reason": "catalog/service key mismatch"})
    if set(runtime.drivers) != {x.sizing.driver for x in pack.catalog}:
        raise SimulationError("invalid_input", "drivers", {"reason": "driver key mismatch"})
    for driver, values in runtime.drivers.items():
        if len(values) != pack.metadata.rounds:
            raise SimulationError("invalid_input", f"drivers/{driver}", {"reason": "wrong round length"})
    if set(runtime.response_disposition) != {x.key for x in pack.events}:
        raise SimulationError("invalid_input", "response_disposition", {"reason": "event key mismatch"})
    if set(runtime.capture_storage) - set(services):
        raise SimulationError("invalid_reference", "capture_storage", {"reason": "unknown service"})
    # Preference dispositions are a one-to-one inventory of every authored
    # scalar source leaf, while runtime pointers must resolve to real v1 views.
    expected_paths: list[str] = []
    def collect(value: Any, path: str) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                if key != "provenance": collect(child, f"{path}/{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value): collect(child, f"{path}/{index}")
        else:
            expected_paths.append(path)
    for name, pref in pack.preferences.items():
        if name == "policies": continue
        raw_pref = pref.model_dump(mode="json", exclude_none=False)
        collect(raw_pref.get("defaults_by_archetype", {}), f"/preferences/{name}/defaults_by_archetype")
        collect(raw_pref.get("overrides", []), f"/preferences/{name}/overrides")
    actual_paths = [row.source_path for row in runtime.preferences.dispositions]
    # One disposition per authored leaf, exactly; the count follows the pack (Riverside has 131).
    if len(actual_paths) != len(set(actual_paths)) or set(actual_paths) != set(expected_paths):
        raise SimulationError("invalid_input", "preferences/dispositions", {"reason": "source path universe mismatch"})
    metrics = {"training_coverage", "asset_reliability", "staff_load_ratio", "platform_placement", "support_tier", "integration_tier", "cost_posture", "process_fit", "communication"}
    stakeholders = {x.key for x in pack.stakeholders}
    categorical = {"platform_placement": {"cloud", "on_prem", "saas"}, "support_tier": {x.key for x in pack.platform.support_tiers}, "integration_tier": {x.key for x in pack.platform.integration_tiers}}
    for rule_index, rule in enumerate(runtime.preferences.rules):
        if rule.stakeholder not in stakeholders | {"senior_management", "it_department", "employees", "operations", "hr", "marketing", "investor", "customer", "vendor", "finance"}:
            raise SimulationError("invalid_reference", f"preferences/rules/{rule_index}/stakeholder")
        if any(cap not in {x.key for x in pack.capabilities} for cap in rule.cares_about):
            raise SimulationError("invalid_reference", f"preferences/rules/{rule_index}/cares_about")
        for view_index, view in enumerate(rule.views):
            if view.metric not in metrics or not isinstance(view.weight, (int, float)) or isinstance(view.weight, bool) or view.weight < 0:
                raise SimulationError("invalid_input", f"preferences/rules/{rule_index}/views/{view_index}")
            if view.metric in categorical and view.ideal not in categorical[view.metric]:
                raise SimulationError("invalid_input", f"preferences/rules/{rule_index}/views/{view_index}/ideal")
            if view.metric not in categorical and (isinstance(view.ideal, bool) or not isinstance(view.ideal, (int, float)) or not 0 <= view.ideal <= 1):
                raise SimulationError("invalid_input", f"preferences/rules/{rule_index}/views/{view_index}/ideal")
    for disposition in runtime.preferences.dispositions:
        if disposition.disposition == "live_v1" and not disposition.runtime_views:
            raise SimulationError("invalid_input", f"preferences/dispositions/{disposition.source_path}")
        for pointer in disposition.runtime_views:
            match = re.fullmatch(r"/preferences/rules/(\d+)/views/(\d+)", pointer)
            if not match or int(match.group(1)) >= len(runtime.preferences.rules) or int(match.group(2)) >= len(runtime.preferences.rules[int(match.group(1))].views):
                raise SimulationError("invalid_reference", f"preferences/dispositions/{disposition.source_path}", {"pointer": pointer})
    if set(runtime.initial.primary) != set(capabilities):
        raise SimulationError("invalid_input", "initial.primary", {"reason": "capability coverage mismatch"})
    if set(runtime.initial.governance) != set(capabilities):
        raise SimulationError("invalid_input", "initial.governance", {"reason": "capability coverage mismatch"})
    if runtime.accounting.tco_estimators != {
        "training": "full_training", "integration": "basic_integration", "process_redesign": "full_process",
        "capacity": "compute_unit", "backup": "backup_unit", "lifecycle": "capex_fraction",
        "policy": "max_policy", "maintenance": "one_round_opex", "data_migration": "capex_fraction",
    }:
        raise SimulationError("invalid_input", "accounting/tco_estimators", {"reason": "exact estimator map required"})
    # The initial estate is authored by the pack.  Validate its shape and joins
    # below, but do not require Riverside's six catalog items, four services, or
    # ten assets.  A new vertical may choose a different starting estate.
    if len({x.id for x in runtime.initial.assets}) != len(runtime.initial.assets):
        raise SimulationError("invalid_input", "initial.assets", {"reason": "initial asset ids must be unique"})
    if any(x.units <= 0 or x.installed_round < 0 for x in runtime.initial.assets):
        raise SimulationError("invalid_input", "initial.assets")
    if set(runtime.people.units) != {x.people_affected.org_unit for x in pack.catalog}:
        raise SimulationError("invalid_input", "people.units", {"reason": "unit registry mismatch"})
    for key, row in runtime.catalog.items():
        source = catalogs[key]
        if set(row.capacity_multiplier_by_config) != set(source.config_tiers) or set(row.opex_multiplier_by_config) != set(source.config_tiers):
            raise SimulationError("invalid_input", f"catalog/{key}", {"reason": "config coverage mismatch"})
        if not set(row.purchasable_placements) <= {x.value for x in source.deployment_modes}:
            raise SimulationError("invalid_input", f"catalog/{key}/purchasable_placements")
        if set(row.capacity_by_capability) != set(source.serves):
            raise SimulationError("invalid_input", f"catalog/{key}/capacity_by_capability", {"reason": "capacity must cover every served capability exactly"})
        if any(value is not None and value <= 0 for value in row.capacity_by_capability.values()):
            raise SimulationError("invalid_input", f"catalog/{key}/capacity_by_capability", {"reason": "capacity must be positive or null"})
    for key, row in runtime.services.items():
        if set(row.serves) != set(capabilities):
            raise SimulationError("invalid_input", f"services/{key}/serves", {"reason": "service must cover all capabilities"})
        if set(row.supply_by_placement) != {x.value for x in services[key].placement_options}:
            raise SimulationError("invalid_input", f"services/{key}/supply_by_placement")
        if set(row.capacity_by_capability) != set(capabilities):
            raise SimulationError("invalid_input", f"services/{key}/capacity_by_capability", {"reason": "capability coverage mismatch"})
        if row.max_units <= 0 or row.max_units > 8:
            raise SimulationError("invalid_input", f"services/{key}/max_units", {"reason": "unit ceiling must be 1..8"})
    # Hiring and communication options are case content; any snake_case keys, at least one each.
    for options in (runtime.people.hiring_options, runtime.people.communication_options):
        if not options or any(not re.fullmatch(r"[a-z][a-z0-9_]*", key) for key in options):
            raise SimulationError("invalid_input", "people", {"reason": "unknown or missing option key"})
    if set(runtime.people.placement_staff_multiplier) != PLACEMENTS:
        raise SimulationError("invalid_input", "people/placement_staff_multiplier", {"reason": "placement map mismatch"})
    asset_ids = {asset.id for asset in runtime.initial.assets}
    if len(asset_ids) != len(runtime.initial.assets):
        raise SimulationError("invalid_input", "initial.assets", {"reason": "duplicate asset id"})
    for asset in runtime.initial.assets:
        source = catalogs.get(asset.source_key) if asset.source_kind == "catalog" else services.get(asset.source_key)
        if source is None:
            raise SimulationError("invalid_reference", f"initial.assets/{asset.id}")
        modes = source.deployment_modes if asset.source_kind == "catalog" else source.placement_options
        if asset.placement not in {x.value for x in modes}:
            raise SimulationError("invalid_reference", f"initial.assets/{asset.id}/placement")
        if asset.source_kind == "catalog" and asset.config not in source.config_tiers:
            raise SimulationError("invalid_reference", f"initial.assets/{asset.id}/config")
        if asset.source_kind == "service" and asset.config is not None:
            raise SimulationError("invalid_input", f"initial.assets/{asset.id}/config", {"reason": "service config must be null"})
        if asset.installed_round > pack.metadata.rounds:
            raise SimulationError("invalid_input", f"initial.assets/{asset.id}/installed_round")
        # IDs, units, installation round, placement and configuration are
        # deliberately pack-authored.  The generic structural rules above are
        # the contract; there is no required ``initial_<source_key>`` naming
        # convention or fixed cardinality.
    if any(value is not None and value not in asset_ids for value in runtime.initial.primary.values()):
        raise SimulationError("invalid_reference", "initial.primary")
    for capability, asset_id in runtime.initial.primary.items():
        if asset_id is not None:
            asset = next(a for a in runtime.initial.assets if a.id == asset_id)
            source = catalogs.get(asset.source_key) or services.get(asset.source_key)
            if capability not in {x.key if hasattr(x, "key") else x for x in source.serves}:
                raise SimulationError("invalid_reference", f"initial.primary/{capability}")
    edge_ids: set[str] = set(); edge_shapes: set[tuple[str, str, str, str | None]] = set()
    entities = {entity.key for entity in pack.entities}
    integration_tiers = {tier.key for tier in pack.platform.integration_tiers}
    catalog_sources = set(catalogs)
    for edge in runtime.initial.connections:
        if edge.src not in asset_ids or edge.dst not in asset_ids or edge.src == edge.dst:
            raise SimulationError("invalid_reference", f"initial.connections/{edge.id}")
        if edge.id in edge_ids:
            raise SimulationError("invalid_input", f"initial.connections/{edge.id}", {"reason": "duplicate connection id"})
        edge_ids.add(edge.id)
        shape = (min(edge.src, edge.dst), max(edge.src, edge.dst), edge.kind, edge.entity)
        if shape in edge_shapes:
            raise SimulationError("invalid_input", f"initial.connections/{edge.id}", {"reason": "duplicate topology/entity edge"})
        edge_shapes.add(shape)
        if edge.kind in {"network", "failover"}:
            if edge.entity is not None or edge.tier is not None:
                raise SimulationError("invalid_input", f"initial.connections/{edge.id}", {"reason": "network/failover entity and tier must be null"})
            if edge.kind == "failover":
                endpoint_sources = {next(a.source_key for a in runtime.initial.assets if a.id == edge.src), next(a.source_key for a in runtime.initial.assets if a.id == edge.dst)}
                if not any("failover" in catalogs.get(source, services.get(source)).roles_filled for source in endpoint_sources):
                    raise SimulationError("invalid_reference", f"initial.connections/{edge.id}", {"reason": "failover endpoint role required"})
        else:
            if edge.entity is None or edge.tier not in integration_tiers:
                raise SimulationError("invalid_reference", f"initial.connections/{edge.id}", {"reason": "integration requires entity and tier"})
            source_asset = next(a for a in runtime.initial.assets if a.id == edge.src)
            receiver_asset = next(a for a in runtime.initial.assets if a.id == edge.dst)
            if source_asset.source_kind != "catalog" or receiver_asset.source_kind != "catalog":
                raise SimulationError("invalid_reference", f"initial.connections/{edge.id}", {"reason": "integration endpoints must be catalog assets"})
            source_item, receiver_item = catalogs[source_asset.source_key], catalogs[receiver_asset.source_key]
            if edge.entity not in entities or not any(item.entity == edge.entity for item in source_item.owns_entities):
                raise SimulationError("invalid_reference", f"initial.connections/{edge.id}/entity")
            if not any(dep.entity == edge.entity and (dep.from_capability is None or dep.from_capability in source_item.serves) for dep in receiver_item.must_be_fed_by):
                raise SimulationError("invalid_reference", f"initial.connections/{edge.id}", {"reason": "receiver dependency mismatch"})


def load_runtime_pack(path: str | Path) -> RuntimePackV1:
    root = Path(path)
    if root.is_file():
        runtime_path, pack_dir = root, root.parent
    else:
        pack_dir, runtime_path = root, root / "runtime.yaml"
    if not runtime_path.exists():
        raise SimulationError("unsupported_operation", "runtime.yaml", {"reason": "runtime supplement missing"})
    report = validate_pack_dir(pack_dir)
    if report.pack is None or report.exit_code != 0:
        raise SimulationError("invalid_input", "casepack", {"reason": "casepack validation failed"})
    pack = report.pack
    try:
        raw = yaml.load(runtime_path.read_text(encoding="utf-8"), Loader=_UniqueLoader)
    except SimulationError:
        raise
    except (OSError, yaml.YAMLError) as exc:
        raise SimulationError("invalid_input", "runtime.yaml", {"reason": "yaml parse error"}) from exc
    if not isinstance(raw, dict):
        raise SimulationError("invalid_input", "runtime.yaml", {"reason": "mapping required"})
    try:
        runtime = RuntimeContentV1.model_validate(raw)
        _validate_against_casepack(pack, runtime)
        _registries(raw, {x.demand_unit for x in pack.capabilities})
    except SimulationError:
        raise
    except Exception as exc:
        raise SimulationError("invalid_input", "runtime", {"reason": str(exc).split("\n", 1)[0]}) from exc
    frozen_pack = copy.deepcopy(pack)
    frozen_runtime = copy.deepcopy(runtime)
    # P2 (design/14): a pack carrying the transformation model has its content in the digest.
    # Packs without it keep exactly the digest they always had.
    from app.transformation.model import load_content
    try:
        transformation = load_content(pack_dir)
    except (ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
        raise SimulationError("invalid_input", "transformation.yaml", {"reason": str(exc).split("\n", 1)[0]}) from exc
    if transformation is not None:
        if transformation["rounds"] != pack.metadata.rounds:
            raise SimulationError("invalid_input", "transformation.yaml", {"reason": "model rounds must equal the pack's rounds"})
        payload = canonical_json({"casepack": frozen_pack, "runtime": frozen_runtime, "transformation": transformation})
    else:
        payload = canonical_json({"casepack": frozen_pack, "runtime": frozen_runtime})
    return RuntimePackV1(casepack=frozen_pack, runtime=frozen_runtime, pack_digest=hashlib.sha256(payload).hexdigest(),
                         canonical_bytes=payload, transformation=transformation)


def normalize_patch(existing: tuple[CommandV1, ...], patch: SheetPatchV1) -> tuple[CommandV1, ...]:
    """Merge category replacements, preserving omitted categories exactly."""
    by_category: dict[str, list[CommandV1]] = {}
    for command in existing:
        by_category.setdefault(COMMAND_CATEGORIES[command.op], []).append(command)
    for category, commands in patch.replace_categories.items():
        by_category[category] = list(commands)
    merged = [command for category in sorted(by_category) for command in sorted(by_category[category], key=lambda x: x.key)]
    keys = [command.key for command in merged]
    if len(keys) != len(set(keys)):
        raise SimulationError("conflicting_commands", "commands", {"reason": "duplicate command key"})
    return tuple(merged)
