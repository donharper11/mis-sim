"""Bounded M6 runtime portability probes.

These tests exercise the runtime boundary with a deliberately different
initial estate while keeping the Riverside casepack as the source catalogue.
The later M6 pack will replace the source content; this seam proves that the
loader is no longer coupled to Riverside's initial source keys and IDs.
"""

from copy import deepcopy
from pathlib import Path
import shutil
import tempfile

import pytest
import yaml
from sqlalchemy import create_engine

from app.casepack.models import Casepack
from app.models.base import Base
from app.models import host_platform as host_models
from app.models import platform as platform_models
from app.models import scheduling as scheduling_models
from app.round import models as round_models
from app.simulation import load_runtime_pack
from app.simulation import models as simulation_models
from app.simulation.consequences import resolve_transition
from app.simulation.estate import initialize_state
from app.simulation.service import SimulationService
from app.simulation.types import CheckpointStateV1, RuntimeContentV1, RuntimePackV1, SimulationError


PACK = Path(__file__).parents[1] / "packs" / "riverside_grocery"


def _runtime_with_authored_non_riverside_estate(raw: dict) -> dict:
    result = deepcopy(raw)
    result["initial"]["assets"] = []
    for index in range(10):
        if index % 2 == 0:
            result["initial"]["assets"].append({
                "id": f"bank_secure_gateway_{index}",
                "source_kind": "catalog",
                "source_key": "next_gen_firewall",
                "placement": "cloud",
                "config": "core",
                "units": 2,
                "installed_round": 0,
            })
        else:
            result["initial"]["assets"].append({
                "id": f"bank_shared_network_{index}",
                "source_kind": "service",
                "source_key": "client_network",
                "placement": "cloud",
                "config": None,
                "units": 2,
                "installed_round": 0,
            })
    result["initial"]["connections"] = []
    result["initial"]["primary"] = {key: None for key in result["initial"]["primary"]}
    return result


def _synthetic_bound_pack() -> RuntimePackV1:
    """Bind a renamed capability through the same typed runtime seam."""
    loaded = load_runtime_pack(PACK)

    def replace(value):
        if isinstance(value, str):
            return "banking_operations" if value == "order_fulfilment" else value
        if isinstance(value, dict):
            return {
                ("banking_operations" if key == "order_fulfilment" else key): replace(child)
                for key, child in value.items()
            }
        if isinstance(value, list):
            return [replace(child) for child in value]
        return value

    return RuntimePackV1(
        casepack=Casepack.model_validate(replace(loaded.casepack.model_dump(mode="python"))),
        runtime=RuntimeContentV1.model_validate(replace(loaded.runtime.model_dump(mode="python"))),
        pack_digest="a" * 64,
        canonical_bytes=b"synthetic-bank-pack",
    )


def test_runtime_accepts_pack_authored_non_riverside_initial_estate():
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "pack"
        shutil.copytree(PACK, target)
        runtime_path = target / "runtime.yaml"
        raw = yaml.safe_load(runtime_path.read_text())
        runtime_path.write_text(yaml.safe_dump(_runtime_with_authored_non_riverside_estate(raw), sort_keys=False))

        loaded = load_runtime_pack(target)

    assert len(loaded.runtime.initial.assets) == 10
    assert all(asset.id.startswith("bank_") for asset in loaded.runtime.initial.assets)
    assert loaded.runtime.initial.primary["order_fulfilment"] is None


def test_runtime_still_rejects_unknown_initial_source_reference():
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "pack"
        shutil.copytree(PACK, target)
        runtime_path = target / "runtime.yaml"
        raw = yaml.safe_load(runtime_path.read_text())
        raw["initial"]["assets"][0]["source_key"] = "bank_unknown_system"
        runtime_path.write_text(yaml.safe_dump(raw, sort_keys=False))

        with pytest.raises(SimulationError) as exc:
            load_runtime_pack(target)

    assert exc.value.code == "invalid_reference"


