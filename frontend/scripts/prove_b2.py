"""Play the three scripted games on the designed screens and read each firm score.

The competent, middle, and negligent teams share one market. Decisions are
entered on Marketplace, Hiring, and Data hub. The round is closed through the
instructor advance API. Passwords are read from the seed source and not printed.
"""
from __future__ import annotations

import ast
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]
ROSTER = (
    ("M2-311", "competent", "Northstar Cell Works"),
    ("M2-312", "median", "Kestrel Batteries"),
    ("M2-313", "negligent", "Helio Storage"),
)
DATA_ACTIONS = ("audit", "cleanse", "govern")
ACTION_LABEL = {
    "audit": "Run a quality audit",
    "cleanse": "Start cleansing",
    "govern": "Start governance",
}
REMOVE_LABEL = {
    "audit": "Remove audit",
    "cleanse": "Remove cleansing",
    "govern": "Remove governance",
}


def _literal(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _password(kind: str) -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    mod = ast.parse(src)
    if kind == "student":
        for node in ast.walk(mod):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if name == "hash_password" and (value := _literal(node.args[0])):
                return value
    else:
        for node in ast.walk(mod):
            if not isinstance(node, ast.Tuple) or len(node.elts) < 4:
                continue
            if _literal(node.elts[0]) == "m2.instructor.a@example.edu" and (value := _literal(node.elts[3])):
                return value
    raise SystemExit(f"{kind} password literal was not found")


def load_game():
    backend = ROOT / "backend"
    sys.path.insert(0, str(backend))
    from app.transformation.model import load_content, run_scripts, script_decisions

    content = load_content(backend / "packs" / "quellis_transformation")
    if not content:
        raise SystemExit("the transformation pack has no content")
    return content, run_scripts, script_decisions


def post_json(path: str, payload: dict, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        f"{BASE}{path}", data=json.dumps(payload).encode(), headers=headers, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise SystemExit(f"{path} failed: {exc.code} {detail}") from exc


def advance_round(instance_id: int, expected_next: int | None) -> None:
    login = post_json("/api/auth/staff-login", {
        "email": "m2.instructor.a@example.edu",
        "password": _password("instructor"),
    })
    token = login.get("access_token")
    if not token:
        raise SystemExit("staff login did not return a token")
    result = post_json(f"/api/instances/{instance_id}/round-control/advance", {}, token)
    if result.get("next_round") != expected_next or len(result.get("advanced") or []) != 3:
        raise SystemExit(
            f"advance expected next {expected_next}, got {result.get('next_round')} "
            f"for {result.get('advanced')}"
        )


def percent_field(share: float) -> str:
    value = round(float(share) * 1000) / 10
    if value == int(value):
        return str(int(value))
    return str(value)


def signature(decisions: list[dict]) -> list[tuple]:
    rows = []
    for row in decisions:
        if "buy" in row or row.get("op") == "model_buy":
            option = row.get("buy") or row.get("option")
            rows.append((
                "buy", option, row["rollout"], round(float(row["train"]), 4),
                round(float(row["licences"]), 4), row["cutover"],
            ))
        elif "hire" in row or row.get("op") == "model_hire":
            kind = row.get("hire") or row.get("kind")
            units = row.get("n", row.get("units", 1))
            rows.append(("hire", kind, int(units)))
        else:
            if row.get("op") == "model_data":
                rows.append((row["action"], row["entity"]))
            else:
                action = next(key for key in DATA_ACTIONS if key in row)
                rows.append((action, row[action]))
    return sorted(rows)


def saved_commands(page) -> list[dict]:
    return page.evaluate(
        """async () => {
          const token = window.sessionStorage.getItem("mis_sim.access_token");
          const me = await fetch("/api/auth/me", { headers: { Authorization: "Bearer " + token } });
          if (!me.ok) throw new Error("identity " + me.status);
          const who = await me.json();
          const response = await fetch("/api/instances/" + who.instance_id + "/transformation", {
            headers: { Authorization: "Bearer " + token },
          });
          if (!response.ok) throw new Error("view " + response.status);
          const body = await response.json();
          return body.decisions || [];
        }"""
    )


def instance_id_from(page) -> int:
    return int(page.evaluate(
        """async () => {
          const token = window.sessionStorage.getItem("mis_sim.access_token");
          const response = await fetch("/api/auth/me", { headers: { Authorization: "Bearer " + token } });
          if (!response.ok) throw new Error("identity " + response.status);
          const body = await response.json();
          if (!body.instance_id) throw new Error("missing instance");
          return body.instance_id;
        }"""
    ))


def expect_saved(scope) -> None:
    try:
        expect(scope.get_by_text("Saved for this round")).to_be_visible()
    except Exception:
        alert = scope.get_by_role("alert")
        if alert.count():
            raise SystemExit(f"save refused: {alert.first.inner_text()}") from None
        raise


def add_buy(page, content: dict, buy: dict):
    product = content["options"][buy["buy"]]["name"]
    rollout = content["rollout"][buy["rollout"]]["name"]
    cutover = content["cutover"][buy["cutover"]]["name"]
    page.get_by_role("region", name="Products").get_by_role("button", name=product).click()
    dialog = page.get_by_role("dialog", name=product)
    expect(dialog).to_be_visible()
    dialog.get_by_role("button", name=rollout).click()
    dialog.get_by_role("button", name=cutover).click()
    dialog.get_by_label("People trained, percent").fill(percent_field(buy["train"]))
    dialog.get_by_label("Licences, percent").fill(percent_field(buy["licences"]))
    dialog.get_by_role("button", name="Add to this round").click()
    expect(dialog).to_contain_text("Added to this round")
    return dialog


def play_round(page, content: dict, decisions: list[dict], round_number: int) -> None:
    buys = [row for row in decisions if "buy" in row]
    hires = [row for row in decisions if "hire" in row]
    data = [row for row in decisions if any(key in row for key in DATA_ACTIONS)]
    page.goto(f"{BASE}/market")
    expect(page.get_by_role("heading", name="Marketplace", exact=True)).to_be_visible()
    expect(page.get_by_text(f"Round {round_number} of 10")).to_be_visible()
    dialog = None
    for buy in buys:
        if dialog is not None:
            dialog.get_by_role("button", name="Close", exact=True).click()
            expect(dialog).to_be_hidden()
        dialog = add_buy(page, content, buy)
    if hires:
        if dialog is not None:
            dialog.get_by_role("button", name="Close", exact=True).click()
            expect(dialog).to_be_hidden()
        page.get_by_role("tab", name="Hiring", exact=True).click()
        for hire in hires:
            role = content["hires"][hire["hire"]]["name"]
            page.get_by_role("textbox", name=f"People to add this round, {role}").fill(str(int(hire.get("n", 1))))
        page.get_by_role("button", name="Save", exact=True).click()
        expect_saved(page)
    elif dialog is not None:
        dialog.get_by_role("button", name="Save", exact=True).click()
        expect_saved(dialog)
    elif not data:
        expect(page.get_by_text(re.compile(r"^Saved this round\s+0$"))).to_be_visible()
    if data:
        page.goto(f"{BASE}/data")
        expect(page.get_by_role("heading", name="Data hub", exact=True)).to_be_visible()
        for row in data:
            action = next(key for key in DATA_ACTIONS if key in row)
            entity = content["display"]["entities"][row[action]]["name"]
            card = page.get_by_role("region", name="Data quality").locator("div.card").filter(has_text=entity)
            card.get_by_role("button", name=ACTION_LABEL[action]).click()
            expect(card.get_by_role("button", name=REMOVE_LABEL[action])).to_be_visible()
        page.get_by_role("button", name="Save", exact=True).click()
        expect_saved(page)


def login(page, student_id: str, password: str, team_name: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_label("Student ID").fill(student_id)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_function("() => location.pathname !== '/login'")
    expect(page.get_by_text(f"{team_name} · Cost Leadership")).to_be_visible()


def read_firm_score(page, team_name: str, expected: str) -> None:
    page.goto(f"{BASE}/")
    expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
    expect(page.get_by_text(f"{team_name} · Cost Leadership")).to_be_visible()
    result = page.get_by_role("region", name="Round result")
    expect(result).to_be_visible()
    text = result.inner_text()
    if not re.search(rf"Firm score\s+{re.escape(expected)}", text):
        raise SystemExit(f"{team_name} firm score was not {expected}: {text!r}")
    if "_" in text or re.search(r"\bK\d+\b", text):
        raise SystemExit(f"raw keys in {team_name} round result: {text!r}")


def main() -> None:
    content, run_scripts, script_decisions = load_game()
    expect.set_options(timeout=25_000)
    password = _password("student")
    played = run_scripts(content, [script for _student, script, _label in ROSTER])
    expected_scores = {
        script: f"{team.kpi_hist[-1]['firm_score'] * 100:.1f}%"
        for team, (_student, script, _label) in zip(played.teams, ROSTER)
    }
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        pages = []
        try:
            for student_id, script, team_name in ROSTER:
                context = browser.new_context(viewport={"width": 1440, "height": 900})
                page = context.new_page()
                page.set_default_timeout(25000)
                page.on("pageerror", lambda err, team_name=team_name: errors.append(f"{team_name}: {err}"))
                login(page, student_id, password, team_name)
                pages.append((page, script, team_name))
            instance_id = instance_id_from(pages[0][0])
            for round_number in range(1, 11):
                for page, script, team_name in pages:
                    decisions = script_decisions(content, script, round_number)
                    print(
                        f"round {round_number} {team_name}: "
                        f"{sum('buy' in row for row in decisions)} buys, "
                        f"{sum('hire' in row for row in decisions)} hires, "
                        f"{sum(any(key in row for key in DATA_ACTIONS) for row in decisions)} data",
                        flush=True,
                    )
                    play_round(page, content, decisions, round_number)
                    stored = signature(saved_commands(page))
                    wanted = signature(decisions)
                    if stored != wanted:
                        raise SystemExit(f"round {round_number} {team_name} stored {stored} wanted {wanted}")
                advance_round(instance_id, None if round_number == 10 else round_number + 1)
                print(f"round {round_number} closed", flush=True)
            recorded = []
            for page, script, team_name in pages:
                read_firm_score(page, team_name, expected_scores[script])
                recorded.append(f"{team_name} {expected_scores[script]}")
                page.get_by_role("button", name="Sign out").click()
                page.wait_for_url("**/login")
        except Exception:
            for page, _script, team_name in pages:
                try:
                    page.screenshot(path=f"/tmp/b2-{team_name.lower()}-fail.png", full_page=True)
                except Exception:
                    pass
            raise
        finally:
            browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("b2 proof passed")
    print("; ".join(recorded))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"b2 proof failed: {exc}", file=sys.stderr)
        raise
