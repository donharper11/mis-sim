"""Prove instructor setup, lock, and advance for a 10-round section.

The disposable database is DATABASE_URL. The 10-round pack is already
registered. Passwords are read from the seed source and not printed.
"""

from __future__ import annotations

import ast
import os
import sqlite3
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from sqlalchemy.engine import make_url

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]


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


def student_pair() -> list[tuple[int, str]]:
    connection = sqlite3.connect(database_path())
    rows = list(connection.execute(
        "SELECT id, name FROM user WHERE role = 'student' ORDER BY id LIMIT 2"
    ))
    connection.close()
    if len(rows) != 2:
        raise SystemExit("the disposable database needs two students")
    return [(int(row[0]), str(row[1])) for row in rows]


def check_stored() -> None:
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
        SELECT section.section_code, simulation_run_v1.current_round,
               simulation_run_v1.advanced_round, simulation_run_v1.status
        FROM simulation_run_v1
        JOIN simulation_instance ON simulation_instance.instance_id = simulation_run_v1.instance_id
        JOIN section ON section.id = simulation_instance.section_id
        WHERE section.section_code = 'D'
        """
    ))
    connection.close()
    if sections.get("A") != (6, 1, "active"):
        raise SystemExit(f"section A no longer reads as a 6-round round 1: {sections.get('A')}")
    if sections.get("D") != (10, 2, "active"):
        raise SystemExit(f"section D did not advance to round 2 of 10: {sections.get('D')}")
    if runs != [("D", 2, 1, "draft")]:
        raise SystemExit(f"section D's run is not round 2 after one advance: {runs}")


def main() -> None:
    students = student_pair()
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

            page.get_by_role("link", name="Round control").click()
            expect(page.get_by_text("1 of 6", exact=True)).to_be_visible()

            page.get_by_role("link", name="Instructor setup").click()
            expect(page.get_by_role("heading", name="Section", exact=True)).to_be_visible()
            page.get_by_label("Section code").fill("D")
            page.get_by_label("Section name").fill("Section D")
            page.get_by_role("button", name="Create section").click()
            section = page.locator("label").filter(has_text="Selected section").locator("select")
            expect(section.locator("option", has_text="Section D")).to_have_count(1)
            section.select_option(value=section.locator("option", has_text="Section D").get_attribute("value"))
            pack = page.locator("select[aria-label='Registered pack']")
            expect(pack).to_be_visible()
            pack.select_option(value=pack.locator("option", has_text="10-round model").get_attribute("value"))
            page.get_by_role("button", name="Bind pack").click()
            expect(page.get_by_text("Pack bound and pinned to this setup.")).to_be_visible()
            expect(page.get_by_text("quellis_transformation 0.3.1")).to_be_visible()

            page.get_by_role("button", name="Create team").click()
            expect(page.get_by_text("Team created.")).to_be_visible()
            for user_id, name in students:
                page.get_by_label("Existing student user ID").fill(str(user_id))
                page.get_by_role("button", name="Enroll existing identity").click()
                expect(page.get_by_text("Existing student identity enrolled.")).to_be_visible()
                team = page.locator(f"select[aria-label='Team for {name}']")
                team.select_option(value=team.locator("option", has_text="Team 1").first.get_attribute("value"))
                expect(page.get_by_text("Roster assignment saved.")).to_be_visible()

            page.locator("select[aria-label='Starting strategy for Team 1']").select_option(label="Cost Leadership")
            page.get_by_role("button", name="Start simulation").click()
            dialog = page.get_by_role("dialog", name="Start this simulation?")
            expect(dialog).to_contain_text("10 rounds")
            if "6 rounds" in dialog.inner_text():
                raise SystemExit("the start dialog showed 6 rounds")
            dialog.get_by_role("button", name="Confirm start").click()
            expect(page.get_by_text("Simulation started. Round 1 is open.")).to_be_visible()

            page.get_by_role("button", name="Open round controls").click()
            expect(page.get_by_text("1 of 10", exact=True)).to_be_visible()
            expect(page.get_by_text("quellis_transformation 0.3.1")).to_be_visible()
            page.get_by_role("button", name="Lock all").click()
            expect(page.get_by_text("All teams locked.")).to_be_visible()
            expect(page.get_by_role("row", name="Team 1")).to_contain_text("locked")
            page.get_by_role("button", name="Advance round").click()
            expect(page.get_by_text("Round advanced.")).to_be_visible()
            expect(page.get_by_text("2 of 10", exact=True)).to_be_visible()
            expect(page.get_by_text("1 of 10", exact=True)).to_have_count(0)
        except Exception:
            page.screenshot(path="/tmp/b4-fail.png", full_page=True)
            raise
        finally:
            browser.close()
    check_stored()
    print("b4 proof passed")
    print("Section D started at round 1 of 10, locked, and advanced to round 2 of 10. Section A stayed at round 1 of 6.")


if __name__ == "__main__":
    main()
