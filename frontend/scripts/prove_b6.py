"""Rehearse one 10-round course on the normal screens.

This is the REHEARSAL-01 end-to-end browser rehearsal. An instructor creates a
section from the normal setup flow, binds quellis_transformation 0.7.0, enrolls
three student teams, pauses/resumes the instance, starts it, and controls every
round. Three demo students play the competent, median, and negligent paths
through the normal decision screens. The rehearsal also verifies reopen,
monitoring, debrief, grade derivation, a documented override, CSV export,
clone/reset/archive lifecycle actions, four-width overflow checks and zero
browser or network diagnostics.

Passwords are read from the seed source and not printed. The disposable
database is DATABASE_URL. Evidence is written under REHEARSAL_OUT
(default /tmp/mis-sim-rehearsal).
"""

from __future__ import annotations

import ast
import csv
import importlib.util
import io
import json
import os
import re
import sqlite3
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from sqlalchemy.engine import make_url

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get("REHEARSAL_OUT", "/tmp/mis-sim-rehearsal"))
TEAMS = (
    ("competent", "Team 1"),
    ("median", "Team 2"),
    ("negligent", "Team 3"),
)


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


def database_path() -> Path:
    url = make_url(os.environ["DATABASE_URL"])
    path = Path(url.database or "").resolve()
    if url.get_backend_name() != "sqlite" or not str(path).startswith("/tmp/mis_sim_browser_"):
        raise SystemExit("refusing a database that is not a local browser file")
    return path


def students() -> list[tuple[int, str, str]]:
    connection = sqlite3.connect(database_path())
    rows = list(connection.execute(
        "SELECT id, student_id, name FROM user WHERE role = 'student' ORDER BY id LIMIT 6"
    ))
    connection.close()
    if len(rows) != 6 or any(not row[1] or not row[2] for row in rows):
        raise SystemExit("the disposable database needs six named students")
    return [(int(row[0]), str(row[1]), str(row[2])) for row in rows]


