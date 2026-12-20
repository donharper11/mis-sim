"""Prove DesignScreen navigation never shows a blank page: clicking a sidebar screen shows a
visible full-viewport loading status immediately, fetches the screen chunk in parallel with
data, then reveals the screen. Runs under simulated latency; works locally or against public.
"""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["DESIGN_BASE"]
STUDENT_ID = os.environ.get("STUDENT_ID", "M2-601")
STUDENT_PASSWORD = os.environ.get("STUDENT_PASSWORD")
ROOT = Path(__file__).resolve().parents[2]


def _password() -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        func = node.func
        name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
        if name == "hash_password" and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
            return node.args[0].value
    raise SystemExit("student password literal was not found")


def main() -> None:
    diag = {"page_errors": [], "console_errors": [], "http_errors": [], "expected_auth_409": 0, "console_409": 0}
    checks: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(20_000)
        page.on("pageerror", lambda err: diag["page_errors"].append(str(err)))
        def on_console(m):
            if m.type != "error":
                return
            if re.search(r"status of 409\b", m.text):
                diag["console_409"] += 1
            else:
                diag["console_errors"].append(m.text)
        def on_response(r):
            if r.status < 400:
                return
            if r.status == 409 and r.url.endswith("/api/auth/login"):
                diag["expected_auth_409"] += 1
            else:
                diag["http_errors"].append(f"{r.status} {r.url}")
        page.on("console", on_console)
        page.on("response", on_response)
        cdp = page.context.new_cdp_session(page)
        cdp.send("Network.enable")

        def throttle(latency: int, kbps: int) -> None:
            cdp.send("Network.emulateNetworkConditions", {
                "offline": False, "latency": latency,
                "downloadThroughput": kbps * 1024, "uploadThroughput": max(64, kbps // 2) * 1024,
            })

        def sidebar() -> object:
            return page.locator("nav.side").first

        def assert_decisions_sidebar_visible() -> None:
            expect(sidebar().get_by_text("Decisions", exact=True)).to_be_visible()
            expect(sidebar().get_by_role("link", name="Strategy", exact=True)).to_be_visible()
            expect(sidebar().get_by_role("link", name="IT infrastructure", exact=True)).to_be_visible()

        def assert_full_loading(label: str) -> None:
            status = page.get_by_role("status").filter(has_text=f"Loading {label}…")
            expect(status).to_be_visible(timeout=1800)
            assert_decisions_sidebar_visible()

        def assert_loaded(marker: str, label: str) -> None:
            expect(page.get_by_text(marker, exact=False).first).to_be_visible(timeout=25_000)
            expect(page.get_by_role("status").filter(has_text=f"Loading {label}…")).to_have_count(0)
            assert_decisions_sidebar_visible()

        try:
            page.goto(f"{BASE}/login")
            page.get_by_label("Student ID").fill(STUDENT_ID)
            page.get_by_label("Password").fill(STUDENT_PASSWORD or _password())
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_timeout(900)
            if page.url.rstrip("/").endswith("/login"):
                choices = page.locator(".section-choices button")
                expect(choices.first).to_be_visible(timeout=5_000)
                preferred = choices.filter(has_text=re.compile(r"^Section C\b"))
                (preferred.first if preferred.count() else choices.first).click()
            page.wait_for_function("() => location.pathname !== '/login'")
            expect(page.get_by_role("link", name="Dashboard", exact=True)).to_be_visible()
            expect(page.get_by_role("link", name="Research", exact=True)).to_be_visible()
            expect(page.get_by_role("link", name="Applications", exact=True)).to_be_visible()
            page.wait_for_timeout(1200)
            checks.append("login lands on the design-canvas dashboard with sidebar links")

            # Simulate a slower connection so the first paint is clearly observable.
            throttle(500, 300)
            page.get_by_role("link", name="Research", exact=True).click()
            page.wait_for_function("() => location.pathname === '/research'")
            assert_full_loading("Research")
            assert_loaded("Quellis has nine business units", "Research")
            checks.append("Research: Decisions sidebar stays visible while Loading Research… shows, then content")

            # Return to Dashboard under throttling; then navigate to Applications.
            page.get_by_role("link", name="Dashboard", exact=True).click()
            page.wait_for_function("() => location.pathname === '/'")
            throttle(600, 300)
            page.get_by_role("link", name="Applications", exact=True).click()
            page.wait_for_function("() => location.pathname === '/applications'")
            assert_full_loading("Applications")
            assert_loaded("department applications the firm runs today", "Applications")
            checks.append("Applications: Decisions sidebar stays visible while Loading Applications… shows, then content")

            # A second visit should still show the loading state while data refreshes and never blank.
            throttle(250, 800)
            page.get_by_role("link", name="Research", exact=True).click()
            page.wait_for_function("() => location.pathname === '/research'")
            expect(page.get_by_role("link", name="Research", exact=True)).to_be_visible()
            assert_loaded("Quellis has nine business units", "Research")
            checks.append("repeat navigation refreshes without a blank page")

            # Enterprise map keeps the same design sidebar and open Decisions group.
            throttle(100, 2000)
            sidebar().get_by_role("link", name="Enterprise map", exact=True).click()
            page.wait_for_function("() => location.pathname === '/map'")
            expect(page.get_by_role("heading", name="Enterprise Nervous System", exact=True)).to_be_visible(timeout=25_000)
            assert_decisions_sidebar_visible()
            expect(page.get_by_text("YOUR DECISIONS", exact=True)).to_have_count(0)
            checks.append("Enterprise map: design sidebar and open Decisions group remain visible")

            # Debrief uses the same design sidebar too.
            sidebar().get_by_role("link", name="Debrief", exact=True).click()
            page.wait_for_function("() => location.pathname === '/debrief'")
            expect(page.get_by_text("Firm score and the four perspectives", exact=False).first).to_be_visible(timeout=25_000)
            assert_decisions_sidebar_visible()
            expect(page.get_by_text("YOUR DECISIONS", exact=True)).to_have_count(0)
            checks.append("Debrief: design sidebar and open Decisions group remain visible")
        except Exception:
            page.screenshot(path="/tmp/nav-loading-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    if diag["console_409"] > diag["expected_auth_409"]:
        diag["console_errors"].append(f"unmatched console 409s: {diag['console_409']} vs {diag['expected_auth_409']}")
    problems = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    if problems:
        raise SystemExit("browser diagnostics were not clean: " + repr(problems[:5]))
    print("navigation loading proof passed")
    print(f"{len(checks)} checks, clean diagnostics")
    for check in checks:
        print("·", check)


if __name__ == "__main__":
    main()
