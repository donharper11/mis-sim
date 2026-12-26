"""Prove the rival-company baseline screens on Section C, as M2-301.

Checks the sparse tabbed Dashboard (Scorecard, Performance by unit, Industry), the
four-strategy Strategy screen, Applications, Training, Rollout and IT infrastructure.
Does not know production ports. The password is read from the seed source and not printed.
"""
from __future__ import annotations

import ast
import os
import re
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
        # Dashboard · Scorecard tab (default): sparse meters and big numbers
        expect(main_body.get_by_role("tab", name="Scorecard", exact=True)).to_have_attribute("aria-selected", "true")
        expect(main_body.get_by_role("tab", name="Performance", exact=True)).to_be_visible()
        expect(main_body.get_by_role("tab", name="Industry", exact=True)).to_be_visible()
        for text in ("Performance index", "Four perspectives, weighted", "33.8", "Financial", "Customer",
                     "Internal", "Learning and growth", "$15,000,000", "5.2%", "Production yield", "88.0%",
                     "On-time delivery", "82.0%", "The result appears when the round closes."):
            expect(main_body.get_by_text(text).first).to_be_visible()
        for removed in ("Ampfield Energy today", "Every rival starts from the same inherited battery company.",
                        "Estate pulse", "Company snapshot", "What we inherited"):
            expect(main_body.get_by_text(removed)).to_have_count(0)

        # Dashboard · Performance tab: grouped by functional unit
        main_body.get_by_role("tab", name="Performance", exact=True).click()
        for text in ("Performance by functional unit", "Round 0 opening values by unit", "Inbound logistics",
                     "Operations", "Outbound logistics", "Sales and marketing", "Service", "Human resources",
                     "Technology", "Procurement", "Production yield", "Accounts payable match rate",
                     "Inventory record accuracy"):
            expect(main_body.get_by_text(text).first).to_be_visible()
        expect(main_body.get_by_text("Where each measure starts")).to_have_count(0)
        expect(main_body.get_by_text("Where the money goes")).to_have_count(0)

        # Dashboard · Industry tab: share visual and board
        main_body.get_by_role("tab", name="Industry", exact=True).click()
        for text in ("Market share", "Industry board", "Meridian Energy Group", "Atlas Power Cells",
                     "16.7%", "33.3%", "Baseline", "your share"):
            expect(main_body.get_by_text(text).first).to_be_visible()

        # Strategy shows all four strategies and a save action, without the old hero
        page.get_by_role("link", name="Strategy", exact=True).click()
        expect(page.get_by_role("heading", name="Strategy", exact=True)).to_be_visible()
        for text in ("Cost Leadership", "Differentiation", "Customer and Supplier Intimacy", "Focus Strategy",
                     "Current strategy:", "Win by running the lowest-cost battery operation",
                     "The four scorecard perspectives stay equally weighted", "Save strategy"):
            expect(page.locator("main").first.get_by_text(text).first).to_be_visible()
        for removed in ("Strategy assigned", "Choosing another one does not change the result.", "How the firm is scored"):
            expect(page.locator("main").first.get_by_text(removed)).to_have_count(0)

        # Applications: dual landing cards, View Existing list, wide inherited modal and demo entry
        page.get_by_role("link", name="Applications", exact=True).click()
        expect(page.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
        main = page.locator("main").first
        for text in ("View existing applications", "Add a new application", "Watch a vendor demo",
                     "These demos do not change the firm score."):
            expect(main.get_by_text(text, exact=False).first).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing applications")).click()
        expect(main.get_by_role("heading", name="View existing applications", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new application")).first).to_be_visible()
        for text in ("Sage 300", "Microsoft Excel and Access", "Inherited"):
            expect(main.get_by_text(text, exact=False).first).to_be_visible()
        main.get_by_role("button", name=re.compile(r"Sage 300")).first.click()
        dialog = page.get_by_role("dialog")
        expect(dialog).to_be_visible()
        assert dialog.bounding_box()["width"] >= 900, "decision modal is not wide enough to read"
        for text in ("System", "Vendor", "Used for", "Inherited at Round 0"):
            expect(dialog.get_by_text(text, exact=False).first).to_be_visible()
        dialog.get_by_role("button", name="Close", exact=True).click()

        # Training: dual landing cards, workforce context, sample lesson and View Existing programs
        page.get_by_role("link", name="Training", exact=True).click()
        expect(page.get_by_role("heading", name="Training", exact=True)).to_be_visible()
        main = page.locator("main").first
        for text in ("View existing training programs", "Add a new training program", "Workforce today",
                     "Training coverage", "People and system users by unit", "614", "273", "0.0%",
                     "No formal training programs yet: learning is on the job and spreadsheet-based.",
                     "This lesson is yours. It does not change the firm score.", "Try the sample lesson"):
            expect(main.get_by_text(text, exact=False).first).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing training programs")).click()
        expect(main.get_by_role("heading", name="View existing training programs", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new training program")).first).to_be_visible()
        expect(main.get_by_text("Inherited on-the-job learning", exact=False).first).to_be_visible()

        # Rollout: new systems only; inherited estate is not a rollout plan and Add is not offered.
        page.get_by_role("link", name="Rollout", exact=True).click()
        expect(page.get_by_role("heading", name="Rollout", exact=True)).to_be_visible()
        main = page.locator("main").first
        for text in ("View existing rollout plans", "Review rollout plans for applications and IT infrastructure"):
            expect(main.get_by_text(text, exact=False).first).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Plan a new rollout")).first).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing rollout plans")).click()
        expect(main.get_by_role("heading", name="View existing rollout plans", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Plan a new rollout")).first).to_be_visible()
        expect(main.get_by_text("No rollout plans yet.", exact=False).first).to_be_visible()
        for inherited_card in ("Dell PowerEdge servers", "Sage 300", "Perimeter firewall", "Microsoft Exchange email"):
            expect(main.get_by_role("button", name=re.compile(inherited_card))).to_have_count(0)

        # IT infrastructure: dual landing cards, estate list, no unit/user/data tables
        page.get_by_role("link", name="IT infrastructure", exact=True).click()
        expect(page.get_by_role("heading", name="IT infrastructure", exact=True)).to_be_visible()
        main = page.locator("main").first
        for text in ("View existing infrastructure", "Add a new infrastructure"):
            expect(main.get_by_text(text, exact=False).first).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing infrastructure")).click()
        expect(main.get_by_role("heading", name="View existing infrastructure", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new infrastructure")).first).to_be_visible()
        for text in ("Dell PowerEdge servers", "Windows Server 2019", "HP EliteDesk desktop PCs",
                     "Company Android phones", "Automated assembly line and 2 robot cells", "Perimeter firewall",
                     "Microsoft Exchange email", "SQL Server 2016"):
            expect(main.get_by_text(text, exact=False).first).to_be_visible()
        for app_copy in ("Sage 300", "Microsoft Excel and Access"):
            expect(main.get_by_text(app_copy, exact=True)).to_have_count(0)
        main.get_by_role("button", name=re.compile(r"Dell PowerEdge servers")).first.click()
        dialog = page.get_by_role("dialog")
        expect(dialog).to_be_visible()
        assert dialog.bounding_box()["width"] >= 900, "infrastructure modal is not wide enough to read"
        dialog.get_by_role("button", name="Close", exact=True).click()
        for removed_heading in ("Units and system users", "Data areas"):
            expect(main.get_by_role("heading", name=removed_heading, exact=True)).to_have_count(0)
        for removed_text in ("Inbound logistics", "Vendor master"):
            expect(main.get_by_text(removed_text)).to_have_count(0)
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
