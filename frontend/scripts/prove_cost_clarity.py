"""Decision pages: capital cost vs recurring operating cost are explicit."""
from __future__ import annotations

import ast
import os
from pathlib import Path

from playwright.sync_api import sync_playwright, expect
import re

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
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 1440, "height": 1000})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(BASE + "/login")
    page.get_by_label("Student ID").fill("M2-301")
    page.get_by_label("Password").fill(student_password())
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_function("() => location.pathname !== '/login'")
    page.wait_for_timeout(1300)
    page.get_by_role("link", name="IT infrastructure", exact=True).click()
    page.wait_for_timeout(800)
    main = page.locator("main").first
    expect(main.get_by_text("Capital costs are paid in equal parts over each system's lead time", exact=False).first).to_be_visible()
    expect(main.get_by_text("Operating costs per round start at go-live", exact=False).first).to_be_visible()
    main.get_by_role("button", name=re.compile("Add a new infrastructure")).first.click()
    page.wait_for_timeout(300)
    d = page.get_by_role("dialog", name="Add a new infrastructure")
    mdm = d.get_by_role("button", name=re.compile("Master data management"))
    expect(mdm).to_be_visible()
    expect(mdm).to_contain_text("$250,000 capital")
    expect(mdm).to_contain_text("$30,000 operating cost per round from go-live")
    expect(mdm).to_contain_text("paid in equal parts over 2 rounds")
    expect(mdm).to_contain_text("starts at go-live (round 3)")
    print("picker MDM card: ok")
    mdm.click()
    d.get_by_role("button", name=re.compile("Next: configure add-ons")).click()
    page.wait_for_timeout(300)
    banner = d.locator(".dc-wizard-selection")
    expect(banner).to_contain_text("$250,000")
    expect(banner).to_contain_text("capital cost, paid in equal parts over 2 rounds")
    expect(banner).to_contain_text("$30,000 operating cost per round from go-live")
    expect(d.get_by_text("Capital cost $250,000 is paid in equal parts over 2 rounds", exact=False).first).to_be_visible()
    expect(d.get_by_text("Operating cost per round starts at go-live (round 3)", exact=False).first).to_be_visible()
    print("wizard banner + cost note: ok")
    d.get_by_role("button", name="Next: review").click()
    page.wait_for_timeout(200)
    d.get_by_role("button", name="Save for this round").click()
    expect(page.get_by_role("dialog")).to_have_count(0)
    main = page.locator("main").first
    if main.get_by_role("button", name=re.compile("View existing infrastructure")).count():
        main.get_by_role("button", name=re.compile("View existing infrastructure")).click()
        page.wait_for_timeout(300)
    main.locator("button.dc-card").filter(has_text="Master data management").first.click()
    page.wait_for_timeout(300)
    modal = page.get_by_role("dialog")
    expect(modal.get_by_text("Capital cost (paid over lead time)", exact=True).first).to_be_visible()
    expect(modal.get_by_text("Operating cost per round from go-live", exact=True).first).to_be_visible()
    expect(modal.get_by_text("Capital cost $250,000 is paid in equal parts over 2 rounds", exact=False).first).to_be_visible()
    expect(modal.get_by_text("Operating cost per round starts at go-live (round 3)", exact=False).first).to_be_visible()
    print("modal cost clarity: ok")
    modal.get_by_role("button", name="Remove from plan").click()
    page.wait_for_timeout(300)
    assert not errs, errs
    b.close()
print("cost clarity proof passed")