def load_b2():
    spec = importlib.util.spec_from_file_location("prove_b2", ROOT / "frontend" / "scripts" / "prove_b2.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def option_value(select, text: str) -> str:
    option = select.locator("option", has_text=text)
    expect(option).to_have_count(1)
    value = option.get_attribute("value")
    if not value:
        raise SystemExit(f"option {text!r} has no value")
    return value


def choose(select, text: str) -> None:
    select.select_option(value=option_value(select, text))


def choose_code(select, code: str) -> None:
    option = select.locator("option", has_text=re.compile(rf"^{re.escape(code)}\b"))
    expect(option).to_have_count(1)
    value = option.get_attribute("value")
    if not value:
        raise SystemExit(f"section code {code!r} option has no value")
    select.select_option(value=value)


def login_staff(page, password: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_role("button", name="Staff").click()
    page.get_by_label("Email").fill("m2.instructor.a@example.edu")
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url("**/instructor/**")


def login_student(page, student_id: str, password: str, team_name: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_label("Student ID").fill(student_id)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    choice = page.get_by_role("button", name="Rehearsal", exact=True)
    choice.wait_for(state="visible")
    choice.click()
    page.wait_for_function("() => location.pathname !== '/login'")
    expect(page.get_by_text(f"{team_name} · Cost Leadership")).to_be_visible()


def assign_team(page, student_name: str, team_name: str) -> None:
    team = page.locator(f"select[aria-label='Team for {student_name}']")
    choose(team, f"{team_name} (")
    expect(page.get_by_text("Roster assignment saved.")).to_be_visible()


def close_round(page, round_number: int) -> None:
    expect(page.get_by_text(f"{round_number} of 10", exact=True)).to_be_visible()
    page.get_by_role("button", name="Lock all").click()
    expect(page.get_by_text("All teams locked.")).to_be_visible()
    for team_name in ("Team 1", "Team 2", "Team 3"):
        expect(page.get_by_role("row", name=team_name)).to_contain_text("locked")
    page.get_by_role("button", name="Advance round").click()
    expect(page.get_by_text("Round advanced.")).to_be_visible()
    if round_number < 10:
        expect(page.get_by_text(f"{round_number + 1} of 10", exact=True)).to_be_visible()
        expect(page.get_by_text(f"{round_number} of 10", exact=True)).to_have_count(0)
        return
    expect(page.get_by_text("10 of 10", exact=True)).to_be_visible()
    expect(page.locator(".setup-facts").get_by_text("completed", exact=True)).to_be_visible()


def watch(page, label: str, diag: dict) -> None:
    def on_console(message):
        if message.type != "error":
            return
        # Chromium logs a resource error for a 409 response without a URL. Keep
        # these messages separately and reconcile them at the end: only 409
        # messages up to the number of observed expected /auth/login 409
        # responses are tolerated. Any extra 409 console error is fatal.
        if "status of 409 (Conflict)" in message.text:
            diag["console_409"].append(f"{label}: {message.text}")
            return
        diag["console_errors"].append(f"{label}: {message.text}")

    def on_response(response):
        if response.status < 400:
            return
        if response.status == 409 and response.url.endswith("/api/auth/login"):
            diag["expected_auth_409"] += 1
            return
        diag["http_errors"].append(f"{label}: {response.status} {response.url}")

    page.on("pageerror", lambda err: diag["page_errors"].append(f"{label}: {err}"))
    page.on("console", on_console)
    page.on("response", on_response)


def overflow(page) -> int:
    return int(page.evaluate("() => document.documentElement.scrollWidth - innerWidth"))


def record_width(page, responsive: list[dict], label: str, width: int, route: str = "") -> None:
    value = overflow(page)
    responsive.append({"label": label, "route": route, "width": width, "overflow": value})
    if value > 1:
        raise SystemExit(f"{label} {route or ''} overflows horizontally at {width}px: {value}")


def check_stored(expected: dict[str, float], section_r_status: str = "completed") -> None:
    connection = sqlite3.connect(database_path())
    sections = {
        code: (total, current, status)
        for code, total, current, status in connection.execute(
            """
            SELECT section.section_code, simulation_instance.total_rounds,
                   simulation_instance.current_round, simulation_instance.status
            FROM section
            JOIN simulation_instance ON simulation_instance.section_id = section.id
            """
        )
    }
    runs = list(connection.execute(
        """
        SELECT team.name, simulation_run_v1.current_round,
               simulation_run_v1.advanced_round, simulation_run_v1.status
        FROM simulation_run_v1
        JOIN team ON team.id = simulation_run_v1.team_id
        JOIN simulation_instance ON simulation_instance.instance_id = simulation_run_v1.instance_id
        JOIN section ON section.id = simulation_instance.section_id
        WHERE section.section_code = 'R'
        ORDER BY team.name
        """
    ))
    connection.close()
    if sections.get("A") != (6, 1, "active") or sections.get("B") != (6, 1, "active"):
        raise SystemExit(f"a 6-round section moved: A={sections.get('A')} B={sections.get('B')}")
    if sections.get("R") != (10, 10, section_r_status):
        raise SystemExit(f"section R did not finish at round 10 ({section_r_status}): {sections.get('R')}")
    wanted = [(name, 10, 10, "completed") for _script, name in TEAMS]
    if runs != wanted:
        raise SystemExit(f"section R runs are not three completed round-10 sheets: {runs}")
    if set(expected) != {name for _script, name in TEAMS}:
        raise SystemExit(f"recorded teams were {sorted(expected)}")


def main() -> None:
    roster = students()
    b2 = load_b2()
    content, run_scripts, script_decisions = b2.load_game()
    played = run_scripts(content, [script for script, _name in TEAMS])
    expected_percent = {}
    expected_grade = {}
    expected_firm = {}
    for team, (script, name) in zip(played.teams, TEAMS):
        firm = float(team.kpi_hist[-1]["firm_score"])
        expected_percent[name] = f"{firm * 100:.1f}%"
        expected_firm[name] = round(firm, 6)
        expected_grade[name] = f"{expected_firm[name]:.4f}"
    players = []
    for index, (script, team_name) in enumerate(TEAMS):
        user_id, student_id, student_name = roster[index * 2]
        partner = roster[index * 2 + 1]
        players.append({
            "script": script,
            "team": team_name,
            "student_id": student_id,
            "members": ((user_id, student_name), (partner[0], partner[2])),
        })
    expect.set_options(timeout=30_000)
    student_password = _password("student")
    OUT.mkdir(parents=True, exist_ok=True)
    diag = {
        "page_errors": [], "console_errors": [], "console_409": [],
        "http_errors": [], "expected_auth_409": 0, "unmatched_console_409": 0,
    }
    checks: list[str] = []
    responsive: list[dict] = []
    debrief_text: dict[str, str] = {}
    pages = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        instructor = browser.new_page(viewport={"width": 1440, "height": 900})
        watch(instructor, "instructor", diag)
        try:
            login_staff(instructor, _password("instructor"))
            instructor.get_by_role("link", name="Round control").click()
            expect(instructor.get_by_text("1 of 6", exact=True)).to_be_visible()

            instructor.get_by_role("link", name="Instructor setup").click()
            expect(instructor.get_by_role("heading", name="Section", exact=True)).to_be_visible()
            instructor.get_by_label("Section code").fill("R")
            instructor.get_by_label("Section name").fill("Rehearsal")
            instructor.get_by_role("button", name="Create section").click()
            section = instructor.locator("label").filter(has_text="Selected section").locator("select")
            expect(section.locator("option", has_text="Rehearsal")).to_have_count(1)
            choose(section, "Rehearsal")
            pack = instructor.locator("select[aria-label='Registered pack']")
            expect(pack).to_be_visible()
            pack.select_option(value="quellis_transformation@0.7.0")
            instructor.get_by_role("button", name="Bind pack").click()
            expect(instructor.get_by_text("Pack bound and pinned to this setup.")).to_be_visible()
            expect(instructor.get_by_text("quellis_transformation 0.7.0")).to_be_visible()

            for number in (1, 2, 3):
                instructor.get_by_role("button", name="Create team").click()
                expect(instructor.locator(f"select[aria-label='Starting strategy for Team {number}']")).to_be_visible()
            for player in players:
                for user_id, student_name in player["members"]:
                    instructor.get_by_label("Existing student user ID").fill(str(user_id))
                    instructor.get_by_role("button", name="Enroll existing identity").click()
                    expect(instructor.get_by_text("Existing student identity enrolled.")).to_be_visible()
                    assign_team(instructor, student_name, player["team"])
            for number in (1, 2, 3):
                instructor.locator(f"select[aria-label='Starting strategy for Team {number}']").select_option(label="Cost Leadership")
            instructor.get_by_role("button", name="Start simulation").click()
            dialog = instructor.get_by_role("dialog", name="Start this simulation?")
            expect(dialog).to_contain_text("10 rounds")
            if "6 rounds" in dialog.inner_text():
                raise SystemExit("the start dialog showed 6 rounds")
            for _script, team_name in TEAMS:
                expect(dialog).to_contain_text(team_name)
            dialog.get_by_role("button", name="Confirm start").click()
            expect(instructor.get_by_text("Simulation started. Round 1 is open.")).to_be_visible()
            instructor.get_by_role("button", name="Open round controls").click()
            expect(instructor.get_by_text("1 of 10", exact=True)).to_be_visible()
            expect(instructor.get_by_text("quellis_transformation 0.7.0")).to_be_visible()

            instructor.get_by_role("button", name="Pause instance", exact=True).click()
            expect(instructor.get_by_text("Instance paused.", exact=True)).to_be_visible()
            expect(instructor.locator(".setup-facts").get_by_text("paused", exact=True).first).to_be_visible()
            instructor.get_by_role("button", name="Resume instance", exact=True).click()
            expect(instructor.get_by_text("Instance resumed.", exact=True)).to_be_visible()
            expect(instructor.locator(".setup-facts").get_by_text("active", exact=True).first).to_be_visible()
            checks.append("instructor pause/resume")
            for width in (1024, 720):
                instructor.set_viewport_size({"width": width, "height": 1000})
                instructor.wait_for_timeout(300)
                record_width(instructor, responsive, "instructor round control", width, "/instructor/round-control")
            instructor.set_viewport_size({"width": 1440, "height": 900})
            instructor.wait_for_timeout(200)

            for player in players:
                context = browser.new_context(viewport={"width": 1440, "height": 900})
                page = context.new_page()
                page.set_default_timeout(30_000)
                watch(page, player["team"], diag)
                login_student(page, player["student_id"], student_password, player["team"])
                pages.append((page, player))

            page0 = pages[0][0]
            for width in (1440, 1280, 1024, 720):
                page0.set_viewport_size({"width": width, "height": 900 if width >= 1024 else 1000})
                page0.goto(BASE + "/")
                expect(page0.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
                page0.wait_for_timeout(400)
                record_width(page0, responsive, "student dashboard", width, "/")
                if width == 720:
                    page0.screenshot(path=str(OUT / "student-dashboard-720.png"))
                page0.goto(BASE + "/applications")
                expect(page0.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
                page0.wait_for_timeout(500)
                record_width(page0, responsive, "student applications", width, "/applications")
                if width == 720:
                    page0.screenshot(path=str(OUT / "student-applications-720.png"))
            page0.set_viewport_size({"width": 1440, "height": 900})
            page0.goto(BASE + "/")

            for round_number in range(1, 11):
                for page, player in pages:
                    decisions = script_decisions(content, player["script"], round_number)
                    print(
                        f"round {round_number} {player['team']}: "
                        f"{sum('buy' in row for row in decisions)} buys, "
                        f"{sum('hire' in row for row in decisions)} hires, "
                        f"{sum(any(key in row for key in b2.DATA_ACTIONS) for row in decisions)} data",
                        flush=True,
                    )
                    b2.play_round(page, content, decisions, round_number)
                    stored = b2.signature(b2.saved_commands(page))
                    wanted = b2.signature(decisions)
                    if stored != wanted:
                        raise SystemExit(f"round {round_number} {player['team']} stored {stored} wanted {wanted}")
                if round_number == 1:
                    instructor.get_by_role("button", name="Lock all", exact=True).click()
                    expect(instructor.get_by_text("All teams locked.", exact=True)).to_be_visible()
                    for _script, team_name in TEAMS:
                        expect(instructor.get_by_role("row", name=team_name)).to_contain_text("locked")
                    instructor.get_by_role("row", name="Team 1").get_by_role("button", name="Reopen", exact=True).click()
                    expect(instructor.get_by_text("reopened.", exact=False)).to_be_visible()
                    expect(instructor.get_by_role("row", name="Team 1")).to_contain_text("draft")
                    expect(instructor.get_by_role("row", name="Team 2")).to_contain_text("locked")
                    checks.append("instructor reopen team after lock-all, then re-lock and advance")
                close_round(instructor, round_number)
                print(f"round {round_number} closed", flush=True)

            recorded = []
            for page, player in pages:
                b2.read_firm_score(page, player["team"], expected_percent[player["team"]])
                page.get_by_role("navigation", name="Simulation screens").get_by_role("link", name="Debrief", exact=True).click()
                expect(page.get_by_text("Market results", exact=True)).to_be_visible()
                region = page.locator('section[aria-label="Round 10 results"]')
                expect(region).to_contain_text(expected_percent[player["team"]])
                debrief_text[player["team"]] = region.inner_text()[:500]
                if player["script"] in {"competent", "negligent"}:
                    page.screenshot(path=str(OUT / f"{player['script']}-debrief.png"), full_page=False)
                recorded.append(f"{player['team']} {player['script']} {expected_percent[player['team']]}")
                page.get_by_role("button", name="Sign out").click()
                page.wait_for_url("**/login")
            checks.append("student debriefs read for all three paths")

            instructor.get_by_role("link", name="Monitoring", exact=True).click()
            expect(instructor.get_by_role("heading", name="Monitoring dashboard", exact=True)).to_be_visible()
            monitoring_section = instructor.locator("label").filter(has_text="Section").locator("select")
            choose_code(monitoring_section, "R")
            expect(instructor.get_by_text("10 of 10", exact=True).first).to_be_visible()
            for _script, team_name in TEAMS:
                expect(instructor.get_by_role("row", name=team_name)).to_be_visible()
            checks.append("instructor monitoring at completed round 10")
            for width in (1024, 720):
                instructor.set_viewport_size({"width": width, "height": 1000})
                instructor.wait_for_timeout(300)
                record_width(instructor, responsive, "instructor monitoring", width, "/instructor/monitoring")
            instructor.set_viewport_size({"width": 1440, "height": 900})
            instructor.wait_for_timeout(200)

            instructor.get_by_role("link", name="Grading", exact=True).click()
            expect(instructor.get_by_role("heading", name="Grade derivation and CSV export")).to_be_visible()
            grading_section = instructor.locator("label").filter(has_text="Section").locator("select")
            choose_code(grading_section, "R")
            expect(instructor.get_by_text("The grade is the firm score from the completed rounds.")).to_be_visible()
            expect(instructor.get_by_text("Weights do not apply. The grade is the stored firm score.")).to_be_visible()
            for _script, team_name in TEAMS:
                expect(instructor.get_by_role("row", name=team_name)).to_contain_text(expected_grade[team_name])
            with instructor.expect_response(
                lambda response: response.request.method == "GET"
                and response.url.endswith("/grades/export")
                and response.status == 200
            ) as exported:
                instructor.get_by_role("button", name="Export CSV").click()
            body = exported.value.text()
            rows = list(csv.DictReader(io.StringIO(body)))
            by_name = {row["team_name"]: row for row in rows}
            if set(by_name) != {name for _script, name in TEAMS}:
                raise SystemExit(f"export teams were {sorted(by_name)}")
            for _script, team_name in TEAMS:
                grade = float(by_name[team_name]["final_grade"])
                if abs(grade - expected_firm[team_name]) > 0.000001:
                    raise SystemExit(f"{team_name} export grade {grade} is not {expected_firm[team_name]}")
            checks.append("grading derived grades and baseline CSV export")

            for width in (1024, 720):
                instructor.set_viewport_size({"width": width, "height": 1000})
                instructor.wait_for_timeout(300)
                record_width(instructor, responsive, "instructor grading", width, "/instructor/grading")
            instructor.set_viewport_size({"width": 1440, "height": 900})
            instructor.wait_for_timeout(200)
            instructor.screenshot(path=str(OUT / "instructor-grading.png"), full_page=False)

            row = instructor.get_by_role("row", name="Team 1")
            row.get_by_role("button", name="Edit", exact=True).click()
            override_form = instructor.locator("form").filter(has_text="Override for Team 1")
            expect(override_form).to_be_visible()
            override_form.get_by_label("Override grade", exact=True).fill("0.5")
            override_form.get_by_label("Reason", exact=True).fill("Rehearsal controlled override")
            override_form.get_by_role("button", name="Save", exact=True).click()
            expect(instructor.get_by_text("Override saved.", exact=True)).to_be_visible()
            row = instructor.get_by_role("row", name="Team 1")
            expect(row).to_contain_text("0.5000")
            expect(row).to_contain_text("Rehearsal controlled override")
            with instructor.expect_response(
                lambda response: response.request.method == "GET"
                and response.url.endswith("/grades/export")
                and response.status == 200
            ) as overridden:
                instructor.get_by_role("button", name="Export CSV").click()
            over_rows = list(csv.DictReader(io.StringIO(overridden.value.text())))
            over_team = next(item for item in over_rows if item["team_name"] == "Team 1")
            if abs(float(over_team["final_grade"]) - 0.5) > 0.000001 or over_team["override_reason"] != "Rehearsal controlled override":
                raise SystemExit(f"override export mismatch: {over_team}")
            checks.append("instructor override saved and exported")

            row.get_by_role("button", name="Edit", exact=True).click()
            clear_form = instructor.locator("form").filter(has_text="Override for Team 1")
            expect(clear_form).to_be_visible()
            clear_form.get_by_label("Override grade", exact=True).fill("")
            clear_form.get_by_label("Reason", exact=True).fill("")
            clear_form.get_by_role("button", name="Save", exact=True).click()
            expect(instructor.get_by_text("Override saved.", exact=True)).to_be_visible()
            expect(instructor.get_by_role("row", name="Team 1")).to_contain_text(expected_grade["Team 1"])
            checks.append("override cleared and derived grade restored")

            instructor.get_by_role("link", name="Instructor setup", exact=True).click()
            expect(instructor.get_by_role("heading", name="Course, section, and roster setup", exact=True)).to_be_visible()
            section_select = instructor.locator("label").filter(has_text="Selected section").locator("select")
            choose_code(section_select, "R")
            expect(instructor.get_by_text("completed / round 10", exact=True).first).to_be_visible()
            expect(instructor.get_by_text("quellis_transformation 0.7.0", exact=True)).to_be_visible()

            course_id = int(instructor.locator("label").filter(has_text="Selected course").locator("select").input_value())
            setup_data = instructor.evaluate(
                """async (courseId) => {
                  const token = sessionStorage.getItem('mis_sim.access_token');
                  const response = await fetch('/api/instructor/courses/' + courseId + '/setup', { headers: { Authorization: 'Bearer ' + token } });
                  if (!response.ok) throw new Error('setup ' + response.status);
                  return await response.json();
                }""",
                course_id,
            )
            rehearsal_section = next(item for item in setup_data["sections"] if item["section_code"] == "R")
            rehearsal_instance = rehearsal_section["instance"]["instance_id"]

            instructor.get_by_role("button", name="Clone section", exact=True).click()
            clone_dialog = instructor.locator(".modal-dialog")
            expect(clone_dialog).to_be_visible()
            clone_dialog.get_by_label("Clone section code").fill("S")
            clone_dialog.get_by_label("Clone section name").fill("Rehearsal clone")
            clone_dialog.get_by_role("button", name="Clone", exact=True).click()
            expect(instructor.get_by_text("Section cloned successfully.")).to_be_visible()
            section_select = instructor.locator("label").filter(has_text="Selected section").locator("select")
            choose_code(section_select, "S")
            expect(instructor.get_by_text("setup / round 0", exact=True).first).to_be_visible()
            expect(instructor.get_by_text("quellis_transformation 0.7.0", exact=True)).to_be_visible()
            checks.append("section clone created a setup copy")

            setup_data = instructor.evaluate(
                """async (courseId) => {
                  const token = sessionStorage.getItem('mis_sim.access_token');
                  const response = await fetch('/api/instructor/courses/' + courseId + '/setup', { headers: { Authorization: 'Bearer ' + token } });
                  if (!response.ok) throw new Error('setup ' + response.status);
                  return await response.json();
                }""",
                course_id,
            )
            clone_section = next(item for item in setup_data["sections"] if item["section_code"] == "S")
            clone_instance = clone_section["instance"]["instance_id"]
            instructor.get_by_role("button", name="Reset instance", exact=True).click()
            reset_dialog = instructor.locator(".modal-dialog")
            expect(reset_dialog).to_be_visible()
            reset_dialog.get_by_label("Confirm instance ID").fill(str(clone_instance))
            reset_dialog.get_by_role("button", name="Reset", exact=True).click()
            expect(instructor.get_by_text("Instance reset. All runtime state cleared.", exact=True)).to_be_visible()
            expect(instructor.get_by_text("setup / round 0", exact=True).first).to_be_visible()
            checks.append("cloned setup instance reset through UI")

            section_select = instructor.locator("label").filter(has_text="Selected section").locator("select")
            choose_code(section_select, "R")
            expect(instructor.get_by_text("completed / round 10", exact=True).first).to_be_visible()
            instructor.get_by_role("button", name="Archive instance", exact=True).click()
            archive_dialog = instructor.locator(".modal-dialog")
            expect(archive_dialog).to_be_visible()
            archive_dialog.get_by_label("Confirm instance ID").fill(str(rehearsal_instance))
            archive_dialog.get_by_role("button", name="Archive", exact=True).click()
            expect(instructor.get_by_text("Instance archived.", exact=True)).to_be_visible()
            section_select = instructor.locator("label").filter(has_text="Selected section").locator("select")
            expect(section_select.locator("option", has_text=re.compile(r"^R\b"))).to_have_count(0)
            instructor.screenshot(path=str(OUT / "instructor-setup-archived.png"), full_page=False)
            checks.append("completed instance archived through UI and removed from active setup sections")
        except Exception:
            try:
                instructor.screenshot(path="/tmp/b6-instructor-fail.png", full_page=True)
            except Exception:
                pass
            for page, player in pages:
                try:
                    page.screenshot(path=f"/tmp/b6-{player['team'].lower().replace(' ', '-')}-fail.png", full_page=True)
                except Exception:
                    pass
            raise
        finally:
            browser.close()
    check_stored({name: float(expected_grade[name]) for _script, name in TEAMS}, section_r_status="archived")
    expected_auth_409 = diag["expected_auth_409"]
    console_409 = diag["console_409"]
    extra_console_409 = console_409[expected_auth_409:]
    diag["unmatched_console_409"] = len(extra_console_409)
    diag["console_errors"].extend(extra_console_409)
    diagnostics = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    evidence = {
        "mode": "REHEARSAL-01 local seeded browser rehearsal",
        "base": BASE,
        "teams": [
            {"team": name, "script": script, "firm_score": expected_firm[name],
             "percent": expected_percent[name], "grade": float(expected_grade[name])}
            for script, name in TEAMS
        ],
        "debrief_excerpts": debrief_text,
        "checks": checks,
        "responsive": responsive,
        "diagnostics": {
            "page_errors": diag["page_errors"], "console_errors": diag["console_errors"],
            "http_errors": diag["http_errors"],
            "expected_auth_409": expected_auth_409,
            "matching_console_409": len(console_409),
            "unmatched_console_409": len(extra_console_409),
            "expected_excluded": [
                "409 /api/auth/login while choosing a section during student sign-in; console 409 messages are tolerated only up to the observed expected login 409 count"
            ],
        },
        "export_teams": sorted(by_name),
    }
    (OUT / "rehearsal-results.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    if diagnostics:
        raise SystemExit("browser diagnostics: " + " | ".join(diagnostics[:8]))
    print("b6 rehearsal proof passed")
    print("; ".join(recorded))
    print("grades " + ", ".join(f"{name} {expected_grade[name]}" for _script, name in TEAMS))
    print("evidence " + str(OUT / "rehearsal-results.json"))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"b6 proof failed: {exc}", file=__import__("sys").stderr)
        raise
