"""Turn machine keys into words for students when the pack has no label for them.

Pack labels always win (`word`). The fallback is sentence case with common acronyms kept
("it_generalist" -> "IT generalist"), never Title Case of a raw key. Placement names are
engine vocabulary (the Placement enum), not case content, so their words live here.
"""

from __future__ import annotations

from typing import Any

ACRONYMS = {"it": "IT", "hr": "HR", "ai": "AI", "ml": "ML", "saas": "SaaS", "crm": "CRM", "erp": "ERP", "bi": "BI",
            "wms": "WMS", "mes": "MES", "edi": "EDI", "api": "API", "sla": "SLA", "kpi": "KPI", "rpo": "RPO", "rto": "RTO",
            "gl": "GL", "ap": "AP", "mrp": "MRP", "spc": "SPC", "olap": "OLAP", "mdm": "MDM", "mgmt": "management"}
PLACEMENT_WORDS = {"on_prem": "On premises", "cloud": "Cloud", "saas": "SaaS (vendor hosted)", "hybrid": "Hybrid"}


def humanize(key: str) -> str:
    words = [w for w in str(key).replace("-", "_").split("_") if w]
    if not words:
        return str(key)
    out = [ACRONYMS.get(w.lower(), w.lower()) for w in words]
    if out[0] == words[0].lower():
        out[0] = out[0][:1].upper() + out[0][1:]
    return " ".join(out)


def word(pack: Any | None, key: str, *families: str) -> str:
    """The pack's label for `key` from the first family that has one, else a readable fallback."""
    if pack is not None:
        labels = pack.casepack.labels
        for family in families or ("misc",):
            value = (getattr(labels, family, None) or {}).get(key)
            if value:
                return value
    return humanize(key)


def unit_label(pack: Any | None, key: str | None) -> str | None:
    """A business unit's name from the pack (runtime people.units), else its misc label."""
    if key is None:
        return None
    if pack is not None:
        unit = pack.runtime.people.units.get(key)
        if unit is not None and getattr(unit, "label", None):
            return unit.label
    return word(pack, key, "misc")


def placement(key: str) -> str:
    return PLACEMENT_WORDS.get(key, humanize(key))
