"""Data-hub explanations shipped inside a case pack (PORT-01 wave 1).

Same rule as the other learning views: teaching content under
``<pack>/learning/``, outside the scored casepack, so the pack digest does not
change. The authoring file is ``design/11-layered-flow/data/data-hub.json``.
A pack with no file has no data hub. The query console, the supplier clean-up,
and the governance switches are not in this file. Nothing here is a score.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.learning.walks import LearningContentError

HUB_FILE = "data-hub.json"
MAX_BYTES = 200_000
_BAD_MARKUP = ("<script", "javascript:", "<foreignobject")
_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
_ID = re.compile(r"^[a-z][a-z0-9-]{0,15}$")
_STORE_TONES = {"live", "warn", "idle"}
_UNLOCK_TONES = {"ready", "locked", "risk"}
_FLOW_TONES = {"run", "warn", "bad"}
_LISTS = ("entities", "stores", "unlocks", "flows", "rules")


def _reject_markup(value: Any, where: str) -> None:
    if isinstance(value, str):
        lowered = value.lower()
        if any(token in lowered for token in _BAD_MARKUP):
            raise LearningContentError(f"{where} contains markup the page cannot show")
        return
    if isinstance(value, dict):
        for key, child in value.items():
            _reject_markup(child, f"{where}.{key}")
        return
    if isinstance(value, list):
        for index, child in enumerate(value):
            _reject_markup(child, f"{where}[{index}]")


def _text(row: Any, key: str, where: str) -> None:
    if not isinstance(row, dict) or not isinstance(row.get(key), str) or not row[key].strip():
        raise LearningContentError(f"{where} needs a {key}")


def _id(row: Any, where: str) -> str:
    value = row.get("id") if isinstance(row, dict) else None
    if not isinstance(value, str) or not _ID.match(value):
        raise LearningContentError(f"{where} has no id")
    return value


def _entity(row: Any, where: str) -> str:
    if not isinstance(row, dict):
        raise LearningContentError(f"{where} must be an object")
    item_id = _id(row, where)
    for key in ("unit", "name", "where", "symptom"):
        _text(row, key, where)
    if any(key in row for key in ("score", "owner", "audit")):
        raise LearningContentError(f"{where} is an explanation, not a measured result")
    return item_id


def _store(row: Any, where: str) -> None:
    if not isinstance(row, dict):
        raise LearningContentError(f"{where} must be an object")
    for key in ("name", "glyph", "status", "note"):
        _text(row, key, where)
    if row.get("tone") not in _STORE_TONES:
        raise LearningContentError(f"{where} has a bad tone")
    if not isinstance(row.get("color"), str) or not _COLOR.match(row["color"]):
        raise LearningContentError(f"{where} needs a colour")


def _unlock(row: Any, where: str) -> None:
    if not isinstance(row, dict):
        raise LearningContentError(f"{where} must be an object")
    for key in ("name", "need", "state"):
        _text(row, key, where)
    if row.get("tone") not in _UNLOCK_TONES:
        raise LearningContentError(f"{where} has a bad tone")


def _flow(row: Any, where: str) -> None:
    if not isinstance(row, dict):
        raise LearningContentError(f"{where} must be an object")
    for key in ("name", "status", "note"):
        _text(row, key, where)
    if row.get("tone") not in _FLOW_TONES:
        raise LearningContentError(f"{where} has a bad tone")


def _rule(row: Any, where: str) -> str:
    if not isinstance(row, dict):
        raise LearningContentError(f"{where} must be an object")
    item_id = _id(row, where)
    for key in ("name", "effect", "cost"):
        _text(row, key, where)
    if "on" in row:
        raise LearningContentError(f"{where} is an explanation, not a switch")
    return item_id


def load_data_hub(pack_dir: str | Path) -> dict[str, Any]:
    """Return the explanation catalog, or empty lists when the file is absent."""
    path = Path(pack_dir) / "learning" / HUB_FILE
    if not path.is_file():
        return {"lede": "", "entities": [], "stores": [], "unlocks": [], "flows": [], "rules": []}
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise LearningContentError(f"{HUB_FILE} is too large")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LearningContentError(f"{HUB_FILE} is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise LearningContentError(f"{HUB_FILE} must be an object")
    _text(payload, "lede", HUB_FILE)
    for key in _LISTS:
        if not isinstance(payload.get(key), list) or not payload[key]:
            raise LearningContentError(f"{HUB_FILE} needs {key}")
    seen: set[str] = set()
    for index, row in enumerate(payload["entities"]):
        item_id = _entity(row, f"entity {index + 1}")
        if item_id in seen:
            raise LearningContentError(f"entity {item_id} is repeated")
        seen.add(item_id)
    for index, row in enumerate(payload["stores"]):
        _store(row, f"store {index + 1}")
    for index, row in enumerate(payload["unlocks"]):
        _unlock(row, f"unlock {index + 1}")
    for index, row in enumerate(payload["flows"]):
        _flow(row, f"flow {index + 1}")
    rule_ids: set[str] = set()
    for index, row in enumerate(payload["rules"]):
        item_id = _rule(row, f"rule {index + 1}")
        if item_id in rule_ids:
            raise LearningContentError(f"rule {item_id} is repeated")
        rule_ids.add(item_id)
    _reject_markup(payload, HUB_FILE)
    return {key: payload[key] for key in ("lede", *_LISTS)}
