"""Process walks shipped inside a case pack (design/13 Q6).

The scored casepack is the YAML the loader already reads. Walk drawings are
extra files under ``<pack>/learning/``. They are teaching content: the loader
never reads them, so they do not change the pack digest and a live instance
does not need a new pack version to receive them.

Authoring source is ``design/11-layered-flow/processes/``. The Quellis pack
builder copies the four walks, their floor
plans, and the shared moving parts into the pack. A pack with no ``learning``
directory has no walks.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Fixed set. The page does not choose filenames, and this list is the order
# students see: procure-to-pay, plan-to-produce, order-to-cash, issue-to-resolve.
WALK_FILES = (
    ("p2p.json", "p2p-scene.svg"),
    ("ptp.json", "ptp-scene.svg"),
    ("o2c.json", "o2c-scene.svg"),
    ("i2r.json", "i2r-scene.svg"),
)
MOVERS_FILE = "movers.json"
MAX_JSON_BYTES = 200_000
MAX_SCENE_BYTES = 200_000


class LearningContentError(ValueError):
    """A pack's learning directory is present but not safe to serve."""


def _read_bytes(path: Path, limit: int) -> bytes:
    if not path.is_file():
        raise LearningContentError(f"{path.name} is missing")
    data = path.read_bytes()
    if len(data) > limit:
        raise LearningContentError(f"{path.name} is too large")
    return data


def _read_json(path: Path) -> Any:
    raw = _read_bytes(path, MAX_JSON_BYTES)
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LearningContentError(f"{path.name} is not valid JSON") from exc


def _scene(path: Path) -> str:
    try:
        text = _read_bytes(path, MAX_SCENE_BYTES).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LearningContentError(f"{path.name} is not text") from exc
    lowered = text.lower()
    if "<script" in lowered or "<foreignobject" in lowered or "javascript:" in lowered:
        raise LearningContentError(f"{path.name} contains markup the page cannot show")
    if "<" not in text:
        raise LearningContentError(f"{path.name} is not a drawing")
    return text


def load_walks(pack_dir: str | Path) -> dict[str, Any]:
    """Return the walks for one pack directory.

    ``{"processes": [], "movers": {}}`` when the pack has no learning content.
    Raises ``LearningContentError`` when the directory is present but incomplete
    or unsafe. The caller turns that into an error response.
    """
    root = Path(pack_dir) / "learning"
    if not root.is_dir():
        return {"processes": [], "movers": {}}

    movers = _read_json(root / MOVERS_FILE)
    if not isinstance(movers, dict) or not movers or any(not isinstance(value, str) for value in movers.values()):
        raise LearningContentError("movers.json must be an object of drawing fragments")

    processes: list[dict[str, Any]] = []
    seen: set[str] = set()
    for walk_name, scene_name in WALK_FILES:
        walk = _read_json(root / walk_name)
        if not isinstance(walk, dict):
            raise LearningContentError(f"{walk_name} must be an object")
        process_id = walk.get("id")
        name = walk.get("name")
        if not isinstance(process_id, str) or not process_id.strip():
            raise LearningContentError(f"{walk_name} has no id")
        if not isinstance(name, str) or not name.strip():
            raise LearningContentError(f"{walk_name} has no name")
        if process_id in seen:
            raise LearningContentError(f"process id {process_id} is repeated")
        seen.add(process_id)
        processes.append({
            "id": process_id,
            "name": name,
            "scene": _scene(root / scene_name),
            "walk": walk,
        })
    return {"processes": processes, "movers": movers}
