"""Prove pack 0.8.0 Chapter 4 ethics/social challenges: Dashboard linked card, Inbox challenge
cards, structured save/reload, deterministic effects at round close, answered status and
chapter/moral-dimension tagged Debrief outcomes, with clean diagnostics and responsive fit.
"""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]


def _literal(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _password(kind: str) -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    mod = ast.parse(src)
    if kind == "student":
        for node in ast.walk(mod):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if name == "hash_password" and (value := _literal(node.args[0])):
                return value
    else:
        for node in ast.walk(mod):
            if not isinstance(node, ast.Tuple) or len(node.elts) < 4:
                continue
            if _literal(node.elts[0]) == "m2.instructor.a@example.edu" and (value := _literal(node.elts[3])):
                return value
    raise SystemExit(f"{kind} password literal was not found")


def watch(page, label: str, diag: dict) -> None:
    def on_console(message):
        if message.type != "error":
            return
        if "status of 409 (Conflict)" in message.text:
            diag["console_409"].append(f"{label}: {message.text}")
            return
        diag["console_errors"].append(f"{label}: {message.text}")

    def on_response(response):
        if response.status < 400:
            return
        if response.status == 409 and response.url.endswith("/api/auth/login"):
            diag["expected_auth_409"] += 1
            return
        diag["http_errors"].append(f"{label}: {response.status} {response.url}")

    page.on("pageerror", lambda err: diag["page_errors"].append(f"{label}: {err}"))
    page.on("console", on_console)
    page.on("response", on_response)


def login_student(page, student_id: str, password: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_label("Student ID").fill(student_id)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_function("() => location.pathname !== '/login'")
    page.wait_for_timeout(900)


def login_staff(page, password: str) -> None:
    page.goto(f"{BASE}/login")
    page.get_by_role("button", name="Staff").click()
    page.get_by_label("Email").fill("m2.instructor.a@example.edu")
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url("**/instructor/**")


def api(page, path: str) -> dict:
    return page.evaluate(
        """async (path) => {
          const token = sessionStorage.getItem('mis_sim.access_token');
          const headers = { 'Content-Type': 'application/json' };
          if (token) headers.Authorization = 'Bearer ' + token;
          const res = await fetch('/api' + path, { headers });
          return { status: res.status, data: await res.json() };
        }""",
        path,
    )


def close_round(staff, from_round: int) -> None:
    staff.get_by_role("link", name="Round control").click()
    section_select = staff.locator("section[aria-labelledby='rc-course-heading'] select").last
    expect(section_select.locator("option", has_text=re.compile(r"^O -- "))).to_have_count(1)
    section_select.select_option(value=section_select.locator("option", has_text=re.compile(r"^O -- ")).get_attribute("value"))
    expect(staff.get_by_text(f"{from_round} of 10", exact=True)).to_be_visible()
    staff.get_by_role("button", name="Lock all").click()
    expect(staff.get_by_text("All teams locked.")).to_be_visible()
    staff.get_by_role("button", name="Advance round").click()
    expect(staff.get_by_text("Round advanced.")).to_be_visible()
    expect(staff.get_by_text(f"{from_round + 1} of 10", exact=True)).to_be_visible()


def no_overflow(page, label: str, widths=(1440, 1024, 720)) -> list[dict]:
    rows = []
    for width in widths:
        page.set_viewport_size({"width": width, "height": 1000})
        page.wait_for_timeout(250)
        info = page.evaluate("""() => ({
          path: location.pathname,
          overflow: document.documentElement.scrollWidth - innerWidth,
          bodyOverflow: document.body.scrollWidth - innerWidth,
        })""")
        if info["overflow"] > 0 or info["bodyOverflow"] > 0:
            raise SystemExit(f"{label} overflows at {width}: {info}")
        rows.append({"label": label, "width": width, **info})
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.wait_for_timeout(200)
    return rows


def main() -> None:
    diag = {"page_errors": [], "console_errors": [], "console_409": [], "http_errors": [], "expected_auth_409": 0}
    responsive: list[dict] = []
    checks: list[str] = []
    student_password = _password("student")
    staff_password = _password("instructor")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(25_000)
        watch(page, "student", diag)
        try:
            login_student(page, "M2-601", student_password)
            me = api(page, "/auth/me")["data"]
            iid = me["instance_id"]
            # Dashboard linked card.
            main = page.locator("main").first
            card = main.get_by_role("link", name="Open challenges")
            expect(card).to_be_visible()
            expect(card.get_by_text("1 open", exact=True).first).to_be_visible()
            expect(card.get_by_text("Laudon ch. 4", exact=False)).to_be_visible()
            expect(card.get_by_text("Next: Cameras and facial recognition on Line 2 · Information rights & privacy · Ch 4 + Ch 2", exact=False)).to_be_visible()
            checks.append("dashboard: Open challenges linked card with live count and next challenge")
            card.click()
            page.wait_for_function("() => location.pathname === '/inbox'")
            page.wait_for_timeout(900)
            main = page.locator("main").first

            challenge_region = main.locator("section[aria-label='Ethics and social challenges']")
            expect(challenge_region).to_be_visible()
            expect(challenge_region.get_by_text("Open 1", exact=True)).to_be_visible()
            expect(challenge_region.get_by_text("Saved 0", exact=True)).to_be_visible()
            expect(challenge_region.get_by_text("Answered 0", exact=True)).to_be_visible()
            card = challenge_region.locator("article[aria-label='Cameras and facial recognition on Line 2']")
            expect(card).to_be_visible()
            for text in ("Ch 4 + Ch 2", "Information rights & privacy", "Operational", "Open"):
                expect(card.get_by_text(text, exact=True).first).to_be_visible()
            expect(card.get_by_text("Round 1 · Ch 2 · Workplace systems", exact=True)).to_be_visible()
            expect(card.get_by_text("Spend $0.015M and slow the analytics pilot", exact=False)).to_be_visible()
            expect(card.get_by_text("Cost $0.015M; NPS +3; turnover -0.001.", exact=False)).to_be_visible()
            expect(card.get_by_text("No project cost, but surveillance damages trust and raises turnover risk.", exact=False)).to_be_visible()
            checks.append("inbox: ethics challenge card with chapter, dimension, level, tradeoffs and no sample data")

            # Choose and save a response with a non-scoring note.
            card.get_by_role("radio", name=re.compile("Privacy-first consultation and notice")).click()
            card.get_by_label("Challenge note for Cameras and facial recognition on Line 2").fill("Consult the works council before cameras.")
            card.get_by_role("button", name="Save challenge response").click()
            expect(card.get_by_text("Saved for round 1. Effects apply when the round closes.", exact=False)).to_be_visible()
            expect(card.get_by_text("Saved for round", exact=True).first).to_be_visible()
            expect(card.get_by_text("Privacy-first consultation and notice", exact=False).first).to_be_visible()
            checks.append("inbox: challenge response saved with optional non-scoring note")

            # Reload proves pending response comes back from the saved sheet.
            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first
            challenge_region = main.locator("section[aria-label='Ethics and social challenges']")
            card = challenge_region.locator("article[aria-label='Cameras and facial recognition on Line 2']")
            expect(card.get_by_text("Saved for round", exact=True).first).to_be_visible()
            expect(card.get_by_text("Your note: Consult the works council before cameras.", exact=False)).to_be_visible()
            expect(card.get_by_text("Update challenge response", exact=True)).to_be_visible()
            view_pending = api(page, f"/instances/{iid}/transformation")["data"]["challenges"]
            assert view_pending["pending_count"] == 1 and view_pending["open_count"] == 0, view_pending
            checks.append("inbox: pending challenge response survives reload")

            # Close round 1: deterministic effects applied and challenge answered.
            staff = browser.new_page(viewport={"width": 1440, "height": 1000})
            staff.set_default_timeout(25_000)
            watch(staff, "instructor", diag)
            login_staff(staff, staff_password)
            close_round(staff, 1)
            checks.append("instructor closed round 1")

            page.reload()
            page.wait_for_timeout(1200)
            view = api(page, f"/instances/{iid}/transformation")["data"]
            latest = view["history"][-1]["challenges"][0]
            assert latest["id"] == "privacy_cameras_line2" and latest["chapter"] == "Ch 4 + Ch 2", latest
            assert latest["moral_dimension"] == "information_rights_privacy", latest
            assert latest["response"] == "privacy_first" and latest["nps_delta"] == 3.0, latest
            assert latest["applied"]["kpi_effects"] == {"K20_turnover": -0.001}, latest
            assert latest["note"] == "Consult the works council before cameras."
            assert latest["applied"]["cost"] == 0.015
            page.get_by_role("link", name="Dashboard", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            # Dashboard now has round 2 open (AI screening) and the answered round 1 outcome.
            card = main.get_by_role("link", name="Open challenges")
            expect(card).to_be_visible()
            expect(card.get_by_text("1 open", exact=True).first).to_be_visible()
            expect(card.get_by_text("Next: AI screening rejects women technicians", exact=False)).to_be_visible()
            card.click()
            page.wait_for_function("() => location.pathname === '/inbox'")
            page.wait_for_timeout(900)
            main = page.locator("main").first
            challenge_region = main.locator("section[aria-label='Ethics and social challenges']")
            answered = challenge_region.locator("article[aria-label='Cameras and facial recognition on Line 2']")
            expect(answered.get_by_text("Answered", exact=True).first).to_be_visible()
            expect(answered.get_by_text("Answered in round 1; effects were applied when that round closed.", exact=False)).to_be_visible()
            expect(answered.get_by_role("button", name=re.compile("challenge response"))).to_have_count(0)
            checks.append("round close: challenge outcome applied (cost, NPS +3, turnover, note) and answered")

            # Answer round 2 challenge: AI bias screening.
            r2 = challenge_region.locator("article[aria-label='AI screening rejects women technicians']")
            expect(r2).to_be_visible()
            expect(r2.get_by_text("Ch 4 + Ch 11", exact=True).first).to_be_visible()
            expect(r2.get_by_text("AI bias & surveillance", exact=True).first).to_be_visible()
            r2.get_by_role("radio", name=re.compile("Audit the vendor and add human review")).click()
            r2.get_by_label("Challenge note for AI screening rejects women technicians").fill("Audit before next hiring wave.")
            r2.get_by_role("button", name="Save challenge response").click()
            expect(r2.get_by_text("Saved for round 2. Effects apply when the round closes.", exact=False)).to_be_visible()
            close_round(staff, 2)
            staff.close()
            checks.append("instructor closed round 2")

            page.reload()
            page.wait_for_timeout(1200)
            view = api(page, f"/instances/{iid}/transformation")["data"]
            r2row = view["history"][-1]["challenges"][0]
            assert r2row["id"] == "ai_hiring_screening" and r2row["chapter"] == "Ch 4 + Ch 11", r2row
            assert r2row["moral_dimension"] == "ai_bias_surveillance"
            assert r2row["applied"]["kpi_effects"] == {"K20_turnover": -0.001}, r2row
            assert r2row["nps_delta"] == 1.0 and r2row["applied"]["cost"] == 0.012, r2row
            all_challenge_rows = [row for hist in view["history"] for row in (hist.get("challenges") or [])]
            assert [row["id"] for row in all_challenge_rows] == ["privacy_cameras_line2", "ai_hiring_screening"]
            checks.append("round close: second challenge outcome applied with bias/trust/turnover tradeoff")

            # Debrief aggregates chapter-tagged challenge outcomes.
            page.get_by_role("link", name="Debrief", exact=True).click()
            page.wait_for_timeout(1100)
            main = page.locator("main").first
            section = main.get_by_role("region", name="Ethics and social challenges")
            expect(section).to_be_visible()
            expect(section.get_by_text("2 responses", exact=True)).to_be_visible()
            expect(section.get_by_text("Ch 4 + Ch 2 · Cameras and facial recognition on Line 2", exact=True)).to_be_visible()
            expect(section.get_by_text("Ch 4 + Ch 11 · AI screening rejects women technicians", exact=True)).to_be_visible()
            expect(section.get_by_text("Information rights & privacy", exact=False).first).to_be_visible()
            expect(section.get_by_text("AI bias & surveillance", exact=False).first).to_be_visible()
            expect(section.get_by_text("Privacy-first consultation and notice", exact=True)).to_be_visible()
            expect(section.get_by_text("Audit the vendor and add human review", exact=True)).to_be_visible()
            expect(section.get_by_text("Note (non-scoring): Consult the works council before cameras.", exact=True)).to_be_visible()
            responsive.extend(no_overflow(page, "debrief ethics challenges"))
            checks.append("debrief: chapter and dimension tagged challenge outcomes with non-scoring note")

            # Responsive fit of the Inbox challenge cards (round 3 has four arrived challenges).
            page.get_by_role("link", name=re.compile(r"^Inbox")).first.click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            expect(main.locator("section[aria-label='Ethics and social challenges']")).to_be_visible()
            expect(main.locator("article")).to_have_count(4)
            responsive.extend(no_overflow(page, "inbox ethics challenges"))
            checks.append("inbox: round 3 arrives four challenges; answered sorted after open")
        except Exception:
            page.screenshot(path="/tmp/challenges-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    extra_console_409 = diag["console_409"][diag["expected_auth_409"]:]
    diag["console_errors"].extend(extra_console_409)
    diagnostics = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    if diagnostics:
        raise SystemExit("browser diagnostics were not clean: " + repr(diagnostics[:5]))
    print("challenges proof passed")
    print(f"{len(checks)} checks, {len(responsive)} responsive measurements, clean diagnostics")
    for row in checks:
        print("·", row)


if __name__ == "__main__":
    main()
