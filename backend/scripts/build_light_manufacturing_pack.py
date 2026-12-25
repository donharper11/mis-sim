"""Build the light-manufacturing second vertical (PACK-01/03/04).

Source: the audited Quellis Energy Systems 0.9.0 competitive pack.  The
structural pack contract, published option catalogue, formulas and calibration
are preserved exactly; every student-facing identity, product context, rival,
segment, supplier, persona and learning artefact is re-authored for a light
manufacturer of built-in kitchen appliances.

Run from backend/:
    python3 scripts/build_light_manufacturing_pack.py
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "packs" / "quellis_transformation_090"
OUT = ROOT / "packs" / "northgate_appliances"

PACK_KEY = "northgate_appliances"
PACK_VERSION = "0.9.0"
DISPLAY_NAME = "Northgate Home Appliances (10-round competitive model)"
VERTICAL = "light_manufacturing"
NARRATIVE = (
    "Northgate Home Appliances makes built-in ovens, induction cooktops and range hoods for "
    "retail kitchen studios, builders and property managers, from two appliance assembly plants, "
    "a component fabrication plant and a head office. It runs on Sage 300, Excel and email, and "
    "is starting to modernise how orders, production, suppliers and the books are handled."
)

RIVAL_COMPANIES = {
    "Ampfield Energy": "Alder Appliance Co.",
    "Cellmark Power": "Brightline Kitchens",
    "Northstar Cell Works": "Calderon Home Systems",
    "Kestrel Batteries": "Dovetail Appliances",
    "Helio Storage": "Everwell Home",
    "Brimstone Cells": "Foundry & Hearth",
    "Aurelia Energy": "Granite Peak Appliances",
    "Joule Foundry": "Hearthline Manufacturing",
    "Cascade Storage": "Ironwood Home Products",
    "Ironside Power": "Juniper Appliances",
}
INCUMBENTS = {
    "Meridian Energy Group": "Meridian Home Group",
    "Atlas Power Cells": "Atlas Appliance Works",
}
SUPPLIERS = {
    "Northfield Cathode": "Northfield Steel",
    "Baylin Materials": "Baylin Coatings",
    "Corrow Chemicals": "Corrow Components",
}
COMPANY_NAMES = {
    "Quellis Energy Systems": "Northgate Home Appliances",
    "Quellis": "Northgate",
    "Voltway": "Harbor Kitchen Retail",
    "Linecraft Systems": "Coilworks Systems",
}
PERSONA_NAMES = {
    "Tom Becker": "Marcus Webb",
    "Grace Liu": "Priya Deshmukh",
    "Dana Okafor": "Sofia Marín",
    "Ana Petrova": "Hannah Osei",
    "Victor Hale": "Daniel Cho",
    "Helen Brandt": "Elaine Voss",
    "Ines Moreau": "Owen Price",
}
PERSONA_FIRST_NAMES = {
    "Tom": "Marcus",
    "Grace": "Priya",
    "Dana": "Sofia",
    "Ana": "Hannah",
    "Victor": "Daniel",
    "Helen": "Elaine",
    "Ines": "Owen",
    "Linecraft": "Coilworks",
}
PERSONA_OVERRIDES = {
    "tom_becker": {
        "name": "Marcus Webb", "role": "Outbound Logistics Manager", "unit": "Outbound logistics",
        "function": "Shipping and delivery",
        "communication_style": "Short, concrete sentences from the shipping dock; names appliance crates, lorries and pick lists.",
        "ground_facts": [
            "Pick lists must match the appliance crate before a lorry leaves.",
            "Training gaps show up first on the loading dock.",
        ],
    },
    "ana_petrova": {
        "name": "Hannah Osei", "role": "HR Manager", "unit": "Human resources",
        "function": "People, payroll and training",
        "communication_style": "Measured and people-centred; names affected staff groups and training gaps before systems.",
        "ground_facts": [
            "Training records must match who actually works the shift.",
            "Payroll and employee-record errors cost trust quickly.",
        ],
    },
    "ines_moreau": {
        "name": "Owen Price", "role": "Purchasing Manager, Harbor Kitchen Retail (customer)",
        "unit": "Customer (Harbor Kitchen Retail)", "function": "Purchasing and supplier expectations",
        "communication_style": "Practical and expectation-driven: dates, quantities and prices.",
        "ground_facts": [
            "Customers care about the promised date and price, not which system is used.",
            "Two different delivery dates from one supplier erode confidence quickly.",
        ],
    },
    "grace_liu": {
        "name": "Priya Deshmukh", "role": "Finance Director", "unit": "Finance",
        "function": "Finance, accounting and planning",
        "communication_style": "Precise and figures-first; frames every issue in cost, cash and control.",
        "ground_facts": [
            "One ledger and a close in days, not weeks.",
            "Every dollar of capital and operating spend needs a provable return.",
        ],
    },
    "linecraft_vendor": {
        "name": "Coilworks Systems", "role": "Assembly Line Equipment Vendor", "unit": "External supplier",
        "function": "Equipment product support and renewals",
        "communication_style": "Polite and factual; names products, versions and support dates.",
        "ground_facts": [
            "Support dates and upgrade paths matter to both sides.",
            "Renewals are easiest before support ends.",
        ],
    },
    "dana_okafor": {
        "name": "Sofia Marín", "role": "Technology Development and IT Lead", "unit": "Technology",
        "function": "IT systems and support",
        "communication_style": "Technically precise; translates dependencies and support load for non-technical colleagues.",
        "ground_facts": [
            "Every new system lands on a small support team.",
            "Planned upgrades beat emergency fixes.",
        ],
    },
    "victor_hale": {
        "name": "Daniel Cho", "role": "Chief Executive", "unit": "Executive office",
        "function": "Strategy and board oversight",
        "communication_style": "Plain and direct; frames issues in customers, the board and competition.",
        "ground_facts": [
            "The board judges results each quarter.",
            "Reputation and regulatory exposure are board-level risks.",
        ],
    },
    "helen_brandt": {
        "name": "Elaine Voss", "role": "External IT Auditor", "unit": "External audit",
        "function": "Risk, controls and evidence",
        "communication_style": "Formal and evidence-based; specific about controls and proof.",
        "ground_facts": [
            "Controls need evidence, not just a stated policy.",
            "Audit findings follow missing evidence trails.",
        ],
    },
}
SEGMENT_NAMES = {
    "volume_oem": "Volume Retail",
    "premium_ess": "Premium Kitchen",
    "service_industrial": "Builder & Property",
    "innovation_ev": "Connected Home",
}
STORY_PHRASES: list[tuple[str, str]] = [
    ("lithium-ion cells and battery packs for energy storage and light electric vehicles",
     "built-in ovens, induction cooktops and range hoods for retail kitchen studios, builders and property managers"),
    ("two cell plants, a pack-assembly plant and a head office",
     "two appliance assembly plants, a component fabrication plant and a head office"),
    ("two cell plants", "two appliance assembly plants"),
    ("cell plants", "appliance assembly plants"),
    ("cell plant", "appliance assembly plant"),
    ("pack-assembly plant", "final assembly plant"),
    ("pack assembly", "final assembly"),
    ("pack line", "final assembly line"),
    ("battery packs", "built-in appliance sets"),
    ("battery pack", "built-in appliance set"),
    ("light-EV packs", "built-in appliance orders"),
    ("light-EV maker", "kitchen appliance retailer"),
    ("light electric vehicles", "kitchen studios and builders"),
    ("energy storage and light electric vehicles", "kitchen studios and builders"),
    ("energy storage", "home kitchens"),
    ("battery modules", "appliance modules"),
    ("battery controllers", "appliance controllers"),
    ("battery firmware", "appliance firmware"),
    ("battery production scrap", "appliance production scrap"),
    ("battery passport standard", "appliance digital passport standard"),
    ("battery makers", "appliance makers"),
    ("battery operation", "appliance operation"),
    ("battery company", "appliance company"),
    ("battery manufacturing", "light manufacturing"),
    ("Battery manufacturing", "Light manufacturing"),
    ("cell-defect", "component-defect"),
    ("cell records", "component records"),
    ("defective cells", "defective components"),
    ("every cell", "every component"),
    ("new cell chemistry", "new component mix"),
    ("cell chemistry", "component mix"),
    ("cathode candidates", "new material candidates"),
    ("Lithium Andes", "Northfield Steel"),
    ("lithium carbonate", "steel coil"),
    ("cobalt sulphate", "copper wire"),
    ("lithium and nickel", "steel, copper and aluminium"),
    ("nickel and lithium", "steel, copper and aluminium"),
    ("lithium", "steel"),
    ("nickel", "copper"),
    ("cobalt", "aluminium"),
    ("electrolyte", "insulation"),
    ("cathode", "steel"),
    ("anode", "copper"),
    ("Lithium", "Steel"),
    ("Nickel", "Copper"),
    ("Cobalt", "Aluminium"),
    ("Electrolyte", "Insulation"),
    ("Cathode", "Steel"),
    ("Anode", "Copper"),
    ("light-EV", "kitchen appliance"),
    ("quellis", "northgate"),
    ("robot cells", "robot work cells"),
    ("Temporary expediting of cells", "Temporary expediting of work cells"),
    ("Cost per good kWh", "Cost per good appliance"),
    ("cost per good kWh", "cost per good appliance"),
    ("$/kWh", "$/unit"),
    ("kWh", "unit"),
    ("MWh", "thousand units"),
    ("QP-48", "NH-48"),
    ("UN3480 dangerous-goods form", "appliance transport paperwork"),
    ("energy-insight service", "appliance-usage insight service"),
    ("energy insights", "appliance-usage insights"),
    ("energy use", "appliance usage"),
    ("energy and support cost", "power and support cost"),
    ("Energy, materials", "Power, materials"),
    ("smart-meter data", "connected-appliance data"),
    ("smart-meter", "connected-appliance"),
    ("smart meter", "connected appliance"),
    ("meter records", "appliance records"),
    ("Harbor Grid Storage", "Harbor Home Retail"),
    ("GridWorks", "HomeWorks"),
    ("Gridstore", "Harbor Home"),
    ("voltage drop", "temperature-control fault"),
    ("lost voltage", "lost temperature control"),
    ("voltage", "temperature control"),
    ("batteries", "appliances"),
    ("Batteries", "Appliances"),
    ("energy", "power"),
    ("Energy", "Power"),
    ("Voltway", "Harbor Kitchen Retail"),
    ("voltway", "harborkitchen"),
    ("Light-EV", "Connected Home"),
    ("NorthPack Logistics", "Northgate Logistics"),
    ("Quellis Energy Systems", "Northgate Home Appliances"),
    ("Quellis", "Northgate"),
    ("Linecraft Systems", "Coilworks Systems"),
    ("Tom Becker", "Marcus Webb"),
    ("Grace Liu", "Priya Deshmukh"),
    ("Dana Okafor", "Sofia Marín"),
    ("Ana Petrova", "Hannah Osei"),
    ("Victor Hale", "Daniel Cho"),
    ("Helen Brandt", "Elaine Voss"),
    ("Ines Moreau", "Owen Price"),
    ("Northfield Cathode", "Northfield Steel"),
    ("Baylin Materials", "Baylin Coatings"),
    ("Corrow Chemicals", "Corrow Components"),
    ("Meridian Energy Group", "Meridian Home Group"),
    ("Atlas Power Cells", "Atlas Appliance Works"),
    ("Ampfield Energy", "Alder Appliance Co."),
    ("Cellmark Power", "Brightline Kitchens"),
    ("Northstar Cell Works", "Calderon Home Systems"),
    ("Kestrel Batteries", "Dovetail Appliances"),
    ("Helio Storage", "Everwell Home"),
    ("Brimstone Cells", "Foundry & Hearth"),
    ("Aurelia Energy", "Granite Peak Appliances"),
    ("Joule Foundry", "Hearthline Manufacturing"),
    ("Cascade Storage", "Ironwood Home Products"),
    ("Ironside Power", "Juniper Appliances"),
    ("battery", "appliance"),
    ("Battery", "Appliance"),
    ("Packs", "Built-in appliance sets"),
    ("Pack", "Built-in appliance set"),
    ("Cells", "Components"),
    ("Cell", "Component"),
]
_WORK_CELLS_TOKEN = "__NORTHGATE_WORK_CELLS__"
_KEYLIKE = re.compile(r"^[a-z0-9_./:{}\[\]%+-]+$")


def _transform_text(value: str, *, learning: bool = False) -> str:
    """Apply curated light-manufacturing wording to a human-readable value.

    Structural keys and machine tokens (lowercase underscore/slash ids) are
    never touched.  Dict keys are also left untouched by the recursive walker.
    """
    if not isinstance(value, str) or not value.strip():
        return value
    if _KEYLIKE.fullmatch(value):
        if "quellis" in value or "voltway" in value:
            return value.replace("quellis", "northgate").replace("voltway", "harborkitchen")
        return value
    text = value.replace("work cells", _WORK_CELLS_TOKEN)
    for old, new in sorted(STORY_PHRASES, key=lambda pair: -len(pair[0])):
        text = text.replace(old, new)
    for first, replacement in PERSONA_FIRST_NAMES.items():
        if first in {"Tom", "Grace", "Dana", "Ana", "Victor", "Helen", "Ines", "Linecraft"}:
            text = re.sub(rf"\b{re.escape(first)}\b", replacement, text)
    # Remaining plural/singular battery nouns, only in human-readable text.
    if not learning:
        text = re.sub(r"\bpacks\b", "built-in appliance sets", text)
        text = re.sub(r"\bpack\b", "built-in appliance set", text)
        text = re.sub(r"\bcells\b", "components", text)
        text = re.sub(r"\bcell\b", "component", text)
    text = re.sub(r"\bwork components\b", "work cells", text)
    text = text.replace(_WORK_CELLS_TOKEN, "work cells")
    return text


def _walk(value, *, learning: bool = False):
    if isinstance(value, dict):
        return {key: _walk(child, learning=learning) for key, child in value.items()}
    if isinstance(value, list):
        return [_walk(child, learning=learning) for child in value]
    if isinstance(value, str):
        return _transform_text(value, learning=learning)
    return value


def _override_identity(pack: dict) -> None:
    pack["pack_key"] = PACK_KEY
    pack["pack_version"] = PACK_VERSION
    pack["display_name"] = DISPLAY_NAME
    pack["vertical"] = VERTICAL
    company = pack.get("company")
    if isinstance(company, dict):
        company["narrative"] = NARRATIVE


def _override_labels(labels: dict) -> None:
    # Explicit role wording for the customer and equipment vendor.
    misc = labels.setdefault("misc", {})
    misc["role_ines_moreau"] = "Purchasing Manager, Harbor Kitchen Retail (customer)"
    misc["role_linecraft_vendor"] = "Coilworks Systems (assembly line vendor)"
    misc["role_tom_becker"] = "Outbound Logistics Manager"
    # Keep customer and event messages specific to kitchen appliances.
    events = labels.setdefault("events", {})
    events["event_stock_figures"] = (
        "Luis picked the Harbor Kitchen Retail order from a list that said 400 built-in appliance "
        "sets. He found 388 and wrote it in pencil. Sage 300 still says 400 left the building."
    )
    events["event_claims_backlog"] = (
        "Our warranty claim on twelve built-in ovens is nineteen days old. Nobody at Northgate can "
        "tell me where it is."
    )
    events["event_dangerous_goods_hold"] = (
        "The carrier held the Harbor Kitchen Retail lorry for two days. The appliance transport "
        "paperwork was incomplete, so the load stayed at the depot."
    )
    events["event_cash_in_suspense"] = (
        "Harbor Kitchen Retail paid $105,633 against our invoice of $118,400. The $12,767 gap has "
        "sat in suspense for three weeks."
    )
    events["event_two_quotes"] = (
        "I received two quotes from Northgate for the same 400 built-in appliance sets on the same "
        "morning, at different prices. Which one should I trust?"
    )


def _override_personas(personas: list[dict]) -> None:
    for row in personas:
        override = PERSONA_OVERRIDES.get(row.get("key"))
        if override:
            for field in ("voice", "stance", "safe_fallback"):
                if isinstance(row.get(field), str):
                    row[field] = _transform_text(row[field])
    by_key = {row.get("key"): row for row in personas}
    by_key["tom_becker"]["voice"] = (
        "Marcus speaks in short, concrete sentences drawn from the loading dock. He names "
        "appliance crates, lorries and pick lists rather than strategy frameworks. When uncertain "
        "he says so plainly."
    )
    by_key["tom_becker"]["stance"] = (
        "Marcus cares about shipping the right built-in appliance sets on time and whether his "
        "team has the tools they need. He distrusts technology promises that arrive without "
        "training, and he measures success by whether the pick list matches what is on the crate."
    )
    by_key["tom_becker"]["safe_fallback"] = (
        "Marcus Webb is not available right now. He is the Outbound Logistics Manager and is "
        "usually on the loading dock between appliance shipments."
    )
    by_key["ines_moreau"]["stance"] = (
        "Owen cares about getting the built-in ovens and cooktops Harbor Kitchen Retail ordered, "
        "on the date promised, at the price quoted. He does not know or care which system "
        "Northgate uses."
    )
    by_key["ines_moreau"]["safe_fallback"] = (
        "Owen Price is not available right now. He is Purchasing Manager at Harbor Kitchen Retail "
        "and can be reached through the customer service desk."
    )
    for row in personas:
        override = PERSONA_OVERRIDES.get(row.get("key"))
        if override:
            row["management_level"] = row.get("management_level")
            # Labels own the displayed name; inbox metadata carries the role/unit/function.
            row["unit"] = override["unit"]
            row["function"] = override["function"]
            row["communication_style"] = override["communication_style"]
            row["ground_facts"] = list(override["ground_facts"])
            if row.get("key") == "tom_becker":
                row["unit"] = "Outbound logistics"


def _override_transformation(transformation: dict) -> None:
    transformation["source"] = (
        "calibrated from the audited 0.9.0 competitive model; "
        "light-manufacturing content authored by backend/scripts/build_light_manufacturing_pack.py"
    )
    display = transformation.get("display", {})
    display["industry_label"] = "Home appliance manufacturing"
    display["rival_companies"] = list(RIVAL_COMPANIES.values())
    display["incumbents"] = list(INCUMBENTS.values())
    notes = display.get("strategy_notes", {})
    if isinstance(notes, dict):
        for key in ("cost_leadership", "differentiation", "customer_supplier_intimacy", "focus_strategy"):
            row = notes.get(key)
            if isinstance(row, dict) and isinstance(row.get("summary"), str):
                row["summary"] = _transform_text(row["summary"])
    measures = display.get("measures", {})
    if isinstance(measures, dict):
        for key in ("demand", "sold"):
            row = measures.get(key)
            if isinstance(row, dict):
                row["unit"] = "thousand units"
        k3 = measures.get("K3_cost_kwh")
        if isinstance(k3, dict):
            k3["name"] = "Cost per good appliance"
            k3["unit"] = "$/unit"
    competition = transformation.get("competition", {})
    if isinstance(competition, dict):
        meta = competition.setdefault("meta", {})
        meta["volume_unit"] = "thousand units"
        for segment in competition.get("segments", []):
            if isinstance(segment, dict) and segment.get("key") in SEGMENT_NAMES:
                segment["name"] = SEGMENT_NAMES[segment["key"]]
        for incumbent in competition.get("incumbents", []):
            if isinstance(incumbent, dict) and incumbent.get("key") == "meridian":
                incumbent["name"] = "Meridian Home Group"
            if isinstance(incumbent, dict) and incumbent.get("key") == "atlas":
                incumbent["name"] = "Atlas Appliance Works"
        suppliers = competition.get("suppliers", {})
        if isinstance(suppliers, dict):
            for row in suppliers.get("list", []):
                if isinstance(row, dict) and row.get("key") in {"northfield", "baylin", "corrow"}:
                    row["name"] = {
                        "northfield": "Northfield Steel",
                        "baylin": "Baylin Coatings",
                        "corrow": "Corrow Components",
                    }[row["key"]]
    challenges = transformation.get("challenges", {})
    if isinstance(challenges, dict):
        for row in challenges.get("challenges", []) or []:
            if isinstance(row, dict) and row.get("id") == "battery_scrap_recycling":
                row["id"] = "appliance_scrap_recycling"
            if isinstance(row, dict) and isinstance(row.get("prompt"), str):
                row["prompt"] = _transform_text(row["prompt"])
    inbox = transformation.get("inbox", {})
    if isinstance(inbox, dict):
        personas = inbox.get("personas", {})
        for key, override in PERSONA_OVERRIDES.items():
            row = personas.get(key)
            if isinstance(row, dict):
                row["name"] = override["name"]
                row["role"] = override["role"]
                row["unit"] = override["unit"]
                row["function"] = override["function"]
                row["communication_style"] = override["communication_style"]
                row["ground_facts"] = list(override["ground_facts"])


def _override_runtime(runtime: dict) -> None:
    disposition = runtime.get("response_disposition", {})
    for key, row in disposition.items() if isinstance(disposition, dict) else []:
        if isinstance(row, dict) and isinstance(row.get("explanation"), str):
            row["explanation"] = _transform_text(row["explanation"])


def _learning_transform(value, *, learning: bool = True):
    return _walk(value, learning=learning)


def build(out: Path = OUT, *, validate: bool = True) -> Path:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for source in sorted(SRC.glob("*.yaml")):
        raw = yaml.safe_load(source.read_text(encoding="utf-8"))
        data = _walk(raw)
        if source.name == "pack.yaml":
            _override_identity(data)
        elif source.name == "labels.yaml" and isinstance(data, dict):
            _override_labels(data)
        elif source.name == "personas.yaml" and isinstance(data, list):
            _override_personas(data)
        elif source.name == "transformation.yaml" and isinstance(data, dict):
            _override_transformation(data)
        elif source.name == "runtime.yaml" and isinstance(data, dict):
            _override_runtime(data)
        header = "# GENERATED by backend/scripts/build_light_manufacturing_pack.py from quellis_transformation_090. Do not edit by hand.\n"
        (out / source.name).write_text(
            header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120),
            encoding="utf-8",
        )
    learning_src = SRC / "learning"
    if learning_src.is_dir():
        for source in sorted(learning_src.rglob("*")):
            if source.is_dir():
                continue
            target = out / "learning" / source.relative_to(learning_src)
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.suffix == ".json":
                payload = json.loads(source.read_text(encoding="utf-8"))
                target.write_text(
                    json.dumps(_walk(payload, learning=False), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
            else:
                target.write_bytes(source.read_bytes())
    preferences_src = SRC / "preferences"
    if preferences_src.is_dir():
        for source in sorted(preferences_src.rglob("*")):
            if source.is_dir():
                continue
            target = out / "preferences" / source.relative_to(preferences_src)
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.suffix == ".yaml":
                raw = yaml.safe_load(source.read_text(encoding="utf-8"))
                target.write_text(
                    yaml.safe_dump(_walk(raw), sort_keys=False, allow_unicode=True, width=120),
                    encoding="utf-8",
                )
            else:
                target.write_bytes(source.read_bytes())
    (out / "PROVENANCE.md").write_text(
        "# Northgate Home Appliances pack provenance\n\n"
        "Second vertical (PACK-01/03/04), generated by "
        "`backend/scripts/build_light_manufacturing_pack.py` from the audited Quellis "
        "Energy Systems 0.9.0 competitive pack. The pack keeps the documented schema, "
        "engine vocabulary, option catalogue and calibrated numeric skeleton; it re-authors "
        "the company, product context, rivals, segments, suppliers, personas, Inbox requests, "
        "programs, challenges, learning artefacts and labels for light manufacturing of "
        "built-in kitchen appliances. No engine code is changed for this vertical.\n",
        encoding="utf-8",
    )
    if validate:
        sys.path.insert(0, str(ROOT))
        from app.casepack.validate import validate_pack_dir
        from app.simulation.content import load_runtime_pack

        report = validate_pack_dir(out)
        errors = list(getattr(report, "errors", []))
        warnings = list(getattr(report, "warnings", []))
        for finding in list(getattr(report, "findings", []))[:20]:
            print(finding)
        print("findings", len(errors), "errors", len(warnings), "warnings", "exit", report.exit_code)
        if report.exit_code != 0:
            raise SystemExit(f"Northgate pack validation failed: {report.exit_code}")
        loaded = load_runtime_pack(out)
        print("loaded", loaded.casepack.metadata.pack_key, loaded.casepack.metadata.pack_version,
              "digest", loaded.pack_digest)
    return out


if __name__ == "__main__":
    build()
