"""Open the twelve designed screens on a disposable Vite. Does not know production ports."""
from __future__ import annotations

import ast
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]


def student_password() -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    mod = ast.parse(src)
    for node in ast.walk(mod):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
        if name != "hash_password" or not node.args:
            continue
        arg = node.args[0]
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    raise SystemExit("student password literal was not found")


def login(page, student_id: str, password: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_label("Student ID").fill(student_id)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_function("() => location.pathname !== '/login'")


def sign_out(page) -> None:
    page.get_by_role("button", name="Sign out").click()
    page.wait_for_url("**/login")


def main() -> None:
    password = student_password()
    screens = [
        ("Dashboard", "Dashboard"),
        ("Inbox", "Inbox"),
        ("Research", "Research"),
        ("Strategy", "Strategy"),
        ("IT infrastructure", "IT infrastructure"),
        ("IT Lab", "IT Lab"),
        ("Applications", "Applications"),
        ("Training", "Training"),
        ("Rollout", "Rollout"),
        ("IT Powerhouse", "IT Powerhouse"),
        ("Marketplace", "Marketplace"),
        ("Data hub", "Data hub"),
    ]
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda err: errors.append(str(err)))
        login(page, "M2-101", password)
        expect(page.get_by_text("MIS Simulation", exact=True)).to_be_visible()
        expect(page.get_by_text("MIS-BNBU")).to_have_count(0)
        expect(page.get_by_role("link", name="Strategy")).to_be_visible()
        sign_out(page)

        login(page, "M2-301", password)
        expect(page.get_by_text("MIS-BNBU")).to_be_visible()
        expect(page.get_by_role("navigation", name="Simulation screens")).to_be_visible()
        expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
        top = page.locator(".topbar")
        expect(top).to_contain_text("Round 1 of 10")
        expect(top).not_to_contain_text("Team Volt")
        expect(top).not_to_contain_text("$1.80M")
        expect(top).to_contain_text("Decisions lock Open")
        expect(top).not_to_contain_text("Fri 17:00")
        for link, title in screens:
            name = re.compile(r"^Inbox") if link == "Inbox" else link
            page.get_by_role("navigation", name="Simulation screens").get_by_role("link", name=name, exact=link != "Inbox").click()
            expect(page.get_by_role("heading", name=title, exact=True).first).to_be_visible()
        stayed = page.url
        page.get_by_role("link", name="People & agents").click()
        if page.url != stayed:
            raise SystemExit(f"People link left the designed screens: {page.url}")
        expect(page.get_by_role("heading", name="Data hub", exact=True)).to_be_visible()
        page.screenshot(path="/tmp/design-dashboard.png", full_page=False)
        page.get_by_role("link", name="Marketplace", exact=True).click()
        expect(page.get_by_role("heading", name="Marketplace", exact=True)).to_be_visible()
        page.screenshot(path="/tmp/design-market.png", full_page=False)
        page.get_by_role("link", name="Strategy", exact=True).click()
        expect(page.get_by_role("heading", name="Strategy", exact=True)).to_be_visible()
        page.screenshot(path="/tmp/design-strategy.png", full_page=False)
        sign_out(page)
        expect(page.get_by_role("button", name="Sign in")).to_be_visible()
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("designed screens proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"designed screens proof failed: {exc}", file=sys.stderr)
        raise