def test_checkpoint_capability_references_bind_to_supplied_pack_vocabulary():
    base = {
        "strategy": "bank_focus", "strategy_declared_round": 0,
        "assets": {}, "connections": {}, "projects": {}, "hiring_orders": {}, "staff_hires": [],
        "support": {"tier": None, "covered_assets": []}, "rollouts": {}, "unit_resistance": {},
        "governance": {"banking_operations": {"owner": None, "sponsor": None}},
        "primary": {"banking_operations": None}, "policies": {}, "capital_balance": 0, "operating_reserve": 0,
        "cost_ledger": [], "technical_debt": [], "signal_ledger": [], "action_history": [],
        "available_funds_by_round": [], "event_history": [], "response_history": [], "tco_forecasts": [],
        "repair_assessment_history": [], "unpriced_signal_exposures": [],
    }

    state = CheckpointStateV1.model_validate(base, context={"capabilities": ("banking_operations",)})
    assert state.primary == {"banking_operations": None}
    with pytest.raises(ValueError):
        CheckpointStateV1.model_validate(base, context={"capabilities": ("customer_operations",)})
    # Without pack context there is no Riverside fallback (Q0, design/13): only
    # the key shape is checked; every live caller binds through RuntimePackV1.
    assert CheckpointStateV1.model_validate(base).primary == {"banking_operations": None}
    bad = deepcopy(base)
    bad["governance"] = {"Banking-Ops": {"owner": None, "sponsor": None}}
    bad["primary"] = {"Banking-Ops": None}
    with pytest.raises(ValueError):
        CheckpointStateV1.model_validate(bad)

    # RuntimePackV1 is the production binding seam: its current pack
    # vocabulary is passed into DTO validation rather than using the fallback.
    loaded = load_runtime_pack(PACK)
    bound = RuntimePackV1(
        casepack=type("SyntheticCasepack", (), {"capabilities": [type("Capability", (), {"key": "banking_operations"})()]})(),
        runtime=loaded.runtime,
        pack_digest="a" * 64,
        canonical_bytes=b"",
    )
    assert bound.validate_state(base).primary == {"banking_operations": None}


def test_bound_pack_initializes_and_transitions_non_riverside_capability_state(tmp_path):
    pack = _synthetic_bound_pack()
    initial = initialize_state(pack, "cost_leadership")
    transition = resolve_transition(pack, initial, [], 1)

    assert "banking_operations" in initial.primary
    assert "banking_operations" in transition.state.primary

    engine = create_engine(f"sqlite:///{tmp_path / 'simulation.db'}", future=True)
    Base.metadata.create_all(engine, tables=[
        x.__table__ for x in (
            *host_models.ALL_TABLES, *platform_models.ALL_TABLES, *round_models.ALL_TABLES,
            *simulation_models.ALL_TABLES, *scheduling_models.ALL_TABLES,
        )
    ])
    try:
        service = SimulationService(engine, pack)
        view = service.initialize(1, 1, "cost_leadership")
        assert "banking_operations" in view.state.primary
        assert "banking_operations" in service.read(1, 1).state.primary
    finally:
        engine.dispose()


def _renamed_copy(tmp: Path, demand_unit: str, declare: bool) -> Path:
    """Copy the Riverside pack with one demand unit and the hiring option renamed (Q0, design/13)."""
    target = tmp / "pack"
    shutil.copytree(PACK, target)
    caps = yaml.safe_load((target / "capabilities.yaml").read_text())
    rows = caps if isinstance(caps, list) else caps[next(iter(caps))]
    row = next(x for x in rows if x["demand_unit"] == "campaigns")
    if declare:
        row["demand_unit"] = demand_unit
    (target / "capabilities.yaml").write_text(yaml.safe_dump(caps, sort_keys=False))
    text = (target / "runtime.yaml").read_text()
    text = text.replace(": campaigns\n", f": {demand_unit}\n").replace("it_generalist", "plant_engineer")
    (target / "runtime.yaml").write_text(text)
    return target


def test_runtime_accepts_case_demand_units_and_hiring_keys():
    with tempfile.TemporaryDirectory() as tmp:
        pack = load_runtime_pack(_renamed_copy(Path(tmp), "battery_packs", declare=True))
        assert set(pack.runtime.people.hiring_options) == {"plant_engineer"}
        assert "battery_packs" in {x.demand_unit for x in pack.casepack.capabilities}


def test_runtime_rejects_undeclared_demand_unit():
    with tempfile.TemporaryDirectory() as tmp:
        with pytest.raises(SimulationError):
            load_runtime_pack(_renamed_copy(Path(tmp), "battery_packs", declare=False))
