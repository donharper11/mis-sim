"""AI-03: grounded debrief narration from an immutable closed-round record.

The narrator receives only the persisted round record (no recomputation), a
compact fact set extracted from that record, and a small set of relevant
textbook chapter links.  It explains the computed causal trace; it does not
produce a result, recommend an action, or evaluate a plan.  When providers are
disabled or fail, a deterministic summary is returned instead.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from app.ai.contracts import GroundingBlockV1, GroundingFactV1

CHAPTER_TITLES: dict[int, str] = {
    1: "Information Systems in Global Business Today",
    2: "Global E-Business and Collaboration",
    3: "Information Systems, Organizations, and Strategy",
    4: "Ethical and Social Issues in Information Systems",
    5: "IT Infrastructure and Emerging Technologies",
    6: "Foundations of Business Intelligence: Databases and Information Management",
    7: "Telecommunications, the Internet, and Wireless Technology",
    8: "Securing Information Systems",
    9: "Achieving Operational Excellence and Customer Intimacy: Enterprise Applications",
    10: "E-commerce: Digital Markets, Digital Goods",
    11: "Managing Knowledge and Artificial Intelligence",
    12: "Enhancing Decision Making",
}

_CHAPTER_HINTS: dict[str, tuple[int, ...]] = {
    "strategy": (1, 3),
    "objectives": (1, 3),
    "competitive": (1, 3),
    "share": (1, 3, 9),
    "financial": (1, 5, 9),
    "customer": (2, 9),
    "internal": (6, 9),
    "learning": (11, 12),
    "data": (6, 12),
    "dq": (6, 12),
    "audit": (6, 8),
    "governance": (6, 8),
    "supply": (9,),
    "supplier": (9,),
    "ops": (9,),
    "yield": (9,),
    "inventory": (9,),
    "on_time": (9,),
    "challenge": (4,),
    "challenges": (4,),
    "program": (11,),
    "lab": (11, 12),
    "trained": (2, 11),
    "ai": (11,),
    "platform": (5,),
    "infrastructure": (5,),
}


def _humanize(key: Any) -> str:
    text = str(key or "").replace("_", " ").strip()
    return text[:1].upper() + text[1:] if text else ""


def _percent(value: float) -> str:
    return f"{value * 100:.1f}%"


class _FactBuilder:
    def __init__(self, *, instance_id: int, team_id: int, round_number: int, active_chapters: list[int]) -> None:
        self.instance_id = instance_id
        self.team_id = team_id
        self.round_number = round_number
        self.active_chapters = active_chapters
        self.facts: list[GroundingFactV1] = []
        self.lines: list[str] = []
        self._keys: set[str] = set()
        self._name_counter = 0

    def add(self, *, key: str, label: str, display: str, numeric: float | int | None = None,
            unit: str | None = None, source_path: str = "/record") -> None:
        if key in self._keys:
            return
        self._keys.add(key)
        self.facts.append(GroundingFactV1(
            key=key, display_value=display, numeric_value=numeric,
            unit=unit, source_path=source_path, round=self.round_number,
        ))
        if label:
            self.lines.append(f"{label}: {display}")

    def add_name(self, text: str) -> str:
        """Add an authored name to the prompt and licence any figures in it."""
        name = text.strip()
        if not name:
            return name
        self._name_counter += 1
        key = f"evidence_name_{self._name_counter}"
        if key not in self._keys:
            self._keys.add(key)
            self.facts.append(GroundingFactV1(
                key=key, display_value=name[:512], numeric_value=None,
                source_path="/record/name", round=self.round_number,
            ))
        return name

    def build(self) -> GroundingBlockV1:
        state = json.dumps({
            "instance_id": self.instance_id,
            "team_id": self.team_id,
            "round": self.round_number,
            "active_chapters": self.active_chapters,
            "facts": [fact.key for fact in self.facts],
            "purpose": "debrief",
        }, sort_keys=True, separators=(",", ":"))
        return GroundingBlockV1.from_digest(
            instance_id=self.instance_id, team_id=self.team_id,
            round=self.round_number, state=state, facts=self.facts,
        )


def _linked_chapters(
    record: Mapping[str, Any], active_chapters: list[int], *,
    text_corpus: str = "",
) -> list[int]:
    active = set(active_chapters) if active_chapters else set(range(1, 13))
    wanted: set[int] = set()
    keys = " ".join(str(key).lower() for key in record.keys())
    corpus = f"{keys} {text_corpus}".lower()
    for hint, chapters in _CHAPTER_HINTS.items():
        if hint in corpus:
            wanted.update(ch for ch in chapters if ch in active)
    if not wanted:
        wanted.update(ch for ch in (1, 9) if ch in active)
    return sorted(wanted)[:5] or sorted(active)[:2]


def build_debrief_evidence(
    *,
    instance_id: int,
    team_id: int,
    round_number: int,
    record: Mapping[str, Any],
    active_chapters: list[int],
) -> dict[str, Any]:
    """Extract immutable facts, qualitative causal notes and chapter links."""
    builder = _FactBuilder(
        instance_id=instance_id, team_id=team_id,
        round_number=round_number, active_chapters=active_chapters,
    )
    builder.add(
        key="round", label="Closed round", display=f"Round {round_number}",
        numeric=round_number, source_path="/record/round",
    )

    strategy = record.get("strategy")
    strategy_name = _humanize(strategy) if isinstance(strategy, str) and strategy else ""
    if strategy_name:
        strategy_name = builder.add_name(strategy_name)
        builder.lines.append(f"Declared strategy: {strategy_name}")

    objectives = record.get("objectives")
    if isinstance(objectives, list) and objectives:
        names = [builder.add_name(_humanize(item)) for item in objectives[:5] if item]
        if names:
            builder.lines.append("Selected objectives: " + ", ".join(names))

    firm_score = record.get("firm_score")
    firm_display = ""
    if isinstance(firm_score, (int, float)) and not isinstance(firm_score, bool):
        firm_display = _percent(float(firm_score))
        builder.add(
            key="firm_score", label="Firm score", display=firm_display,
            numeric=float(firm_score), unit="percent", source_path="/record/firm_score",
        )

    rank = record.get("rank")
    if isinstance(rank, int) and not isinstance(rank, bool) and rank > 0:
        builder.add(
            key="rank", label="Rank", display=f"Rank {rank}",
            numeric=rank, source_path="/record/rank",
        )

    perspectives = record.get("perspectives")
    if isinstance(perspectives, Mapping):
        labels = {
            "financial": "Financial perspective",
            "customer": "Customer perspective",
            "internal": "Internal process perspective",
            "internal_process": "Internal process perspective",
            "learning": "Learning and growth perspective",
            "learning_growth": "Learning and growth perspective",
        }
        for key in ("financial", "customer", "internal", "internal_process", "learning", "learning_growth"):
            value = perspectives.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                label = labels[key]
                builder.add(
                    key=f"perspective_{key}", label=label, display=_percent(float(value)),
                    numeric=float(value), unit="percent", source_path=f"/record/perspectives/{key}",
                )

    share = record.get("share")
    if share is None:
        share = record.get("K5_share")
    if isinstance(share, (int, float)) and not isinstance(share, bool):
        builder.add(
            key="share", label="Market share", display=_percent(float(share)),
            numeric=float(share), unit="percent", source_path="/record/share",
        )

    revenue = record.get("revenue")
    if isinstance(revenue, (int, float)) and not isinstance(revenue, bool):
        builder.add(
            key="revenue", label="Revenue", display=f"${float(revenue):,.1f}M",
            numeric=float(revenue), unit="usd_millions", source_path="/record/revenue",
        )

    operating_profit = record.get("operating_profit")
    if isinstance(operating_profit, (int, float)) and not isinstance(operating_profit, bool):
        builder.add(
            key="operating_profit", label="Operating profit", display=f"${float(operating_profit):,.1f}M",
            numeric=float(operating_profit), unit="usd_millions", source_path="/record/operating_profit",
        )

    competitive = record.get("competitive_advantage")
    causal_notes: list[str] = []
    competitive_label = ""
    if isinstance(competitive, Mapping):
        competitive_label = str(competitive.get("label") or competitive.get("level") or "").strip()
        if competitive_label:
            competitive_label = builder.add_name(competitive_label)
            builder.lines.append(f"Competitive position label: {competitive_label}")

    # Qualitative causal trace.  No raw figures are copied here; passage of the
    # causal direction is what the narrator explains in prose.
    for key, label in (("audit_report", "A data-quality audit was recorded"),
                       ("governance_policy", "A governance policy record was produced"),
                       ("bullwhip", "A bullwhip diagnostic was recorded"),
                       ("crm", "A CRM-role diagnostic was recorded"),
                       ("system_types", "A system-types diagnostic was recorded"),
                       ("request_responses", "Inbox requests were answered"),
                       ("programs", "IT Powerhouse programs were active"),
                       ("lab", "IT Lab modules were active"),
                       ("challenges", "Challenge responses were recorded")):
        if record.get(key):
            causal_notes.append(label + ".")

    bridges = record.get("bridges")
    if isinstance(bridges, Mapping):
        share_bridge = bridges.get("share")
        total = share_bridge.get("total") if isinstance(share_bridge, Mapping) else None
        if isinstance(total, Mapping):
            own = float(total.get("own") or 0.0)
            rivals = float(total.get("rival_teams") or 0.0) + float(total.get("incumbents") or 0.0)
            if own > 1e-5 and (own + rivals) < -1e-5:
                causal_notes.append("Own offer move added share, but rival and incumbent moves more than offset it.")
            elif rivals < -1e-4 and abs(own) < 1e-4:
                causal_notes.append("Rival and incumbent moves reduced share even though the own offer was unchanged.")
            elif own > 1e-5:
                causal_notes.append("Own offer move contributed positively to share.")
            elif own < -1e-5:
                causal_notes.append("Own offer move weighed on share.")
        demand_bridge = bridges.get("demand")
        if isinstance(demand_bridge, Mapping) and isinstance(demand_bridge.get("delta"), (int, float)):
            delta = float(demand_bridge["delta"])
            if delta > 0.01:
                causal_notes.append("Demand moved up through pool growth and share movement.")
            elif delta < -0.01:
                causal_notes.append("Demand softened through pool or share movement.")
        pl_bridge = bridges.get("pl")
        if isinstance(pl_bridge, Mapping):
            op_delta = pl_bridge.get("operating_profit_delta")
            if isinstance(op_delta, (int, float)):
                if op_delta > 0.01:
                    causal_notes.append("The profit bridge shows operating profit improving on the round.")
                elif op_delta < -0.01:
                    causal_notes.append("The profit bridge shows operating profit under pressure on the round.")

    coherence = record.get("coherence")
    if isinstance(coherence, Mapping):
        objective_coherence = coherence.get("objective_coherence")
        if isinstance(objective_coherence, (int, float)) and float(objective_coherence) < 0.65:
            causal_notes.append("Strategy coherence was below the fit threshold, suppressing capability use.")

    in_flight = record.get("in_flight")
    if isinstance(in_flight, list) and in_flight:
        names = [str(item.get("option") or "") for item in in_flight if isinstance(item, Mapping)]
        labels = [builder.add_name(_humanize(name)) for name in names[:3] if name]
        if labels:
            causal_notes.append("Purchases still in flight and not yet live: " + ", ".join(labels) + ".")

    units = record.get("units")
    if isinstance(units, Mapping):
        fatigued = []
        stalled = []
        for unit, row in units.items():
            if not isinstance(row, Mapping):
                continue
            if isinstance(row.get("fatigue"), (int, float)) and float(row["fatigue"]) > 1e-6:
                fatigued.append(builder.add_name(_humanize(unit)))
            if isinstance(row.get("stalled"), (int, float)) and float(row["stalled"]) > 1e-4:
                stalled.append(builder.add_name(_humanize(unit)))
        if fatigued:
            causal_notes.append("Change load exceeded capacity in: " + ", ".join(fatigued[:4]) + ".")
        if stalled:
            causal_notes.append("Adoption stalled in: " + ", ".join(stalled[:4]) + ".")

    ops = record.get("ops")
    if isinstance(ops, Mapping):
        if isinstance(ops.get("lost"), (int, float)) and float(ops["lost"]) > 1e-6:
            causal_notes.append("Stockouts limited sales this round.")
        if isinstance(ops.get("end_inventory"), (int, float)) and float(ops["end_inventory"]) > 5.0:
            causal_notes.append("Ending inventory remained high relative to sales.")
        if isinstance(ops.get("supply_fill"), (int, float)) and float(ops["supply_fill"]) < 0.999:
            causal_notes.append("Supplier fill constrained production and delivery.")

    suppliers = record.get("suppliers")
    if isinstance(suppliers, Mapping):
        tight = [builder.add_name(_humanize(key)) for key, row in suppliers.items()
                 if isinstance(row, Mapping) and row.get("tight")]
        if tight:
            causal_notes.append("Supplier markets were tight for: " + ", ".join(tight[:3]) + ".")

    contributions = record.get("kpi_contributions")
    if isinstance(contributions, list) and contributions:
        ranked = []
        for row in contributions:
            if not isinstance(row, Mapping):
                continue
            contribution = row.get("contribution")
            if isinstance(contribution, (int, float)):
                ranked.append((abs(float(contribution)), float(contribution), str(row.get("kpi") or row.get("key") or "")))
        ranked.sort(reverse=True)
        movers = [builder.add_name(_humanize(key)) for _, _, key in ranked[:4] if key]
        if movers:
            causal_notes.append("Largest computed score movements came from: " + ", ".join(movers) + ".")

    why = record.get("why")
    if isinstance(why, Mapping) and why:
        keys = [builder.add_name(_humanize(key)) for key in list(why.keys())[:5]]
        if keys:
            causal_notes.append("The round's explanation trace recorded movements in: " + ", ".join(keys) + ".")

    perspective_keys = " ".join(str(key) for key in perspectives.keys()) if isinstance(perspectives, Mapping) else ""
    contribution_keys = " ".join(
        str(row.get("kpi") or row.get("key") or "") for row in contributions if isinstance(row, Mapping)
    ) if isinstance(contributions, list) else ""
    text_corpus = " ".join([
        str(strategy or ""),
        " ".join(str(x) for x in (objectives or [])),
        perspective_keys,
        contribution_keys,
        " ".join(causal_notes),
    ])
    linked = _linked_chapters(record, active_chapters, text_corpus=text_corpus)
    chapter_links = []
    for chapter in linked:
        title = CHAPTER_TITLES.get(chapter, f"Textbook chapter {chapter}")
        builder.add(
            key=f"chapter_{chapter}", label="", display=f"Chapter {chapter}",
            numeric=chapter, source_path="/course/active_chapters",
        )
        chapter_links.append({
            "chapter": chapter, "title": title,
            "href": f"/coach?chapter={chapter}",
        })
    chapter_parts: list[str] = []
    for link in chapter_links:
        chapter_label = builder.add_name("Chapter " + str(link["chapter"]))
        title_label = builder.add_name(str(link["title"]))
        chapter_parts.append(f"{chapter_label} ({title_label})")
    chapter_line = "; ".join(chapter_parts)
    if chapter_line:
        builder.lines.append("Relevant textbook chapters: " + chapter_line + ".")

    grounding = builder.build()
    fallback_parts = ["Deterministic debrief summary."]
    if firm_display:
        fallback_parts.append(f"Round {round_number} firm score was {firm_display}.")
    if strategy_name:
        fallback_parts.append(f"The declared strategy was {strategy_name}.")
    if causal_notes:
        fallback_parts.append(" ".join(causal_notes[:4]))
    fallback_parts.append("AI narration is off, so this summary contains no generated text.")
    return {
        "grounding": grounding,
        "fact_lines": builder.lines,
        "fallback": " ".join(fallback_parts),
        "chapter_links": chapter_links,
        "causal_notes": causal_notes,
    }
