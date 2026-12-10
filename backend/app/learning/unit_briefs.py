"""Unit briefs shipped inside a case pack (PORT-01 wave 1).

The first step of the hands-on order (unit brief -> process map -> walk -> interview): what
each business unit does, who runs it, its people and system users, its systems, what it is
judged on, and where it acts in the end-to-end processes. Teaching content under
``<pack>/learning/``, outside the scored casepack. The authoring file is
``design/11-layered-flow/units/unit-briefs.json`` (built by build_briefs.py there).
A pack with no file has no briefs. Nothing here is a score.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.learning.walks import LearningContentError

BRIEFS_FILE = "unit-briefs.json"
MAX_BYTES = 200_000
_BAD_MARKUP = ("<script", "javascript:", "<foreignobject")
_CODE = re.compile(r"^[A-Z]{2,3}$")
_KEY = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


def _clean(value: Any, where: str) -> None:
    if isinstance(value, str):
        if any(token in value.lower() for token in _BAD_MARKUP):
            raise LearningContentError(f"{where} contains markup the page cannot show")
    elif isinstance(value, dict):
        for key, child in value.items():
            _clean(child, f"{where}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _clean(child, f"{where}[{index}]")


def _strings(row: dict, key: str, where: str) -> None:
    if not isinstance(row.get(key), list) or not all(isinstance(x, str) and x.strip() for x in row[key]):
        raise LearningContentError(f"{where} needs a list of {key}")


def _brief(row: Any, where: str) -> str:
    if not isinstance(row, dict):
        raise LearningContentError(f"{where} must be an object")
    for key in ("code", "unit", "name", "work"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise LearningContentError(f"{where} needs a {key}")
    if not _CODE.match(row["code"]) or not _KEY.match(row["unit"]):
        raise LearningContentError(f"{where} has a bad code or unit key")
    if row.get("chain") not in ("primary", "support"):
        raise LearningContentError(f"{where} chain must be primary or support")
    for key in ("headcount", "system_users"):
        if isinstance(row.get(key), bool) or not isinstance(row.get(key), int) or row[key] < 0:
            raise LearningContentError(f"{where} needs a whole-number {key}")
    if row["system_users"] > row["headcount"]:
        raise LearningContentError(f"{where} has more system users than people")
    if row.get("head") is not None and (not isinstance(row["head"], str) or not row["head"].strip()):
        raise LearningContentError(f"{where} head must be text or empty")
    _strings(row, "systems", where)
    _strings(row, "judged", where)
    if not isinstance(row.get("processes"), list) or not isinstance(row.get("kpis"), list):
        raise LearningContentError(f"{where} needs processes and kpis lists")
    for index, process in enumerate(row["processes"]):
        at = f"{where} process {index + 1}"
        if not isinstance(process, dict) or not all(isinstance(process.get(k), str) and process[k] for k in ("id", "name", "walk", "role")):
            raise LearningContentError(f"{at} needs id, name, walk and role")
        _strings(process, "in", at)
        _strings(process, "out", at)
        if not isinstance(process.get("steps"), list):
            raise LearningContentError(f"{at} needs steps")
    for index, kpi in enumerate(row["kpis"]):
        if not isinstance(kpi, dict) or not all(isinstance(kpi.get(k), str) and kpi[k] for k in ("id", "name", "start", "best", "perspective")):
            raise LearningContentError(f"{where} KPI {index + 1} needs id, name, start, best and perspective")
    return row["code"]


def load_unit_briefs(pack_dir: str | Path) -> dict[str, Any]:
    """Validated briefs, or {"units": []} when the pack ships none."""
    path = Path(pack_dir) / "learning" / BRIEFS_FILE
    if not path.is_file():
        return {"lede": "", "source": "", "units": []}
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise LearningContentError(f"{BRIEFS_FILE} is too large")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LearningContentError(f"{BRIEFS_FILE} is not valid JSON") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("units"), list) or not payload["units"]:
        raise LearningContentError(f"{BRIEFS_FILE} needs units")
    _clean(payload, BRIEFS_FILE)
    seen: set[str] = set()
    for index, row in enumerate(payload["units"]):
        code = _brief(row, f"unit {index + 1}")
        if code in seen:
            raise LearningContentError(f"unit {code} is repeated")
        seen.add(code)
    return {"lede": str(payload.get("lede", "")), "source": str(payload.get("source", "")), "units": payload["units"]}
