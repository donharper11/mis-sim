"""Prove the rival-company baseline screens on Section C, as M2-301.

Checks the tabbed Dashboard (Overview, Performance, Industry), Strategy, Applications,
Training, Rollout and IT infrastructure all show the inherited Round-0 company data.
Does not know production ports. The password is read from the seed source and not printed.
"""
from __future__ import annotations

import ast
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]
ACTIVE_NAV = ["Dashboard", "Research", "Strategy", "IT infrastructure", "Applications", "Training", "Rollout",
              "Marketplace", "Data hub"]
INACTIVE_NAV = ["Inbox", "IT Lab", "IT Powerhouse", "People & agents"]


def student_password() -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    mod = ast.parse(src)
    for node in ast.walk(mod):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        func = node.func
        name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
        if name != "hash_password":
            continue
        arg = node.args[0]
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    raise SystemExit("student password literal was not found")


def main() -> None:
    password = student_password()
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(20000)
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(f"{BASE}/login")
        page.get_by_label("Student ID").fill("M2-301")
        page.get_by_label("Password").fill(password)
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_function("() => location.pathname !== '/login'")

        nav = page.get_by_role("navigation", name="Simulation screens")
        for label in ACTIVE_NAV:
            expect(nav.get_by_role("link", name=label, exact=True)).to_be_visible()
        for label in INACTIVE_NAV:
            expect(nav.get_by_role("link", name=label, exact=True)).to_have_count(0)
        top = page.locator(".topbar")
        expect(top).to_contain_text("Battery manufacturing")
        expect(top).to_contain_text("Cost Leadership")
        expect(top).to_contain_text("Round 1 of 10")
        expect(top).not_to_contain_text("Team Volt")

        main_body = page.locator("main").first
        # Dashboard · Overview tab (default)
        for text in ("Ampfield Energy today", "Company snapshot", "Estate pulse", "What we inherited",
                     "Every rival starts from the same inherited battery company.", "$15,000,000", "5.2%",
                     "$100 per kWh", "$50 per kWh", "Legacy server room", "10 inherited systems", "Production yield"):
            expect(main_body.get_by_text(text).first).to_be_visible()
        expect(main_body.get_by_role("tab", name="Overview", exact=True)).to_have_attribute("aria-selected", "true")

        # Dashboard · Performance tab: meters, cost bars and trend placeholder
        main_body.get_by_role("tab", name="Performance", exact=True).click()
        for text in ("Where each measure starts", "Where the money goes", "Round trend", "Operating cost base",
                     "$14.22M", "Operating profit", "$0.78M",
                     "No closed round yet. The firm-score and revenue trend appears here after round 1 closes."):
            expect(main_body.get_by_text(text).first).to_be_visible()

        # Dashboard · Industry tab: share visual and board
        main_body.get_by_role("tab", name="Industry", exact=True).click()
        for text in ("Market share", "Industry board", "Meridian Energy Group", "Atlas Power Cells",
                     "16.7%", "33.3%", "Baseline", "your share"):
            expect(main_body.get_by_text(text).first).to_be_visible()

        # Strategy shows the pack brief, focus KPI meters and scorecard weights
        page.get_by_role("link", name="Strategy", exact=True).click()
        expect(page.get_by_role("heading", name="Strategy", exact=True)).to_be_visible()
        for text in ("Cost Leadership", "Win by running the lowest-cost battery operation",
                     "How the firm is scored", "Production yield", "88.0%",
                     "Choosing another one does not change the result."):
            expect(page.locator("main").first.get_by_text(text).first).to_be_visible()

        # Applications shows the inherited business systems above the vendor demo entry
        page.get_by_role("link", name="Applications", exact=True).click()
        expect(page.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
        for text in ("Systems in use today", "Sage 300", "Microsoft Excel and Access", "Live since Round 0",
                     "Watch a vendor demo"):
            expect(page.locator("main").first.get_by_text(text).first).to_be_visible()

        # Training shows the inherited workforce and 0% formal coverage
        page.get_by_role("link", name="Training", exact=True).click()
        expect(page.get_by_role("heading", name="Training", exact=True)).to_be_visible()
        for text in ("Workforce today", "Training coverage", "People and system users by unit", "614", "273",
                     "0.0%", "No formal training programs yet: learning is on the job and spreadsheet-based."):
            expect(page.locator("main").first.get_by_text(text).first).to_be_visible()

        # Rollout shows the systems already live since Round 0 and the empty new-rollout state
        page.get_by_role("link", name="Rollout", exact=True).click()
        expect(page.get_by_role("heading", name="Rollout", exact=True)).to_be_visible()
        for text in ("Live since Round 0", "10 inherited systems are already in production",
                     "This round's rollouts", "Systems you save on the Marketplace appear here.", "Sage 300"):
            expect(page.locator("main").first.get_by_text(text).first).to_be_visible()

        # IT infrastructure shows the platform and coloured estate cards
        page.get_by_role("link", name="IT infrastructure", exact=True).click()
        expect(page.get_by_role("heading", name="IT infrastructure", exact=True)).to_be_visible()
        expect(page.get_by_text("Legacy server room", exact=True)).to_be_visible()
        for text in ("Round 0 estate online", "Inherited estate", "Sage 300", "Dell PowerEdge servers",
                     "Windows Server 2019", "SQL Server 2016", "Microsoft Excel and Access", "Inbound logistics",
                     "Vendor master"):
            expect(page.locator("main").first.get_by_text(text).first).to_be_visible()
        expect(page.get_by_text("This case does not include that exercise.")).to_have_count(0)
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url("**/login")
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("company baseline proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"company baseline proof failed: {exc}", file=sys.stderr)
        raise
