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
        expect(main.get_by_role("button", name=re.compile(r"View existing rollout plans")).first).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new rollout plan"))).to_have_count(0)
        main.get_by_role("button", name=re.compile(r"View existing rollout plans")).click()
        expect(main.get_by_role("heading", name="View existing rollout plans", exact=True)).to_be_visible()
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
        # Plan a new rollout without leaving Rollout: radio -> dropdown -> settings -> save.
        main.get_by_role("button", name=re.compile(r"Plan a new rollout")).first.click()
        wizard = page.get_by_role("dialog", name="Plan a new rollout")
        expect(wizard).to_be_visible()
        expect(wizard.get_by_role("link", name="Open Applications", exact=True)).to_have_count(0)
        expect(wizard.get_by_role("link", name="Open IT infrastructure", exact=True)).to_have_count(0)
        wizard.get_by_role("radio", name=re.compile("IT infrastructure")).click()
        picker = wizard.get_by_role("combobox", name="Select IT infrastructure")
        expect(picker).to_be_visible()
        options = picker.locator("option")
        assert options.count() >= 2, "rollout infrastructure picker has no available options"
        chosen_label = options.nth(1).inner_text().split(" · planned this round")[0].strip()
        picker.select_option(index=1)
        page.wait_for_timeout(300)
        expect(wizard.locator(".dc-wizard-selection")).to_contain_text(chosen_label)
        wizard.get_by_role("button", name=re.compile("Next: rollout settings")).click()
        expect(wizard.get_by_text("Rollout approach", exact=False).first).to_be_visible()
        expect(wizard.get_by_text("Cut-over", exact=False).first).to_be_visible()
        expect(wizard.get_by_text("Licences, percent", exact=False).first).to_be_visible()
        wizard.get_by_role("button", name="Next: review").click()
        expect(wizard.get_by_role("button", name="Save rollout plan")).to_be_visible()
        wizard.get_by_role("button", name="Save rollout plan").click()
        expect(wizard).to_be_hidden()
        expect(main.get_by_text(re.compile(re.escape(chosen_label) + " rollout plan saved for this round."))).to_be_visible()
        saved = main.get_by_role("button", name=re.compile(re.escape(chosen_label))).first
        expect(saved).to_be_visible()
        saved_img = saved.locator("img")
        expect(saved_img).to_be_visible()
        assert saved_img.evaluate("img => img.complete && img.naturalWidth > 0"), "saved rollout plan image did not load"
        saved.click()
        saved_dialog = page.get_by_role("dialog")
        expect(saved_dialog).to_be_visible()
        expect(saved_dialog.get_by_text("Rollout plan for this round", exact=False).first).to_be_visible()
        saved_dialog.get_by_role("button", name="Close", exact=True).click()
        expect(saved_dialog).to_be_hidden()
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
