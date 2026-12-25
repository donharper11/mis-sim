"""Prove pack 0.8.0 Chapter 9 Bullwhip, signal-sharing policy and CRM roles in the UI.

Uses a fresh Section O on a disposable SQLite database. The proof checks that the
Applications landing stays clean (dual cards only, no Bullwhip/CRM/System-roles/Vendor-
demos blocks), that application cards carry their own CRM role tags, exercises signal-
sharing prerequisite refusal and persistence through the transformation API, derives
operational and analytical CRM with real purchased systems and clean customer data, and
verifies Dashboard, Enterprise map and Debrief diagnostics.
"""

from __future__ import annotations

import ast
import json
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]


def _literal(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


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
        if "status of 422 (Unprocessable Entity)" in message.text:
            diag["console_422"].append(f"{label}: {message.text}")
            return
        diag["console_errors"].append(f"{label}: {message.text}")

    def on_response(response):
        if response.status < 400:
            return
        if response.status == 409 and response.url.endswith("/api/auth/login"):
            diag["expected_auth_409"] += 1
            return
        if response.status == 422 and response.url.endswith("/transformation"):
            diag["validation_422"] += 1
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
    if current["status"] != 200:
        raise SystemExit(f"could not read transformation view: {current}")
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


def main() -> None:
    diag = {"page_errors": [], "console_errors": [], "console_409": [], "console_422": [], "http_errors": [],
            "expected_auth_409": 0, "validation_422": 0}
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
            page.get_by_role("link", name="Applications", exact=True).click()
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
            expect(main.get_by_role("button", name=re.compile(r"View existing applications")).first).to_be_visible()
            expect(main.get_by_role("button", name=re.compile(r"Add a new application")).first).to_be_visible()
            for legacy in ("Bullwhip Index", "CRM capabilities", "System roles", "Vendor demos"):
                expect(main.get_by_text(legacy, exact=True)).to_have_count(0)
            responsive.extend(no_overflow(page, "applications clean landing"))
            checks.append("applications: clean dual landing with no Bullwhip/CRM/System-roles/Vendor-demos blocks")

            # Forecast sharing without a supplier channel is refused by the transformation API.
            me = api(page, "GET", "/auth/me")["data"]
            iid = me["instance_id"]
            current = api(page, "GET", f"/instances/{iid}/transformation")["data"]
            refused = api(page, "PATCH", f"/instances/{iid}/transformation", {
                "expected_revision": current["revision"],
                "commands": [{"key": "supply_chain_current", "op": "model_supply_chain", "signal_sharing": "forecast"}],
            })
            assert refused["status"] != 200 and "supplier collaboration channel" in str(refused["data"]).lower(), refused
            checks.append("api: signal-sharing prerequisite refusal without a supplier channel")

            # Set up real systems and clean customer data through the same API the wizard uses.
            me = api(page, "GET", "/auth/me")["data"]
            iid = me["instance_id"]
            patch_decisions(page, iid, [
                {"key": "obj_current", "op": "model_objectives", "objectives": ["customer_supplier_intimacy"]},
                {"key": "hire_developer", "op": "model_hire", "kind": "developer", "units": 1},
                {"key": "buy_scm_suite", "op": "model_buy", "option": "scm_suite", "rollout": "basic", "train": 1, "licences": 1, "cutover": "phased"},
                {"key": "buy_salesforce", "op": "model_buy", "option": "salesforce", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
                {"key": "buy_integration", "op": "model_buy", "option": "integration", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
                {"key": "buy_warehouse", "op": "model_buy", "option": "warehouse", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
                {"key": "cleanse_customer", "op": "model_data", "action": "cleanse", "entity": "customer"},
            ])
            staff = browser.new_page(viewport={"width": 1440, "height": 1000})
            staff.set_default_timeout(25_000)
            watch(staff, "instructor", diag)
            login_staff(staff, staff_password)
            close_round(staff, 1)
            checks.append("instructor closed round 1")

            # Round 2: complete the analytical CRM foundation (all go live in round 3).
            page.reload()
            page.wait_for_timeout(1200)
            patch_decisions(page, iid, [
                {"key": "buy_bi_olap", "op": "model_buy", "option": "bi_olap", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
                {"key": "buy_cvp", "op": "model_buy", "option": "customer_value_platform", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
            ])
            close_round(staff, 2)
            checks.append("instructor closed round 2")

            # Round 3: SCM is live; operational CRM is active; analytical CRM is enabled by clean data + store + analytics + customer analytics.
            page.reload()
            page.wait_for_timeout(1200)
            page.get_by_role("link", name="Applications", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
            for legacy in ("Bullwhip Index", "CRM capabilities", "System roles", "Vendor demos"):
                expect(main.get_by_text(legacy, exact=True)).to_have_count(0)
            main.get_by_role("button", name=re.compile(r"View existing applications")).click()
            page.wait_for_timeout(600)
            salesforce_card = main.locator("button.dc-card").filter(has_text="Salesforce").first
            expect(salesforce_card).to_be_visible()
            salesforce_roles = [text.strip() for text in salesforce_card.locator(".dc-role-chip").all_inner_texts()]
            assert "Operational CRM" in salesforce_roles, salesforce_roles
            checks.append("applications: Salesforce card carries its CRM role tag; no separate Bullwhip/CRM/System-roles card")

            # Save the signal-sharing policy through the transformation API now that the SCM channel is live.
            patch_decisions(page, iid, [{"key": "supply_chain_current", "op": "model_supply_chain", "signal_sharing": "forecast"}])
            saved = api(page, "GET", f"/instances/{iid}/transformation")["data"]
            assert saved["supply_chain"]["policy"]["selected"] == "forecast", saved["supply_chain"]["policy"]
            checks.append("api: operational + analytical CRM derived; signal policy saved as forecast")
            page.reload()
            page.wait_for_timeout(1200)
            main = page.locator("main").first

            # Saving an unrelated plan on Applications must preserve the saved signal choice.
            main.get_by_role("button", name=re.compile(r"Add a new application")).first.click()
            wizard = page.get_by_role("dialog", name="Add a new application")
            expect(wizard).to_be_visible()
            wizard.get_by_role("button", name=re.compile(r"Supplier extranet")).click()
            wizard.get_by_role("button", name="Next: configure add-ons").click()
            wizard.get_by_role("button", name="Next: review").click()
            wizard.get_by_role("button", name="Save for this round").click()
            expect(page.get_by_role("dialog")).to_have_count(0)
            page.reload()
            page.wait_for_timeout(1200)
            kept = api(page, "GET", f"/instances/{iid}/transformation")["data"]
            assert kept["supply_chain"]["policy"]["selected"] == "forecast", kept["supply_chain"]["policy"]
            checks.append("api: plan save preserves supply-chain choice")

            # Close round 3 so the policy takes effect and the Bullwhip Index settles with SCM dampening.
            close_round(staff, 3)
            staff.close()
            checks.append("instructor closed round 3")

            view = api(page, "GET", f"/instances/{iid}/transformation")["data"]
            bw = view["supply_chain"]["bullwhip"]
            crm = view["supply_chain"]["crm"]
            assert bw["round"] == 3 and bw["is_baseline"] is False, bw
            assert float(bw["raw"]) > 0 and float(bw["damp"]) > 0, bw
            assert crm["operational"]["enabled"] is True and crm["analytical"]["enabled"] is True, crm

            page.reload()
            page.wait_for_timeout(1200)
            page.get_by_role("link", name="Applications", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
            for legacy in ("Bullwhip Index", "CRM capabilities", "System roles", "Vendor demos"):
                expect(main.get_by_text(legacy, exact=True)).to_have_count(0)
            main.get_by_role("button", name=re.compile(r"View existing applications")).click()
            page.wait_for_timeout(600)
            salesforce_card = main.locator("button.dc-card").filter(has_text="Salesforce").first
            expect(salesforce_card).to_be_visible()
            salesforce_roles = [text.strip() for text in salesforce_card.locator(".dc-role-chip").all_inner_texts()]
            assert "Operational CRM" in salesforce_roles, salesforce_roles
            responsive.extend(no_overflow(page, "applications ch9 closed round"))
            checks.append("applications: clean workspace after round close; CRM role tags stay on application cards; Bullwhip/CRM diagnostics live on Dashboard, map and Debrief")

            # Marketplace role tags for CRM options.
            page.get_by_role("link", name="Marketplace", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            search = main.get_by_placeholder("Search a product, vendor or ID")
            search.fill("Salesforce")
            page.wait_for_timeout(400)
            expect(main.get_by_text("Operational CRM", exact=False).first).to_be_visible()
            search.fill("Customer value")
            page.wait_for_timeout(400)
            expect(main.get_by_text("Analytical CRM", exact=False).first).to_be_visible()
            checks.append("marketplace: CRM role tags")

            # Dashboard supporting diagnostic and CRM roles.
            page.get_by_role("link", name="Dashboard", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            expect(main.get_by_text("Bullwhip Index", exact=False).first).to_be_visible()
            expect(main.get_by_text(bw["value_text"], exact=False).first).to_be_visible()
            expect(main.get_by_text("CRM roles", exact=False).first).to_be_visible()
            expect(main.get_by_text("Operational CRM: Active", exact=True)).to_be_visible()
            expect(main.get_by_text("Analytical CRM: Enabled", exact=True)).to_be_visible()
            responsive.extend(no_overflow(page, "dashboard ch9"))
            checks.append("dashboard: Bullwhip index and CRM roles")

            # Enterprise map diagnostics strip.
            page.get_by_role("link", name="Enterprise map", exact=True).click()
            page.wait_for_timeout(1200)
            body = page.locator("body")
            expect(page.locator("[aria-label='Supply-chain, CRM and system-role diagnostics']")).to_be_visible()
            expect(body.get_by_text("Bullwhip Index", exact=False).first).to_be_visible()
            expect(body.get_by_text("Operational CRM", exact=False).first).to_be_visible()
            checks.append("enterprise map: supply-chain and CRM diagnostics")

            # Debrief explains the index and the CRM capabilities.
            page.get_by_role("link", name="Debrief", exact=True).click()
            page.wait_for_timeout(1000)
            body = page.locator("body")
            expect(body.get_by_text("Bullwhip diagnostic", exact=False).first).to_be_visible()
            expect(body.get_by_text("CRM capabilities", exact=False).first).to_be_visible()
            expect(body.get_by_text("Analytical CRM", exact=False).first).to_be_visible()
            expect(body.get_by_text("Customer churn: Customer analytics 10%", exact=False).first).to_be_visible()
            expect(body.get_by_text("does not add a second score", exact=False).first).to_be_visible()
            checks.append("debrief: Bullwhip and CRM explanations")
        except Exception:
            page.screenshot(path="/tmp/ch9-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    extra_console_409 = diag["console_409"][diag["expected_auth_409"]:]
    diag["console_errors"].extend(extra_console_409)
    if diag["validation_422"] != 1:
        diag["http_errors"].append(f"expected exactly one deliberate 422 validation refusal, saw {diag['validation_422']}")
    extra_console_422 = diag["console_422"][diag["validation_422"]:]
    diag["console_errors"].extend(extra_console_422)
    diagnostics = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    if diagnostics:
        raise SystemExit("browser diagnostics were not clean: " + repr(diagnostics[:5]))
    print("ch9 proof passed")
    print(f"{len(checks)} checks, {len(responsive)} responsive measurements, clean diagnostics")
    for row in checks:
        print("·", row)


if __name__ == "__main__":
    main()
