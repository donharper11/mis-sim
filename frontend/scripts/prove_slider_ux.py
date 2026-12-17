"""Prove slider usability and modal stability on the add-on table.

A real mouse drag must follow the pointer, keep the same slider DOM node and focus, leave
the modal position and scroll position untouched, and update the live cost strip. Clicking
along the track must also update the value without rebuilding the modal.
"""

from __future__ import annotations

import re

from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:3004"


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
        main_loc.get_by_role("button", name=re.compile("View existing applications")).click()
        page.wait_for_timeout(250)
        main_loc.locator("button.dc-card").filter(has_text="Sage 300").first.click()
        page.wait_for_timeout(300)
        dialog = page.get_by_role("dialog")

        # The add-ons are one clean 4-column table, not individual cards.
        expect(dialog.locator(".dc-addon-table")).to_be_visible()
        expect(dialog.locator(".dc-addon-head")).to_contain_text("Add-on")
        expect(dialog.locator(".dc-addon-head")).to_contain_text("Level")
        expect(dialog.locator(".dc-addon-head")).to_contain_text("What this level offers")
        expect(dialog.locator(".dc-addon-head")).to_contain_text("Cost")
        expect(dialog.locator(".dc-addon-row")).to_have_count(5)
        expect(dialog.locator("input[type=range].dc-range")).to_have_count(5)

        slider = dialog.get_by_label("Analytics and AI")
        slider.scroll_into_view_if_needed()
        page.wait_for_timeout(150)
        dialog.evaluate("""(dlg) => {
          const nodes = [dlg, ...dlg.querySelectorAll('div')];
          const scroller = nodes.find((el) => el.scrollHeight > el.clientHeight + 10 && ['auto', 'scroll'].includes(getComputedStyle(el).overflowY));
          if (scroller) { scroller.scrollTop = 110; window.__dcUxScroller = scroller; }
        }""")
        page.wait_for_timeout(80)
        box = slider.bounding_box()
        modal_box = dialog.bounding_box()
        scroll_before = page.evaluate("() => window.__dcUxScroller ? window.__dcUxScroller.scrollTop : 0")
        cost_before = dialog.locator(".dc-cost-strip").inner_text()
        handle = slider.element_handle()
        y = box["y"] + box["height"] / 2
        page.mouse.move(box["x"] + 9, y)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] * 0.65, y, steps=18)
        page.wait_for_timeout(120)
        during = {
            "value": handle.evaluate("(el) => el.value"),
            "connected": handle.evaluate("(el) => el.isConnected"),
            "active": handle.evaluate("(el) => el.getRootNode().activeElement === el"),
        }
        modal_mid = dialog.bounding_box()
        scroll_mid = page.evaluate("() => window.__dcUxScroller ? window.__dcUxScroller.scrollTop : 0")
        cost_mid = dialog.locator(".dc-cost-strip").inner_text()
        page.mouse.up()
        page.wait_for_timeout(150)

        assert during["connected"], "slider DOM node was replaced during drag"
        assert during["active"], "slider lost focus during drag"
        assert int(during["value"]) > 20, f"slider did not follow pointer: {during['value']}"
        assert abs(modal_mid["y"] - modal_box["y"]) < 1, "modal moved during drag"
        assert scroll_mid == scroll_before, f"modal scroll jumped during drag: {scroll_before} -> {scroll_mid}"
        assert cost_mid != cost_before, "live cost did not update during drag"

        # Clicking along the track moves the value and keeps the same modal node.
        box2 = slider.bounding_box()
        handle_after = slider.element_handle()
        page.mouse.click(box2["x"] + box2["width"] * 0.85, box2["y"] + box2["height"] / 2)
        page.wait_for_timeout(150)
        assert int(slider.input_value()) > int(during["value"]), "track click did not move slider"
        assert handle_after.evaluate("(el) => el.isConnected"), "track click rebuilt the slider node"
        assert abs(dialog.bounding_box()["y"] - modal_box["y"]) < 1, "modal moved after track click"

        assert not errors, f"page errors: {errors}"
        browser.close()
    print("slider UX stability proof passed")


if __name__ == "__main__":
    main()
