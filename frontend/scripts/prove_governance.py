"""Prove pack 0.8.0 Chapter 6 governance, recurring audit and data options in the UI.

Checks the Data hub compact governance policy form (including prerequisite guidance and
save/reload persistence), the deterministic recurring audit report after round close,
file-environment diagnostics, new data-foundation options in Marketplace/Infrastructure,
governance preservation when a plan is saved, and audit findings on Dashboard/Debrief.

Uses Section O (M2-601) created by setup_objectives_section.py on a disposable SQLite
database. Passwords are read from the seed source and not printed.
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
        if "status of 422 (Unprocessable Entity)" in message.text:
            diag["console_422"].append(f"{label}: {message.text}")
            return
        diag["console_errors"].append(f"{label}: {message.text}")

    def on_response(response):
        if response.status < 400:
            return
        if response.status == 409 and response.url.endswith("/api/auth/login"):
            diag["expected_auth_409"] += 1
            return
        if response.status == 422 and response.url.endswith("/transformation"):
            diag["validation_422"] += 1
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
    diag = {"page_errors": [], "console_errors": [], "console_409": [], "console_422": [], "http_errors": [], "expected_auth_409": 0, "validation_422": 0}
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
            page.get_by_role("link", name="Data hub", exact=True).click()
            expect(page.get_by_role("heading", name="Data hub", exact=True)).to_be_visible()
            main = page.locator("main").first
            # Defaults and derived file-silo problems before any policy or audit.
            expect(main.get_by_role("heading", name="Data governance policy", exact=True)).to_be_visible()
            for label, value in (("Data ownership", "none"), ("Access to data", "open"),
                                 ("Quality gate for new records", "none"), ("Record retention", "none"),
                                 ("Recurring data-quality audit", "none")):
                expect(main.locator(f'select[aria-label="{label}"]')).to_have_value(value)
            expect(main.get_by_text("No additional policy cost per round", exact=True)).to_be_visible()
            expect(main.get_by_text("No recurring audit report yet", exact=False).first).to_be_visible()
            expect(main.get_by_role("heading", name="File-environment problems", exact=True)).to_be_visible()
            expect(main.get_by_text("Data redundancy and inconsistency", exact=True)).to_be_visible()
            expect(main.get_by_text("Program-data dependence", exact=True)).to_be_visible()
            expect(main.get_by_text("Inflexibility", exact=True)).to_be_visible()
            expect(main.get_by_text("No sharing across units", exact=True)).to_be_visible()
            poor = main.locator("section[aria-label='File-environment problems']").get_by_text("Poor security and privacy control", exact=True).locator("xpath=..")
            expect(poor).to_contain_text("Open problem")
            expect(main.get_by_role("tab", name="Governance", exact=True)).to_have_count(0)
            expect(main.get_by_role("button", name="Save governance policy")).to_have_attribute("aria-disabled", "true")
            responsive.extend(no_overflow(page, "data hub governance defaults"))
            checks.append("data hub: neutral defaults and file-silo problems")

            # Selecting the strongest master-match gate without MDM is refused with a plain message.
            gate_select = main.locator('select[aria-label="Quality gate for new records"]')
            gate_select.select_option(value="master_match")
            expect(main.get_by_role("button", name="Save governance policy")).to_have_attribute("aria-disabled", "false")
            main.get_by_role("button", name="Save governance policy").click()
            expect(main.get_by_role("alert").filter(has_text="Master-data matching needs Master data management live.")).to_be_visible()
            expect(main.get_by_text("Open problem", exact=True).first).to_be_visible()
            checks.append("data hub: prerequisite guidance")

            # Save a complete firm-wide policy.
            main.locator('select[aria-label="Data ownership"]').select_option(value="assigned")
            main.locator('select[aria-label="Access to data"]').select_option(value="least_privilege")
            gate_select.select_option(value="validation")
            main.locator('select[aria-label="Record retention"]').select_option(value="statutory")
            main.locator('select[aria-label="Recurring data-quality audit"]').select_option(value="full")
            expect(main.get_by_text("Estimated policy cost: $165,000 per round", exact=True)).to_be_visible()
            main.get_by_role("button", name="Save governance policy").click()
            expect(main.get_by_text("Saved. It takes effect when the round closes.", exact=True)).to_be_visible()
            poor = main.locator("section[aria-label='File-environment problems']").get_by_text("Poor security and privacy control", exact=True).locator("xpath=..")
            expect(poor).to_contain_text("Resolved")
            checks.append("data hub: governance policy save")

            # Reload persists all five choices.
            page.reload()
            page.wait_for_timeout(1300)
            main = page.locator("main").first
            for label, value in (("Data ownership", "assigned"), ("Access to data", "least_privilege"),
                                 ("Quality gate for new records", "validation"), ("Record retention", "statutory"),
                                 ("Recurring data-quality audit", "full")):
                expect(main.locator(f'select[aria-label="{label}"]')).to_have_value(value)
            expect(main.get_by_text("Saved for this round", exact=False).first).to_be_visible()
            checks.append("data hub: governance policy reload persistence")

            # --- Marketplace: new data options exist, with real prerequisites ---
            page.get_by_role("link", name="Marketplace", exact=True).click()
            expect(page.get_by_role("heading", name="Marketplace", exact=True)).to_be_visible()
            main = page.locator("main").first
            search = main.get_by_placeholder("Search a product, vendor or ID")
            search.fill("NoSQL")
            page.wait_for_timeout(400)
            nosql_card = main.get_by_role("button", name=re.compile(r"NoSQL document and sensor store"))
            expect(nosql_card).to_be_visible()
            search.fill("Hadoop")
            page.wait_for_timeout(400)
            hadoop_card = main.get_by_role("button", name=re.compile(r"Big-data processing platform"))
            expect(hadoop_card).to_be_visible()
            hadoop_card.click()
            dialog = page.get_by_role("dialog")
            expect(dialog).to_be_visible()
            expect(dialog.get_by_text("needs a data lake or NoSQL store live", exact=False).first).to_be_visible()
            dialog.get_by_role("button", name="Close", exact=True).click()
            expect(page.get_by_role("dialog")).to_have_count(0)
            search.fill("Data-mining")
            page.wait_for_timeout(400)
            mining_card = main.get_by_role("button", name=re.compile(r"Data-mining workbench"))
            expect(mining_card).to_be_visible()
            mining_card.click()
            dialog = page.get_by_role("dialog")
            expect(dialog).to_be_visible()
            expect(dialog.get_by_text("needs a data store, integration, and item/customer error", exact=False).first).to_be_visible()
            dialog.get_by_role("button", name="Close", exact=True).click()
            checks.append("marketplace: NoSQL, Hadoop and data-mining options with prerequisites")

            # --- IT infrastructure: buy NoSQL; saving the plan must keep the saved policy ---
            page.get_by_role("link", name="IT infrastructure", exact=True).click()
            page.wait_for_timeout(800)
            main = page.locator("main").first
            main.get_by_role("button", name=re.compile(r"Add a new infrastructure")).first.click()
            wizard = page.get_by_role("dialog", name="Add a new infrastructure")
            expect(wizard).to_be_visible()
            expect(wizard.get_by_role("button", name=re.compile(r"NoSQL document and sensor store"))).to_be_visible()
            wizard.get_by_role("button", name=re.compile(r"NoSQL document and sensor store")).click()
            wizard.get_by_role("button", name="Next: configure add-ons").click()
            wizard.get_by_role("button", name="Next: review").click()
            wizard.get_by_role("button", name="Save for this round").click()
            expect(page.get_by_role("dialog")).to_have_count(0)
            expect(main.get_by_role("status").filter(has_text="NoSQL document and sensor store saved for this round.")).to_be_visible()
            page.reload()
            page.wait_for_timeout(1300)
            page.get_by_role("link", name="Data hub", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            expect(main.locator('select[aria-label="Access to data"]')).to_have_value("least_privilege")
            expect(main.locator('select[aria-label="Recurring data-quality audit"]')).to_have_value("full")
            checks.append("it infrastructure: buy NoSQL; saving a plan keeps governance policy")

            # --- Instructor closes round 1 so the recurring audit produces its report ---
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

            # --- Data hub after round close: audit report and updated file-silo diagnostics ---
            page.reload()
            page.wait_for_timeout(1300)
            page.get_by_role("link", name="Data hub", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Latest data-quality audit", exact=True)).to_be_visible()
            expect(main.get_by_text("Round 1 · Full audit", exact=True)).to_be_visible()
            expect(main.get_by_text("Full audit: all 6 data areas checked.", exact=True)).to_be_visible()
            expect(main.get_by_text("First audit", exact=False).first).to_be_visible()
            expect(main.get_by_text("Suggested fix:", exact=False).first).to_be_visible()
            expect(main.get_by_text("Assign a vendor-master owner, clean duplicate supplier records and validate new vendors at entry.", exact=False)).to_be_visible()
            expect(main.get_by_text("Complete ", exact=False).first).to_be_visible()
            expect(main.get_by_text("Accurate ", exact=False).first).to_be_visible()
            expect(main.get_by_text("Unique ", exact=False).first).to_be_visible()
            poor = main.locator("section[aria-label='File-environment problems']").get_by_text("Poor security and privacy control", exact=True).locator("xpath=..")
            expect(poor).to_contain_text("Resolved")
            inflex = main.locator("section[aria-label='File-environment problems']").get_by_text("Inflexibility", exact=True).locator("xpath=..")
            expect(inflex).to_contain_text("Resolved")
            responsive.extend(no_overflow(page, "data hub audit report"))
            checks.append("data hub: deterministic audit report and file-silo updates after round close")

            # --- Dashboard and Debrief surface the audit findings ---
            page.get_by_role("link", name="Dashboard", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            expect(main.get_by_text("Latest data audit", exact=False).first).to_be_visible()
            expect(main.get_by_text("after round 1", exact=False).first).to_be_visible()
            checks.append("dashboard: latest data audit")

            page.get_by_role("link", name="Debrief", exact=True).click()
            page.wait_for_timeout(900)
            body = page.locator("body")
            expect(body.get_by_text("Data-quality audit", exact=False).first).to_be_visible()
            expect(body.get_by_text("Round 1 · Full audit", exact=False).first).to_be_visible()
            expect(body.get_by_text("Assign a vendor-master owner", exact=False).first).to_be_visible()
            checks.append("debrief: data-quality audit findings")
        except Exception:
            page.screenshot(path="/tmp/governance-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    extra_console_409 = diag["console_409"][diag["expected_auth_409"]:]
    diag["console_errors"].extend(extra_console_409)
    if diag["validation_422"] != 1:
        diag["http_errors"].append(f"expected exactly one deliberate 422 validation refusal, saw {diag['validation_422']}")
    extra_console_422 = diag["console_422"][diag["validation_422"]:]
    diag["console_errors"].extend(extra_console_422)
    diagnostics = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    if diagnostics:
        raise SystemExit("browser diagnostics were not clean: " + repr(diagnostics[:5]))
    print("governance proof passed")
    print(f"{len(checks)} checks, {len(responsive)} responsive measurements, clean diagnostics")
    for row in checks:
        print("·", row)


if __name__ == "__main__":
    main()
