"""Open Applications as M2-301, play one vendor demo, and reject an invented fit score.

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
PRODUCTS = ["Salesforce Sales Cloud", "Oracle Fusion Cloud ERP", "Siemens Opcenter"]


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
        page.get_by_role("link", name="Applications", exact=True).click()
        expect(page.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
        expect(page.get_by_text("Team Volt")).to_have_count(0)
        expect(page.get_by_text("Fit-gap")).to_have_count(0)
        expect(page.get_by_text("/ 100")).to_have_count(0)
        expect(page.get_by_text("Best score")).to_have_count(0)
        main = page.locator("main").first
        expect(main.get_by_role("button", name=re.compile(r"Add a new application")).first).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"View existing applications")).first).to_be_visible()
        expect(main.get_by_text("These demos do not change the firm score.")).to_be_visible()
        page.get_by_role("button", name=re.compile(r"Watch a vendor demo")).click()
        expect(page.get_by_role("heading", name="Vendor demos", exact=True)).to_be_visible()
        for name in PRODUCTS:
            expect(page.get_by_role("tab", name=re.compile(name))).to_be_visible()
        expect(page.get_by_text("Fit-gap")).to_have_count(0)
        expect(page.get_by_text("agree with the vendor")).to_have_count(0)
        page.get_by_role("button", name="New quote (as Sam Lee)").click()
        expect(page.get_by_role("heading", name="New quote for Voltway", exact=True)).to_be_visible()
        expect(page.get_by_text("Possible duplicate.")).to_be_visible()
        expect(page.get_by_text("Saved for you. This does not change the firm score.")).to_be_visible()
        expect(page.get_by_text("Fit-gap")).to_have_count(0)
        expect(page.get_by_text("/ 100")).to_have_count(0)
        expect(page.get_by_text("Team Volt")).to_have_count(0)
        page.reload()
        page.get_by_role("link", name="Applications", exact=True).click()
        page.get_by_role("button", name=re.compile(r"Watch a vendor demo")).click()
        expect(page.get_by_role("button", name="Open Q-0412 instead")).to_be_visible()
        expect(page.get_by_text("Fit-gap")).to_have_count(0)
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url("**/login")
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("applications proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"applications proof failed: {exc}", file=sys.stderr)
        raise
