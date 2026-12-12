"""Rehearse one 10-round course on the normal screens.

An instructor sets the section up, three demo students play the competent,
middle, and negligent decisions, and the instructor locks and advances each
round. The debrief, grade, and CSV export are read from those screens.
Passwords are read from the seed source and not printed. The disposable
database is DATABASE_URL. The 10-round pack is already registered.
"""

from __future__ import annotations

import ast
import csv
import importlib.util
import io
import os
import sqlite3
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from sqlalchemy.engine import make_url

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]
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


def check_stored(expected: dict[str, float]) -> None:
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
    if sections.get("R") != (10, 10, "completed"):
        raise SystemExit(f"section R did not finish at round 10: {sections.get('R')}")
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
    errors: list[str] = []
    pages = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        instructor = browser.new_page(viewport={"width": 1440, "height": 900})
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
            choose(pack, "10-round model")
            instructor.get_by_role("button", name="Bind pack").click()
            expect(instructor.get_by_text("Pack bound and pinned to this setup.")).to_be_visible()
            expect(instructor.get_by_text("quellis_transformation 0.3.1")).to_be_visible()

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
            expect(instructor.get_by_text("quellis_transformation 0.3.1")).to_be_visible()

            for player in players:
                context = browser.new_context(viewport={"width": 1440, "height": 900})
                page = context.new_page()
                page.set_default_timeout(30_000)
                page.on("pageerror", lambda err, team=player["team"]: errors.append(f"{team}: {err}"))
                login_student(page, player["student_id"], student_password, player["team"])
                pages.append((page, player))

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
                close_round(instructor, round_number)
                print(f"round {round_number} closed", flush=True)

            recorded = []
            for page, player in pages:
                b2.read_firm_score(page, player["team"], expected_percent[player["team"]])
                recorded.append(f"{player['team']} {player['script']} {expected_percent[player['team']]}")
                page.get_by_role("button", name="Sign out").click()
                page.wait_for_url("**/login")

            instructor.get_by_role("link", name="Grading").click()
            expect(instructor.get_by_role("heading", name="Grade derivation and CSV export")).to_be_visible()
            grading_section = instructor.locator("label").filter(has_text="Section").locator("select")
            expect(grading_section.locator("option", has_text="Rehearsal")).to_have_count(1)
            choose(grading_section, "Rehearsal")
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
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    check_stored({name: float(expected_grade[name]) for _script, name in TEAMS})
    print("b6 proof passed")
    print("; ".join(recorded))
    print("grades " + ", ".join(f"{name} {expected_grade[name]}" for _script, name in TEAMS))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"b6 proof failed: {exc}", file=__import__("sys").stderr)
        raise
