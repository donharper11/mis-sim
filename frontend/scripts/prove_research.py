"""Open Research as M2-301 and read the case briefs and walks.

Does not know production ports. The password is read from the seed source and not printed.
Spotting a problem is saved for that student and is read back after reload.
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
UNITS = [
    "Inbound logistics",
    "Operations",
    "Outbound logistics",
    "Sales and marketing",
    "Service",
    "Procurement",
    "Technology",
    "Human resources",
    "Firm infrastructure (finance)",
]
WALKS = ["Procure-to-pay", "Plan-to-produce", "Order-to-cash", "Issue-to-resolve"]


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


def main() -> None:
    password = student_password()
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(20000)
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(f"{BASE}/login")
        page.get_by_label("Student ID").fill("M2-301")
        page.get_by_label("Password").fill(password)
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_function("() => location.pathname !== '/login'")
        page.get_by_role("link", name="Research", exact=True).click()
        expect(page.get_by_role("heading", name="Research", exact=True)).to_be_visible()
        expect(page.get_by_text("Team Volt")).to_have_count(0)
        expect(page.get_by_text("Request an interview")).to_have_count(0)
        expect(page.get_by_text("4 processes")).to_be_visible()
        page.get_by_role("button", name=re.compile(r"Unit profiles")).click()
        expect(page.get_by_role("heading", name="Unit profiles", exact=True)).to_be_visible()
        expect(page.get_by_text("Priorities known")).to_have_count(0)
        expect(page.get_by_text("Team Volt")).to_have_count(0)
        for name in UNITS:
            expect(page.get_by_role("button", name=name, exact=True)).to_be_visible()
        inbound = page.get_by_role("row", name=re.compile(r"Inbound logistics"))
        expect(inbound).to_contain_text("36")
        expect(inbound).not_to_contain_text("60")
        expect(page.get_by_role("row", name=re.compile(r"Human resources"))).to_contain_text("No named head")
        page.get_by_role("button", name="Human resources", exact=True).click()
        dialog = page.get_by_role("dialog", name="Unit profile")
        expect(dialog).to_contain_text("No named head")
        expect(dialog).to_contain_text("This unit has no step in the four process walks.")
        expect(dialog.get_by_role("button", name=re.compile(r"Interview"))).to_have_count(0)
        dialog.get_by_role("button", name="Close", exact=True).click()
        expect(dialog).to_be_hidden()
        page.get_by_role("button", name="Inbound logistics", exact=True).click()
        dialog = page.get_by_role("dialog", name="Unit profile")
        expect(dialog).to_contain_text("Receive, store and issue materials")
        expect(dialog).to_contain_text("Inventory record accuracy")
        expect(dialog).to_contain_text("36 staff")
        dialog.get_by_role("button", name="Close", exact=True).click()
        page.get_by_role("button", name="← Back").click()
        page.get_by_role("button", name=re.compile(r"Walk a process")).click()
        expect(page.get_by_role("heading", name="Process walk: Procure-to-pay")).to_be_visible()
        expect(page.get_by_text("36 staff")).to_be_visible()
        expect(page.get_by_text("Team Volt")).to_have_count(0)
        for name in WALKS:
            expect(page.get_by_role("button", name=name, exact=True)).to_be_visible()
        page.get_by_role("button", name="Plan-to-produce", exact=True).click()
        expect(page.get_by_role("heading", name="Process walk: Plan-to-produce")).to_be_visible()
        expect(page.get_by_text("The drawn rooms on this screen are only for procure-to-pay and order-to-cash.")).to_be_visible()
        page.get_by_role("button", name="Issue-to-resolve", exact=True).click()
        expect(page.get_by_role("heading", name="Process walk: Issue-to-resolve")).to_be_visible()
        page.get_by_role("button", name="Order-to-cash", exact=True).click()
        expect(page.get_by_role("heading", name="Process walk: Order-to-cash")).to_be_visible()
        page.get_by_role("button", name="Procure-to-pay", exact=True).click()
        page.get_by_role("tab", name="3 · Walk the floor").click()
        spot = page.get_by_role("button", name=re.compile(r"Need 6,000 kg"))
        spot.click()
        expect(spot).to_have_attribute("aria-pressed", "true")
        page.get_by_role("button", name="Check this stop").click()
        expect(page.get_by_text("Saved for you. This does not change the firm score.")).to_be_visible()
        page.reload()
        page.get_by_role("link", name="Research", exact=True).click()
        page.get_by_role("button", name=re.compile(r"Walk a process")).click()
        page.get_by_role("tab", name="3 · Walk the floor").click()
        spot = page.get_by_role("button", name=re.compile(r"Need 6,000 kg"))
        expect(spot).to_have_attribute("aria-pressed", "true")
        expect(page.get_by_text(re.compile(r"Problem spotted|Missed|False alarm|Fine")).first).to_be_visible()
        expect(page.get_by_text("Team Volt")).to_have_count(0)
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url("**/login")
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("research proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"research proof failed: {exc}", file=sys.stderr)
        raise
