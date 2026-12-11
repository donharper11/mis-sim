"""Open Training as M2-301, finish the sample lesson, and reject a calendar.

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
ANSWERS = [
    "950 kg, what arrived",
    "Puts the invoice on hold for a price variance",
    "The order is still waiting for approval",
]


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


def reject_calendar(page) -> None:
    expect(page.get_by_text("calendar")).to_have_count(0)
    expect(page.get_by_text("Book a class")).to_have_count(0)
    expect(page.get_by_text("Booked classes")).to_have_count(0)
    expect(page.get_by_text("Cover cost")).to_have_count(0)
    expect(page.get_by_text("S-101")).to_have_count(0)
    expect(page.get_by_role("button", name="View training programs")).to_have_count(0)
    expect(page.get_by_role("button", name="Create a training program")).to_have_count(0)
    expect(page.get_by_text("Team Volt")).to_have_count(0)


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
        page.get_by_role("link", name="Training", exact=True).click()
        expect(page.get_by_role("heading", name="Training", exact=True)).to_be_visible()
        expect(page.get_by_text("This lesson is yours. It does not change the firm score.")).to_be_visible()
        reject_calendar(page)
        page.get_by_role("button", name="Try the sample lesson").click()
        expect(page.get_by_role("heading", name="Try a lesson", exact=True)).to_be_visible()
        expect(page.get_by_text("Receiving goods in Oracle Fusion")).to_be_visible()
        expect(page.get_by_role("heading", name="Receiving › Expected today", exact=True)).to_be_visible()
        expect(page.get_by_text("PO-3312")).to_be_visible()
        reject_calendar(page)
        page.get_by_role("button", name="Next", exact=True).click()
        expect(page.get_by_role("heading", name="Receiving › PO-3312", exact=True)).to_be_visible()
        expect(page.get_by_text("Saved for you. This does not change the firm score.")).to_be_visible()
        page.get_by_role("button", name="Next", exact=True).click()
        page.get_by_role("button", name="Start the questions", exact=True).click()
        expect(page.get_by_role("heading", name="Lithium Andes delivered 950 kg against a purchase order for 1,000 kg. What do you enter on the receipt?", exact=True)).to_be_visible()
        for label in ANSWERS:
            page.get_by_role("button", name=label, exact=True).click()
        expect(page.get_by_text("3 of 3")).to_be_visible()
        expect(page.get_by_text("your score", exact=True)).to_be_visible()
        expect(page.get_by_text("Saved for you. This does not change the firm score.")).to_be_visible()
        reject_calendar(page)
        page.reload()
        page.get_by_role("link", name="Training", exact=True).click()
        page.get_by_role("button", name="Try the sample lesson").click()
        expect(page.get_by_text("3 of 3")).to_be_visible()
        expect(page.get_by_text("your score", exact=True)).to_be_visible()
        expect(page.get_by_text("You chose: 950 kg, what arrived")).to_be_visible()
        reject_calendar(page)
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url("**/login")
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("training proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"training proof failed: {exc}", file=sys.stderr)
        raise
