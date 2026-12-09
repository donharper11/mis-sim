"""Vendor demos shipped inside a case pack (PORT-01 wave 1).

Same rule as the process walks: teaching content under ``<pack>/learning/``,
outside the scored casepack, so the pack digest does not change. The authoring
file is ``design/11-layered-flow/demos/vendor-demos.json``, copied in by the
Quellis pack builder. A pack with no demos file has no demos.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.learning.walks import LearningContentError

DEMO_FILE = "vendor-demos.json"
MAX_BYTES = 200_000
CHOICE_IDS = {"fit", "cfg", "add", "gap"}
_BAD_MARKUP = ("<script", "javascript:", "<foreignobject")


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


_WEIGHTS = {"CORE", "LIGHTER"}
_ALERTS = {"warn", "info", "ok"}
_TONES = {"link", "bad"}
_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _need_text(row: Any, where: str) -> str:
    if not isinstance(row, dict) or not isinstance(row.get("text"), str) or not row["text"].strip():
        raise LearningContentError(f"{where} needs a text")
    if row.get("weight") not in _WEIGHTS:
        raise LearningContentError(f"{where} needs a weight")
    return row["text"]


def _cells(value: Any, where: str) -> None:
    if not isinstance(value, list) or not value or not all(isinstance(cell, str) for cell in value):
        raise LearningContentError(f"{where} needs text cells")


def _step(row: Any, where: str) -> None:
    if not isinstance(row, dict):
        raise LearningContentError(f"{where} must be an object")
    for key in ("tab", "crumb", "user", "title", "say"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise LearningContentError(f"{where} needs a {key}")
    if not isinstance(row.get("hot", ""), str):
        raise LearningContentError(f"{where} has a bad action")
    alert = row.get("alert")
    if alert is not None:
        if not isinstance(alert, dict) or alert.get("kind") not in _ALERTS:
            raise LearningContentError(f"{where} has a bad alert")
        if not isinstance(alert.get("head"), str) or not isinstance(alert.get("text"), str):
            raise LearningContentError(f"{where} has a bad alert")
    fields = row.get("fields")
    if fields is not None:
        if not isinstance(fields, list):
            raise LearningContentError(f"{where} has bad fields")
        for field in fields:
            if not isinstance(field, dict) or not isinstance(field.get("k"), str) or not isinstance(field.get("v"), str):
                raise LearningContentError(f"{where} has bad fields")
            if field.get("tone") not in (None, *_TONES):
                raise LearningContentError(f"{where} has a bad field tone")
    rows = row.get("rows")
    if rows is not None:
        if not isinstance(rows, list):
            raise LearningContentError(f"{where} has a bad table")
        for index, item in enumerate(rows):
            if isinstance(item, list):
                _cells(item, f"{where} row {index + 1}")
            elif isinstance(item, dict):
                _cells(item.get("cells"), f"{where} row {index + 1}")
            else:
                raise LearningContentError(f"{where} row {index + 1} is not a table row")


def _demo(row: Any, choices: set[str]) -> str:
    if not isinstance(row, dict):
        raise LearningContentError("a demo must be an object")
    demo_id = row.get("id")
    if not isinstance(demo_id, str) or not demo_id.strip():
        raise LearningContentError("a demo has no id")
    for key in ("product", "pid", "glyph", "initials", "unit", "problem", "who", "subject", "quote", "url"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise LearningContentError(f"{demo_id} needs a {key}")
    if not isinstance(row.get("color"), str) or not _COLOR.match(row["color"]):
        raise LearningContentError(f"{demo_id} needs a colour")
    needs = row.get("needs")
    answers = row.get("answers")
    steps = row.get("steps")
    if not isinstance(needs, list) or not isinstance(answers, list) or len(needs) != len(answers) or not needs:
        raise LearningContentError(f"{demo_id} needs and answers must match")
    if not isinstance(steps, list) or not steps:
        raise LearningContentError(f"{demo_id} has no screens")
    for index, need in enumerate(needs):
        _need_text(need, f"{demo_id} need {index + 1}")
    for index, answer in enumerate(answers):
        if not isinstance(answer, dict) or answer.get("choice") not in choices:
            raise LearningContentError(f"{demo_id} answer {index + 1} is not a fit-gap choice")
        if not isinstance(answer.get("why"), str) or not answer["why"].strip():
            raise LearningContentError(f"{demo_id} answer {index + 1} has no reason")
    for index, step in enumerate(steps):
        _step(step, f"{demo_id} step {index + 1}")
    _reject_markup(row, demo_id)
    return demo_id


def load_demos(pack_dir: str | Path) -> dict[str, Any]:
    """Return ``{"options": [...], "demos": [...]}``.

    An empty catalog when the pack has no vendor-demo file. Raises
    ``LearningContentError`` when the file is present but not safe to serve.
    """
    path = Path(pack_dir) / "learning" / DEMO_FILE
    if not path.is_file():
        return {"options": [], "demos": []}
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise LearningContentError(f"{DEMO_FILE} is too large")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LearningContentError(f"{DEMO_FILE} is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise LearningContentError(f"{DEMO_FILE} must be an object")
    options = payload.get("options")
    demos = payload.get("demos")
    if not isinstance(options, list) or not options or not isinstance(demos, list):
        raise LearningContentError(f"{DEMO_FILE} needs options and demos")
    choices: set[str] = set()
    for option in options:
        if not isinstance(option, dict) or not isinstance(option.get("id"), str) or not isinstance(option.get("label"), str):
            raise LearningContentError("a fit-gap option needs an id and a label")
        if option["id"] not in CHOICE_IDS:
            raise LearningContentError(f"unknown fit-gap choice {option['id']}")
        choices.add(option["id"])
    if choices != CHOICE_IDS:
        raise LearningContentError("the fit-gap choices are incomplete")
    seen: set[str] = set()
    for demo in demos:
        demo_id = _demo(demo, choices)
        if demo_id in seen:
            raise LearningContentError(f"demo {demo_id} is repeated")
        seen.add(demo_id)
    return {"options": options, "demos": demos}
