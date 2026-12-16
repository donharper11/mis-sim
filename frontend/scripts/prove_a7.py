"""Open the three screens this case does not run, as M2-301.

The screens stay out of the navigation; a direct link still shows the designed frame and
one sentence. Does not know production ports. The password is read from the seed source and
not printed.
"""
from __future__ import annotations

import ast
import os
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]
SENTENCE = "This case does not include that exercise."
PAGES = [
    ("Inbox", "/inbox", "Inbox"),
    ("IT Lab", "/lab", "IT Lab"),
    ("IT Powerhouse", "/powerhouse", "IT Powerhouse"),
]
HIDDEN = [
    "Team Volt",
    "Low-cost leadership",
    "Legacy estate",
    "Volt Hybrid",
    "Server virtualization",
    "Edge box on Line 2",
    "Defect detection at the edge",
    "Quantum chemistry pilot",
    "Heater controller fault",
    "Drive bearing wearing out",
    "Coolant pump failure",
    "Process redesign sprint",
    "Decision-rights workshop",
    "Power-user bootcamp",
    "Technical college partnership",
    "Vendor implementation partner",
    "sample messages and answers",
    "sample figures",
    "simulated hosts",
    "sample programs and prices",
]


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
        for link, path, heading in PAGES:
            expect(page.get_by_role("navigation", name="Simulation screens").get_by_role("link", name=link, exact=True)).to_have_count(0)
            page.goto(f"{BASE}{path}")
            expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
            expect(page.get_by_text(SENTENCE, exact=True)).to_be_visible()
            for sample in HIDDEN:
                expect(page.get_by_text(sample)).to_have_count(0)
        page.get_by_role("button", name="Sign out").click()
        page.wait_for_url("**/login")
        browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("a7 proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"a7 proof failed: {exc}", file=sys.stderr)
        raise
