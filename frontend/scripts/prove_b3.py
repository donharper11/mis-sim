"""Read a 10-round section's grade on the instructor page.

The completed rehearsal is the disposable database named by DATABASE_URL.
The grade is the stored firm score. The old scorecard stays off the page.
A 6-round instance keeps the scorecard grade. Passwords are not printed.
"""

from __future__ import annotations

import ast
import json
import os
import sqlite3
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from sqlalchemy.engine import make_url

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]
EXPECTED = {"Northstar Cell Works": "81.7%", "Kestrel Batteries": "49.6%", "Helio Storage": "24.8%"}


def _literal(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def instructor_password() -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.Tuple) or len(node.elts) < 4:
            continue
        if _literal(node.elts[0]) != "m2.instructor.a@example.edu":
            continue
        value = _literal(node.elts[3])
        if value:
            return value
    raise SystemExit("instructor password literal was not found")


def database_path() -> Path:
    url = make_url(os.environ["DATABASE_URL"])
    path = Path(url.database or "").resolve()
    if url.get_backend_name() != "sqlite" or not str(path).startswith("/tmp/mis_sim_browser_"):
        raise SystemExit("refusing a database that is not a local browser file")
    return path


def load_stored() -> dict:
    connection = sqlite3.connect(database_path())
    ten_round = list(connection.execute(
        "SELECT instance_id FROM simulation_instance WHERE pack_key = 'quellis_transformation'"
    ))
    if len(ten_round) != 1:
        raise SystemExit("the disposable database needs one 10-round instance")
    instance_id = ten_round[0][0]
    section = connection.execute(
        """
        SELECT section.section_code, section.section_name
        FROM simulation_instance
        JOIN section ON section.id = simulation_instance.section_id
        WHERE simulation_instance.instance_id = ?
        """,
        (instance_id,),
    ).fetchone()
    teams = {}
    rows = connection.execute(
        """
        SELECT team.name, round_result.round, round_result.payload
        FROM team
        JOIN round_result ON round_result.team_id = team.id
            AND round_result.instance_id = team.instance_id
        WHERE team.instance_id = ?
        ORDER BY team.name, round_result.round
        """,
        (instance_id,),
    )
    for name, _round, payload in rows:
        body = json.loads(payload)
        record = body["transformation"]["record"]
        entry = teams.setdefault(name, {"firms": [], "old": [], "perspectives": []})
        entry["firms"].append(float(record["firm_score"]))
        entry["old"].append(body["scorecard"])
        entry["perspectives"].append(record["perspectives"])
    six_round = [row[0] for row in connection.execute(
        "SELECT instance_id FROM simulation_instance WHERE pack_key != 'quellis_transformation' ORDER BY instance_id"
    )]
    connection.close()
    if set(teams) != set(EXPECTED):
        raise SystemExit("the 10-round section does not have the three expected rival companies")
    for name, expected in EXPECTED.items():
        shown = f"{teams[name]['firms'][-1] * 100:.1f}%"
        if shown != expected:
            raise SystemExit(f"{name} stored firm score is {shown}, not the rehearsal score {expected}")
    return {
        "instance_id": instance_id,
        "section_label": f"{section[0]} - {section[1]}",
        "teams": teams,
        "six_round": six_round,
    }


