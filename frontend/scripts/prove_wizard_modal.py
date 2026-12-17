"""Prove the +Add wizard is a focused modal dialog over the page.

The wizard keeps the underlying landing/list visible behind a fixed overlay, contains the
add-on table and slider interaction (stable real mouse drag), closes back to the page, and
fits at 1440/1024/720 widths without page overflow.
"""

from __future__ import annotations

import re

from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:3004"


def set_range(locator, value):
    locator.evaluate(
        "(el, v) => { el.value = String(v); el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); }",
        value,
    )


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(BASE + "/login")
        page.get_by_label("Student ID").fill("M2-301")
        page.get_by_label("Password").fill("StudentPass!2026")
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_function("() => location.pathname !== '/login'")
        page.wait_for_timeout(1200)
        page.get_by_role("link", name="Applications", exact=True).click()
        page.wait_for_timeout(700)
        main_loc = page.locator("main").first

        main_loc.get_by_role("button", name=re.compile("Add a new application")).first.click()
        page.wait_for_timeout(250)
        dialog = page.get_by_role("dialog", name="Add a new application")
        expect(dialog).to_be_visible()
        expect(page.get_by_role("dialog")).to_have_count(1)
        # Underlying page remains in place behind the fixed overlay.
        expect(main_loc.get_by_role("button", name=re.compile("View existing applications")).first).to_be_visible()
        assert dialog.evaluate("""(dlg) => {
          let el = dlg.parentElement;
          while (el) { if (getComputedStyle(el).position === 'fixed') return true; el = el.parentElement; }
          return false;
        }"""), "wizard dialog is not inside a fixed overlay"

        dialog.get_by_role("button", name=re.compile("HubSpot")).click()
        dialog.get_by_role("button", name="Next: configure add-ons").click()
        expect(dialog.locator(".dc-wizard-selection")).to_contain_text("HubSpot")
        expect(dialog.locator(".dc-wizard-selection")).to_contain_text("Configuring application")
        expect(dialog.locator(".dc-addon-table")).to_be_visible()
        expect(dialog.locator(".dc-addon-head")).to_contain_text("Add-on")
        expect(dialog.locator(".dc-addon-head")).to_contain_text("Cost")
        expect(dialog.locator(".dc-addon-row")).to_have_count(5)

        # Real drag inside the wizard keeps the slider node/focus and modal position stable.
        slider = dialog.get_by_label("Analytics and AI")
        slider.scroll_into_view_if_needed()
        page.wait_for_timeout(100)
        box = slider.bounding_box()
        modal_box = dialog.bounding_box()
        handle = slider.element_handle()
        before_cost = dialog.locator(".dc-cost-strip").first.inner_text()
        page.mouse.move(box["x"] + 9, box["y"] + box["height"] / 2)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] * 0.65, box["y"] + box["height"] / 2, steps=15)
        page.wait_for_timeout(100)
        drag = handle.evaluate("(el) => ({ v: el.value, conn: el.isConnected, active: el.getRootNode().activeElement === el })")
        mid_box = dialog.bounding_box()
        mid_cost = dialog.locator(".dc-cost-strip").first.inner_text()
        page.mouse.up()
        page.wait_for_timeout(100)
        assert drag["conn"], "wizard slider node was replaced during drag"
        assert drag["active"], "wizard slider lost focus during drag"
        assert int(drag["v"]) > 20, f"wizard slider did not follow pointer: {drag['v']}"
        assert abs(mid_box["y"] - modal_box["y"]) < 1, "wizard dialog moved during drag"
        assert mid_cost != before_cost, "wizard live cost did not update during drag"
        assert int(slider.input_value()) == int(drag["v"])
        # Keep the selected value clear of the saved draft; this proof closes without saving.
        set_range(slider, 0)

        dialog.get_by_role("button", name="Close", exact=True).click()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(main_loc.get_by_role("button", name=re.compile("View existing applications")).first).to_be_visible()

        # Open from the list view and confirm the dialog fits at narrower desktop widths.
        main_loc.get_by_role("button", name=re.compile("View existing applications")).click()
        page.wait_for_timeout(200)
        main_loc.get_by_role("button", name=re.compile("Add a new application")).first.click()
        page.wait_for_timeout(200)
        dialog = page.get_by_role("dialog", name="Add a new application")
        dialog.get_by_role("button", name=re.compile("HubSpot")).click()
        dialog.get_by_role("button", name="Next: configure add-ons").click()
        page.wait_for_timeout(200)
        for width in (1024, 720):
            page.set_viewport_size({"width": width, "height": 1000})
            page.wait_for_timeout(250)
            box = dialog.bounding_box()
            overflow = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth")
            assert box["x"] >= -1 and box["x"] + box["width"] <= width + 1, (width, box)
            assert overflow <= 0, f"page overflow at {width}: {overflow}"
        expect(dialog.locator(".dc-addon-table")).to_be_visible()

        assert not errors, f"page errors: {errors}"
        browser.close()
    print("wizard modal proof passed")


if __name__ == "__main__":
    main()
