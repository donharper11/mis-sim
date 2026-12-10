"""Sample lessons shipped inside a case pack (PORT-01 wave 1).

Same rule as the process walks and vendor demos: teaching content under
``<pack>/learning/``, outside the scored casepack, so the pack digest does not
change. The authoring file is ``design/11-layered-flow/lessons/lesson.json``,
copied in by the Quellis pack builder. A pack with no lesson file has no lesson.
The training calendar is not part of this file.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.learning.walks import LearningContentError

LESSON_FILE = "lesson.json"
MAX_BYTES = 200_000
_BAD_MARKUP = ("<script", "javascript:", "<foreignobject")
_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,15}$")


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


def _screen(row: Any, where: str) -> None:
    if not isinstance(row, dict):
        raise LearningContentError(f"{where} must be an object")
    _text(row, "crumb", where)
    _text(row, "say", where)
    rows = row.get("rows")
    if not isinstance(rows, list) or not rows:
        raise LearningContentError(f"{where} needs rows")
    for index, cells in enumerate(rows):
        if not isinstance(cells, list) or not cells or not all(isinstance(cell, str) and cell.strip() for cell in cells):
            raise LearningContentError(f"{where} row {index + 1} needs text")


def _question(row: Any, where: str) -> None:
    if not isinstance(row, dict):
        raise LearningContentError(f"{where} must be an object")
    _text(row, "q", where)
    _text(row, "why", where)
    options = row.get("options")
    if not isinstance(options, list) or len(options) < 2 or not all(isinstance(option, str) and option.strip() for option in options):
        raise LearningContentError(f"{where} needs options")
    answer = row.get("answer")
    if not isinstance(answer, int) or isinstance(answer, bool) or not 0 <= answer < len(options):
        raise LearningContentError(f"{where} has no answer")


def _lesson(row: Any) -> str:
    if not isinstance(row, dict):
        raise LearningContentError("a lesson must be an object")
    lesson_id = row.get("id")
    if not isinstance(lesson_id, str) or not _ID.match(lesson_id):
        raise LearningContentError("a lesson has no id")
    for key in ("name", "title", "lede"):
        _text(row, key, lesson_id)
    if not isinstance(row.get("color"), str) or not _COLOR.match(row["color"]):
        raise LearningContentError(f"{lesson_id} needs a colour")
    screens = row.get("screens")
    questions = row.get("questions")
    if not isinstance(screens, list) or not screens:
        raise LearningContentError(f"{lesson_id} has no screens")
    if not isinstance(questions, list) or not questions:
        raise LearningContentError(f"{lesson_id} has no questions")
    for index, screen in enumerate(screens):
        _screen(screen, f"{lesson_id} screen {index + 1}")
    for index, question in enumerate(questions):
        _question(question, f"{lesson_id} question {index + 1}")
    _reject_markup(row, lesson_id)
    return lesson_id


def load_lessons(pack_dir: str | Path) -> dict[str, Any]:
    """Return ``{"lessons": [...]}``.

    An empty catalog when the pack has no lesson file. Raises
    ``LearningContentError`` when the file is present but not safe to serve.
    """
    path = Path(pack_dir) / "learning" / LESSON_FILE
    if not path.is_file():
        return {"lessons": []}
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise LearningContentError(f"{LESSON_FILE} is too large")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LearningContentError(f"{LESSON_FILE} is not valid JSON") from exc
    if not isinstance(payload, dict):
        raise LearningContentError(f"{LESSON_FILE} must be an object")
    lessons = payload.get("lessons")
    if not isinstance(lessons, list):
        raise LearningContentError(f"{LESSON_FILE} needs lessons")
    seen: set[str] = set()
    for lesson in lessons:
        lesson_id = _lesson(lesson)
        if lesson_id in seen:
            raise LearningContentError(f"lesson {lesson_id} is repeated")
        seen.add(lesson_id)
    return {"lessons": lessons}
