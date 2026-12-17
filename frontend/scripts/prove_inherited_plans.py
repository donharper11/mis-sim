"""Prove every View Existing decision modal is actionable, not just a read-only record.

On Round 1 all existing records are inherited, so opening them must still present the
page's real decision fields and save a planned decision for the round.
"""

from playwright.sync_api import expect, sync_playwright
import re

BASE = "http://127.0.0.1:3004"
REPLACEMENT_HEADING = "Plan a replacement or addition for the next round"


def sign_in(page):
    page.goto(BASE + "/login")
    page.get_by_label("Student ID").fill("M2-301")
    page.get_by_label("Password").fill("StudentPass!2026")
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_function("() => location.pathname !== '/login'")
    page.wait_for_timeout(1200)


def open_view(page, main, view_re):
    main.get_by_role("button", name=re.compile(view_re)).click()
    expect(main.locator("button.dc-card").first).to_be_visible()


def set_range(locator, value):
    locator.evaluate(
        "(el, v) => { el.value = String(v); el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }",
        value,
    )


def remove_planned(page, main):
    planned = main.locator("button.dc-card").filter(has_text="New this round").first
    expect(planned).to_be_visible()
    planned.click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_role("button", name="Remove from plan").click()
    expect(main.get_by_role("status").filter(has_text="Removed from this round's plan.")).to_be_visible()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        sign_in(page)
        main_loc = page.locator("main").first

        # Applications inherited record: complete fields and save a replacement plan.
        page.get_by_role("link", name="Applications", exact=True).click()
        page.wait_for_timeout(700)
        main_loc = page.locator("main").first
        open_view(page, main_loc, r"View existing applications")
        main_loc.locator("button.dc-card").filter(has_text="Sage 300").first.click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_text(REPLACEMENT_HEADING, exact=True)).to_be_visible()
        expect(dialog.get_by_label("Replacement system")).to_be_visible()
        expect(dialog.get_by_label("Tier")).to_be_visible()
        for label in ("Integration and master data", "Analytics and AI", "Workflow automation",
                      "Security and monitoring", "Mobile and portal access"):
            expect(dialog.get_by_label(label)).to_be_visible()
        for not_here in ("Rollout approach", "Cut-over", "People trained, percent", "Licences, percent"):
            expect(dialog.get_by_label(not_here)).to_have_count(0)
        expect(dialog.get_by_text("Rollout, cut-over, training and licences are managed on the Rollout and Training screens.", exact=False).first).to_be_visible()
        dialog.get_by_label("Replacement system").select_option(value="netsuite")
        dialog.get_by_label("Tier").select_option(value="advanced")
        set_range(dialog.get_by_label("Analytics and AI"), 60)
        set_range(dialog.get_by_label("Security and monitoring"), 40)
        expect(dialog.locator(".dc-cost-strip").first).to_be_visible()
        dialog.get_by_role("button", name="Save plan for this round").click()
        expect(main_loc.get_by_role("status").filter(has_text="Plan saved for this round.")).to_be_visible()
        expect(main_loc.locator("button.dc-card").filter(has_text="Oracle NetSuite")).to_be_visible()

        # The newly planned item is editable through the normal modal.
        main_loc.locator("button.dc-card").filter(has_text="Oracle NetSuite").first.click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_label("Tier")).to_have_value("advanced")
        expect(dialog.get_by_label("Analytics and AI")).to_have_value("60")
        expect(dialog.get_by_label("Security and monitoring")).to_have_value("40")
        dialog.get_by_role("button", name="Close", exact=True).click()
        remove_planned(page, main_loc)

        # IT infrastructure inherited record: tier and module fields save a plan.
        page.get_by_role("link", name="IT infrastructure", exact=True).click()
        page.wait_for_timeout(700)
        main_loc = page.locator("main").first
        open_view(page, main_loc, r"View existing infrastructure")
        main_loc.locator("button.dc-card").filter(has_text="Dell PowerEdge servers").first.click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_text(REPLACEMENT_HEADING, exact=True)).to_be_visible()
        expect(dialog.get_by_label("Replacement system")).to_be_visible()
        expect(dialog.get_by_label("Tier")).to_be_visible()
        for label in ("Integration and master data", "Analytics and AI", "Workflow automation",
                      "Security and monitoring"):
            expect(dialog.get_by_label(label)).to_be_visible()
        # A platform replacement (Dell server / firewall / cloud platform, need 1) must not
        # offer customer/supplier mobile and portal access.
        expect(dialog.get_by_label("Mobile and portal access")).to_have_count(0)
        dialog.get_by_label("Replacement system").select_option(value="cloud")
        expect(dialog.get_by_label("Mobile and portal access")).to_have_count(0)
        for not_here in ("Rollout approach", "Cut-over", "People trained, percent", "Licences, percent"):
            expect(dialog.get_by_label(not_here)).to_have_count(0)
        dialog.get_by_label("Tier").select_option(value="advanced")
        set_range(dialog.get_by_label("Security and monitoring"), 70)
        dialog.get_by_role("button", name="Save plan for this round").click()
        expect(main_loc.get_by_role("status").filter(has_text="Plan saved for this round.")).to_be_visible()
        planned = main_loc.locator("button.dc-card").filter(has_text="New this round").first
        expect(planned).to_be_visible()
        planned.click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_label("Tier")).to_have_value("advanced")
        expect(dialog.get_by_label("Security and monitoring")).to_have_value("70")
        expect(dialog.get_by_label("Mobile and portal access")).to_have_count(0)
        dialog.get_by_role("button", name="Close", exact=True).click()
        remove_planned(page, main_loc)

        # Training inherited record: program design fields save a training program.
        page.get_by_role("link", name="Training", exact=True).click()
        page.wait_for_timeout(700)
        main_loc = page.locator("main").first
        open_view(page, main_loc, r"View existing training programs")
        main_loc.locator("button.dc-card").filter(has_text="Inherited on-the-job learning").first.click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_text(REPLACEMENT_HEADING, exact=True)).to_be_visible()
        expect(dialog.get_by_label("Replacement system")).to_be_visible()
        expect(dialog.get_by_label("Training format")).to_be_visible()
        expect(dialog.get_by_label("Training provider")).to_be_visible()
        expect(dialog.get_by_label("Hours per person")).to_be_visible()
        expect(dialog.get_by_label("Hands-on practice, percent")).to_be_visible()
        expect(dialog.get_by_label("Follow-up coaching, percent")).to_be_visible()
        expect(dialog.get_by_label("People trained, percent")).to_be_visible()
        expect(dialog.get_by_label("Cut-over")).to_have_count(0)
        expect(dialog.get_by_label("Licences, percent")).to_have_count(0)
        expect(dialog.get_by_label("Rollout approach")).to_have_count(0)
        dialog.get_by_label("Replacement system").select_option(value="hubspot")
        dialog.get_by_label("Training format").select_option(value="vendor")
        dialog.get_by_label("Training provider").select_option(value="integrator")
        set_range(dialog.get_by_label("Hours per person"), 20)
        set_range(dialog.get_by_label("Hands-on practice, percent"), 65)
        set_range(dialog.get_by_label("Follow-up coaching, percent"), 35)
        dialog.get_by_label("People trained, percent").fill("80")
        dialog.get_by_role("button", name="Save plan for this round").click()
        expect(main_loc.get_by_role("status").filter(has_text="Plan saved for this round.")).to_be_visible()
        planned = main_loc.locator("button.dc-card").filter(has_text="New this round").first
        expect(planned).to_be_visible()
        planned.click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_label("Training format")).to_have_value("vendor")
        expect(dialog.get_by_label("Hours per person")).to_have_value("20")
        dialog.get_by_role("button", name="Close", exact=True).click()
        remove_planned(page, main_loc)

        # Rollout View is empty on Round 1; rollout is for new systems and offers no Add action.
        page.get_by_role("link", name="Rollout", exact=True).click()
        page.wait_for_timeout(700)
        main_loc = page.locator("main").first
        expect(main_loc.get_by_role("button", name=re.compile(r"Add a new rollout plan"))).to_have_count(0)
        main_loc.get_by_role("button", name=re.compile(r"View new-system rollout plans")).click()
        expect(main_loc.get_by_role("button", name=re.compile(r"Add a new rollout plan"))).to_have_count(0)
        expect(main_loc.get_by_text(re.compile(r"No new systems are planned this round"))).to_be_visible()

        assert not errors, f"page errors: {errors}"
        browser.close()
    print("inherited plan modal proof passed")


if __name__ == "__main__":
    main()
