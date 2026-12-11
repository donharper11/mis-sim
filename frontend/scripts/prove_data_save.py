"""Save one Data hub audit on a disposable Vite and read it back.

Does not know production ports. The password is read from the seed source and not printed.
A Marketplace buy already stored for this team must still be there after the data save.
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


def main() -> None:
    password = student_password()
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(f"{BASE}/login")
        page.get_by_label("Student ID").fill("M2-301")
        page.get_by_label("Password").fill(password)
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_function("() => location.pathname !== '/login'")
        page.get_by_role("link", name="Data hub", exact=True).click()
        expect(page.get_by_role("heading", name="Data hub", exact=True)).to_be_visible()
        expect(page.get_by_text("Vendor master").first).to_be_visible()
        expect(page.get_by_text("Accounts payable mismatches")).to_be_visible()
        expect(page.get_by_text("Lithium Andes")).to_have_count(0)
        expect(page.get_by_text("Supplier master")).to_have_count(0)
        expect(page.get_by_text("Team Volt")).to_have_count(0)
        expect(page.get_by_text("$1.80M")).to_have_count(0)
        expect(page.get_by_text("Fri 17:00")).to_have_count(0)
        expect(page.get_by_text("Rows moved today")).to_have_count(0)
        card = page.locator(".card").filter(has_text="Vendor master").first
        card.get_by_role("button", name=re.compile(r"Run a quality audit")).click()
        expect(page.get_by_text("Audit is in this round. The error rate appears when the round closes.")).to_be_visible()
        expect(page.get_by_text("not saved yet")).to_be_visible()
        page.get_by_role("button", name="Save", exact=True).click()
        expect(page.get_by_text("Saved for this round.")).to_be_visible()
        page.reload()
        expect(page.get_by_role("heading", name="Data hub", exact=True)).to_be_visible()
        expect(page.get_by_text("Audit is in this round. The error rate appears when the round closes.")).to_be_visible()
        expect(page.get_by_text("14.0%")).to_have_count(0)
        expect(page.get_by_text("Lithium Andes")).to_have_count(0)
        page.get_by_role("tab", name="Query console").click()
        expect(page.get_by_text("This case has no query console.")).to_be_visible()
        expect(page.get_by_text("cell_batches")).to_have_count(0)
        page.get_by_role("tab", name="Clean supplier data").click()
        expect(page.get_by_text("Lithium Andes")).to_have_count(0)
        expect(page.get_by_text("Cleansing costs")).to_be_visible()
        page.get_by_role("tab", name="Governance").click()
        expect(page.get_by_text("0.5 points").first).to_be_visible()
        expect(page.get_by_text("Block invoices")).to_have_count(0)
        page.get_by_role("link", name="Marketplace", exact=True).click()
        expect(page.get_by_role("heading", name="Marketplace", exact=True)).to_be_visible()
        page.get_by_role("button", name=re.compile(r"HubSpot")).first.click()
        dialog = page.get_by_role("dialog", name=re.compile(r"HubSpot"))
        expect(dialog).to_contain_text("Basic training")
        expect(dialog).to_contain_text("10% trained")
        dialog.get_by_role("button", name="Close", exact=True).click()
        expect(dialog).to_be_hidden()
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url("**/login")
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("data hub save proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"data hub save proof failed: {exc}", file=sys.stderr)
        raise
