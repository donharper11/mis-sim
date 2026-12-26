"""Prove the pack-version switch path for new sections: instructor setup creates a section,
binds quellis_transformation@0.8.0, starts it for 10 rounds, and a student sees the full
0.8.0 design canvas (Inbox, IT Lab, IT Powerhouse, map, debrief, challenges).
"""

from __future__ import annotations

import ast
import os
import re
import sqlite3
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from sqlalchemy.engine import make_url

BASE = os.environ.get("DESIGN_BASE", "http://127.0.0.1:3009")
ROOT = Path(__file__).resolve().parents[2]


def _literal(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _password(kind: str) -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    mod = ast.parse(src)
    if kind == "student":
        for node in ast.walk(mod):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            fn = node.func
            name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
            if name == "hash_password" and (value := _literal(node.args[0])):
                return value
    else:
        for node in ast.walk(mod):
            if isinstance(node, ast.Tuple) and len(node.elts) >= 4 and _literal(node.elts[0]) == "m2.instructor.a@example.edu":
                value = _literal(node.elts[3])
                if value:
                    return value
    raise SystemExit(f"{kind} password literal was not found")


def db_path() -> Path:
    url = make_url(os.environ["DATABASE_URL"])
    path = Path(url.database or "").resolve()
    if url.get_backend_name() != "sqlite" or not str(path).startswith("/tmp/mis_sim_browser_"):
        raise SystemExit("refusing a database that is not a local browser file")
    return path


def students() -> list[tuple[int, str, str]]:
    con = sqlite3.connect(db_path())
    rows = list(con.execute("SELECT id, student_id, name FROM user WHERE role='student' ORDER BY id LIMIT 2"))
    con.close()
    if len(rows) != 2:
        raise SystemExit("the disposable database needs two students")
    return [(int(a), str(b), str(c)) for a, b, c in rows]


def stored() -> None:
    con = sqlite3.connect(db_path())
    row = con.execute(
        """SELECT i.pack_key, i.pack_version, i.total_rounds, i.current_round, i.status
           FROM section s JOIN simulation_instance i ON i.section_id=s.id WHERE s.section_code='H'"""
    ).fetchone()
    teams = con.execute(
        """SELECT count(*) FROM team t JOIN simulation_instance i ON i.instance_id=t.instance_id
           JOIN section s ON s.id=i.section_id WHERE s.section_code='H'"""
    ).fetchone()[0]
    con.close()
    if row is None or tuple(row) != ("quellis_transformation", "0.8.0", 10, 1, "active"):
        raise SystemExit(f"section H binding is wrong: {row}")
    if teams != 1:
        raise SystemExit(f"section H team count is {teams}")


def main() -> None:
    first, second = students()
    problems: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        staff_context = browser.new_context(viewport={"width": 1440, "height": 1000})
        staff = staff_context.new_page()
        staff.set_default_timeout(25_000)
        expected_409 = {"responses": 0}
        def watch(target, label):
            target.on("pageerror", lambda err: problems.append(f"{label} pageerror: {err}"))
            def on_console(message):
                if message.type != "error":
                    return
                if "status of 409 (Conflict)" in message.text:
                    return
                problems.append(f"{label} console: {message.text}")
            def on_response(response):
                if response.status == 409 and response.url.endswith("/api/auth/login"):
                    expected_409["responses"] += 1
            target.on("console", on_console)
            target.on("response", on_response)
        watch(staff, "staff")

        def staff_login() -> None:
            staff.goto(f"{BASE}/login")
            staff.get_by_role("button", name="Staff").click()
            staff.get_by_label("Email").fill("m2.instructor.a@example.edu")
            staff.get_by_label("Password").fill(_password("instructor"))
            staff.get_by_role("button", name="Sign in").click()
            staff.wait_for_url("**/instructor/**")

        staff_login()
        staff.get_by_role("link", name="Round control").click()
        expect(staff.get_by_text("1 of 6", exact=True)).to_be_visible()
        staff.get_by_role("link", name="Instructor setup").click()
        expect(staff.get_by_role("heading", name="Section", exact=True)).to_be_visible()
        staff.get_by_label("Section code").fill("H")
        staff.get_by_label("Section name").fill("Section H 080")
        staff.get_by_role("button", name="Create section").click()
        section = staff.locator("label").filter(has_text="Selected section").locator("select")
        expect(section.locator("option", has_text="Section H 080")).to_have_count(1)
        section.select_option(value=section.locator("option", has_text="Section H 080").get_attribute("value"))
        pack = staff.locator("select[aria-label='Registered pack']")
        expect(pack).to_be_visible()
        pack.select_option(value="quellis_transformation@0.8.0")
        staff.get_by_role("button", name="Bind pack").click()
        expect(staff.get_by_text("Pack bound and pinned to this setup.")).to_be_visible()
        expect(staff.get_by_text("quellis_transformation 0.8.0")).to_be_visible()
        staff.get_by_role("button", name="Create team").click()
        expect(staff.get_by_text("Team created.")).to_be_visible()
        for user_id, _student_id, student_name in (first, second):
            staff.get_by_label("Existing student user ID").fill(str(user_id))
            staff.get_by_role("button", name="Enroll existing identity").click()
            expect(staff.get_by_text("Existing student identity enrolled.")).to_be_visible()
            team = staff.locator(f"select[aria-label='Team for {student_name}']")
            team.select_option(value=team.locator("option", has_text="Team 1").first.get_attribute("value"))
            expect(staff.get_by_text("Roster assignment saved.")).to_be_visible()
        staff.locator("select[aria-label='Starting strategy for Team 1']").select_option(label="Cost Leadership")
        staff.get_by_role("button", name="Start simulation").click()
        dialog = staff.get_by_role("dialog", name="Start this simulation?")
        expect(dialog).to_contain_text("10 rounds")
        if "6 rounds" in dialog.inner_text():
            raise SystemExit("the start dialog showed 6 rounds")
        dialog.get_by_role("button", name="Confirm start").click()
        expect(staff.get_by_text("Simulation started. Round 1 is open.")).to_be_visible()
        staff.get_by_role("button", name="Open round controls").click()
        expect(staff.get_by_text("1 of 10", exact=True)).to_be_visible()
        expect(staff.get_by_text("quellis_transformation 0.8.0")).to_be_visible()

        # Student sees the complete 0.8.0 design canvas on the newly bound section.
        student_context = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = student_context.new_page()
        page.set_default_timeout(25_000)
        watch(page, "student")
        page.goto(f"{BASE}/login")
        page.get_by_label("Student ID").fill(first[1])
        page.get_by_label("Password").fill(_password("student"))
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_timeout(900)
        section_choice = page.get_by_role("button", name="Section H 080", exact=True)
        if section_choice.count():
            section_choice.first.click()
        page.wait_for_function("() => location.pathname !== '/login'")
        page.wait_for_timeout(900)
        for label in ("Dashboard", "Enterprise map", "Debrief", "Research", "Strategy", "IT infrastructure", "IT Lab", "Applications", "Training", "Rollout", "IT Powerhouse", "Marketplace", "Data hub"):
            expect(page.get_by_role("link", name=label, exact=True).first).to_be_visible()
        expect(page.locator("nav.side").get_by_text("Decisions", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name=re.compile(r"^Inbox")).first).to_be_visible()
        expect(page.get_by_role("link", name="Open challenges")).to_be_visible()

        page.get_by_role("link", name=re.compile(r"^Inbox")).first.click()
        page.wait_for_function("() => location.pathname === '/inbox'")
        page.wait_for_timeout(900)
        main = page.locator("main").first
        expect(main.get_by_role("heading", name="Inbox", exact=True)).to_be_visible()
        expect(main.locator("section[aria-label='Ethics and social challenges']")).to_be_visible()
        expect(main.get_by_text("Cameras and facial recognition on Line 2", exact=False).first).to_be_visible()

        page.get_by_role("link", name="IT Lab", exact=True).click()
        page.wait_for_function("() => location.pathname === '/lab'")
        page.wait_for_timeout(900)
        main = page.locator("main").first
        expect(main.get_by_role("heading", name="IT Lab", exact=True)).to_be_visible()
        for code in ("LB-01", "LB-02", "LB-03", "LB-04"):
            expect(main.get_by_text(code, exact=True).first).to_be_visible()

        page.get_by_role("link", name="IT Powerhouse", exact=True).click()
        page.wait_for_function("() => location.pathname === '/powerhouse'")
        page.wait_for_timeout(900)
        main = page.locator("main").first
        expect(main.get_by_role("heading", name="IT Powerhouse", exact=True)).to_be_visible()
        main.get_by_role("button", name=re.compile("Implement a new program")).click()
        expect(main.get_by_role("heading", name="Implement a new program", exact=True)).to_be_visible()
        for code in ("PB-01", "PB-02", "PB-03", "PB-04", "PB-05", "PB-06", "PB-07", "PB-08"):
            expect(main.get_by_text(code, exact=True).first).to_be_visible()

        page.get_by_role("link", name="Enterprise map", exact=True).click()
        page.wait_for_function("() => location.pathname === '/map'")
        page.wait_for_timeout(1000)
        expect(page.get_by_role("heading", name="Enterprise Nervous System", exact=True)).to_be_visible()
        expect(page.locator("nav.side").get_by_text("Decisions", exact=True)).to_be_visible()
        expect(page.locator(".em-node").first).to_be_visible()
        assert page.locator(".em-node").count() >= 39
        expect(page.get_by_text("IT Lab", exact=False).first).to_be_visible()

        page.get_by_role("link", name="Debrief", exact=True).click()
        page.wait_for_function("() => location.pathname === '/debrief'")
        page.wait_for_timeout(900)
        expect(page.get_by_text("Firm score and the four perspectives", exact=False).first).to_be_visible()
        expect(page.locator("nav.side").get_by_text("Decisions", exact=True)).to_be_visible()
        staff_context.close()
        student_context.close()
        browser.close()

    if problems:
        raise SystemExit("browser diagnostics were not clean: " + repr(problems[:5]))
    if expected_409["responses"] < 1:
        raise SystemExit("expected the multi-section 409 login chooser to be exercised")
    stored()
    print("bind 0.8 proof passed")
    print("Instructor created Section H, bound quellis_transformation@0.8.0, enrolled students, started 10 rounds; student saw Inbox/challenges, IT Lab, IT Powerhouse, map, debrief and Decisions sidebar.")


if __name__ == "__main__":
    main()
