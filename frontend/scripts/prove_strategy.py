"""Open Strategy as M2-301, see all four strategies and save a strategy change.

Runs against a disposable section; it saves a pending strategy declaration for this round.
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
SAMPLE = [
    "Team Volt",
    "Low-cost leadership",
    "Product differentiation",
    "Focus on a market niche",
    "Customer & supplier intimacy",
    "Volt (you)",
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
        page.get_by_role("link", name="Strategy", exact=True).click()
        expect(page.get_by_role("heading", name="Strategy", exact=True)).to_be_visible()
        for label in ("Cost Leadership", "Differentiation", "Customer and Supplier Intimacy", "Focus Strategy"):
            expect(page.locator("main").first.get_by_text(label).first).to_be_visible()
        expect(page.locator("main").first).to_contain_text("Current strategy:")
        expect(page.locator("main").first).to_contain_text("Cost Leadership")
        expect(page.get_by_text("Strategy assigned")).to_have_count(0)
        expect(page.get_by_text("Choosing another one does not change the result.")).to_have_count(0)
        for sample in SAMPLE:
            expect(page.get_by_text(sample)).to_have_count(0)
        page.get_by_role("radio", name="Differentiation").click()
        expect(page.get_by_role("button", name="Save strategy change")).to_be_visible()
        page.get_by_role("button", name="Save strategy change").click()
        expect(page.get_by_text("Saved. It takes effect when the round closes.")).to_be_visible()
        page.reload()
        expect(page.get_by_role("heading", name="Strategy", exact=True)).to_be_visible()
        expect(page.locator("main").first).to_contain_text("Current strategy:")
        expect(page.locator("main").first).to_contain_text("Differentiation")
        expect(page.locator("main").first).to_contain_text("Saved for this round")
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url("**/login")
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("strategy proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"strategy proof failed: {exc}", file=sys.stderr)
        raise
