"""Prove pack 0.8.0 Chapter 1 IS Strategic Objectives through normal screens.

Checks the Strategy objective selector (max 3), survival and derived Competitive
Advantage cards, save/reload persistence, same-round unlocking, hard-gate guidance in
Applications, Marketplace and Enterprise map, and the derived advantage display after
round 1 closes on Strategy, Dashboard and Debrief.

Uses Section O (M2-601 / M2-602) created by setup_objectives_section.py on a disposable
SQLite database. Passwords are read from the seed source and not printed.
"""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]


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


def watch(page, label: str, diag: dict) -> None:
    def on_console(message):
        if message.type != "error":
            return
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


def login_student(page, student_id: str, password: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_label("Student ID").fill(student_id)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_function("() => location.pathname !== '/login'")
    page.wait_for_timeout(900)


def login_staff(page, password: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_role("button", name="Staff").click()
    page.get_by_label("Email").fill("m2.instructor.a@example.edu")
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url("**/instructor/**")


def no_overflow(page, label: str, widths=(1440, 1024, 720)) -> list[dict]:
    rows = []
    for width in widths:
        page.set_viewport_size({"width": width, "height": 1000})
        page.wait_for_timeout(250)
        info = page.evaluate("""() => ({
          path: location.pathname,
          overflow: document.documentElement.scrollWidth - innerWidth,
          bodyOverflow: document.body.scrollWidth - innerWidth,
        })""")
        if info["overflow"] > 0 or info["bodyOverflow"] > 0:
            raise SystemExit(f"{label} overflows at {width}: {info}")
        rows.append({"label": label, "width": width, **info})
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.wait_for_timeout(200)
    return rows


def main() -> None:
    diag = {"page_errors": [], "console_errors": [], "console_409": [], "http_errors": [], "expected_auth_409": 0}
    responsive: list[dict] = []
    checks: list[str] = []
    student_password = _password("student")
    staff_password = _password("instructor")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(25_000)
        watch(page, "student", diag)
        try:
            login_student(page, "M2-601", student_password)
            expect(page.locator(".topbar")).to_contain_text("Round 1 of 10")

            # --- Strategy: objective selector, gates summary, derived and survival cards ---
            page.get_by_role("link", name="Strategy", exact=True).click()
            expect(page.get_by_role("heading", name="Strategy", exact=True)).to_be_visible()
            expect(page.get_by_role("tab", name="Strategy", exact=True)).to_have_attribute("aria-selected", "true")
            expect(page.get_by_role("tab", name="Objectives", exact=True)).to_be_visible()
            page.get_by_role("tab", name="Objectives", exact=True).click()
            main = page.locator("main").first
            expect(page.get_by_role("heading", name="IS Strategic Objectives", exact=True)).to_be_visible()
            expect(main.get_by_text("0 of 3 selected · neutral plan", exact=True)).to_be_visible()
            expect(main.get_by_role("checkbox")).to_have_count(4)
            for text in (
                "Operational Excellence", "New Products, Services & Business Models",
                "Customer & Supplier Intimacy", "Improved Decision Making",
                "Unlocks: Process automation kit · Quality control tower",
                "Derived · not selected", "Competitive advantage is derived after round 1 closes",
                "Baseline obligation · not selected", "Survival",
                "Keep critical systems running and recover from disruption.",
                "Free to choose or change through round 2.",
                "Free through round 2 · one change in rounds 3–5 ($250,000) · locked from round 6",
                "See systems unlocked in Marketplace",
            ):
                expect(main.get_by_text(text, exact=False).first).to_be_visible()
            expect(main.get_by_role("button", name="Save IS objectives")).to_have_attribute("aria-disabled", "true")
            responsive.extend(no_overflow(page, "strategy objectives"))

            # Max 3 selection; the fourth card refuses and explains the limit.
            cards = main.get_by_role("checkbox")
            cards.filter(has_text="Operational Excellence").click()
            cards.filter(has_text="New Products, Services & Business Models").click()
            cards.filter(has_text="Customer & Supplier Intimacy").click()
            expect(main.get_by_text("3 of 3 selected", exact=True)).to_be_visible()
            cards.filter(has_text="Improved Decision Making").click()
            expect(main.get_by_text("Choose up to 3 objectives. Remove one before adding another.", exact=True)).to_be_visible()
            expect(main.get_by_text("3 of 3 selected", exact=True)).to_be_visible()
            # Keep Operational Excellence and Improved Decision Making.
            cards.filter(has_text="New Products, Services & Business Models").click()
            cards.filter(has_text="Customer & Supplier Intimacy").click()
            expect(main.get_by_text("1 of 3 selected", exact=True)).to_be_visible()
            cards.filter(has_text="Improved Decision Making").click()
            expect(main.get_by_text("2 of 3 selected", exact=True)).to_be_visible()
            expect(cards.filter(has_text="Operational Excellence")).to_have_attribute("aria-checked", "true")
            expect(cards.filter(has_text="Improved Decision Making")).to_have_attribute("aria-checked", "true")
            expect(main.get_by_role("button", name="Save IS objectives")).to_have_attribute("aria-disabled", "false")
            main.get_by_role("button", name="Save IS objectives").click()
            expect(main.get_by_text("Saved. It takes effect when the round closes.", exact=True)).to_be_visible()
            checks.append("strategy objectives: max 3, save")

            # Reload survives; saved selection shows as pending for the round.
            page.reload()
            page.wait_for_timeout(1300)
            page.get_by_role("tab", name="Objectives", exact=True).click()
            main = page.locator("main").first
            expect(page.get_by_role("heading", name="IS Strategic Objectives", exact=True)).to_be_visible()
            expect(main.get_by_text("2 of 3 selected", exact=True)).to_be_visible()
            expect(main.get_by_text("Saved for this round", exact=False).first).to_be_visible()
            expect(main.get_by_role("checkbox").filter(has_text="Operational Excellence")).to_have_attribute("aria-checked", "true")
            expect(main.get_by_role("checkbox").filter(has_text="Improved Decision Making")).to_have_attribute("aria-checked", "true")
            checks.append("strategy objectives: reload persistence")

            # --- Applications: objective banner and gate guidance in the Add wizard ---
            page.get_by_role("link", name="Applications", exact=True).click()
            expect(page.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
            main = page.locator("main").first
            responsive.extend(no_overflow(page, "applications objectives"))
            main.get_by_role("button", name=re.compile(r"Add a new application")).first.click()
            wizard = page.get_by_role("dialog", name="Add a new application")
            expect(wizard).to_be_visible()
            expect(wizard.get_by_text("Strategic objectives unlock specialized systems", exact=False).first).to_be_visible()
            expect(wizard.locator("button[aria-pressed]").filter(has_text="Needs objective")).to_have_count(3)
            process = wizard.get_by_role("button", name=re.compile(r"Process automation kit"))
            innovation = wizard.get_by_role("button", name=re.compile(r"Innovation lab & digital twin"))
            expect(process).to_be_visible()
            assert "Needs objective" not in process.inner_text(), "unlocked specialized asset should be selectable"
            assert "Needs objective" in innovation.inner_text(), "unselected-objective asset should show a gate badge"
            innovation.click()
            expect(wizard.get_by_text("Requires IS objective: New Products, Services & Business Models. Choose it in Strategy first.", exact=False).first).to_be_visible()
            # The unlocked specialized system can be added and saved without dropping the objectives.
            process.click()
            wizard.get_by_role("button", name="Next: configure add-ons").click()
            wizard.get_by_role("button", name="Next: review").click()
            wizard.get_by_role("button", name="Save for this round").click()
            expect(page.get_by_role("dialog")).to_have_count(0)
            expect(main.get_by_role("status").filter(has_text="Process automation kit saved for this round.")).to_be_visible()
            page.reload()
            page.wait_for_timeout(1300)
            page.get_by_role("link", name="Strategy", exact=True).click()
            page.wait_for_timeout(900)
            page.get_by_role("tab", name="Objectives", exact=True).click()
            main = page.locator("main").first
            expect(main.get_by_text("2 of 3 selected", exact=True)).to_be_visible()
            expect(main.get_by_role("checkbox").filter(has_text="Operational Excellence")).to_have_attribute("aria-checked", "true")
            checks.append("applications: same-round unlock, gate guidance, save keeps objectives")

            # --- Marketplace: gated product badge, detail guidance and direct link ---
            page.get_by_role("link", name="Marketplace", exact=True).click()
            expect(page.get_by_role("heading", name="Marketplace", exact=True)).to_be_visible()
            main = page.locator("main").first
            expect(main.get_by_text("Needs objective", exact=True).first).to_be_visible()
            innovation_card = main.get_by_role("button", name=re.compile(r"Innovation lab & digital twin"))
            expect(innovation_card).to_be_visible()
            innovation_card.click()
            dialog = page.get_by_role("dialog")
            expect(dialog).to_be_visible()
            expect(dialog.get_by_text("Requires IS objective: New Products, Services & Business Models. Choose it in Strategy.", exact=False).first).to_be_visible()
            expect(dialog.get_by_role("link", name="Open Strategy to choose an objective")).to_be_visible()
            dialog.get_by_role("button", name="Close", exact=True).click()
            expect(page.get_by_role("dialog")).to_have_count(0)
            responsive.extend(no_overflow(page, "marketplace gated"))
            checks.append("marketplace: gated badge and detail link")

            # --- Enterprise map: gate blocker sends the student to Strategy ---
            page.get_by_role("link", name="Enterprise map", exact=True).click()
            page.wait_for_timeout(700)
            expect(page.get_by_text("Supplier collaboration exchange", exact=False).first).to_be_visible()
            page.get_by_role("button", name=re.compile(r"Supplier collaboration exchange")).first.click()
            drawer = page.get_by_role("dialog").last
            expect(drawer.get_by_text("Requires IS objective: Customer & Supplier Intimacy", exact=False).first).to_be_visible()
            expect(drawer.get_by_text("Choose IS objective in Strategy", exact=False).first).to_be_visible()
            drawer.get_by_role("button", name=re.compile(r"Choose IS objective in Strategy")).click()
            page.wait_for_timeout(700)
            assert page.url.endswith("/strategy"), page.url
            checks.append("enterprise map: gate blocker links to Strategy")

            # --- Instructor closes round 1 so the derived advantage appears ---
            staff = browser.new_page(viewport={"width": 1440, "height": 1000})
            staff.set_default_timeout(25_000)
            watch(staff, "instructor", diag)
            login_staff(staff, staff_password)
            staff.get_by_role("link", name="Round control").click()
            section_select = staff.locator("section[aria-labelledby='rc-course-heading'] select").last
            expect(section_select.locator("option", has_text=re.compile(r"^O -- "))).to_have_count(1)
            section_select.select_option(value=section_select.locator("option", has_text=re.compile(r"^O -- ")).get_attribute("value"))
            expect(staff.get_by_text("1 of 10", exact=True)).to_be_visible()
            staff.get_by_role("button", name="Lock all").click()
            expect(staff.get_by_text("All teams locked.")).to_be_visible()
            staff.get_by_role("button", name="Advance round").click()
            expect(staff.get_by_text("Round advanced.")).to_be_visible()
            expect(staff.get_by_text("2 of 10", exact=True)).to_be_visible()
            staff.close()
            checks.append("instructor closed round 1")

            # --- Student sees derived advantage after round 1 on Strategy, Dashboard and Debrief ---
            page.reload()
            page.wait_for_timeout(1300)
            page.get_by_role("link", name="Strategy", exact=True).click()
            page.wait_for_timeout(900)
            page.get_by_role("tab", name="Objectives", exact=True).click()
            main = page.locator("main").first
            expect(main.get_by_text("2 of 3 selected", exact=True)).to_be_visible()
            ca_card = main.get_by_role("article").filter(has_text="Competitive Advantage")
            # The card is a section with an aria-label; fall back to the visible card text.
            strategy_text = main.inner_text()
            assert "after round 1" in strategy_text, "derived advantage did not appear after round close"
            for text in ("Competitive Advantage", "What produced it?", "Firm score", "Market share", "Operating margin"):
                expect(main.get_by_text(text, exact=False).first).to_be_visible()
            expect(main.get_by_role("checkbox").filter(has_text="Operational Excellence")).to_have_attribute("aria-checked", "true")
            expect(main.get_by_role("checkbox").filter(has_text="Improved Decision Making")).to_have_attribute("aria-checked", "true")
            checks.append("strategy: derived advantage after round 1")

            page.get_by_role("link", name="Dashboard", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            expect(main.get_by_text("Competitive advantage · derived", exact=False).first).to_be_visible()
            expect(main.get_by_text("after round 1", exact=False).first).to_be_visible()
            checks.append("dashboard: derived advantage")

            page.get_by_role("link", name="Debrief", exact=True).click()
            page.wait_for_timeout(900)
            page_body = page.locator("body")
            expect(page_body.get_by_text("Competitive advantage", exact=False).first).to_be_visible()
            expect(page_body.get_by_text("IS strategic objectives", exact=False).first).to_be_visible()
            expect(page_body.get_by_text("Operational Excellence", exact=False).first).to_be_visible()
            expect(page_body.get_by_text("Improved Decision Making", exact=False).first).to_be_visible()
            checks.append("debrief: derived advantage and selected objectives")
        except Exception:
            page.screenshot(path="/tmp/objectives-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    extra_console_409 = diag["console_409"][diag["expected_auth_409"]:]
    diag["console_errors"].extend(extra_console_409)
    diagnostics = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    if diagnostics:
        raise SystemExit("browser diagnostics were not clean: " + repr(diagnostics[:5]))
    print("objectives proof passed")
    print(f"{len(checks)} checks, {len(responsive)} responsive measurements, clean diagnostics")
    for row in checks:
        print("·", row)


if __name__ == "__main__":
    main()
