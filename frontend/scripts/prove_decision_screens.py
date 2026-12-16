"""Exercise the live decision workspace on Applications, Training, Rollout and IT infrastructure.

Proves the dual landing cards, View Existing lists, top-right Add actions, three-step Add
wizards, wide edit modals, saved changes surviving reload, shared Marketplace decisions,
and removal from the plan. Leaves the round's plan clean.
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


def open_modal_card(main, name: str):
    card = main.get_by_role("button", name=re.compile(re.escape(name))).first
    expect(card).to_be_visible()
    card.click()
    dialog = main.page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    assert dialog.bounding_box()["width"] >= 900, "decision modal is not wide enough to read"
    return dialog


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
        page.wait_for_timeout(1100)
        main = page.locator("main").first

        # Applications: dual landing, inherited details, Add wizard, modal edit and persistence.
        page.get_by_role("link", name="Applications", exact=True).click()
        expect(main.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"View existing applications")).first).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new application")).first).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing applications")).click()
        expect(main.get_by_role("heading", name="View existing applications", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new application")).first).to_be_visible()
        dialog = open_modal_card(main, "Sage 300")
        expect(dialog.get_by_text("Inherited at Round 0", exact=False).first).to_be_visible()
        dialog.get_by_role("button", name="Close", exact=True).click()

        main.get_by_role("button", name=re.compile(r"Add a new application")).first.click()
        expect(main.get_by_role("heading", name="Add a new application", exact=True)).to_be_visible()
        expect(main.get_by_text("1 Select application", exact=True)).to_be_visible()
        main.get_by_role("button", name=re.compile(r"HubSpot")).click()
        main.get_by_role("button", name=re.compile(r"Next: delivery plan")).click()
        main.get_by_label("Tier").select_option(value="advanced")
        main.get_by_role("button", name=re.compile(r"Advanced analytics")).click()
        main.get_by_label("Rollout approach").select_option(label="Basic training")
        main.get_by_label("Cut-over").select_option(label="Big bang")
        main.get_by_label("People trained, percent").fill("80")
        main.get_by_label("Licences, percent").fill("90")
        main.get_by_role("button", name="Next: review").click()
        review = main.locator("section.card")
        expect(review.get_by_text("People trained", exact=True)).to_be_visible()
        expect(review.get_by_text("80%", exact=True)).to_be_visible()
        expect(review.get_by_text("Licences", exact=True)).to_be_visible()
        expect(review.get_by_text("90%", exact=True)).to_be_visible()
        expect(review.get_by_text("Advanced analytics", exact=False).first).to_be_visible()
        main.get_by_role("button", name="Save for this round").click()
        expect(main.get_by_role("status").filter(has_text="HubSpot saved for this round.")).to_be_visible()
        dialog = open_modal_card(main, "HubSpot")
        for section in ("Business fit", "Capabilities delivered", "Commercials and timing", "Tier and application features", "Delivery plan for this round"):
            expect(dialog.get_by_text(section, exact=True).first).to_be_visible()
        expect(dialog.get_by_label("Tier")).to_have_value("advanced")
        expect(dialog.get_by_role("button", name=re.compile(r"Advanced analytics"))).to_have_attribute("aria-pressed", "true")
        expect(dialog.get_by_text("95%", exact=False)).to_have_count(0)
        dialog.get_by_label("Tier").select_option(value="premium")
        dialog.get_by_label("People trained, percent").fill("65")
        dialog.get_by_role("button", name="Save changes").click()
        expect(main.get_by_role("status").filter(has_text="Changes saved for this round.")).to_be_visible()
        dialog = open_modal_card(main, "HubSpot")
        expect(dialog.get_by_label("People trained, percent")).to_have_value("65")
        expect(dialog.get_by_label("Tier")).to_have_value("premium")
        expect(dialog.get_by_role("button", name=re.compile(r"Advanced analytics"))).to_have_attribute("aria-pressed", "true")
        expect(dialog.get_by_text("90% licensed", exact=False).first).to_be_visible()
        dialog.get_by_role("button", name="Close", exact=True).click()

        # Rollout: the same saved decision appears with its rollout details; edit and reload.
        page.get_by_role("link", name="Rollout", exact=True).click()
        expect(main.get_by_role("heading", name="Rollout", exact=True)).to_be_visible()
        main.get_by_role("button", name=re.compile(r"Add a new rollout plan")).first.click()
        expect(main.get_by_role("heading", name="Add a new rollout plan", exact=True)).to_be_visible()
        main.locator("section.card button[aria-pressed]").first.click()
        main.get_by_role("button", name=re.compile(r"Next: rollout approach")).click()
        expect(main.get_by_label("Senior sponsorship, percent")).to_be_visible()
        expect(main.get_by_text("Complementary rollout assets, percent", exact=False).first).to_be_visible()
        main.get_by_role("button", name="← Back", exact=True).click()
        main.get_by_role("button", name="← Back", exact=True).click()
        expect(main.get_by_role("button", name=re.compile(r"View existing rollout plans")).first).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing rollout plans")).click()
        expect(main.get_by_role("heading", name="View existing rollout plans", exact=True)).to_be_visible()
        expect(main.get_by_text("Basic training", exact=False).first).to_be_visible()
        expect(main.get_by_text("Big bang", exact=False).first).to_be_visible()
        dialog = open_modal_card(main, "HubSpot")
        for section in ("Rollout plan for this round", "System context", "Decision record"):
            expect(dialog.get_by_text(section, exact=True).first).to_be_visible()
        for text in ("Basic training", "Big bang", "65% trained", "90% licensed"):
            expect(dialog.get_by_text(text, exact=False).first).to_be_visible()
        dialog.get_by_label("Licences, percent").fill("75")
        dialog.get_by_label("Job and process redesign, percent").fill("20")
        dialog.get_by_label("Senior sponsorship, percent").fill("40")
        dialog.get_by_label("Power users, percent").fill("30")
        dialog.get_by_label("Incentives, percent").fill("20")
        expect(dialog.get_by_text("charged this round", exact=False).first).to_be_visible()
        dialog.get_by_role("button", name="Save changes").click()
        expect(main.get_by_role("status").filter(has_text="Changes saved for this round.")).to_be_visible()
        page.reload()
        page.wait_for_timeout(1200)
        page.get_by_role("link", name="Rollout", exact=True).click()
        page.wait_for_timeout(600)
        main = page.locator("main").first
        main.get_by_role("button", name=re.compile(r"View existing rollout plans")).click()
        dialog = open_modal_card(main, "HubSpot")
        expect(dialog.get_by_label("Licences, percent")).to_have_value("75")
        expect(dialog.get_by_label("Senior sponsorship, percent")).to_have_value("40")
        expect(dialog.get_by_label("Job and process redesign, percent")).to_have_value("20")
        dialog.get_by_role("button", name="Close", exact=True).click()

        # Training: the shared decision shows as a training program and edits coverage.
        page.get_by_role("link", name="Training", exact=True).click()
        expect(main.get_by_role("heading", name="Training", exact=True)).to_be_visible()
        expect(main.get_by_text("Workforce today", exact=False).first).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing training programs")).click()
        expect(main.get_by_role("heading", name="View existing training programs", exact=True)).to_be_visible()
        expect(main.get_by_text("Training coverage 65%", exact=False).first).to_be_visible()
        dialog = open_modal_card(main, "HubSpot")
        for section in ("Program scope", "Training plan for this round", "Workforce context"):
            expect(dialog.get_by_text(section, exact=True).first).to_be_visible()
        expect(dialog.get_by_label("Cut-over")).to_have_count(0)
        expect(dialog.get_by_label("Licences, percent")).to_have_count(0)
        dialog.get_by_label("Training format").select_option(value="vendor")
        dialog.get_by_label("Training provider").select_option(value="integrator")
        dialog.get_by_label("Hours per person").fill("16")
        dialog.get_by_label("Hands-on practice, percent").fill("60")
        dialog.get_by_label("Follow-up coaching, percent").fill("30")
        dialog.get_by_label("People trained, percent").fill("60")
        dialog.get_by_role("button", name="Save changes").click()
        expect(main.get_by_role("status").filter(has_text="Changes saved for this round.")).to_be_visible()
        expect(main.get_by_text("Training coverage 60%", exact=False).first).to_be_visible()
        dialog = open_modal_card(main, "HubSpot")
        expect(dialog.get_by_label("Training format")).to_have_value("vendor")
        expect(dialog.get_by_label("Training provider")).to_have_value("integrator")
        expect(dialog.get_by_label("Hours per person")).to_have_value("16")
        expect(dialog.get_by_label("Hands-on practice, percent")).to_have_value("60")
        expect(dialog.get_by_label("Follow-up coaching, percent")).to_have_value("30")
        dialog.get_by_role("button", name="Close", exact=True).click()
        main.get_by_role("button", name="← Back", exact=True).click()
        main.get_by_role("button", name=re.compile(r"Add a new training program")).first.click()
        expect(main.get_by_role("heading", name="Add a new training program", exact=True)).to_be_visible()
        expect(main.get_by_text("1 Select system", exact=True)).to_be_visible()
        main.locator("section.card button[aria-pressed]").first.click()
        main.get_by_role("button", name=re.compile(r"Next: training coverage")).click()
        expect(main.get_by_label("Training format")).to_be_visible()
        expect(main.get_by_label("Training provider")).to_be_visible()
        expect(main.get_by_label("Hours per person")).to_be_visible()
        expect(main.get_by_label("Cut-over")).to_have_count(0)
        expect(main.get_by_label("Licences, percent")).to_have_count(0)
        main.get_by_role("button", name="← Back", exact=True).click()
        main.get_by_role("button", name="← Back", exact=True).click()

        # IT infrastructure: estate list, inherited modal, filtered Add wizard, edit and remove.
        page.get_by_role("link", name="IT infrastructure", exact=True).click()
        expect(main.get_by_role("heading", name="IT infrastructure", exact=True)).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing infrastructure")).click()
        expect(main.get_by_role("heading", name="View existing infrastructure", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new infrastructure")).first).to_be_visible()
        cards = main.locator("button.dc-card")
        expect(cards.first).to_be_visible()
        assert cards.count() == 6, "infrastructure should list the six inherited hardware, network and plant items"
        for app_copy in ("Sage 300", "Microsoft Excel and Access", "SQL Server 2016"):
            expect(main.get_by_text(app_copy, exact=True)).to_have_count(0)
        dialog = open_modal_card(main, "Dell PowerEdge servers")
        expect(dialog.get_by_text("Inherited at Round 0", exact=False).first).to_be_visible()
        dialog.get_by_role("button", name="Close", exact=True).click()
        main.get_by_role("button", name=re.compile(r"Add a new infrastructure")).first.click()
        expect(main.get_by_role("heading", name="Add a new infrastructure", exact=True)).to_be_visible()
        options = main.locator("section.card button[aria-pressed]")
        expect(options.first).to_be_visible()
        assert 1 <= options.count() <= 8, "infrastructure wizard must show platform, data or AI options only"
        main.get_by_role("button", name=re.compile(r"Cloud warehouse")).first.click()
        main.get_by_role("button", name=re.compile(r"Next: deployment plan")).click()
        main.get_by_label("Tier").select_option(value="advanced")
        main.get_by_role("button", name=re.compile(r"Security and identity")).click()
        main.get_by_label("People trained, percent").fill("70")
        main.get_by_role("button", name="Next: review").click()
        expect(main.get_by_text("Cloud warehouse", exact=False).first).to_be_visible()
        main.get_by_role("button", name="Save for this round").click()
        expect(main.get_by_role("status").filter(has_text="Cloud warehouse saved for this round.")).to_be_visible()
        dialog = open_modal_card(main, "Cloud warehouse")
        for section in ("Infrastructure profile", "Commercials and capacity", "Tier and infrastructure modules", "Deployment plan for this round"):
            expect(dialog.get_by_text(section, exact=True).first).to_be_visible()
        expect(dialog.get_by_label("Tier")).to_have_value("advanced")
        expect(dialog.get_by_role("button", name=re.compile(r"Security and identity"))).to_have_attribute("aria-pressed", "true")
        dialog.get_by_label("People trained, percent").fill("50")
        dialog.get_by_role("button", name="Save changes").click()
        expect(main.get_by_role("status").filter(has_text="Changes saved for this round.")).to_be_visible()
        dialog = open_modal_card(main, "Cloud warehouse")
        expect(dialog.get_by_label("People trained, percent")).to_have_value("50")
        dialog.get_by_role("button", name="Remove from plan").click()
        expect(main.get_by_role("status").filter(has_text="Removed from this round's plan.")).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Cloud warehouse"))).to_have_count(0)

        # Clean up the shared HubSpot plan and prove it disappears from every view.
        page.get_by_role("link", name="Rollout", exact=True).click()
        page.wait_for_timeout(600)
        main = page.locator("main").first
        main.get_by_role("button", name=re.compile(r"View existing rollout plans")).click()
        dialog = open_modal_card(main, "HubSpot")
        dialog.get_by_role("button", name="Remove from plan").click()
        expect(main.get_by_role("status").filter(has_text="Removed from this round's plan.")).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"HubSpot"))).to_have_count(0)
        page.get_by_role("link", name="Applications", exact=True).click()
        page.wait_for_timeout(600)
        main = page.locator("main").first
        main.get_by_role("button", name=re.compile(r"View existing applications")).click()
        expect(main.get_by_role("button", name=re.compile(r"HubSpot"))).to_have_count(0)
        page.get_by_role("link", name="Training", exact=True).click()
        page.wait_for_timeout(600)
        main = page.locator("main").first
        main.get_by_role("button", name=re.compile(r"View existing training programs")).click()
        expect(main.get_by_role("button", name=re.compile(r"HubSpot"))).to_have_count(0)

        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url("**/login")
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("decision screens proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"decision screens proof failed: {exc}", file=sys.stderr)
        raise
