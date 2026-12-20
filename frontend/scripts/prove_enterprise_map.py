"""Enterprise map: dedicated live canvas, node selection, drawer, lenses and pulse."""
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
    password = os.environ.get("STUDENT_PASSWORD") or student_password()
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
        page.wait_for_timeout(900)
        if page.url.rstrip("/").endswith("/login"):
            choices = page.locator(".section-choices button")
            expect(choices.first).to_be_visible(timeout=5_000)
            preferred = choices.filter(has_text=re.compile(r"^Section C\b"))
            (preferred.first if preferred.count() else choices.first).click()
        page.wait_for_function("() => location.pathname !== '/login'")

        page.get_by_role("link", name="Enterprise map", exact=True).click()
        expect(page).to_have_url(f"{BASE}/map")
        expect(page.get_by_role("heading", name="Enterprise Nervous System", exact=True)).to_be_visible()
        assert page.locator(".em-node").count() >= 39
        expect(page.get_by_role("button", name="Cloud warehouse", exact=False).first).to_be_visible()
        expect(page.get_by_role("button", name="Sage 300", exact=False).first).to_be_visible()
        expect(page.get_by_role("button", name="Decision makers & scorecard", exact=False).first).to_be_visible()
        expect(page.locator(".em-drawer")).to_have_count(0)
        expect(page.get_by_text("150 MWh / round", exact=False).first).to_be_visible()
        overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert overflow <= 1, f"enterprise map overflows horizontally: {overflow}"
        packets = page.locator(".em-edges circle")
        assert packets.count() > 0, "live pulse should render moving packets"
        page.get_by_role("button", name="Pause pulse", exact=True).click()
        expect(page.get_by_role("button", name="Resume pulse", exact=True)).to_be_visible()
        expect(page.locator(".em-edges circle")).to_have_count(0)
        page.get_by_role("button", name="Resume pulse", exact=True).click()
        expect(page.locator(".em-edges circle").first).to_be_visible()

        # Click a node: selected state + neighbours + console drawer.
        warehouse = page.get_by_role("button", name="Cloud warehouse", exact=False).first
        warehouse.click()
        expect(page.locator(".em-node.is-selected")).to_have_count(1)
        expect(page.locator(".em-node.is-neighbor").first).to_be_visible()
        expect(page.locator(".em-node.is-dim").first).to_be_visible()
        drawer = page.get_by_role("dialog", name="Cloud warehouse")
        expect(drawer).to_be_visible()
        for text in ("Capital cost", "$250,000", "Operating / round", "operating cost per round from go-live",
                     "What it feeds", "Depends on", "Data entities / measures"):
            expect(drawer.get_by_text(text, exact=False).first).to_be_visible()
        expect(page.locator(".em-edge-label").first).to_be_visible()

        # Flow lens filters the network.
        page.get_by_role("button", name="Material", exact=True).click()
        expect(page.get_by_role("button", name="Material", exact=True)).to_have_attribute("aria-pressed", "true")
        assert "is-dim" in (warehouse.get_attribute("class") or "")
        page.get_by_role("button", name="All flows", exact=True).click()
        assert "is-dim" not in (warehouse.get_attribute("class") or "")

        # Click another node: drawer switches; inherited action navigation works.
        sage = page.get_by_role("button", name="Sage 300", exact=False).first
        sage.click()
        drawer = page.get_by_role("dialog", name="Sage 300")
        expect(drawer).to_be_visible()
        expect(drawer.get_by_text("Inherited · Round 0", exact=False).first).to_be_visible()
        drawer.get_by_role("button", name="Open in Applications", exact=True).click()
        expect(page).to_have_url(f"{BASE}/applications")

        # Reopen and verify Esc closes the drawer and clears selection.
        page.get_by_role("link", name="Enterprise map", exact=True).click()
        expect(page.get_by_role("heading", name="Enterprise Nervous System", exact=True)).to_be_visible()
        page.get_by_role("button", name="Decision makers & scorecard", exact=False).first.click()
        expect(page.get_by_role("dialog", name="Decision makers & scorecard")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator(".em-drawer")).to_have_count(0)
        expect(page.locator(".em-node.is-selected")).to_have_count(0)

        # Deliberately absent? Locked analytics nodes are present with blocker detail.
        bi = page.get_by_role("button", name="BI and OLAP", exact=False).first
        bi.click()
        drawer = page.get_by_role("dialog", name="BI and OLAP")
        expect(drawer).to_be_visible()
        expect(drawer.get_by_text("Blocker", exact=True)).to_be_visible()
        expect(drawer.get_by_text("warehouse", exact=False).first).to_be_visible()

        assert not errors, f"page errors: {errors}"
        browser.close()
    print("enterprise map proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"enterprise map proof failed: {exc}", file=sys.stderr)
        raise
