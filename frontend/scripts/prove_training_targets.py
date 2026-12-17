"""Training page: new + existing system targets and training-only plans for inherited systems."""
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

        page.get_by_role("link", name="Training", exact=True).click()
        page.wait_for_timeout(700)
        main = page.locator("main").first
        main.get_by_role("button", name=re.compile(r"View existing training programs")).click()
        expect(main.get_by_role("heading", name="View existing training programs", exact=True)).to_be_visible()
        main.get_by_role("button", name=re.compile(r"Add a new training program")).first.click()
        dialog = page.get_by_role("dialog", name="Add a new training program")
        expect(dialog).to_be_visible()
        expect(dialog.get_by_text("New system", exact=False).first).to_be_visible()
        expect(dialog.get_by_text("Existing system", exact=False).first).to_be_visible()
        expect(dialog.get_by_role("button", name=re.compile(r"Microsoft Exchange email"))).to_be_visible()
        expect(dialog.get_by_role("button", name=re.compile(r"Microsoft Excel and Access"))).to_be_visible()
        dialog.get_by_role("button", name=re.compile(r"Microsoft Exchange email")).click()
        dialog.get_by_role("button", name=re.compile(r"Next: training coverage")).click()
        expect(dialog.locator(".dc-wizard-selection")).to_contain_text("Configuring training for")
        expect(dialog.locator(".dc-wizard-selection")).to_contain_text("Microsoft Exchange email")
        expect(dialog.locator(".dc-wizard-selection")).to_contain_text("Infrastructure · Existing system")
        expect(dialog.get_by_label("People trained, percent")).to_be_visible()
        expect(dialog.get_by_label("Training format")).to_be_visible()
        for not_here in ("Rollout approach", "Cut-over", "Licences, percent"):
            expect(dialog.get_by_label(not_here)).to_have_count(0)
        dialog.get_by_label("People trained, percent").fill("60")
        dialog.get_by_label("Training format").select_option(value="vendor")
        dialog.get_by_label("Training provider").select_option(value="integrator")
        dialog.get_by_role("button", name="Next: review").click()
        expect(dialog.get_by_text("Existing system · rollout and cut-over do not apply", exact=False).first).to_be_visible()
        dialog.get_by_role("button", name="Save for this round").click()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(main.get_by_role("status").filter(has_text="Training program saved for this round.")).to_be_visible()
        card = main.locator("button.dc-card").filter(has_text="Microsoft Exchange email").first
        expect(card).to_be_visible()
        expect(card).to_contain_text("Existing training")
        expect(card).to_contain_text("Training coverage 60%")

        filters = main.get_by_role("group", name="Filter by asset class")
        filters.get_by_role("button", name="Applications").click()
        expect(main.locator("button.dc-card").filter(has_text="Microsoft Exchange email")).to_have_count(0)
        filters.get_by_role("button", name="Infrastructure").click()
        expect(main.locator("button.dc-card").filter(has_text="Microsoft Exchange email").first).to_be_visible()
        filters.get_by_role("button", name="All").click()

        card.click()
        dialog = page.get_by_role("dialog", name="Microsoft Exchange email training")
        expect(dialog).to_be_visible()
        for section in ("Program scope", "Training plan for this round", "Decision record"):
            expect(dialog.get_by_text(section, exact=True).first).to_be_visible()
        expect(dialog.get_by_text("Existing system: rollout and cut-over do not apply.", exact=False).first).to_be_visible()
        expect(dialog.get_by_label("People trained, percent")).to_have_value("60")
        expect(dialog.get_by_label("Rollout approach")).to_have_count(0)
        dialog.get_by_label("People trained, percent").fill("75")
        dialog.get_by_role("button", name="Save changes").click()
        expect(main.get_by_role("status").filter(has_text="Changes saved for this round.")).to_be_visible()
        card = main.locator("button.dc-card").filter(has_text="Microsoft Exchange email").first
        card.click()
        dialog = page.get_by_role("dialog", name="Microsoft Exchange email training")
        expect(dialog.get_by_label("People trained, percent")).to_have_value("75")
        dialog.get_by_role("button", name="Close", exact=True).click()

        page.reload()
        page.wait_for_timeout(1200)
        page.get_by_role("link", name="Training", exact=True).click()
        page.wait_for_timeout(700)
        main = page.locator("main").first
        main.get_by_role("button", name=re.compile(r"View existing training programs")).click()
        card = main.locator("button.dc-card").filter(has_text="Microsoft Exchange email").first
        expect(card).to_contain_text("Training coverage 75%")
        payload = page.evaluate("async () => { const token = sessionStorage.getItem('mis_sim.access_token'); const r = await fetch('/api/instances/3/transformation', { headers: { Authorization: 'Bearer ' + token } }); return r.json(); }")
        rows = [row for row in payload.get("decisions", []) if row.get("op") == "model_training"]
        assert len(rows) == 1 and rows[0]["target"] == "email" and abs(rows[0]["train"] - 0.75) < 1e-9, rows

        card.click()
        dialog = page.get_by_role("dialog", name="Microsoft Exchange email training")
        dialog.get_by_role("button", name="Remove from plan").click()
        expect(main.get_by_role("status").filter(has_text="Removed from this round's plan.")).to_be_visible()
        expect(main.locator("button.dc-card").filter(has_text="Microsoft Exchange email")).to_have_count(0)
        payload = page.evaluate("async () => { const token = sessionStorage.getItem('mis_sim.access_token'); const r = await fetch('/api/instances/3/transformation', { headers: { Authorization: 'Bearer ' + token } }); return r.json(); }")
        assert not [row for row in payload.get("decisions", []) if row.get("op") == "model_training"]

        # New system target: a buy planned this round can be trained from Training without re-buying it.
        page.get_by_role("link", name="Applications", exact=True).click()
        page.wait_for_timeout(700)
        main = page.locator("main").first
        main.get_by_role("button", name=re.compile("Add a new application")).first.click()
        app_dialog = page.get_by_role("dialog", name="Add a new application")
        app_dialog.get_by_role("button", name=re.compile("HubSpot")).click()
        app_dialog.get_by_role("button", name=re.compile("Next: configure add-ons")).click()
        app_dialog.get_by_role("button", name="Next: review").click()
        app_dialog.get_by_role("button", name="Save for this round").click()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(main.get_by_role("status").filter(has_text="HubSpot saved for this round.")).to_be_visible()

        page.get_by_role("link", name="Training", exact=True).click()
        page.wait_for_timeout(700)
        main = page.locator("main").first
        main.get_by_role("button", name=re.compile("View existing training programs")).click()
        main.get_by_role("button", name=re.compile("Add a new training program")).first.click()
        dialog = page.get_by_role("dialog", name="Add a new training program")
        planned_target = dialog.get_by_role("button", name=re.compile(r"HubSpot"))
        expect(planned_target).to_be_visible()
        expect(planned_target).to_contain_text("New system")
        planned_target.click()
        dialog.get_by_role("button", name=re.compile("Next: training coverage")).click()
        expect(dialog.locator(".dc-wizard-selection")).to_contain_text("Configuring training for")
        expect(dialog.locator(".dc-wizard-selection")).to_contain_text("HubSpot")
        expect(dialog.get_by_label("People trained, percent")).to_be_visible()
        dialog.get_by_label("People trained, percent").fill("55")
        dialog.get_by_role("button", name="Next: review").click()
        expect(dialog.get_by_text("People trained", exact=True).first).to_be_visible()
        expect(dialog.get_by_text("55%", exact=True).first).to_be_visible()
        dialog.get_by_role("button", name="Save for this round").click()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(main.get_by_role("status").filter(has_text="Training program saved for this round.")).to_be_visible()
        new_card = main.locator("button.dc-card").filter(has_text="HubSpot").first
        expect(new_card).to_contain_text("Training coverage 55%")
        expect(new_card).to_contain_text("New this round")
        new_card.click()
        dialog = page.get_by_role("dialog", name="HubSpot training")
        expect(dialog.get_by_label("People trained, percent")).to_have_value("55")
        dialog.get_by_role("button", name="Remove from plan").click()
        expect(main.get_by_role("status").filter(has_text="Removed from this round's plan.")).to_be_visible()
        page.get_by_role("link", name="Applications", exact=True).click()
        page.wait_for_timeout(700)
        main = page.locator("main").first
        main.get_by_role("button", name=re.compile("View existing applications")).click()
        expect(main.locator("button.dc-card").filter(has_text="HubSpot")).to_have_count(0)

        page.get_by_role("link", name="Rollout", exact=True).click()
        page.wait_for_timeout(700)
        main = page.locator("main").first
        expect(main.get_by_role("button", name=re.compile(r"Add a new rollout plan"))).to_have_count(0)
        main.get_by_role("button", name=re.compile(r"View new-system rollout plans")).click()
        expect(main.get_by_text("Microsoft Exchange email", exact=False)).to_have_count(0)

        assert not errors, f"page errors: {errors}"
        browser.close()
    print("training targets proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"training targets proof failed: {exc}", file=sys.stderr)
        raise
