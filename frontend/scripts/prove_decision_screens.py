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


def set_range(locator, value):
    locator.evaluate(
        "(el, v) => { el.value = String(v); el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }",
        value,
    )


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
        wizard = page.get_by_role("dialog", name="Add a new application")
        expect(wizard).to_be_visible()
        expect(page.get_by_role("dialog")).to_have_count(1)
        expect(wizard.get_by_text("1 Select application", exact=True)).to_be_visible()
        wizard.get_by_role("button", name=re.compile(r"HubSpot")).click()
        wizard.get_by_role("button", name=re.compile(r"Next: configure add-ons")).click()
        for label in ("Integration and master data", "Analytics and AI", "Workflow automation",
                      "Security and monitoring", "Mobile and portal access"):
            expect(wizard.get_by_label(label)).to_be_visible()
        wizard.get_by_label("Tier").select_option(value="advanced")
        set_range(wizard.get_by_label("Analytics and AI"), 60)
        set_range(wizard.get_by_label("Security and monitoring"), 40)
        expect(wizard.get_by_text("Advanced · 60%", exact=False).first).to_be_visible()
        before_wizard = wizard.locator(".dc-cost-strip").first.inner_text()
        set_range(wizard.get_by_label("Workflow automation"), 50)
        expect(wizard.locator(".dc-cost-strip").first).not_to_have_text(before_wizard)
        set_range(wizard.get_by_label("Workflow automation"), 0)
        for not_here in ("Rollout approach", "Cut-over", "People trained, percent", "Licences, percent"):
            expect(wizard.get_by_label(not_here)).to_have_count(0)
        wizard.get_by_role("button", name="Next: review").click()
        expect(wizard.get_by_text("Analytics and AI 60%", exact=False).first).to_be_visible()
        expect(wizard.get_by_text("Delivery settings", exact=True).first).to_be_visible()
        expect(wizard.get_by_text("Managed on Rollout and Training screens", exact=False).first).to_be_visible()
        wizard.get_by_role("button", name="Save for this round").click()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(main.get_by_role("status").filter(has_text="HubSpot saved for this round.")).to_be_visible()
        dialog = open_modal_card(main, "HubSpot")
        for section in ("Business fit", "Capabilities delivered", "Commercials and timing", "Tier and add-ons"):
            expect(dialog.get_by_text(section, exact=True).first).to_be_visible()
        expect(dialog.get_by_text("Delivery plan for this round", exact=True)).to_have_count(0)
        expect(dialog.get_by_text("Rollout, cut-over, training and licences are managed on the Rollout and Training screens.", exact=False).first).to_be_visible()
        expect(dialog.get_by_label("Rollout approach")).to_have_count(0)
        expect(dialog.get_by_label("Tier")).to_have_value("advanced")
        expect(dialog.get_by_label("Analytics and AI")).to_have_value("60")
        expect(dialog.get_by_label("Security and monitoring")).to_have_value("40")
        before_addons = dialog.locator(".dc-cost-strip").first.inner_text()
        before_component = dialog.locator(".dc-cost-item").nth(1).inner_text()
        set_range(dialog.get_by_label("Analytics and AI"), 80)
        after_addons = dialog.locator(".dc-cost-strip").first.inner_text()
        after_component = dialog.locator(".dc-cost-item").nth(1).inner_text()
        assert before_addons != after_addons, "moving an add-on slider must change add-on cost"
        assert before_component != after_component, "moving an add-on slider must change component cost"
        expect(dialog.get_by_text("Leading · 80%", exact=False).first).to_be_visible()
        expect(dialog.get_by_text("95%", exact=False)).to_have_count(0)
        expect(dialog.get_by_label("People trained, percent")).to_have_count(0)
        dialog.get_by_label("Tier").select_option(value="premium")
        dialog.get_by_role("button", name="Save changes").click()
        expect(main.get_by_role("status").filter(has_text="Changes saved for this round.")).to_be_visible()
        dialog = open_modal_card(main, "HubSpot")
        expect(dialog.get_by_label("Tier")).to_have_value("premium")
        expect(dialog.get_by_label("Analytics and AI")).to_have_value("80")
        expect(dialog.get_by_label("Security and monitoring")).to_have_value("40")
        expect(dialog.get_by_text("100% licensed", exact=False).first).to_be_visible()
        dialog.get_by_role("button", name="Close", exact=True).click()

        # Rollout: new systems only; same saved decision appears with its delivery details.
        page.get_by_role("link", name="Rollout", exact=True).click()
        expect(main.get_by_role("heading", name="Rollout", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Plan a new rollout")).first).to_be_visible()
        expect(main.get_by_text("Review rollout plans for applications and IT infrastructure", exact=False).first).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing rollout plans")).click()
        expect(main.get_by_role("heading", name="View existing rollout plans", exact=True)).to_be_visible()
        filters = main.get_by_role("group", name="Filter by asset class")
        filters.get_by_role("button", name="Applications").click()
        expect(main.get_by_text("HubSpot", exact=False).first).to_be_visible()
        filters.get_by_role("button", name="Infrastructure").click()
        expect(main.get_by_text("HubSpot", exact=False)).to_have_count(0)
        filters.get_by_role("button", name="All").click()
        expect(main.get_by_text("Dell PowerEdge servers", exact=False)).to_have_count(0)
        expect(main.get_by_text("Basic training", exact=False).first).to_be_visible()
        expect(main.get_by_text("Big bang", exact=False).first).to_be_visible()
        dialog = open_modal_card(main, "HubSpot")
        for section in ("Rollout plan for this round", "System context", "Decision record"):
            expect(dialog.get_by_text(section, exact=True).first).to_be_visible()
        for text in ("Basic training", "Big bang", "80% trained", "100% licensed"):
            expect(dialog.get_by_text(text, exact=False).first).to_be_visible()
        expect(dialog.get_by_text("Training coverage:", exact=False).first).to_be_visible()
        expect(dialog.get_by_label("People trained, percent")).to_have_count(0)
        dialog.get_by_label("Licences, percent").fill("75")
        set_range(dialog.get_by_label("Job and process redesign, percent"), 20)
        set_range(dialog.get_by_label("Senior sponsorship, percent"), 40)
        set_range(dialog.get_by_label("Power users, percent"), 30)
        set_range(dialog.get_by_label("Incentives, percent"), 20)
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
        expect(main.get_by_text("Training coverage 80%", exact=False).first).to_be_visible()
        dialog = open_modal_card(main, "HubSpot")
        for section in ("Program scope", "Training plan for this round", "Workforce context"):
            expect(dialog.get_by_text(section, exact=True).first).to_be_visible()
        expect(dialog.get_by_label("Cut-over")).to_have_count(0)
        expect(dialog.get_by_label("Licences, percent")).to_have_count(0)
        expect(dialog.get_by_label("Rollout approach")).to_have_count(0)
        dialog.get_by_label("Training format").select_option(value="vendor")
        dialog.get_by_label("Training provider").select_option(value="integrator")
        set_range(dialog.get_by_label("Hours per person"), 16)
        set_range(dialog.get_by_label("Hands-on practice, percent"), 60)
        set_range(dialog.get_by_label("Follow-up coaching, percent"), 30)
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
        wizard = page.get_by_role("dialog", name="Add a new training program")
        expect(wizard).to_be_visible()
        expect(wizard.get_by_text("1 Select system", exact=True)).to_be_visible()
        wizard.locator("button[aria-pressed]").first.click()
        wizard.get_by_role("button", name=re.compile(r"Next: training coverage")).click()
        expect(wizard.get_by_label("Training format")).to_be_visible()
        expect(wizard.get_by_label("Training provider")).to_be_visible()
        expect(wizard.get_by_label("Hours per person")).to_be_visible()
        expect(wizard.get_by_label("Cut-over")).to_have_count(0)
        expect(wizard.get_by_label("Licences, percent")).to_have_count(0)
        expect(wizard.get_by_label("Rollout approach")).to_have_count(0)
        wizard.get_by_role("button", name="Close", exact=True).click()
        expect(page.get_by_role("dialog")).to_have_count(0)

        # IT infrastructure: estate list, inherited modal, filtered Add wizard, edit and remove.
        page.get_by_role("link", name="IT infrastructure", exact=True).click()
        expect(main.get_by_role("heading", name="IT infrastructure", exact=True)).to_be_visible()
        main.get_by_role("button", name=re.compile(r"View existing infrastructure")).click()
        expect(main.get_by_role("heading", name="View existing infrastructure", exact=True)).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Add a new infrastructure")).first).to_be_visible()
        cards = main.locator("button.dc-card")
        expect(cards.first).to_be_visible()
        assert cards.count() == 8, "infrastructure should list the six hardware/network/plant items plus inherited Exchange email and SQL Server"
        for outside in ("Sage 300", "Microsoft Excel and Access"):
            expect(main.get_by_text(outside, exact=True)).to_have_count(0)
        expect(main.get_by_text("Microsoft Exchange email", exact=False).first).to_be_visible()
        expect(main.get_by_text("SQL Server 2016", exact=False).first).to_be_visible()
        dialog = open_modal_card(main, "Dell PowerEdge servers")
        expect(dialog.get_by_text("Inherited at Round 0", exact=False).first).to_be_visible()
        dialog.get_by_role("button", name="Close", exact=True).click()
        main.get_by_role("button", name=re.compile(r"Add a new infrastructure")).first.click()
        wizard = page.get_by_role("dialog", name="Add a new infrastructure")
        expect(wizard).to_be_visible()
        options = wizard.locator("button[aria-pressed]")
        expect(options.first).to_be_visible()
        assert 1 <= options.count() <= 10, "infrastructure wizard must show shared enterprise platform, data, AI, collaboration and knowledge options"
        expect(wizard.get_by_role("button", name=re.compile(r"Collaboration and email suite"))).to_be_visible()
        expect(wizard.get_by_role("button", name=re.compile(r"Knowledge and content management"))).to_be_visible()
        wizard.get_by_role("button", name=re.compile(r"Public cloud")).first.click()
        wizard.get_by_role("button", name=re.compile(r"Next: configure add-ons")).click()
        for label in ("Integration and master data", "Analytics and AI", "Workflow automation",
                      "Security and monitoring"):
            expect(wizard.get_by_label(label)).to_be_visible()
        expect(wizard.get_by_label("Mobile and portal access")).to_have_count(0)
        for not_here in ("Rollout approach", "Cut-over", "People trained, percent", "Licences, percent"):
            expect(wizard.get_by_label(not_here)).to_have_count(0)
        wizard.get_by_label("Tier").select_option(value="advanced")
        set_range(wizard.get_by_label("Security and monitoring"), 70)
        set_range(wizard.get_by_label("Analytics and AI"), 40)
        wizard.get_by_role("button", name="Next: review").click()
        expect(wizard.get_by_text("Public cloud", exact=False).first).to_be_visible()
        wizard.get_by_role("button", name="Save for this round").click()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(main.get_by_role("status").filter(has_text="Public cloud saved for this round.")).to_be_visible()
        dialog = open_modal_card(main, "Public cloud")
        for section in ("Infrastructure profile", "Commercials and capacity", "Tier and add-ons"):
            expect(dialog.get_by_text(section, exact=True).first).to_be_visible()
        expect(dialog.get_by_text("Deployment plan for this round", exact=True)).to_have_count(0)
        expect(dialog.get_by_text("Rollout, cut-over, training and licences are managed on the Rollout and Training screens.", exact=False).first).to_be_visible()
        expect(dialog.get_by_label("Rollout approach")).to_have_count(0)
        expect(dialog.get_by_label("Tier")).to_have_value("advanced")
        expect(dialog.get_by_label("Security and monitoring")).to_have_value("70")
        expect(dialog.get_by_label("Analytics and AI")).to_have_value("40")
        set_range(dialog.get_by_label("Analytics and AI"), 60)
        dialog.get_by_role("button", name="Save changes").click()
        expect(main.get_by_role("status").filter(has_text="Changes saved for this round.")).to_be_visible()
        dialog = open_modal_card(main, "Public cloud")
        expect(dialog.get_by_label("Analytics and AI")).to_have_value("60")
        expect(dialog.get_by_label("People trained, percent")).to_have_count(0)
        dialog.get_by_role("button", name="Remove from plan").click()
        expect(main.get_by_role("status").filter(has_text="Removed from this round's plan.")).to_be_visible()
        expect(main.get_by_role("button", name=re.compile(r"Public cloud"))).to_have_count(0)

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
