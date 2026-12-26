"""Verify the live pack 0.8.0 experience after the production migration.

Checks that student M2-301 can open:
1. the pre-played Showcase section at round 6 (5 rounds closed) and sees the full
   Laudon 0.8.0 shape: round history, objectives/derived advantage, Inbox requests and
   challenges, deployed IT Lab modules, active Powerhouse programs, governance/audit,
   Bullwhip/CRM, map diagnostics and Debrief outcomes;
2. a clean Section C on 0.8.0 at round 1 with the complete 0.8.0 navigation and neutral
   objectives.

Use DESIGN_BASE=http://127.0.0.1:3009 or https://mis-sim.camdani.com. The student password is
read from the seed source and never printed. Multi-section login 409s are expected and
reconciled; all other browser diagnostics must be clean.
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
SHOWCASE_PATTERN = re.compile(r"Showcase 0\.8\.0", re.I)
CLEAN_PATTERN = re.compile(r"^Section C\b", re.I)


def _literal(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def student_password() -> str:
    if os.environ.get("STUDENT_PASSWORD"):
        return os.environ["STUDENT_PASSWORD"]
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        fn = node.func
        name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
        if name == "hash_password" and (value := _literal(node.args[0])):
            return value
    raise SystemExit("student password literal was not found")


def login(page, section_pattern: re.Pattern | None) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_label("Student ID").fill(STUDENT_ID)
    page.get_by_label("Password").fill(student_password())
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_timeout(900)
    if section_pattern is not None:
        choice = page.get_by_role("button", name=section_pattern)
        expect(choice.first).to_be_visible()
        choice.first.click()
    page.wait_for_function("() => location.pathname !== '/login'")
    page.wait_for_timeout(1000)


def open_screen(page, link_name: str, heading: str) -> None:
    page.get_by_role("link", name=link_name, exact=True).click()
    expect(page.get_by_role("heading", name=heading, exact=True).first).to_be_visible(timeout=25_000)
    page.wait_for_timeout(750)


def main() -> None:
    problems: list[str] = []
    expected_auth_409 = {"responses": 0}
    checks: list[str] = []

    def watch(page, label: str) -> None:
        page.on("pageerror", lambda err: problems.append(f"{label} pageerror: {err}"))

        def on_console(message):
            if message.type != "error":
                return
            if re.search(r"status of 409\b", message.text):
                return
            problems.append(f"{label} console: {message.text}")

        def on_response(response):
            if response.status == 409 and response.url.endswith("/api/auth/login"):
                expected_auth_409["responses"] += 1

        page.on("console", on_console)
        page.on("response", on_response)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        # 1. Pre-played showcase at round 6 (five rounds closed).
        showcase_context = browser.new_context(viewport={"width": 1440, "height": 1050})
        page = showcase_context.new_page()
        page.set_default_timeout(25_000)
        watch(page, "showcase")
        login(page, SHOWCASE_PATTERN)
        expect(page.get_by_text("Round 6 of 10", exact=True)).to_be_visible()
        expect(page.get_by_text("After round 5", exact=False).first).to_be_visible()
        expect(page.get_by_text("Bullwhip Index", exact=False).first).to_be_visible()
        expect(page.get_by_role("link", name="Open challenges")).to_be_visible()
        checks.append("showcase dashboard: round 6 open, round 5 results, Bullwhip and Open challenges")

        open_screen(page, "Strategy", "Strategy")
        main = page.locator("main").first
        page.get_by_role("tab", name="Objectives", exact=True).click()
        expect(main.get_by_role("heading", name="IS Strategic Objectives", exact=True)).to_be_visible()
        expect(main.get_by_text("2 of 3 selected", exact=True)).to_be_visible()
        expect(main.get_by_role("checkbox").filter(has_text="Operational Excellence")).to_have_attribute("aria-checked", "true")
        expect(main.get_by_text("Competitive Advantage", exact=False).first).to_be_visible()
        checks.append("showcase strategy: 2 selected objectives and derived competitive advantage")

        page.get_by_role("link", name=re.compile(r"^Inbox")).first.click()
        expect(page.get_by_role("heading", name="Inbox", exact=True).first).to_be_visible(timeout=25_000)
        page.wait_for_timeout(800)
        main = page.locator("main").first
        expect(main.get_by_text("Answered", exact=True).first).to_be_visible()
        expect(main.get_by_text("Ethics & social challenges", exact=False).first).to_be_visible()
        expect(main.get_by_text("Answered in round 1", exact=False).first).to_be_visible()
        expect(main.get_by_text("Your answered response", exact=False).first).to_be_visible()
        checks.append("showcase inbox: answered request and answered ethics challenge outcomes")

        open_screen(page, "IT Lab", "IT Lab")
        main = page.locator("main").first
        expect(main.get_by_text("4 started · 4 deployed", exact=False).first).to_be_visible()
        for code in ("LB-01", "LB-02", "LB-03", "LB-04"):
            expect(main.get_by_role("button", name=re.compile(f"{code} Deployed"))).to_be_visible()
        checks.append("showcase IT Lab: all four modules deployed")

        open_screen(page, "IT Powerhouse", "IT Powerhouse")
        main = page.locator("main").first
        expect(main.get_by_text("2 programs · 1 active", exact=False).first).to_be_visible()
        checks.append("showcase IT Powerhouse: two programs with one active")

        open_screen(page, "Data hub", "Data hub")
        main = page.locator("main").first
        expect(main.get_by_text("Data governance policy", exact=False).first).to_be_visible()
        expect(main.get_by_text("Latest data-quality audit", exact=False).first).to_be_visible()
        expect(main.get_by_text("Round 5 · Sample audit", exact=False).first).to_be_visible()
        checks.append("showcase data hub: governance policy and latest round-5 audit")

        page.get_by_role("link", name="Enterprise map", exact=True).click()
        expect(page.get_by_role("heading", name="Enterprise Nervous System", exact=True)).to_be_visible(timeout=25_000)
        page.wait_for_timeout(1000)
        expect(page.locator("nav.side").get_by_text("Decisions", exact=True)).to_be_visible()
        expect(page.locator(".em-node").first).to_be_visible()
        assert page.locator(".em-node").count() >= 39
        expect(page.get_by_text("Bullwhip Index", exact=False).first).to_be_visible()
        expect(page.get_by_text("IT Lab", exact=False).first).to_be_visible()
        expect(page.get_by_text("System roles", exact=False).first).to_be_visible()
        checks.append("showcase enterprise map: 0.8 nodes and diagnostics with Decisions sidebar")

        open_screen(page, "Debrief", "Debrief")
        expect(page.get_by_text("Firm score and the four perspectives", exact=False).first).to_be_visible()
        expect(page.get_by_text("IS STRATEGIC OBJECTIVES", exact=False).first).to_be_visible()
        expect(page.get_by_text("Data-quality audit", exact=False).first).to_be_visible()
        expect(page.get_by_text("Bullwhip diagnostic", exact=False).first).to_be_visible()
        expect(page.get_by_text("IT Lab", exact=False).first).to_be_visible()
        expect(page.get_by_text("IT Powerhouse", exact=False).first).to_be_visible()
        checks.append("showcase debrief: objectives, audit, Bullwhip, Lab and Powerhouse outcomes")
        showcase_context.close()

        # 2. Clean Section C on 0.8.0 at round 1.
        clean_context = browser.new_context(viewport={"width": 1440, "height": 1050})
        page = clean_context.new_page()
        page.set_default_timeout(25_000)
        watch(page, "clean")
        login(page, CLEAN_PATTERN)
        expect(page.get_by_text("Round 1 of 10", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name=re.compile(r"^Inbox")).first).to_be_visible()
        expect(page.get_by_role("link", name="IT Lab", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="IT Powerhouse", exact=True)).to_be_visible()
        expect(page.locator("nav.side").get_by_text("Decisions", exact=True)).to_be_visible()
        checks.append("clean Section C: 0.8.0 navigation on round 1")

        open_screen(page, "Strategy", "Strategy")
        main = page.locator("main").first
        page.get_by_role("tab", name="Objectives", exact=True).click()
        expect(main.get_by_role("heading", name="IS Strategic Objectives", exact=True)).to_be_visible()
        expect(main.get_by_text("0 of 3 selected · neutral plan", exact=True)).to_be_visible()
        checks.append("clean Section C strategy: neutral 0 selected objectives at round 1")

        page.get_by_role("link", name="IT Lab", exact=True).click()
        expect(page.get_by_role("heading", name="IT Lab", exact=True).first).to_be_visible(timeout=25_000)
        page.wait_for_timeout(800)
        main = page.locator("main").first
        expect(main.get_by_text("0 started", exact=False).first).to_be_visible()
        checks.append("clean Section C IT Lab: no pre-played modules at round 1")
        clean_context.close()
        browser.close()

    if expected_auth_409["responses"] < 2:
        raise SystemExit("expected multi-section login 409 chooser for both showcase and clean login")
    if problems:
        raise SystemExit("browser diagnostics were not clean: " + repr(problems[:5]))
    print("live 0.8 proof passed")
    print(f"{len(checks)} checks, clean diagnostics")
    for check in checks:
        print("·", check)


if __name__ == "__main__":
    main()
