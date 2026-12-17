"""Save one Marketplace system, then open Rollout and reject sample plans.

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
SAMPLE = ["Finance go-live", "Procurement go-live", "Open the go-live room", "Go-live email", "Hypercare queue"]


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
        page.get_by_role("link", name="Marketplace", exact=True).click()
        expect(page.get_by_role("heading", name="Marketplace", exact=True)).to_be_visible()
        page.get_by_role("button", name=re.compile(r"HubSpot")).first.click()
        dialog = page.get_by_role("dialog", name=re.compile(r"HubSpot"))
        expect(dialog).to_be_visible()
        dialog.get_by_role("button", name=re.compile(r"Basic training")).click()
        dialog.get_by_role("button", name=re.compile(r"Big bang")).click()
        dialog.get_by_label("People trained, percent").fill("10")
        dialog.get_by_label("Licences, percent").fill("25")
        dialog.get_by_role("button", name="Add to this round").click()
        expect(dialog).to_contain_text("10% trained")
        dialog.get_by_role("button", name="Save", exact=True).click()
        expect(dialog).to_contain_text("Saved for this round")
        dialog.get_by_role("button", name="Close", exact=True).click()
        expect(dialog).to_be_hidden()
        page.get_by_role("link", name="Rollout", exact=True).click()
        expect(page.get_by_role("heading", name="Rollout", exact=True)).to_be_visible()
        main = page.locator("main").first
        expect(main.get_by_role("button", name=re.compile(r"View new-system rollout plans")).first).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new rollout plan"))).to_have_count(0)
        main.get_by_role("button", name=re.compile(r"View new-system rollout plans")).click()
        expect(main.get_by_role("heading", name="View new-system rollout plans", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new rollout plan"))).to_have_count(0)
        hubspot = main.get_by_role("button", name=re.compile(r"HubSpot")).first
        expect(hubspot).to_be_visible()
        hubspot.click()
        dialog = page.get_by_role("dialog")
        expect(dialog).to_be_visible()
        assert dialog.bounding_box()["width"] >= 900, "rollout modal is not wide enough to read"
        for text in ("HubSpot", "Basic training", "Big bang", "10% trained", "25% licensed", "Training coverage:"):
            expect(dialog.get_by_text(text, exact=False).first).to_be_visible()
        expect(dialog.get_by_label("People trained, percent")).to_have_count(0)
        expect(dialog.get_by_text("set on the Training screen", exact=False).first).to_be_visible()
        dialog.get_by_role("button", name="Close", exact=True).click()
        for sample in SAMPLE:
            expect(page.get_by_text(sample)).to_have_count(0)
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url("**/login")
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("rollout proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"rollout proof failed: {exc}", file=sys.stderr)
        raise
