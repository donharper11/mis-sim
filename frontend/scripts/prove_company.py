"""Prove the rival-company baseline and industry board on Section C, as M2-301.

Checks the inherited company view on Dashboard, the live industry board, and the inherited
estate on IT infrastructure. Does not know production ports. The password is read from the
seed source and not printed.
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
        for text in ("Every rival starts from the same inherited battery company.", "$15,000,000", "5.2%",
                     "$1,500,000", "Industry board", "Meridian Energy Group", "Atlas Power Cells", "16.7%",
                     "33.3%", "Baseline"):
            expect(main_body.get_by_text(text).first).to_be_visible()

        page.get_by_role("link", name="IT infrastructure", exact=True).click()
        expect(page.get_by_role("heading", name="IT infrastructure", exact=True)).to_be_visible()
        expect(page.get_by_text("Legacy server room", exact=True)).to_be_visible()
        for text in ("Inherited estate", "Sage 300", "Dell PowerEdge servers", "Windows Server 2019",
                     "SQL Server 2016", "Microsoft Excel and Access", "Inbound logistics", "Vendor master"):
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
