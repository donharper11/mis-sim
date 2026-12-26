"""Prove pack 0.8.0 Chapter 5 IT Lab: restored nav, LB-01..LB-04 live UI, Pending->In lab->Tested->Deployed,
config-change clears Tested, deterministic replays, real effects, map diagnostics and Debrief.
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
    page.wait_for_timeout(800)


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


def open_lab(page, main) -> None:
    link = page.get_by_role("link", name="IT Lab", exact=True)
    expect(link).to_be_visible()
    link.click()
    page.wait_for_function("() => location.pathname === '/lab'")
    page.wait_for_timeout(900)
    main = page.locator("main").first
    expect(main.get_by_role("heading", name="IT Lab", exact=True)).to_be_visible()


def open_module(main, code: str, name: str) -> None:
    main.get_by_role("button", name=re.compile(rf"{code}.*{re.escape(name)}")).click()
    expect(main.get_by_role("heading", name=name, exact=True)).to_be_visible()
    illustration = main.locator("section[aria-label='Lab illustration'] img")
    expect(illustration).to_be_visible()
    assert illustration.evaluate("img => img.complete && img.naturalWidth > 0"), f"{code} detail illustration did not load"
    box = illustration.bounding_box()
    assert box and box["height"] >= 100, f"{code} detail illustration is too small: {box}"


def back_to_lab(main) -> None:
    main.get_by_role("button", name="← IT Lab").click()
    expect(main.get_by_role("heading", name="IT Lab", exact=True)).to_be_visible()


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
            me = api(page, "GET", "/auth/me")["data"]
            iid = me["instance_id"]
            patch_decisions(page, iid, [
                {"key": "objectives_current", "op": "model_objectives", "objectives": ["innovation"]},
                {"key": "buy_hybrid_plat", "op": "model_buy", "option": "hybrid_plat", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
                {"key": "buy_edge_kit", "op": "model_buy", "option": "edge_kit", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
            ])
            staff = browser.new_page(viewport={"width": 1440, "height": 1000})
            staff.set_default_timeout(25_000)
            watch(staff, "instructor", diag)
            login_staff(staff, staff_password)
            close_round(staff, 1)
            close_round(staff, 2)
            checks.append("instructor closed rounds 1-2 (platform and edge hardware live)")

            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first
            open_lab(page, main)
            main = page.locator("main").first
            for label in ("Pending", "In lab", "Tested", "Deployed"):
                expect(main.get_by_text(label, exact=True).first).to_be_visible()
            for code in ("LB-01", "LB-02", "LB-03", "LB-04"):
                expect(main.get_by_text(code, exact=True).first).to_be_visible()
            expect(main.get_by_text("Server virtualization", exact=True)).to_be_visible()
            expect(main.get_by_text("Edge box on Line 2", exact=True)).to_be_visible()
            expect(main.get_by_text("Defect detection at the edge", exact=True)).to_be_visible()
            expect(main.get_by_text("Quantum chemistry pilot", exact=True)).to_be_visible()
            expect(main.get_by_text("Not started", exact=True)).to_have_count(4)
            expect(main.get_by_text("Blocked: LB-02 deployed", exact=False)).to_be_visible()
            expect(main.get_by_text("Ready to buy; needs a cloud quantum job before deploy", exact=False)).to_be_visible()
            expect(main.get_by_text("Microsoft Hyper-V on two Dell PowerEdge R760", exact=False)).to_have_count(0)
            checks.append("lab: restored nav, four modules, prerequisites, no sample data")

            # LB-01 full lifecycle with config-change-clears-Tested.
            open_module(main, "LB-01", "Server virtualization")
            checks.append("lab: selected module carries its illustration onto the detail screen")
            expect(main.get_by_text("✓ On-premises refresh or Hybrid platform live", exact=False)).to_be_visible()
            expect(main.get_by_text("round 3", exact=False).first).to_be_visible()
            main.get_by_role("button", name="Buy LB-01").click()
            expect(main.get_by_text("Lab purchased. It is Pending", exact=False)).to_be_visible()
            expect(main.get_by_text("Pending", exact=True).first).to_be_visible()
            expect(main.get_by_label("OS image")).to_have_value("ubuntu")
            expect(main.get_by_role("switch")).to_have_attribute("aria-checked", "false")
            main.get_by_role("switch").click()
            expect(main.get_by_role("switch")).to_have_attribute("aria-checked", "true")
            expect(main.get_by_text("Unsaved configuration changes.", exact=True)).to_be_visible()
            main.get_by_role("button", name="Save configuration").click()
            expect(main.get_by_text("Configuration saved.", exact=False)).to_be_visible()
            expect(main.get_by_text("In lab", exact=True).first).to_be_visible()
            main.get_by_role("button", name="Run last-quarter test").click()
            expect(main.get_by_text("Last-quarter replay complete.", exact=True)).to_be_visible()
            expect(main.get_by_text("Tested", exact=True).first).to_be_visible()
            expect(main.get_by_text("Month-end fits; host failure recovers in 5 minutes.", exact=True)).to_be_visible()
            # Change configuration after test: Tested is cleared and deploy is blocked.
            main.get_by_role("switch").click()
            expect(main.get_by_text("Unsaved configuration changes.", exact=True)).to_be_visible()
            expect(main.get_by_role("button", name="Run last-quarter test")).to_have_attribute("aria-disabled", "true")
            main.get_by_role("button", name="Save configuration").click()
            expect(main.get_by_text("Configuration saved.", exact=False)).to_be_visible()
            expect(main.get_by_text("In lab", exact=True).first).to_be_visible()
            expect(main.get_by_text("Month-end fits; host failure recovers in 5 minutes.", exact=True)).to_have_count(0)
            # Set HA back on, test again, deploy.
            main.get_by_role("switch").click()
            main.get_by_role("button", name="Save configuration").click()
            expect(main.get_by_text("In lab", exact=True).first).to_be_visible()
            main.get_by_role("button", name="Run last-quarter test").click()
            expect(main.get_by_text("Tested", exact=True).first).to_be_visible()
            expect(main.get_by_role("button", name="Deploy")).to_have_attribute("aria-disabled", "false")
            main.get_by_role("button", name="Deploy").click()
            expect(main.get_by_text("Deployed. Effects start from the next round close.", exact=True)).to_be_visible()
            expect(main.get_by_text("Deployed; effects start from round 4 close.", exact=False)).to_be_visible()
            checks.append("lab LB-01: Pending -> In lab -> Tested -> deploy and config change clears Tested")

            back_to_lab(main)
            expect(main.get_by_role("button", name=re.compile("LB-01 Deployed Server virtualization"))).to_be_visible()

            # LB-02 with real edge hardware prerequisite.
            open_module(main, "LB-02", "Edge box on Line 2")
            expect(main.get_by_text("✓ Edge box and sensor kit live", exact=False)).to_be_visible()
            main.get_by_role("button", name="Buy LB-02").click()
            expect(main.get_by_text("Lab purchased. It is Pending", exact=False)).to_be_visible()
            main.get_by_label("Wired sensors on Line 2").fill("2")
            main.get_by_label("Temperature stop threshold (C)").fill("84")
            main.get_by_role("button", name="Save configuration").click()
            expect(main.get_by_text("Configuration saved.", exact=False)).to_be_visible()
            main.get_by_role("button", name="Run last-quarter test").click()
            expect(main.get_by_text("Tested", exact=True).first).to_be_visible()
            expect(main.get_by_text("Caught 3 of 3 incidents; 0 false alarm(s).", exact=True)).to_be_visible()
            responsive.extend(no_overflow(page, "lab LB-02 tested detail"))
            main.get_by_role("button", name="Deploy").click()
            expect(main.get_by_text("Deployed. Effects start from the next round close.", exact=True)).to_be_visible()
            checks.append("lab LB-02: hardware prerequisite, config costs, replay caught 3/3 and deploy")
            back_to_lab(main)
            close_round(staff, 3)
            checks.append("instructor closed round 3")

            # Round 4: LB-02 deployed unlocks LB-03; LB-01 and LB-02 now apply effects.
            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first
            open_lab(page, main)
            main = page.locator("main").first
            open_module(main, "LB-01", "Server virtualization")
            expect(main.get_by_text("Old servers consolidated", exact=False)).to_be_visible()
            back_to_lab(main)
            open_module(main, "LB-03", "Defect detection at the edge")
            expect(main.get_by_text("✓ LB-02 deployed", exact=False)).to_be_visible()
            main.get_by_role("button", name="Buy LB-03").click()
            expect(main.get_by_text("Lab purchased. It is Pending", exact=False)).to_be_visible()
            main.get_by_label("Runs on").select_option("npu")
            main.get_by_label("Line 2 images labelled").fill("2000")
            main.get_by_role("switch").click()
            page.wait_for_timeout(200)
            main.get_by_role("button", name="Save configuration").click()
            expect(main.get_by_text("Configuration saved.", exact=False)).to_be_visible()
            main.get_by_role("button", name="Run last-quarter test").click()
            expect(main.get_by_text("Tested", exact=True).first).to_be_visible()
            expect(main.get_by_text("Caught 268/300 defects, scrapped 598 good cells, 0 unchecked.", exact=True)).to_be_visible()
            main.get_by_role("button", name="Deploy").click()
            expect(main.get_by_text("Deployed. Effects start from the next round close.", exact=True)).to_be_visible()
            checks.append("lab LB-03: unlocked by deployed LB-02, NPU retrain replay and deploy")
            back_to_lab(main)

            open_module(main, "LB-04", "Quantum chemistry pilot")
            expect(main.get_by_text("✓ Innovation objective selected", exact=False)).to_be_visible()
            expect(main.get_by_text("○ At least 1 cloud quantum job", exact=False)).to_be_visible()
            main.get_by_role("button", name="Buy LB-04").click()
            expect(main.get_by_text("Lab purchased. It is Pending", exact=False)).to_be_visible()
            main.get_by_role("button", name="Save configuration").click()
            expect(main.get_by_text("Configuration saved.", exact=False)).to_be_visible()
            main.get_by_role("button", name="Submit cloud job and test").click()
            expect(main.get_by_text("Tested", exact=True).first).to_be_visible()
            expect(main.get_by_text("Cloud quantum jobs submitted: 1", exact=True)).to_be_visible()
            expect(main.get_by_text("Answer found", exact=False).first).to_be_visible()
            main.get_by_role("button", name="Deploy").click()
            expect(main.get_by_text("Deployed. Effects start from the next round close.", exact=True)).to_be_visible()
            checks.append("lab LB-04: innovation gate, cloud job cost/replay and deploy")
            back_to_lab(main)
            close_round(staff, 4)
            staff.close()
            checks.append("instructor closed round 4")

            # Round 5: effects applied in round 4 record; map and Debrief show Lab status/effects.
            page.reload()
            page.wait_for_timeout(1200)
            view = api(page, "GET", f"/instances/{iid}/transformation")["data"]
            latest = view["history"][-1]["lab"]
            by_code = {row["code"]: row for row in latest}
            assert by_code["LB-01"]["status"] == "deployed" and by_code["LB-01"]["applied"] is True, by_code
            assert by_code["LB-02"]["status"] == "deployed" and by_code["LB-02"]["applied"] is True, by_code
            assert by_code["LB-03"]["status"] == "deployed" and by_code["LB-03"]["applied"] is False, by_code
            assert by_code["LB-04"]["status"] == "deployed" and by_code["LB-04"]["applied"] is False, by_code
            assert "Old servers consolidated" in by_code["LB-01"]["effect_note"]

            page.get_by_role("link", name="Enterprise map", exact=True).click()
            page.wait_for_timeout(1300)
            strip = page.locator("[aria-label='Supply-chain, CRM and system-role diagnostics']")
            expect(strip).to_be_visible()
            expect(strip.get_by_text("IT Lab", exact=False)).to_be_visible()
            expect(strip.get_by_text("LB-01: Deployed", exact=False)).to_be_visible()
            checks.append("enterprise map: IT Lab diagnostics status")

            page.get_by_role("link", name="Debrief", exact=True).click()
            page.wait_for_timeout(1100)
            main = page.locator("main").first
            section = main.get_by_role("region", name="IT Lab modules")
            expect(section).to_be_visible()
            for label in ("LB-01 · Server virtualization", "LB-02 · Edge box on Line 2",
                          "LB-03 · Defect detection at the edge", "LB-04 · Quantum chemistry pilot"):
                expect(section.get_by_text(label, exact=True)).to_be_visible()
            expect(section.get_by_text("Old servers consolidated", exact=False)).to_be_visible()
            expect(section.get_by_text("Line 2 edge rules catch 3 of 3", exact=False)).to_be_visible()
            responsive.extend(no_overflow(page, "debrief IT Lab modules"))
            checks.append("debrief: deployed Lab modules, replay and effect notes")
        except Exception:
            page.screenshot(path="/tmp/lab-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    extra_console_409 = diag["console_409"][diag["expected_auth_409"]:]
    diag["console_errors"].extend(extra_console_409)
    diagnostics = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    if diagnostics:
        raise SystemExit("browser diagnostics were not clean: " + repr(diagnostics[:5]))
    print("lab proof passed")
    print(f"{len(checks)} checks, {len(responsive)} responsive measurements, clean diagnostics")
    for row in checks:
        print("·", row)


if __name__ == "__main__":
    main()
