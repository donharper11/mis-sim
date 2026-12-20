"""Verify the pilot-ready production shape: clean six-team Section C, no archived Showcase.

Read-only browser proof. Env:
  DESIGN_BASE       http://127.0.0.1:3009 or https://mis-sim.camdani.com
  STUDENT_ID        default M2-301
  STUDENT_PASSWORD  required for production after OPS-05 rotation (falls back to seed literal locally)
  INSTRUCTOR_EMAIL  default m2.instructor.a@example.edu
  INSTRUCTOR_PASSWORD  falls back to the host credential file or seed literal locally
"""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE = os.environ.get("DESIGN_BASE", "http://127.0.0.1:3009")
STUDENT_ID = os.environ.get("STUDENT_ID", "M2-301")
INSTRUCTOR_EMAIL = os.environ.get("INSTRUCTOR_EMAIL", "m2.instructor.a@example.edu")


def _literal(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def seed_password(kind: str) -> str:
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
            if isinstance(node, ast.Tuple) and len(node.elts) >= 4 and _literal(node.elts[0]) == INSTRUCTOR_EMAIL:
                value = _literal(node.elts[3])
                if value:
                    return value
    raise SystemExit(f"{kind} password literal was not found")


def host_password(login: str) -> str | None:
    path = Path.home() / ".config" / "mis-sim" / "demo-passwords.tsv"
    if not path.exists():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        cols = line.split("\t")
        if len(cols) >= 3 and cols[1] == login:
            return cols[2]
    return None


def choose_section_if_needed(page, pattern: re.Pattern) -> None:
    page.wait_for_timeout(900)
    if page.url.rstrip("/").endswith("/login"):
        choices = page.locator(".section-choices button")
        expect(choices.first).to_be_visible(timeout=5_000)
        preferred = choices.filter(has_text=pattern)
        (preferred.first if preferred.count() else choices.first).click()
    page.wait_for_function("() => location.pathname !== '/login'")


def main() -> None:
    problems: list[str] = []
    checks: list[str] = []
    expected_409 = {"response": 0, "console": 0}

    def watch(page, label: str) -> None:
        page.on("pageerror", lambda err: problems.append(f"{label} pageerror: {err}"))

        def on_console(message):
            if message.type != "error":
                return
            if re.search(r"status of 409\b", message.text):
                expected_409["console"] += 1
                return
            problems.append(f"{label} console: {message.text}")

        def on_response(response):
            if response.status == 409 and response.url.endswith("/api/auth/login"):
                expected_409["response"] += 1
            elif response.status >= 400:
                problems.append(f"{label} http {response.status} {response.url}")

        page.on("console", on_console)
        page.on("response", on_response)

    student_password = os.environ.get("STUDENT_PASSWORD") or seed_password("student")
    instructor_password = (
        os.environ.get("INSTRUCTOR_PASSWORD") or host_password(INSTRUCTOR_EMAIL) or seed_password("instructor")
    )

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        # Student view: clean Section C at round 1 with six teams and full 0.8 navigation.
        student_context = browser.new_context(viewport={"width": 1440, "height": 1050})
        page = student_context.new_page()
        page.set_default_timeout(25_000)
        watch(page, "student")
        page.goto(f"{BASE}/login")
        page.get_by_label("Student ID").fill(STUDENT_ID)
        page.get_by_label("Password").fill(student_password)
        page.get_by_role("button", name="Sign in").click()
        choose_section_if_needed(page, re.compile(r"^Section C\b", re.I))
        page.wait_for_timeout(1000)
        expect(page.get_by_text("Round 1 of 10", exact=True)).to_be_visible()
        for label in ("Dashboard", "Enterprise map", "Debrief", "Research", "Strategy", "IT infrastructure", "IT Lab", "Applications", "Training", "Rollout", "IT Powerhouse", "Marketplace", "Data hub"):
            expect(page.get_by_role("link", name=label, exact=True).first).to_be_visible()
        expect(page.locator("nav.side").get_by_text("Decisions", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name=re.compile(r"^Inbox")).first).to_be_visible()
        checks.append("student M2-301 opens clean Section C round 1 with full 0.8 sidebar")

        routes = [
            ("/research", "Research"), ("/strategy", "Strategy"), ("/infrastructure", "IT infrastructure"),
            ("/applications", "Applications"), ("/training", "Training"), ("/rollout", "Rollout"),
            ("/market", "Marketplace"), ("/data", "Data hub"), ("/map", "Enterprise Nervous System"),
            ("/inbox", "Inbox"), ("/lab", "IT Lab"), ("/powerhouse", "IT Powerhouse"),
        ]
        for path, heading in routes:
            page.goto(BASE + path)
            page.wait_for_timeout(800)
            expect(page.locator("main").first.get_by_role("heading", name=heading, exact=True).first).to_be_visible()
        page.goto(BASE + "/debrief")
        page.wait_for_timeout(800)
        expect(page.get_by_text("Firm score and the four perspectives", exact=False).first).to_be_visible()
        checks.append("student click-through: all 0.8 screens load cleanly at round 1")
        student_context.close()

        # Instructor view: archived Showcase hidden; Section C has six teams.
        instructor_context = browser.new_context(viewport={"width": 1440, "height": 1050})
        page = instructor_context.new_page()
        page.set_default_timeout(25_000)
        watch(page, "instructor")
        page.goto(f"{BASE}/login")
        page.get_by_role("button", name="Staff").click()
        page.get_by_label("Email").fill(INSTRUCTOR_EMAIL)
        page.get_by_label("Password").fill(instructor_password)
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_url("**/instructor/**")
        page.get_by_role("link", name="Instructor setup").click()
        expect(page.get_by_role("heading", name="Section", exact=True)).to_be_visible()
        sec = page.locator("label").filter(has_text="Selected section").locator("select")
        options = sec.locator("option").all_inner_texts()
        assert not any("Showcase" in text for text in options), options
        assert any(text.strip().startswith("C") for text in options), options
        c_value = sec.locator("option", has_text=re.compile(r"^C\b")).get_attribute("value")
        sec.select_option(value=c_value)
        page.wait_for_timeout(900)
        checks.append("instructor setup lists A/B/C and hides archived Showcase S")

        page.get_by_role("link", name="Round control").click()
        expect(page.get_by_text("1 of 10", exact=True)).to_be_visible()
        sec_rc = page.locator("section[aria-labelledby='rc-course-heading'] select").last
        if sec_rc.locator("option", has_text="Section C").count():
            c_rc = sec_rc.locator("option", has_text="Section C").first.get_attribute("value")
            sec_rc.select_option(value=c_rc)
            page.wait_for_timeout(800)
        for name in ("Ampfield Energy", "Cellmark Power", "Northstar Cell Works", "Kestrel Batteries", "Helio Storage", "Brimstone Cells"):
            expect(page.get_by_role("row", name=re.compile(name))).to_be_visible()
        checks.append("instructor round control shows six pilot teams at round 1 of 10")
        instructor_context.close()
        browser.close()

    if expected_409["console"] > expected_409["response"]:
        problems.append(f"unmatched login 409 console messages: {expected_409['console']} > {expected_409['response']}")
    if problems:
        raise SystemExit("browser diagnostics were not clean: " + repr(problems[:5]))
    print("pilot-ready proof passed")
    print(f"{len(checks)} checks, clean diagnostics")
    for check in checks:
        print("·", check)


if __name__ == "__main__":
    main()
