"""Prove pack 0.8.0 Chapter 2 restored Inbox, management levels, requests and personas.

Fresh Section O on a disposable SQLite database. Checks restored Inbox navigation and
badge, level-tagged authored requests, structured response save/reload with optional
non-scoring note, grounded persona fallback narration, round-by-round arrival, all three
management levels across rounds, Debrief response history, and responsive layout.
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


def close_round(staff, from_round: int) -> None:
    staff.get_by_role("link", name="Round control").click()
    section_select = staff.locator("section[aria-labelledby='rc-course-heading'] select").last
    expect(section_select.locator("option", has_text=re.compile(r"^O -- "))).to_have_count(1)
    section_select.select_option(value=section_select.locator("option", has_text=re.compile(r"^O -- ")).get_attribute("value"))
    expect(staff.get_by_text(f"{from_round} of 10", exact=True)).to_be_visible()
    staff.get_by_role("button", name="Lock all").click()
    expect(staff.get_by_text("All teams locked.")).to_be_visible()
    staff.get_by_role("button", name="Advance round").click()
    expect(staff.get_by_text("Round advanced.")).to_be_visible()
    expect(staff.get_by_text(f"{from_round + 1} of 10", exact=True)).to_be_visible()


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


def open_inbox(page, main) -> None:
    link = page.get_by_role("link", name=re.compile(r"^Inbox"))
    expect(link).to_be_visible()
    link.click()
    page.wait_for_function("() => location.pathname === '/inbox'")
    page.wait_for_timeout(900)
    expect(main.get_by_role("heading", name="Inbox", exact=True)).to_be_visible()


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
            main = page.locator("main").first
            # Inbox nav is restored for 0.8.0 and carries a live badge.
            inbox_link = page.get_by_role("link", name=re.compile(r"^Inbox"))
            expect(inbox_link).to_be_visible()
            expect(inbox_link.locator(".badge")).to_have_text("1")
            inbox_link.click()
            page.wait_for_function("() => location.pathname === '/inbox'")
            page.wait_for_timeout(1000)
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Inbox", exact=True)).to_be_visible()
            expect(main.get_by_text("Laudon ch. 2", exact=True)).to_be_visible()
            levels = main.locator('[aria-label="Management levels"]')
            expect(levels.get_by_text("Operational", exact=True)).to_be_visible()
            expect(levels.get_by_text("TPS", exact=True)).to_be_visible()
            expect(levels.get_by_text("Tactical", exact=True)).to_be_visible()
            expect(levels.get_by_text("MIS / DSS", exact=True)).to_be_visible()
            expect(levels.get_by_text("Strategic", exact=True)).to_be_visible()
            expect(levels.get_by_text("ESS", exact=True)).to_be_visible()
            expect(main.get_by_text("Stock count mismatch on the dock", exact=True).first).to_be_visible()
            expect(main.get_by_text("Tom Becker · Outbound Logistics Manager", exact=True)).to_be_visible()
            expect(main.get_by_text("Variance report does not explain the margin gap", exact=False)).to_have_count(0)
            expect(main.get_by_role("heading", name="Stock count mismatch on the dock", exact=True)).to_be_visible()
            expect(main.get_by_text("The morning count shows battery modules missing from two bins.", exact=False)).to_be_visible()
            checks.append("inbox: restored nav, badge, levels and round 1 request")

            # Save response with optional note; it is pending until the round closes.
            save = main.get_by_role("button", name="Save response")
            expect(save).to_be_visible()
            expect(save).to_have_attribute("aria-disabled", "true")
            main.get_by_role("radio", name=re.compile("Recount the two bins tonight")).click()
            expect(main.get_by_role("radio", name=re.compile("Recount the two bins tonight"))).to_have_attribute("aria-checked", "true")
            main.get_by_label("Optional note").fill("Dock team will recount both bins tonight.")
            expect(save).to_have_attribute("aria-disabled", "false")
            save.click()
            expect(main.get_by_text("Response saved for round 1. It applies when the round closes.")).to_be_visible()
            expect(main.get_by_text("Your saved response", exact=True)).to_be_visible()
            expect(main.get_by_text("Recount the two bins tonight", exact=True).first).to_be_visible()
            checks.append("inbox: structured response saved with non-scoring note")

            # Pending response and note persist across reload; Ask persona uses authored fallback.
            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first
            expect(main.get_by_text("Your saved response", exact=True)).to_be_visible()
            expect(main.get_by_label("Optional note")).to_have_value("Dock team will recount both bins tonight.")
            expect(main.get_by_text("0 open · 1 saved · 0 answered", exact=True)).to_be_visible()
            main.get_by_role("button", name="Ask Tom for context").click()
            reply = main.get_by_role("region", name="Persona reply")
            expect(reply).to_be_visible()
            expect(reply.get_by_text("Tom Becker", exact=False).first).to_be_visible()
            expect(reply.get_by_text("Pick lists must match the pallet", exact=False).first).to_be_visible()
            expect(reply.get_by_text("authored fallback (AI off)", exact=False).first).to_be_visible()
            expect(reply.get_by_text("does not change the score", exact=False).first).to_be_visible()
            checks.append("inbox: pending persistence and grounded persona fallback")

            # Level filters work before the next request arrives.
            main.get_by_role("button", name="Tactical", exact=True).click()
            expect(main.get_by_text("No requests match this filter.", exact=True)).to_be_visible()
            main.get_by_role("button", name="All", exact=True).click()
            expect(main.get_by_text("Stock count mismatch on the dock", exact=True).first).to_be_visible()
            responsive.extend(no_overflow(page, "inbox round 2 pending"))

            staff = browser.new_page(viewport={"width": 1440, "height": 1000})
            staff.set_default_timeout(25_000)
            watch(staff, "instructor", diag)
            login_staff(staff, staff_password)
            close_round(staff, 1)
            checks.append("instructor closed round 1")

            # Round 2: operational answer applied, tactical request arrives.
            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first
            expect(main.get_by_text("Variance report does not explain the margin gap", exact=True).first).to_be_visible()
            expect(main.get_by_text("Stock count mismatch on the dock", exact=True).first).to_be_visible()
            expect(main.get_by_text("Answered 1", exact=False)).to_be_visible()
            expect(main.get_by_role("heading", name="Variance report does not explain the margin gap", exact=True)).to_be_visible()
            expect(main.get_by_text("Grace Liu", exact=False).first).to_be_visible()
            expect(main.get_by_text("Tactical · MIS / DSS", exact=True)).to_be_visible()
            main.get_by_role("radio", name=re.compile("Reconcile purchasing and plant records")).click()
            main.get_by_label("Optional note").fill("Trace the top variance lines.")
            main.get_by_role("button", name="Save response").click()
            expect(main.get_by_text("Response saved for round 2. It applies when the round closes.")).to_be_visible()
            checks.append("inbox: round 2 tactical request answered")
            close_round(staff, 2)
            checks.append("instructor closed round 2")

            # Round 3: strategic request arrives.
            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Board asks for a portfolio risk review", exact=True)).to_be_visible()
            expect(main.get_by_text("Strategic · ESS", exact=True)).to_be_visible()
            expect(main.get_by_text("Victor Hale", exact=False).first).to_be_visible()
            main.get_by_role("radio", name=re.compile("Publish a board risk register with named owners")).click()
            main.get_by_label("Optional note").fill("Named owners and review dates.")
            main.get_by_role("button", name="Save response").click()
            expect(main.get_by_text("Response saved for round 3. It applies when the round closes.")).to_be_visible()
            checks.append("inbox: round 3 strategic request answered")
            close_round(staff, 3)
            staff.close()
            checks.append("instructor closed round 3")

            # Debrief shows all three levels and real response effects.
            page.reload()
            page.wait_for_timeout(1200)
            page.get_by_role("link", name="Debrief", exact=True).click()
            page.wait_for_timeout(1100)
            main = page.locator("main").first
            responses = main.get_by_role("region", name="Inbox responses")
            expect(responses).to_be_visible()
            expect(responses.get_by_text("3 answered", exact=True)).to_be_visible()
            expect(responses.get_by_text("Round 1 · Stock count mismatch on the dock", exact=True)).to_be_visible()
            expect(responses.get_by_text("Operational · TPS", exact=True)).to_be_visible()
            expect(responses.get_by_text("Recount the two bins tonight", exact=True)).to_be_visible()
            expect(responses.get_by_text("Note (non-scoring): Dock team will recount both bins tonight.", exact=False)).to_be_visible()
            expect(responses.get_by_text("Round 2 · Variance report does not explain the margin gap", exact=True)).to_be_visible()
            expect(responses.get_by_text("Tactical · MIS / DSS", exact=True)).to_be_visible()
            expect(responses.get_by_text("Round 3 · Board asks for a portfolio risk review", exact=True)).to_be_visible()
            expect(responses.get_by_text("Strategic · ESS", exact=True)).to_be_visible()
            expect(responses.get_by_text("Publish a board risk register with named owners", exact=True)).to_be_visible()
            checks.append("debrief: operational, tactical and strategic responses visible")
            responsive.extend(no_overflow(page, "debrief inbox responses"))

            # Inbox is reachable from the Debrief navigation too and has round 4 arrived.
            inbox_link = page.get_by_role("link", name=re.compile(r"^Inbox"))
            expect(inbox_link).to_be_visible()
            inbox_link.click()
            page.wait_for_function("() => location.pathname === '/inbox'")
            page.wait_for_timeout(1000)
            main = page.locator("main").first
            expect(main.get_by_text("Training records do not match the floor", exact=True).first).to_be_visible()
            responsive.extend(no_overflow(page, "inbox round 4"))
            checks.append("inbox: restored navigation from Debrief and round 4 arrival")
        except Exception:
            page.screenshot(path="/tmp/inbox-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    extra_console_409 = diag["console_409"][diag["expected_auth_409"]:]
    diag["console_errors"].extend(extra_console_409)
    diagnostics = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    if diagnostics:
        raise SystemExit("browser diagnostics were not clean: " + repr(diagnostics[:5]))
    print("inbox proof passed")
    print(f"{len(checks)} checks, {len(responsive)} responsive measurements, clean diagnostics")
    for row in checks:
        print("·", row)


if __name__ == "__main__":
    main()