def get_json(path: str, token: str) -> dict:
    request = urllib.request.Request(path, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def put_json(path: str, payload: dict, token: str) -> dict:
    request = urllib.request.Request(
        path,
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="PUT",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def main() -> None:
    stored = load_stored()
    expect.set_options(timeout=25_000)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            page.goto(f"{BASE}/login")
            page.get_by_role("button", name="Staff").click()
            page.get_by_label("Email").fill("m2.instructor.a@example.edu")
            page.get_by_label("Password").fill(instructor_password())
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url("**/instructor/**")
            page.goto(f"{BASE}/instructor/grading")
            section = page.locator("label").filter(has_text="Section").locator("select")
            expect(section).to_be_visible()
            section.select_option(label="A - Section A")
            expect(page.get_by_text("configure BSC weights")).to_be_visible()
            section.select_option(label=stored["section_label"])
            expect(page.get_by_text("The grade is the firm score from the completed rounds.")).to_be_visible()
            expect(page.get_by_text("Weights do not apply. The grade is the stored firm score.")).to_be_visible()
            expect(page.get_by_text("configure BSC weights")).to_have_count(0)
            expect(page.get_by_text("Internal process")).to_have_count(0)
            expect(page.get_by_text("Learning/growth")).to_have_count(0)
            expect(page.get_by_role("columnheader", name="Learning and growth")).to_be_visible()
            text = page.locator("body").inner_text()
            for name, entry in stored["teams"].items():
                shown = f"{round(entry['firms'][-1], 6):.4f}"
                row = page.get_by_role("row", name=name)
                expect(row).to_contain_text(shown)
                old = entry["old"][-1]
                for value in old.values():
                    if f"{value:.4f}" in text:
                        raise SystemExit(f"the old scorecard value {value:.4f} is on the grading page")
            token = page.evaluate("() => window.sessionStorage.getItem('mis_sim.access_token')")
        except Exception:
            page.screenshot(path="/tmp/b3-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    grades = get_json(f"{BASE}/api/instructor/instances/{stored['instance_id']}/grades", token)
    if grades["grade_source"] != "firm_score" or grades["config"]["rounds_mode"] != "final":
        raise SystemExit("the 10-round grade is not the final firm score")
    by_name = {team["team_name"]: team for team in grades["teams"]}
    for name, entry in stored["teams"].items():
        team = by_name[name]
        firm = entry["firms"][-1]
        perspectives = entry["perspectives"][-1]
        if team["derived_grade"] != round(firm, 6) or team["final_grade"] != round(firm, 6):
            raise SystemExit(f"{name} grade is not the stored firm score")
        if abs(team["final_realised_value"] - firm) > 1e-12:
            raise SystemExit(f"{name} realised value is not the stored firm score")
        if team["scorecard"]["financial"] != perspectives["financial"]:
            raise SystemExit(f"{name} breakdown is not the firm-score perspectives")
        if team["scorecard"]["internal_process"] != perspectives["internal"]:
            raise SystemExit(f"{name} breakdown still uses the old internal score")
        if team["scorecard"]["learning_growth"] != perspectives["learning"]:
            raise SystemExit(f"{name} breakdown still uses the old learning score")
        if abs(team["scorecard"]["financial"] - entry["old"][-1]["financial"]) < 1e-9:
            raise SystemExit(f"{name} breakdown still shows the old scorecard")
    for instance_id in stored["six_round"]:
        six = get_json(f"{BASE}/api/instructor/instances/{instance_id}/grades", token)
        if six["grade_source"] != "scorecard":
            raise SystemExit(f"instance {instance_id} no longer uses the scorecard grade")
    put_json(
        f"{BASE}/api/instructor/instances/{stored['instance_id']}/grades/config",
        {
            "weight_financial": 1,
            "weight_customer": 0,
            "weight_internal_process": 0,
            "weight_learning_growth": 0,
            "rounds_mode": "final",
        },
        token,
    )
    weighted = get_json(f"{BASE}/api/instructor/instances/{stored['instance_id']}/grades", token)
    for name, entry in stored["teams"].items():
        team = next(item for item in weighted["teams"] if item["team_name"] == name)
        if team["derived_grade"] != round(entry["firms"][-1], 6):
            raise SystemExit(f"weights changed the {name} firm score")
    put_json(
        f"{BASE}/api/instructor/instances/{stored['instance_id']}/grades/config",
        {
            "weight_financial": 0.25,
            "weight_customer": 0.25,
            "weight_internal_process": 0.25,
            "weight_learning_growth": 0.25,
            "rounds_mode": "average",
        },
        token,
    )
    averaged = get_json(f"{BASE}/api/instructor/instances/{stored['instance_id']}/grades", token)
    for name, entry in stored["teams"].items():
        team = next(item for item in averaged["teams"] if item["team_name"] == name)
        expected = round(sum(entry["firms"]) / len(entry["firms"]), 6)
        if team["derived_grade"] != expected:
            raise SystemExit(f"{name} average is not the mean of the stored firm scores")
        if abs(team["final_realised_value"] - entry["firms"][-1]) > 1e-12:
            raise SystemExit(f"{name} realised value changed in average mode")
    lines = [f"{name} {EXPECTED[name]}" for name in ("Northstar Cell Works", "Kestrel Batteries", "Helio Storage")]
    print("b3 proof passed")
    print("; ".join(lines))


if __name__ == "__main__":
    main()
