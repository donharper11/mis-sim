"""Pack 0.8.0 Chapter 5 IT Lab: LB-01 virtualization, LB-02 edge box, LB-03 edge vision, LB-04 quantum.

Lifecycle per module: Pending (bought, no effect) -> In lab (configured) -> Tested (last-quarter
replay run) -> Deployed. A configuration change clears Tested. Only a Deployed configuration
affects the engine, from the round after deployment. Tests replay last quarter's authored
events and deterministic models; they never forecast.
"""

from __future__ import annotations

import copy
import hashlib
import math
from typing import Any, Callable

MODULE_CODES = ("LB-01", "LB-02", "LB-03", "LB-04")
ACTIONS = ("buy", "configure", "test", "deploy")
LIFECYCLE = ("pending", "in_lab", "tested", "deployed")


class LabError(ValueError):
    """A lab action the rules do not allow. Nothing is applied."""


def block(content: dict[str, Any]) -> dict[str, Any] | None:
    raw = content.get("lab")
    return raw if isinstance(raw, dict) else None


def modules(content: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = block(content)
    return (raw or {}).get("modules") or {}


def lifecycle(content: dict[str, Any]) -> list[dict[str, Any]]:
    raw = block(content)
    return list((raw or {}).get("lifecycle") or [])


def module(content: dict[str, Any], key: str) -> dict[str, Any] | None:
    return modules(content).get(key)


def _choice_keys(field: dict[str, Any]) -> set[str]:
    return {str(option.get("key")) for option in field.get("options") or []}


def _normalize_field(field: dict[str, Any], value: Any, label: str) -> Any:
    ftype = field.get("type")
    if ftype == "choice":
        options = _choice_keys(field)
        text = str(value)
        if text not in options:
            raise LabError(f"{label} must be one of {', '.join(sorted(options))}")
        return text
    if ftype == "bool":
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.lower() in {"true", "false"}:
            return value.lower() == "true"
        raise LabError(f"{label} must be true or false")
    if ftype == "int":
        if isinstance(value, bool):
            raise LabError(f"{label} must be an integer")
        try:
            number = int(value)
        except (TypeError, ValueError) as exc:
            raise LabError(f"{label} must be an integer") from exc
        if isinstance(value, float) and value != number:
            raise LabError(f"{label} must be an integer")
        lo, hi = int(field.get("min", 0)), int(field.get("max", 0))
        if not lo <= number <= hi:
            raise LabError(f"{label} must be between {lo} and {hi}")
        return number
    raise LabError(f"{label} has an unsupported field type")


def default_config(content: dict[str, Any], module_key: str) -> dict[str, Any]:
    row = module(content, module_key)
    if row is None:
        raise LabError(f"lab module '{module_key}' is not in this case's IT Lab catalogue")
    fields = row.get("fields") or {}
    return {name: _normalize_field(spec, spec.get("default"), f"{row['name']} {spec.get('label') or name}") for name, spec in fields.items()}


def normalize_config(content: dict[str, Any], module_key: str, raw: Any) -> dict[str, Any]:
    row = module(content, module_key)
    if row is None:
        raise LabError(f"lab module '{module_key}' is not in this case's IT Lab catalogue")
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise LabError("lab configuration must be an object")
    fields = row.get("fields") or {}
    unknown = set(raw) - set(fields)
    if unknown:
        raise LabError(f"unknown configuration fields for {row['code']}: {', '.join(sorted(unknown))}")
    config = default_config(content, module_key)
    for name, value in raw.items():
        spec = fields[name]
        config[name] = _normalize_field(spec, value, f"{row['name']} {spec.get('label') or name}")
    if module_key == "lb03_edge_vision" and config.get("retrained") and int(config.get("labeled_images") or 0) < 500:
        raise LabError("label at least 500 Line 2 images before retraining")
    return config


def config_cost(content: dict[str, Any], module_key: str, config: dict[str, Any]) -> float:
    """Add-on cost for a configuration (excludes the one-off module purchase cost)."""
    row = module(content, module_key)
    costs = (row or {}).get("costs") or {}
    if module_key == "lb01_virtualization":
        total = 0.0
        if config.get("os") == "windows":
            total += float(costs.get("os_windows") or 0.0)
        elif config.get("os") == "rhel":
            total += float(costs.get("os_rhel") or 0.0)
        if config.get("ha"):
            total += float(costs.get("ha") or 0.0)
        return total
    if module_key == "lb02_edge_box":
        total = max(0, int(config.get("sensors") or 1) - 1) * float(costs.get("extra_sensor") or 0.0)
        if config.get("processing") == "cloud":
            total += float(costs.get("cloud_processing") or 0.0)
        return total
    if module_key == "lb03_edge_vision":
        total = 0.0
        if config.get("hardware") == "npu":
            total += float(costs.get("npu") or 0.0)
        elif config.get("hardware") == "gpu":
            total += float(costs.get("gpu") or 0.0)
        if config.get("retrained"):
            total += float(costs.get("retrain") or 0.0)
        return total
    return 0.0


def purchase_cost(content: dict[str, Any], module_key: str) -> float:
    row = module(content, module_key) or {}
    return float((row.get("costs") or {}).get("purchase") or 0.0)


def job_cost(content: dict[str, Any], module_key: str, config: dict[str, Any]) -> float:
    row = module(content, module_key) or {}
    if module_key == "lb04_quantum":
        return float((row.get("costs") or {}).get(str(config.get("service") or "")) or 0.0)
    return 0.0


def prerequisite_rows(content: dict[str, Any], module_key: str, team: Any, round_number: int) -> list[dict[str, Any]]:
    row = module(content, module_key) or {}
    requires = row.get("requires") or {}
    entries = getattr(team, "lab", {}) or {}
    rows: list[dict[str, Any]] = []
    option_keys = list(requires.get("options") or [])
    if option_keys:
        names = [((content.get("options") or {}).get(key) or {}).get("name") or key.replace("_", " ").title() for key in option_keys]
        live_names = []
        for option_key in option_keys:
            live = (getattr(team, "golive", {}) or {}).get(option_key)
            if live is not None and live <= round_number:
                live_names.append(f"{((content.get('options') or {}).get(option_key) or {}).get('name') or option_key.replace('_', ' ').title()} (round {live})")
        passed = bool(live_names)
        rows.append({
            "key": "options", "option_keys": option_keys, "label": " or ".join(names) + " live",
            "passed": passed, "actual_text": ", ".join(live_names) if passed else "none live",
            "detail": requires.get("description") or "",
        })
    for required_module in requires.get("deployed") or []:
        entry = entries.get(required_module) or {}
        passed = entry.get("status") == "deployed" and entry.get("deployed_round") is not None and int(entry.get("deployed_round") or 0) < round_number
        required_row = module(content, required_module) or {}
        rows.append({
            "key": f"module:{required_module}", "label": f"{required_row.get('code') or required_module} deployed",
            "passed": passed,
            "actual_text": "deployed" if passed else (entry.get("status") or "not started").replace("_", " "),
            "detail": requires.get("description") or "",
        })
    for objective in requires.get("objectives") or []:
        selected = objective in (getattr(team, "objectives", []) or [])
        rows.append({
            "key": f"objective:{objective}", "label": f"{objective.replace('_', ' ').title()} objective selected",
            "passed": selected, "actual_text": "selected" if selected else "not selected",
            "detail": requires.get("description") or "",
        })
    jobs = int(requires.get("jobs") or 0)
    if jobs:
        entry = entries.get(module_key) or {}
        ran = int(entry.get("jobs_run") or 0)
        rows.append({
            "key": "jobs", "label": f"At least {jobs} cloud quantum job",
            "passed": ran >= jobs, "actual_text": f"{ran} job(s) submitted" if ran else "no cloud job yet",
            "detail": requires.get("description") or "",
        })
    if not rows and requires.get("description"):
        rows.append({"key": "none", "label": "No prerequisite", "passed": True, "actual_text": "ready", "detail": requires.get("description") or ""})
    return rows


def prerequisites_ok(content: dict[str, Any], module_key: str, team: Any, round_number: int, *, include_jobs: bool = True) -> tuple[bool, str]:
    rows = prerequisite_rows(content, module_key, team, round_number)
    if not include_jobs:
        rows = [row for row in rows if row.get("key") != "jobs"]
    failed = [row for row in rows if not row["passed"]]
    if failed:
        req = module(content, module_key) or {}
        detail = ((req.get("requires") or {}).get("description") or "").strip()
        first = failed[0]
        return False, detail or f"{first['label']}: {first['actual_text']}"
    return True, ""


def _grover(qubits: int, steps: int, shots: int) -> dict[str, Any]:
    n_items = 2 ** qubits
    theta = math.asin(1.0 / math.sqrt(n_items))
    optimum = max(1, round(math.pi / 4.0 * math.sqrt(n_items)))
    amplitude = math.sin((2 * steps + 1) * theta)
    probability = amplitude * amplitude
    hits = round(shots * probability)
    return {
        "candidates": n_items,
        "optimal_steps": optimum,
        "answer_probability": probability,
        "answer_hits": hits,
        "shots": shots,
        "overshot": steps > optimum,
    }


def replay_result(content: dict[str, Any], module_key: str, config: dict[str, Any]) -> dict[str, Any]:
    """Deterministic last-quarter replay for a module configuration."""
    if module_key == "lb01_virtualization":
        hosts = int(config.get("hosts") or 2)
        workloads = int(config.get("workloads") or 1)
        ha = bool(config.get("ha"))
        capacity_ok = workloads <= hosts * 2
        close = {
            "label": "Month-end close",
            "status": "passed" if capacity_ok else "warning",
            "detail": "Peak CPU, memory and disk fit the chosen sizing." if capacity_ok
            else "Peak queues: workloads exceed host headroom.",
        }
        failure = {
            "label": "Host power-supply failure",
            "status": "passed" if ha else "failed",
            "detail": "Failover cluster restarts VMs on the other host in about 5 minutes." if ha
            else "No failover cluster: VMs stay down for about 6.5 hours.",
        }
        return {
            "name": (module(content, module_key) or {}).get("replay", {}).get("name", ""),
            "detail": (module(content, module_key) or {}).get("replay", {}).get("detail", ""),
            "results": [close, failure],
            "passed": capacity_ok and ha,
            "summary": f"Month-end {'fits' if capacity_ok else 'queues'}; host failure {'recovers in 5 minutes' if ha else 'takes 6.5 hours'}.",
        }
    if module_key == "lb02_edge_box":
        sensors = int(config.get("sensors") or 1)
        processing = str(config.get("processing") or "edge")
        data_mode = str(config.get("data_mode") or "alerts")
        threshold = int(config.get("threshold") or 88)
        heater = sensors >= 1 and threshold <= 92
        bearing = sensors >= 2 and (processing == "edge" or data_mode == "raw")
        coolant = processing == "edge" and threshold <= 90
        false_alarms = 1 if threshold < 82 else 0
        results = [
            {"label": "A · Heater controller fault", "status": "caught" if heater else "failed",
             "detail": f"Temperature rule at {threshold} C: " + ("caught before 95 C." if heater else "too late for the heater fault.")},
            {"label": "B · Drive bearing wear", "status": "caught" if bearing else "failed",
             "detail": "Vibration sensor and local/raw data: " + ("caught." if bearing else "invisible without vibration wired or raw cloud data.")},
            {"label": "C · Coolant pump failure in a storm", "status": "caught" if coolant else "failed",
             "detail": "Edge processing: " + ("caught locally while the link is down." if coolant else "missed while the cloud link is down." if processing == "cloud" else "threshold too high.")},
            {"label": "Normal week false alarms", "status": "none" if not false_alarms else "warning",
             "detail": "No false alarms." if not false_alarms else "Hot normal peaks trigger a false alarm."},
        ]
        caught = sum(1 for item in (heater, bearing, coolant) if item)
        return {"name": (module(content, module_key) or {}).get("replay", {}).get("name", ""),
                "detail": (module(content, module_key) or {}).get("replay", {}).get("detail", ""),
                "results": results, "caught": caught, "false_alarms": false_alarms,
                "passed": caught == 3 and false_alarms == 0,
                "summary": f"Caught {caught} of 3 incidents; {false_alarms} false alarm(s)."}
    if module_key == "lb03_edge_vision":
        row = module(content, module_key) or {}
        model_size = str(config.get("model_size") or "medium")
        hardware = str(config.get("hardware") or "cpu")
        threshold = int(config.get("threshold") or 50) / 100.0
        labeled = int(config.get("labeled_images") or 0)
        retrained = bool(config.get("retrained"))
        speed = float(((row.get("speed_table") or {}).get(model_size) or {}).get(hardware) or 0.0)
        line_rate = float(row.get("line_rate") or 12)
        coverage = max(0.0, min(1.0, speed / line_rate if line_rate else 0.0))
        quality = float((row.get("quality_base") or {}).get(model_size) or 0.0)
        if retrained:
            quality += 0.08 * (1.0 - math.exp(-labeled / 1000.0))
        defects, good = 300, 9700
        catch_rate = max(0.0, min(1.0, (0.55 + 0.42 * quality + (0.5 - threshold) * 0.3) * coverage))
        caught = round(defects * catch_rate)
        missed = defects - caught
        false_rate = max(0.0, min(1.0, (0.16 - 0.12 * quality + threshold * 0.14 - 0.07) * coverage))
        scrapped = round(good * false_rate)
        unchecked = round(10000 * (1.0 - coverage))
        effective = (caught / defects) * coverage
        return {
            "name": row.get("replay", {}).get("name", ""), "detail": row.get("replay", {}).get("detail", ""),
            "speed": speed, "line_rate": line_rate, "coverage": coverage, "quality": quality,
            "caught": caught, "missed": missed, "scrapped": scrapped, "unchecked": unchecked,
            "effective_quality": effective,
            "results": [
                {"label": "Defects caught", "status": "info", "detail": f"{caught} of {defects}"},
                {"label": "Defects missed", "status": "warning" if missed else "passed", "detail": str(missed)},
                {"label": "Good cells scrapped", "status": "info", "detail": str(scrapped)},
                {"label": "Cells unchecked (speed)", "status": "warning" if unchecked > 5000 else "info", "detail": f"{unchecked} of 10,000 at {speed:g} cells/s"},
            ],
            "passed": effective >= 0.75,
            "summary": f"Caught {caught}/{defects} defects, scrapped {scrapped} good cells, {unchecked} unchecked.",
        }
    if module_key == "lb04_quantum":
        row = module(content, module_key) or {}
        service = str(config.get("service") or "braket")
        qubits = int(config.get("qubits") or 6)
        steps = int(config.get("steps") or 8)
        shots = int(config.get("shots") or 100)
        result = _grover(qubits, steps, shots)
        return {
            "name": row.get("replay", {}).get("name", ""), "detail": row.get("replay", {}).get("detail", ""),
            "service": service, **result,
            "results": [
                {"label": "Candidates", "status": "info", "detail": str(result["candidates"])},
                {"label": "Optimal steps", "status": "info", "detail": f"{steps} used vs about {result['optimal_steps']} optimal"},
                {"label": "Answer in shots", "status": "passed" if result["answer_hits"] > 0 else "warning", "detail": f"{result['answer_hits']} of {shots} ({result['answer_probability'] * 100:.1f}%)"},
            ],
            "passed": result["answer_hits"] > 0,
            "summary": f"Answer found {result['answer_hits']} of {shots} shots ({result['answer_probability'] * 100:.1f}% chance).",
        }
    raise LabError(f"lab module '{module_key}' is not in this case's IT Lab catalogue")


def _choice_label(content: dict[str, Any], module_key: str, field_name: str, value: Any) -> str:
    field = ((module(content, module_key) or {}).get("fields") or {}).get(field_name) or {}
    if field.get("type") == "choice":
        for option in field.get("options") or []:
            if str(option.get("key")) == str(value):
                return str(option.get("label") or value)
    if field.get("type") == "bool":
        return "on" if value else "off"
    return str(value)


def config_text(content: dict[str, Any], module_key: str, config: dict[str, Any]) -> str:
    fields = (module(content, module_key) or {}).get("fields") or {}
    parts = []
    for name in fields:
        label = fields[name].get("label") or name
        parts.append(f"{label}: {_choice_label(content, module_key, name, config.get(name))}")
    return " · ".join(parts)


def _status_note(content: dict[str, Any], entry: dict[str, Any], t: int) -> tuple[bool, str]:
    module_key = entry.get("module") or ""
    status = entry.get("status") or "pending"
    if status != "deployed":
        life = next((row for row in lifecycle(content) if row.get("key") == status), {})
        label = life.get("label") or status.replace("_", " ").title()
        description = life.get("description") or "No effect yet."
        return False, f"{label}: {description}"
    deployed_round = entry.get("deployed_round")
    if deployed_round is None:
        return False, "No effect."
    deployed_round = int(deployed_round)
    if t <= deployed_round:
        return False, f"Deployed; effects start from round {deployed_round + 1} close."
    if module_key == "lb04_quantum":
        row = module(content, module_key) or {}
        pilot_rounds = int(row.get("pilot_rounds") or 2)
        if t > deployed_round + pilot_rounds:
            return False, f"Two-round pilot completed after round {deployed_round + pilot_rounds}."
        outcome = pilot_outcome(content, entry, team=None)
        return True, outcome["note"]
    effects, note = active_effects_for(content, module_key, entry.get("config") or {}, t, deployed_round)
    return bool(effects), note


def _seed_roll(entry: dict[str, Any], team: Any = None) -> int:
    seed = f"{getattr(team, 'name', '')}|{entry.get('module')}|{entry.get('deployed_round')}|{sorted((entry.get('config') or {}).items())}"
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def pilot_outcome(content: dict[str, Any], entry: dict[str, Any], team: Any = None) -> dict[str, Any]:
    row = module(content, "lb04_quantum") or {}
    chance = float(row.get("breakthrough_chance") or 0.0)
    roll = _seed_roll(entry, team)
    hit = roll < round(chance * 100)
    effects = dict(((row.get("effects") or {}).get("breakthrough") or {}))
    return {
        "roll": roll,
        "chance": chance,
        "breakthrough": hit,
        "effects": effects if hit else {},
        "note": "Quantum pilot breakthrough: cathode screening accelerated." if hit
        else "Quantum pilot ran for two rounds; no breakthrough this time (the payoff is never guaranteed).",
    }


def active_effects_for(content: dict[str, Any], module_key: str, config: dict[str, Any], t: int, deployed_round: int) -> tuple[dict[str, float], str]:
    """Deployed modifier effects for one module at round t."""
    row = module(content, module_key) or {}
    effects = row.get("effects") or {}
    if module_key == "lb01_virtualization":
        workloads = int(config.get("workloads") or 1)
        ha = bool(config.get("ha"))
        os_name = str(config.get("os") or "ubuntu")
        multiplier = float((effects.get("k3_os_multiplier") or {}).get(os_name) or 1.0)
        k3_delta = -float(effects.get("k3_saving_base") or 0.0) * workloads * multiplier
        uptime = float(effects.get("uptime_base") or 0.0) + (float(effects.get("uptime_ha") or 0.0) if ha else 0.0)
        if workloads >= 3:
            uptime += float(effects.get("uptime_workload_3") or 0.0)
        close_delta = -float(effects.get("close_days_per_workload") or 0.0) * workloads - (float(effects.get("close_days_ha") or 0.0) if ha else 0.0)
        return (
            {"K3_cost_kwh": k3_delta, "K18_uptime": uptime, "K16_close_days": close_delta},
            f"Old servers consolidated: energy/support cost down, uptime {'with failover' if ha else 'without failover'}, close faster by {workloads} workload(s).",
        )
    if module_key == "lb02_edge_box":
        replay = replay_result(content, module_key, config)
        caught = int(replay.get("caught") or 0)
        false_alarms = int(replay.get("false_alarms") or 0)
        if caught <= 0:
            return {}, "No Line 2 incidents caught by this rule set; no engine effect."
        share = caught / 3.0
        penalty = float(effects.get("false_alarm_penalty") or 0.0) * false_alarms
        return (
            {
                "K18_uptime": max(0.0, float(effects.get("uptime_success") or 0.0) * share - penalty),
                "K11_yield": float(effects.get("yield_success") or 0.0) * share,
                "K10_warranty": -float(effects.get("warranty_success") or 0.0) * share,
            },
            f"Line 2 edge rules catch {caught} of 3 last-quarter failure patterns; uptime and yield improve, warranty exposure falls.",
        )
    if module_key == "lb03_edge_vision":
        replay = replay_result(content, module_key, config)
        effective = float(replay.get("effective_quality") or 0.0)
        scrapped = int(replay.get("scrapped") or 0)
        return (
            {
                "K11_yield": float(effects.get("yield_quality") or 0.0) * effective,
                "K10_warranty": -float(effects.get("warranty_quality") or 0.0) * effective,
                "K3_cost_kwh": float(effects.get("scrap_cost") or 0.0) * scrapped,
            },
            f"Edge vision catches {replay.get('caught')} of 300 defects; yield and warranty improve, scrap adds a small cost.",
        )
    return {}, "Lab module active."


def _module_effect_kpis(content: dict[str, Any], entry: dict[str, Any], t: int, team: Any = None) -> tuple[dict[str, float], str, bool]:
    module_key = entry.get("module") or ""
    status = entry.get("status") or "pending"
    if status != "deployed" or entry.get("deployed_round") is None:
        life = next((row for row in lifecycle(content) if row.get("key") == status), {})
        label = life.get("label") or status.replace("_", " ").title()
        description = life.get("description") or "No effect yet."
        return {}, f"{label}: {description}", False
    deployed_round = int(entry["deployed_round"])
    if t <= deployed_round:
        return {}, f"Deployed; effects start from round {deployed_round + 1} close.", False
    if module_key == "lb04_quantum":
        row = module(content, module_key) or {}
        if t > deployed_round + int(row.get("pilot_rounds") or 2):
            return {}, f"Two-round pilot completed after round {deployed_round + int(row.get('pilot_rounds') or 2)}.", False
        outcome = pilot_outcome(content, entry, team=team)
        return outcome["effects"], outcome["note"], bool(outcome["breakthrough"])
    effects, note = active_effects_for(content, module_key, entry.get("config") or {}, t, deployed_round)
    return effects, note, bool(effects)


def apply_actions(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    decisions: list[dict[str, Any]],
    spend: Callable[[Any, str, float], None],
) -> None:
    """Apply typed lab actions in sheet order (buy -> configure -> test -> deploy)."""
    actions = [d["lab"] for d in decisions if isinstance(d, dict) and "lab" in d]
    if not actions:
        return
    raw = block(content)
    if raw is None:
        raise LabError("this case does not include the IT Lab")
    if not isinstance(getattr(team, "lab", None), dict):
        team.lab = {}
    for action in actions:
        module_key = str(action.get("module") or "")
        row = module(content, module_key)
        if row is None:
            raise LabError(f"lab module '{module_key}' is not in this case's IT Lab catalogue")
        act = str(action.get("action") or "")
        if act not in ACTIONS:
            raise LabError(f"action must be one of {', '.join(ACTIONS)}")
        code = row.get("code") or module_key
        entry = team.lab.get(module_key)
        if act == "buy":
            if entry is not None:
                raise LabError(f"{code} is already in the IT Lab")
            ok, reason = prerequisites_ok(content, module_key, team, round_number, include_jobs=False)
            if not ok:
                raise LabError(f"{code} is blocked: {reason}")
            config = default_config(content, module_key)
            cost = purchase_cost(content, module_key) + config_cost(content, module_key, config)
            spend(team, f"lab {code}", cost)
            team.lab[module_key] = {
                "module": module_key, "status": "pending", "config": config,
                "config_cost_paid": config_cost(content, module_key, config),
                "purchase_paid": purchase_cost(content, module_key),
                "purchased_round": round_number, "tested_round": None, "tested_config": None,
                "deployed_round": None, "jobs_run": 0, "last_replay": None, "last_job": None,
            }
            continue
        if entry is None:
            raise LabError(f"buy {code} before using '{act}'")
        if act == "configure":
            config = normalize_config(content, module_key, action.get("config"))
            new_cost = config_cost(content, module_key, config)
            paid = float(entry.get("config_cost_paid") or 0.0)
            if new_cost > paid + 1e-9:
                spend(team, f"lab {code}", new_cost - paid)
                entry["config_cost_paid"] = new_cost
            changed = config != (entry.get("config") or {})
            entry["config"] = config
            if changed:
                entry["tested_config"] = None
                entry["tested_round"] = None
                entry["deployed_round"] = None
                entry["last_replay"] = None
                entry["status"] = "in_lab"
            elif entry.get("status") == "pending":
                entry["status"] = "in_lab"
            continue
        if act == "test":
            if entry.get("status") not in {"in_lab", "tested"}:
                if entry.get("status") == "pending":
                    raise LabError(f"save a configuration for {code} before testing")
                raise LabError(f"{code} is already deployed; change its configuration to test again")
            ok, reason = prerequisites_ok(content, module_key, team, round_number, include_jobs=False)
            if not ok:
                raise LabError(f"{code} cannot be tested: {reason}")
            config = copy.deepcopy(entry.get("config") or {})
            if module_key == "lb04_quantum":
                cost = job_cost(content, module_key, config)
                if cost:
                    spend(team, f"lab {code} cloud job", cost)
                entry["jobs_run"] = int(entry.get("jobs_run") or 0) + 1
                replay = replay_result(content, module_key, config)
                replay["service_cost"] = cost
                replay["job_number"] = entry["jobs_run"]
                entry["last_job"] = copy.deepcopy(replay)
            else:
                replay = replay_result(content, module_key, config)
            entry["last_replay"] = replay
            entry["tested_config"] = copy.deepcopy(config)
            entry["tested_round"] = round_number
            entry["status"] = "tested"
            continue
        if act == "deploy":
            if entry.get("status") != "tested":
                raise LabError(f"run a last-quarter test for {code} before deploying")
            if entry.get("tested_config") != (entry.get("config") or {}):
                raise LabError(f"the configuration changed after testing; test {code} again")
            ok, reason = prerequisites_ok(content, module_key, team, round_number)
            if not ok:
                raise LabError(f"{code} cannot be deployed: {reason}")
            entry["status"] = "deployed"
            entry["deployed_round"] = round_number
            continue


def rows_for_round(content: dict[str, Any], team: Any, round_number: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for module_key, entry in (getattr(team, "lab", None) or {}).items():
        row = module(content, module_key) or {}
        status = entry.get("status") or "pending"
        effects, note, applied = _module_effect_kpis(content, entry, round_number, team)
        config = entry.get("config") or {}
        replay = copy.deepcopy(entry.get("last_replay") or {})
        if module_key == "lb04_quantum" and status == "deployed":
            deployed_round = entry.get("deployed_round")
            if deployed_round is not None and round_number > int(deployed_round) and round_number <= int(deployed_round) + int(row.get("pilot_rounds") or 2):
                outcome = pilot_outcome(content, entry, team=team)
                replay = {
                    "name": "Two-round quantum pilot",
                    "summary": outcome["note"],
                    "breakthrough": outcome["breakthrough"],
                    "results": [{"label": "Pilot outcome", "status": "passed" if outcome["breakthrough"] else "info", "detail": outcome["note"]}],
                }
        rows.append({
            "module": module_key, "code": row.get("code") or "", "name": row.get("name") or "",
            "unit": row.get("unit") or "",
            "status": status, "status_label": {"pending": "Pending", "in_lab": "In lab", "tested": "Tested", "deployed": "Deployed"}.get(status, status.title()),
            "config": copy.deepcopy(config), "config_text": config_text(content, module_key, config),
            "purchased_round": entry.get("purchased_round"), "tested_round": entry.get("tested_round"),
            "deployed_round": entry.get("deployed_round"), "jobs_run": int(entry.get("jobs_run") or 0),
            "replay": replay, "applied": applied, "effect_note": note,
            "kpi_effects": effects,
        })
    rows.sort(key=lambda row: row["code"])
    return rows


def apply_record_effects(content: dict[str, Any], team: Any, round_number: int, record: dict[str, Any], why: dict[str, Any]) -> tuple[dict[str, float], list[dict[str, Any]]]:
    rows = rows_for_round(content, team, round_number)
    if not rows:
        return {}, []
    applied: dict[str, float] = {}
    rules = content["kpis"]["rules"]
    for row in rows:
        for kpi, delta in (row.get("kpi_effects") or {}).items():
            if kpi not in record or kpi not in rules or not delta:
                continue
            rule = rules[kpi]
            base, best = float(rule["base"]), float(rule["best"])
            value = float(record[kpi]) + float(delta)
            if max(abs(base), abs(best)) <= 1.0:
                value = max(0.0, min(1.0, value))
            else:
                value = max(0.0, value)
            record[kpi] = value
            applied[kpi] = applied.get(kpi, 0.0) + float(delta)
            if isinstance(why, dict) and isinstance(why.get(kpi), dict):
                why[kpi]["value"] = value
                why[kpi]["lab_delta"] = why[kpi].get("lab_delta", 0.0) + float(delta)
    return applied, rows


def apply_late_effects(content: dict[str, Any], team: Any, round_number: int, record: dict[str, Any], why: dict[str, Any]) -> dict[str, float]:
    """Apply lab effects on KPIs computed after the KPI-rule step (K3 cost per kWh)."""
    applied: dict[str, float] = {}
    for row in rows_for_round(content, team, round_number):
        delta = float((row.get("kpi_effects") or {}).get("K3_cost_kwh") or 0.0)
        if not delta or "K3_cost_kwh" not in record:
            continue
        record["K3_cost_kwh"] = max(0.0, float(record["K3_cost_kwh"]) + delta)
        applied["K3_cost_kwh"] = applied.get("K3_cost_kwh", 0.0) + delta
        if isinstance(why, dict) and isinstance(why.get("K3_cost_kwh"), dict):
            why["K3_cost_kwh"]["value"] = record["K3_cost_kwh"]
            why["K3_cost_kwh"]["lab_delta"] = why["K3_cost_kwh"].get("lab_delta", 0.0) + delta
    return applied


def validate_block(content: dict[str, Any]) -> None:
    raw = block(content)
    if raw is None:
        return
    if not isinstance(raw, dict):
        raise ValueError("lab must be an object")
    for field in ("intro", "note"):
        if not str(raw.get(field) or "").strip():
            raise ValueError(f"lab.{field} is required")
    life = raw.get("lifecycle")
    if not isinstance(life, list) or [row.get("key") for row in life if isinstance(row, dict)] != list(LIFECYCLE):
        raise ValueError("lab.lifecycle must list pending, in_lab, tested and deployed")
    rows = raw.get("modules")
    if not isinstance(rows, dict) or not rows:
        raise ValueError("lab.modules must not be empty")
    codes: set[str] = set()
    kpi_rules = set(((content.get("kpis") or {}).get("rules") or {}).keys())
    option_keys = set((content.get("options") or {}).keys())
    for key, row in rows.items():
        code = row.get("code")
        if not isinstance(code, str) or code not in MODULE_CODES or code in codes:
            raise ValueError(f"lab module {key} needs a unique LB-01..LB-04 code")
        codes.add(code)
        for field in ("name", "unit", "tagline"):
            if not str(row.get(field) or "").strip():
                raise ValueError(f"lab module {key} needs {field}")
        if row.get("unit") not in (content.get("units") or {}):
            raise ValueError(f"lab module {key} names an unknown unit")
        requires = row.get("requires")
        if not isinstance(requires, dict):
            raise ValueError(f"lab module {key} needs requires")
        for option_key in requires.get("options") or []:
            if option_key not in option_keys:
                raise ValueError(f"lab module {key} requires unknown option {option_key}")
        for required in requires.get("deployed") or []:
            if required not in rows:
                raise ValueError(f"lab module {key} requires unknown lab module {required}")
        if not isinstance(requires.get("description"), str) or not requires["description"].strip():
            raise ValueError(f"lab module {key} requires a description")
        costs = row.get("costs")
        if not isinstance(costs, dict) or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 0.5 for v in costs.values()):
            raise ValueError(f"lab module {key} costs must be bounded non-negative numbers")
        if costs.get("purchase") is None:
            raise ValueError(f"lab module {key} needs a purchase cost")
        fields = row.get("fields")
        if not isinstance(fields, dict) or not fields:
            raise ValueError(f"lab module {key} needs configuration fields")
        for fname, spec in fields.items():
            ftype = spec.get("type")
            if ftype not in {"choice", "int", "bool"} or not str(spec.get("label") or "").strip():
                raise ValueError(f"lab module {key} field {fname} needs a type and label")
            if ftype == "choice":
                options = spec.get("options")
                if not isinstance(options, list) or len(options) < 2 or any(not str(o.get("key") or "").strip() or not str(o.get("label") or "").strip() for o in options):
                    raise ValueError(f"lab module {key} field {fname} needs at least two choice options")
                if spec.get("default") not in {o["key"] for o in options}:
                    raise ValueError(f"lab module {key} field {fname} default must be an option")
            if ftype == "int":
                lo, hi, default = spec.get("min"), spec.get("max"), spec.get("default")
                if not isinstance(lo, int) or not isinstance(hi, int) or lo > hi or not isinstance(default, int) or not lo <= default <= hi:
                    raise ValueError(f"lab module {key} field {fname} needs min <= default <= max")
            if ftype == "bool" and not isinstance(spec.get("default"), bool):
                raise ValueError(f"lab module {key} field {fname} needs a boolean default")
        replay = row.get("replay")
        if not isinstance(replay, dict) or not str(replay.get("name") or "").strip() or not str(replay.get("detail") or "").strip():
            raise ValueError(f"lab module {key} needs replay name and detail")
        effects = row.get("effects")
        if not isinstance(effects, dict) or not effects:
            raise ValueError(f"lab module {key} needs effects")
        if key == "lb03_edge_vision":
            for model in (row.get("quality_base") or {}):
                if model not in (row.get("speed_table") or {}):
                    raise ValueError(f"lab module {key} speed_table is missing {model}")
        if key == "lb04_quantum":
            for kpi in ((effects.get("breakthrough") or {}).keys()):
                if kpi not in kpi_rules:
                    raise ValueError(f"lab module {key} has an invalid KPI effect for {kpi}")
            chance = row.get("breakthrough_chance")
            if isinstance(chance, bool) or not isinstance(chance, (int, float)) or not 0 <= chance <= 1:
                raise ValueError(f"lab module {key} breakthrough_chance must be between 0 and 1")
    if set(codes) != set(MODULE_CODES):
        raise ValueError("lab.modules must contain LB-01, LB-02, LB-03 and LB-04")


def build_view(content: dict[str, Any], team: Any, round_number: int, unit_labels: dict[str, str] | None = None) -> dict[str, Any] | None:
    raw = block(content)
    if raw is None:
        return None
    labels = unit_labels or {}
    entries = getattr(team, "lab", None) or {}
    modules_view: list[dict[str, Any]] = []
    for key, row in modules(content).items():
        entry = entries.get(key)
        status = (entry or {}).get("status") or "not_started"
        config = copy.deepcopy((entry or {}).get("config") or default_config(content, key))
        prereq = prerequisite_rows(content, key, team, round_number)
        prereq_ok = all(item["passed"] for item in prereq if item.get("key") != "jobs")
        deploy_prereq_ok = all(item["passed"] for item in prereq)
        fields = []
        for fname, spec in (row.get("fields") or {}).items():
            fields.append({
                "key": fname, "type": spec.get("type"), "label": spec.get("label"),
                "minimum": spec.get("min"), "maximum": spec.get("max"),
                "options": [{"key": o["key"], "label": o["label"]} for o in (spec.get("options") or [])],
                "value": config.get(fname),
            })
        replay = copy.deepcopy((entry or {}).get("last_replay") or {})
        effects, note, applied = _module_effect_kpis(content, entry, round_number, team) if entry else ({}, "", False)
        can_buy = entry is None and prereq_ok
        can_configure = entry is not None and status in {"pending", "in_lab", "tested", "deployed"}
        can_test = entry is not None and status in {"in_lab", "tested"} and prereq_ok
        deploy_ready = (
            entry is not None and status == "tested" and deploy_prereq_ok
            and (entry or {}).get("tested_config") == (entry or {}).get("config")
        )
        reasons: list[str] = []
        if entry is None and not prereq_ok:
            reasons.append((row.get("requires") or {}).get("description") or "Prerequisites are not met.")
        if entry is not None and status == "pending":
            reasons.append("Save a configuration to move it into the lab.")
        if entry is not None and status == "in_lab":
            reasons.append("Run the last-quarter replay test before deploying.")
        if entry is not None and status == "tested" and not deploy_ready:
            reasons.append("Configuration changed after the test; test again before deploying.")
        if entry is not None and status == "deployed":
            reasons.append("Deployed; configuration changes clear Tested and Deployed.")
        if not prereq_ok:
            reasons.append((row.get("requires") or {}).get("description") or "Prerequisites are not met.")
        if key == "lb04_quantum" and entry is not None and int((entry or {}).get("jobs_run") or 0) < 1:
            reasons.append("Submit at least one cloud quantum job before deploying.")
        cost_estimate = purchase_cost(content, key) + config_cost(content, key, config)
        modules_view.append({
            "key": key, "code": row.get("code"), "name": row.get("name"),
            "unit": row.get("unit"), "unit_label": labels.get(row.get("unit")) or row.get("unit", "").replace("_", " ").title(),
            "tagline": row.get("tagline"), "status": status,
            "status_label": {"not_started": "Not started", "pending": "Pending", "in_lab": "In lab", "tested": "Tested", "deployed": "Deployed"}.get(status, status.title()),
            "purchased": entry is not None, "config": config, "config_text": config_text(content, key, config) if entry else "",
            "config_fields": fields, "purchase_cost": purchase_cost(content, key),
            "purchase_cost_text": f"${purchase_cost(content, key):.3f}M", "cost_estimate": cost_estimate,
            "cost_estimate_text": f"${cost_estimate:.3f}M",
            "cost_note": row.get("cost_note") or "Module setup plus configured add-ons; cloud quantum jobs are charged per job.",
            "prerequisites": prereq, "prerequisites_ok": prereq_ok,
            "can_buy": can_buy, "can_configure": can_configure, "can_test": can_test, "can_deploy": bool(deploy_ready),
            "reasons": reasons, "replay_definition": row.get("replay") or {}, "replay": replay,
            "tested_round": (entry or {}).get("tested_round"), "deployed_round": (entry or {}).get("deployed_round"),
            "jobs_run": int((entry or {}).get("jobs_run") or 0),
            "applied": applied, "effect_note": note, "active_kpi_effects": effects,
            "pilot_rounds": int(row.get("pilot_rounds") or 0),
            "breakthrough_chance": row.get("breakthrough_chance"),
        })
    summary = {
        "total": len(modules_view),
        "owned": sum(1 for row in modules_view if row["purchased"]),
        "pending": sum(1 for row in modules_view if row["status"] == "pending"),
        "in_lab": sum(1 for row in modules_view if row["status"] == "in_lab"),
        "tested": sum(1 for row in modules_view if row["status"] == "tested"),
        "deployed": sum(1 for row in modules_view if row["status"] == "deployed"),
    }
    return {
        "intro": raw.get("intro") or "", "note": raw.get("note") or "",
        "lifecycle": [{"key": row.get("key"), "label": row.get("label"), "description": row.get("description")} for row in lifecycle(content)],
        "modules": modules_view, "summary": summary, "round": round_number,
        "summary_line": f"{summary['owned']} started · {summary['deployed']} deployed · {summary['tested']} tested · {summary['in_lab']} in lab · {summary['pending']} pending",
    }


def map_diagnostics(content: dict[str, Any], team: Any, round_number: int) -> dict[str, Any] | None:
    raw = block(content)
    if raw is None:
        return None
    rows = []
    for key, row in modules(content).items():
        entry = (getattr(team, "lab", None) or {}).get(key) or {}
        status = entry.get("status") or "not_started"
        _, note, applied = _module_effect_kpis(content, entry, round_number, team) if entry else ({}, "", False)
        rows.append({
            "module": key, "code": row.get("code"), "name": row.get("name"),
            "status": status, "status_label": {"not_started": "Not started", "pending": "Pending", "in_lab": "In lab", "tested": "Tested", "deployed": "Deployed"}.get(status, status.title()),
            "applied": applied, "note": note,
        })
    return {"modules": rows, "summary_line": " · ".join(f"{row['code']}: {row['status_label']}" for row in rows)}
