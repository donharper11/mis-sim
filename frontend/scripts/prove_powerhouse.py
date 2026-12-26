"""Prove pack 0.8.0 Chapter 5 IT Powerhouse: restored nav, 8 programs, targets, planning/cancel,
active/expired lifecycle, diminishing repeat, derived calendar and Debrief.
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


def api(page, method: str, path: str, body: dict | None = None) -> dict:
    return page.evaluate(
        """async ({ method, path, body }) => {
          const token = sessionStorage.getItem('mis_sim.access_token');
          const headers = { 'Content-Type': 'application/json' };
          if (token) headers.Authorization = 'Bearer ' + token;
          const res = await fetch('/api' + path, {
            method, headers,
            body: body === null || body === undefined ? undefined : JSON.stringify(body),
          });
          const text = await res.text();
          let data = null;
          try { data = text ? JSON.parse(text) : null; } catch (e) { data = text; }
          return { status: res.status, data };
        }""",
        {"method": method, "path": path, "body": body},
    )


def patch_decisions(page, instance_id: int, commands: list[dict]) -> dict:
    current = api(page, "GET", f"/instances/{instance_id}/transformation")
    result = api(page, "PATCH", f"/instances/{instance_id}/transformation", {
        "expected_revision": current["data"]["revision"],
        "commands": commands,
    })
    if result["status"] != 200:
        raise SystemExit(f"setup patch failed: {result}")
    return result["data"]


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


def open_powerhouse(page, main) -> None:
    link = page.get_by_role("link", name="IT Powerhouse", exact=True)
    expect(link).to_be_visible()
    link.click()
    page.wait_for_function("() => location.pathname === '/powerhouse'")
    page.wait_for_timeout(1000)
    main = page.locator("main").first
    expect(main.get_by_role("heading", name="IT Powerhouse", exact=True)).to_be_visible()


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
            # Put a real go-live on the plan so PB-01/PB-07 have a valid target option.
            me = api(page, "GET", "/auth/me")["data"]
            iid = me["instance_id"]
            patch_decisions(page, iid, [
                {"key": "buy_collab", "op": "model_buy", "option": "collab", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
            ])
            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first
            open_powerhouse(page, main)
            main = page.locator("main").first
            expect(main.get_by_text("Programs this round: 0 of 2", exact=True).first).to_be_visible()
            expect(main.get_by_text("0 programs · 0 active · 0 planned this round", exact=True)).to_be_visible()
            expect(main.get_by_role("button", name=re.compile("Implement a new program"))).to_be_visible()
            checks.append("powerhouse: restored nav and live landing")

            # Browse 8 programs with the three Table 1.3 asset filters.
            main.get_by_role("button", name=re.compile("Implement a new program")).click()
            page.wait_for_timeout(300)
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Implement a new program", exact=True)).to_be_visible()
            for code in ("PB-01", "PB-02", "PB-03", "PB-04", "PB-05", "PB-06", "PB-07", "PB-08"):
                expect(main.get_by_text(code, exact=True).first).to_be_visible()
            shop_cards = main.locator("button.card")
            shop_imgs = shop_cards.locator("img")
            expect(shop_imgs.first).to_be_visible()
            assert shop_cards.count() >= 8 and shop_imgs.count() == shop_cards.count(), f"shop cards missing images: {shop_imgs.count()} of {shop_cards.count()}"
            assert shop_imgs.first.evaluate("img => img.complete && img.naturalWidth > 0"), "shop card image not loaded"
            expect(main.get_by_text("Process redesign sprint", exact=True)).to_be_visible()
            expect(main.get_by_text("Industry standards group", exact=True)).to_be_visible()
            main.get_by_role("button", name="Organizational", exact=True).click()
            expect(main.get_by_text("Process redesign sprint", exact=True)).to_be_visible()
            expect(main.get_by_text("Decision-rights workshop", exact=True)).to_be_visible()
            expect(main.get_by_text("Executive roadshow", exact=True)).to_have_count(0)
            main.get_by_role("button", name="Managerial", exact=True).click()
            expect(main.get_by_text("Executive roadshow", exact=True)).to_be_visible()
            expect(main.get_by_text("Process redesign sprint", exact=True)).to_have_count(0)
            main.get_by_role("button", name="All", exact=True).click()
            checks.append("powerhouse: eight programs and asset filters")

            # PB-01 targeted go-live: open modal, choose target, add to plan.
            main.get_by_role("button", name=re.compile("Process redesign sprint")).click()
            dialog = page.get_by_role("dialog", name="Program details")
            expect(dialog).to_be_visible()
            expect(dialog.get_by_text("$0.12M · 1 round", exact=True)).to_be_visible()
            expect(dialog.get_by_text("Boosts process and redesign capture", exact=False)).to_be_visible()
            dialog.get_by_label("Program target").select_option(label="Collaboration and email suite")
            page.wait_for_timeout(250)
            dialog = page.get_by_role("dialog", name="Program details")
            expect(dialog.get_by_label("Program target")).to_have_value("collab")
            expect(dialog.get_by_text("Round 2", exact=True)).to_be_visible()
            expect(dialog.get_by_text("Starts next round", exact=False)).to_be_visible()
            dialog.get_by_role("button", name="Add program").click()
            expect(dialog).to_have_count(0)
            main = page.locator("main").first
            expect(main.get_by_text("Program added for next round", exact=False).first).to_be_visible()
            expect(main.get_by_role("heading", name="Programs", exact=True)).to_be_visible()
            row_pb01 = main.locator("tr", has_text="PB-01")
            expect(row_pb01).to_contain_text("Process redesign sprint")
            expect(row_pb01.locator("img")).to_be_visible()
            assert row_pb01.locator("img").evaluate("img => img.complete && img.naturalWidth > 0"), "existing program row image not loaded"
            expect(row_pb01).to_contain_text("Collaboration and email suite")
            expect(row_pb01).to_contain_text("Planned for next round")
            expect(row_pb01).to_contain_text("Round 2")
            expect(main.get_by_text("Programs this round: 1 of 2", exact=True)).to_be_visible()
            checks.append("powerhouse: PB-01 targeted go-live planned")

            # Add PB-03; the third program is blocked by the 2-per-round limit.
            main.get_by_role("button", name="Implement a new program").click()
            page.wait_for_timeout(250)
            main = page.locator("main").first
            after_save_cards = main.locator("button.card")
            after_save_imgs = after_save_cards.locator("img")
            expect(after_save_imgs.first).to_be_visible()
            assert after_save_cards.count() >= 8 and after_save_imgs.count() == after_save_cards.count(), f"shop images lost after saving a program: {after_save_imgs.count()} of {after_save_cards.count()}"
            main.get_by_role("button", name=re.compile("Executive roadshow")).click()
            dialog = page.get_by_role("dialog", name="Program details")
            dialog.get_by_role("button", name="Add program").click()
            expect(dialog).to_have_count(0)
            main = page.locator("main").first
            expect(main.locator("tr", has_text="PB-03")).to_contain_text("Executive roadshow")
            expect(main.get_by_text("Programs this round: 2 of 2", exact=True)).to_be_visible()
            main.get_by_role("button", name="Implement a new program").click()
            main.get_by_role("button", name=re.compile("Innovation challenge")).click()
            dialog = page.get_by_role("dialog", name="Program details")
            expect(dialog.get_by_text("You have committed 2 programs this round", exact=False)).to_be_visible()
            expect(dialog.get_by_role("button", name="Add program")).to_have_attribute("aria-disabled", "true")
            dialog.get_by_role("button", name="Cancel", exact=True).click()
            checks.append("powerhouse: two-program round limit enforced in UI")

            # Cancel planned PB-03 before close; add unit-targeted PB-02 instead.
            main = page.locator("main").first
            main.get_by_role("button", name="← Back").click()
            main.get_by_role("button", name=re.compile("View programs")).click()
            main = page.locator("main").first
            row_pb03 = main.locator("tr", has_text="PB-03")
            row_pb03.get_by_role("button", name="Cancel").click()
            expect(main.get_by_text("Program cancelled before the round closed", exact=False)).to_be_visible()
            expect(main.locator("tr", has_text="PB-03")).to_have_count(0)
            expect(main.get_by_text("Programs this round: 1 of 2", exact=True)).to_be_visible()
            main.get_by_role("button", name="Implement a new program").click()
            main.get_by_role("button", name=re.compile("Decision-rights workshop")).click()
            dialog = page.get_by_role("dialog", name="Program details")
            dialog.get_by_label("Program target").select_option(label="Operations")
            page.wait_for_timeout(250)
            dialog = page.get_by_role("dialog", name="Program details")
            dialog.get_by_role("button", name="Add program").click()
            expect(dialog).to_have_count(0)
            main = page.locator("main").first
            row_pb02 = main.locator("tr", has_text="PB-02")
            expect(row_pb02).to_contain_text("Operations")
            expect(row_pb02).to_contain_text("Planned for next round")
            checks.append("powerhouse: cancel before close and unit target")
            responsive.extend(no_overflow(page, "powerhouse programs table"))

            # Derived non-scoring calendar events from the real programs and units.
            main.get_by_role("button", name="← Back").click()
            main.get_by_role("button", name=re.compile("Programs on the calendar")).click()
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Programs on the firm calendar", exact=True)).to_be_visible()
            expect(main.get_by_text("Process redesign workshop", exact=True)).to_be_visible()
            expect(main.get_by_text("Decision-rights workshop", exact=True)).to_be_visible()
            expect(main.get_by_text("Starting next round", exact=True).first).to_be_visible()
            expect(main.get_by_text("Invited:", exact=False).first).to_be_visible()
            expect(main.get_by_text("narrative and non-scoring", exact=False).first).to_be_visible()
            cal_img = main.locator("section.card img").first
            expect(cal_img).to_be_visible()
            assert cal_img.evaluate("img => img.complete && img.naturalWidth > 0"), "calendar event image not loaded"
            checks.append("powerhouse: derived non-scoring calendar")

            staff = browser.new_page(viewport={"width": 1440, "height": 1000})
            staff.set_default_timeout(25_000)
            watch(staff, "instructor", diag)
            login_staff(staff, staff_password)
            close_round(staff, 1)
            checks.append("instructor closed round 1")

            # Round 2: programs are active; no cancel; repeat PB-01 shows 0.60x note.
            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first
            open_powerhouse(page, main)
            main = page.locator("main").first
            expect(main.get_by_text("2 programs · 2 active · 0 planned this round", exact=True)).to_be_visible()
            main.get_by_role("button", name=re.compile("View programs")).click()
            main = page.locator("main").first
            expect(main.locator("tr", has_text="PB-01")).to_contain_text("Active")
            expect(main.locator("tr", has_text="PB-02")).to_contain_text("Active")
            expect(main.get_by_role("button", name="Cancel")).to_have_count(0)
            main.get_by_role("button", name="Implement a new program").click()
            main.get_by_role("button", name=re.compile("Process redesign sprint")).click()
            dialog = page.get_by_role("dialog", name="Program details")
            expect(dialog.get_by_text("Committed before (1 prior)", exact=False)).to_be_visible()
            expect(dialog.get_by_text("0.60×", exact=False)).to_be_visible()
            dialog.get_by_label("Program target").select_option(label="Collaboration and email suite")
            page.wait_for_timeout(250)
            dialog = page.get_by_role("dialog", name="Program details")
            dialog.get_by_role("button", name="Add program").click()
            expect(dialog).to_have_count(0)
            main = page.locator("main").first
            new_pb01 = main.locator("tr", has_text="PB-01").filter(has_text="Planned for next round")
            expect(new_pb01).to_contain_text("×0.60")
            expect(main.get_by_text("Programs this round: 1 of 2", exact=True)).to_be_visible()
            checks.append("powerhouse: active programs, no mid-duration cancel, repeat 0.60x")

            # Calendar shows active events; close round 2 so first programs expire in round 3.
            main.get_by_role("button", name="← Back").click()
            main.get_by_role("button", name=re.compile("Programs on the calendar")).click()
            main = page.locator("main").first
            expect(main.get_by_text("Running this round", exact=True).first).to_be_visible()
            expect(main.get_by_text("Process redesign workshop", exact=True).first).to_be_visible()
            close_round(staff, 2)
            staff.close()
            checks.append("instructor closed round 2")

            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first
            open_powerhouse(page, main)
            main = page.locator("main").first
            main.get_by_role("button", name=re.compile("View programs")).click()
            main = page.locator("main").first
            expect(main.locator("tr", has_text="PB-01").filter(has_text="Expired").first).to_contain_text("×1.00")
            expect(main.locator("tr", has_text="PB-01").filter(has_text="Active").first).to_contain_text("×0.60")
            expect(main.locator("tr", has_text="PB-02")).to_contain_text("Expired")
            checks.append("powerhouse: active to expired lifecycle visible")

            # Debrief shows the program plan, statuses and effect notes.
            page.get_by_role("link", name="Debrief", exact=True).click()
            page.wait_for_timeout(1100)
            main = page.locator("main").first
            section = main.get_by_role("region", name="IT Powerhouse programs")
            expect(section).to_be_visible()
            expect(section.get_by_text("PB-01 · Process redesign sprint", exact=True).first).to_be_visible()
            expect(section.get_by_text("PB-02 · Decision-rights workshop", exact=True)).to_be_visible()
            expect(section.get_by_text("Active", exact=True).first).to_be_visible()
            expect(section.get_by_text("Boosts process and redesign capture", exact=False).first).to_be_visible()
            responsive.extend(no_overflow(page, "debrief powerhouse programs"))
            checks.append("debrief: IT Powerhouse programs and effects")
        except Exception:
            page.screenshot(path="/tmp/powerhouse-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    extra_console_409 = diag["console_409"][diag["expected_auth_409"]:]
    diag["console_errors"].extend(extra_console_409)
    diagnostics = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    if diagnostics:
        raise SystemExit("browser diagnostics were not clean: " + repr(diagnostics[:5]))
    print("powerhouse proof passed")
    print(f"{len(checks)} checks, {len(responsive)} responsive measurements, clean diagnostics")
    for row in checks:
        print("·", row)


if __name__ == "__main__":
    main()
