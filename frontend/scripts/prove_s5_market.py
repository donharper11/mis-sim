"""Browser proof for the transformation decision screens.

Runs against a disposable Vite and API. It does not know production ports.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["S5_BASE"]
API = os.environ["S5_API"]
PASSWORD = os.environ["S5_STUDENT_PASSWORD"]
STAFF_PASSWORD = os.environ["S5_STAFF_PASSWORD"]
INFO = json.loads(Path("/tmp/s5-section.json").read_text(encoding="utf-8"))
SNAKE = re.compile(r"\b[a-z]+_[a-z0-9_]*\b")
KPI = re.compile(r"\bK\d+")


def login(page, student_id: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_label("Student ID").fill(student_id)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url(re.compile(r".*/(market)?$"))


def add_system(page, name: str, rollout: str, cutover: str, trained: str, licences: str) -> None:
    page.get_by_role("tab", name="Catalogue").click()
    card = page.get_by_role("article", name=name)
    card.get_by_role("button", name="Add to shortlist").click()
    page.get_by_role("tab", name=re.compile(r"^Shortlist")).click()
    row = page.get_by_role("article", name=name)
    row.get_by_role("radio", name=re.compile(rollout)).check()
    row.get_by_role("radio", name=re.compile(cutover)).check()
    row.get_by_label("People trained, percent").fill(trained)
    row.get_by_label("Licences, percent").fill(licences)
    row.get_by_role("button", name="Add to this round").click()


def assert_no_raw_keys(page) -> None:
    text = page.locator("main").inner_text()
    snakes = SNAKE.findall(text)
    kpis = KPI.findall(text)
    if snakes or kpis:
        raise SystemExit(f"raw keys on screen: {snakes[:8]} {kpis[:8]}")


def advance() -> None:
    import urllib.error
    import urllib.request
    body = json.dumps({
        "email": "m2.instructor.a@example.edu", "password": STAFF_PASSWORD, "section_id": INFO["section_id"],
    }).encode()
    request = urllib.request.Request(f"{API}/api/auth/staff-login", data=body, headers={"content-type": "application/json"})
    with urllib.request.urlopen(request) as response:
        token = json.load(response)["access_token"]
    call = urllib.request.Request(
        f"{API}/api/instances/{INFO['instance_id']}/round-control/advance",
        data=b"{}", method="POST", headers={"authorization": f"Bearer {token}", "content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(call) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"advance failed: {exc.code} {exc.read().decode()[:500]}") from exc
    if not payload:
        raise SystemExit("advance returned nothing")


def main() -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        login(page, INFO["live_student_id"])
        expect(page.get_by_role("link", name="Strategy")).to_be_visible()
        expect(page.get_by_role("link", name="Marketplace")).to_have_count(0)
        page.goto(f"{BASE}/market")
        expect(page.get_by_role("heading", name="This case does not use the marketplace")).to_be_visible()
        page.goto(f"{BASE}/applications")
        expect(page.locator("h1")).to_have_text("Applications")

        page.evaluate("() => sessionStorage.clear()")
        login(page, INFO["student_id"])
        expect(page.get_by_role("link", name="Marketplace")).to_be_visible()
        expect(page.get_by_role("link", name="Strategy")).to_have_count(0)
        page.get_by_role("link", name="Marketplace").click()
        expect(page.get_by_role("heading", name="Transformation budget")).to_be_visible()
        expect(page.get_by_text("Model budget")).to_be_visible()
        expect(page.get_by_role("article", name="EDI service")).to_be_visible()
        expect(page.get_by_role("button", name="Platform", exact=True)).to_be_visible()
        expect(page.get_by_role("tab", name="Build, buy or hybrid")).to_be_visible()
        assert_no_raw_keys(page)

        add_system(page, "EDI service", "Basic training", "Big bang", "80", "100")
        page.get_by_role("tab", name="This round").click()
        page.get_by_role("checkbox", name="Audit Vendor master this round").check()
        page.get_by_label("Additional Developer").fill("1")
        page.get_by_role("button", name="Save decisions").click()
        expect(page.get_by_role("button", name="Save decisions")).to_be_enabled(timeout=15000)
        expect(page.get_by_text("In this round: Basic training, Big bang, 80% trained, 100% licensed.")).to_be_visible()
        assert_no_raw_keys(page)

        add_system(page, "SAP S/4HANA Cloud", "None, announcement only", "Big bang", "0", "100")
        add_system(page, "Custom ERP", "None, announcement only", "Big bang", "0", "100")
        add_system(page, "Hybrid ERP", "None, announcement only", "Big bang", "0", "100")
        page.get_by_role("button", name="Save decisions").click()
        expect(page.locator("[role=alert]").filter(has_text=re.compile(r"cost \$[\d,]+ more than the transformation budget"))).to_be_visible(timeout=15000)
        page.reload()
        expect(page.get_by_text("In this round: Basic training, Big bang, 80% trained, 100% licensed.")).to_be_visible()
        expect(page.get_by_role("article", name="SAP S/4HANA Cloud").get_by_text("In this round")).to_have_count(0)

        advance()
        page.goto(f"{BASE}/debrief")
        expect(page.locator("p.market-score")).to_have_text(re.compile(r"^Firm score \d+\.\d%$"))
        expect(page.get_by_text("Revenue", exact=True)).to_be_visible()
        expect(page.get_by_text("Learning and growth", exact=True)).to_be_visible()
        assert_no_raw_keys(page)
        browser.close()
    print("browser proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"browser proof failed: {exc}", file=sys.stderr)
        raise
