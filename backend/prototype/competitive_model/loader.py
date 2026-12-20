"""Pack loader for the competitive causal prototype."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

DEFAULT_PACK_PATH = Path(__file__).with_name("pack.yaml")


def load_pack(path: str | Path | None = None) -> dict[str, Any]:
    """Load and lightly validate the prototype pack tables."""
    file_path = Path(path) if path else DEFAULT_PACK_PATH
    with file_path.open("r", encoding="utf-8") as handle:
        pack: dict[str, Any] = yaml.safe_load(handle)
    for required in ("meta", "constants", "strategies", "objectives", "options",
                     "segments", "suppliers", "unit_groups", "unit_cap_prefs", "kpis"):
        if required not in pack:
            raise ValueError(f"prototype pack missing section {required}")
    option_keys = {row["key"] for row in pack["options"]}
    for option in pack["options"]:
        for gate in [option.get("objective_gate")] if option.get("objective_gate") else []:
            if gate not in pack["objectives"]:
                raise ValueError(f"option {option['key']} gates unknown objective {gate}")
        for group in option.get("requires_live") or []:
            for required_key in group:
                if required_key not in option_keys:
                    raise ValueError(f"option {option['key']} requires unknown option {required_key}")
    return pack


def options_by_key(pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["key"]: row for row in pack["options"]}
