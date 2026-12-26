"""Prove pack 0.8.0 Chapter 2 system roles, DSS/ESS derivation and Power BI/Tableau.

Fresh Section O on a disposable SQLite database. Checks the cleaned Applications dual
landing, role chips/tooltips on wizard options, existing application cards and Marketplace
cards, derived DSS/ESS from real data/analytics/portal/security/sponsor configuration across
rounds (engine/API and card chips), Enterprise map diagnostics and Debrief, and responsive layout.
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
            page.get_by_role("link", name="Applications", exact=True).click()
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
            expect(main.get_by_role("button", name=re.compile(r"View existing applications")).first).to_be_visible()
            expect(main.get_by_role("button", name=re.compile(r"Add a new application")).first).to_be_visible()
            for legacy in ("Bullwhip Index", "CRM capabilities", "System roles", "Vendor demos"):
                expect(main.get_by_text(legacy, exact=True)).to_have_count(0)
            responsive.extend(no_overflow(page, "applications landing"))
            main.get_by_role("button", name=re.compile(r"Add a new application")).first.click()
            wizard = page.get_by_role("dialog", name="Add a new application")
            expect(wizard).to_be_visible()
            chips = set(wizard.locator(".dc-role-chip").all_inner_texts())
            for role in ("TPS", "MIS", "DSS", "ESS", "KMS"):
                assert role in chips, f"waiting for {role} role chip on application options, saw {chips}"
            wizard.get_by_role("button", name="Close add wizard", exact=True).click()
            expect(wizard).to_be_hidden()
            checks.append("applications: dual landing only and TPS/MIS/DSS/ESS/KMS role chips on application options")

            # Marketplace: Power BI and Tableau are real named products with MIS role tags.
            page.get_by_role("link", name="Marketplace", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            search = main.get_by_placeholder("Search a product, vendor or ID")
            search.fill("Power BI")
            page.wait_for_timeout(400)
            expect(main.get_by_role("button", name=re.compile(r"Microsoft Power BI"))).to_be_visible()
            expect(main.get_by_text("MIS", exact=True).first).to_be_visible()
            search.fill("Tableau")
            page.wait_for_timeout(400)
            expect(main.get_by_role("button", name=re.compile(r"Tableau"))).to_be_visible()
            checks.append("marketplace: Power BI and Tableau products with MIS role chips")

            # Configure the real estate: data foundation, integration, analytics, AI add-on,
            # Power BI with portal/security/sponsor, plus TPS and KMS systems.
            me = api(page, "GET", "/auth/me")["data"]
            iid = me["instance_id"]
            patch_decisions(page, iid, [
                {"key": "buy_warehouse", "op": "model_buy", "option": "warehouse", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
                {"key": "buy_integration", "op": "model_buy", "option": "integration", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
                {
                    "key": "buy_power_bi", "op": "model_buy", "option": "power_bi", "rollout": "basic",
                    "train": 1, "licences": 1, "cutover": "bigbang",
                    "addons": {"analytics": 60, "mobile_portal": 60, "security": 60}, "rollout_sponsor": 60,
                },
                {"key": "buy_hubspot", "op": "model_buy", "option": "hubspot", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
                {"key": "buy_collab", "op": "model_buy", "option": "collab", "rollout": "basic", "train": 1, "licences": 1, "cutover": "bigbang"},
            ])
            staff = browser.new_page(viewport={"width": 1440, "height": 1000})
            staff.set_default_timeout(25_000)
            watch(staff, "instructor", diag)
            login_staff(staff, staff_password)
            close_round(staff, 1)
            checks.append("instructor closed round 1")

            # Round 2: systems are live; DSS and ESS are derived from real configuration.
            live = api(page, "GET", f"/instances/{iid}/transformation")["data"]
            role_rows = {row["key"]: row for row in live["system_types"]["roles"]}
            assert role_rows["dss"]["status_text"] == "Enabled", role_rows["dss"]
            assert role_rows["ess"]["status_text"] == "Enabled", role_rows["ess"]
            page.reload()
            page.wait_for_timeout(1200)
            page.get_by_role("link", name="Applications", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            expect(main.get_by_role("heading", name="Applications", exact=True)).to_be_visible()
            expect(main.get_by_text("System roles", exact=True)).to_have_count(0)
            checks.append("engine: DSS and ESS derived after real configuration (no separate System roles card on Applications)")

            # Applications plan card itself shows role chips with prerequisite tooltip.
            main.get_by_role("button", name=re.compile(r"View existing applications")).click()
            page.wait_for_timeout(600)
            power_card = main.locator("button.dc-card").filter(has_text="Microsoft Power BI").first
            expect(power_card).to_be_visible()
            role_texts = [text.strip() for text in power_card.locator(".dc-role-chip").all_inner_texts()]
            for role in ("MIS", "DSS-enabled", "ESS-enabled"):
                assert role in role_texts, f"Power BI plan card missing {role} chip, saw {role_texts}"
            role_wrap = power_card.locator(".dc-role-chip").first.locator("xpath=..")
            assert "DSS-enabled" in (role_wrap.get_attribute("title") or ""), role_wrap.get_attribute("title")
            checks.append("applications: Power BI plan card shows MIS · DSS-enabled · ESS-enabled role chips and tooltip")

            # Marketplace Power BI card carries the derived role chips.
            page.get_by_role("link", name="Marketplace", exact=True).click()
            page.wait_for_timeout(900)
            main = page.locator("main").first
            search = main.get_by_placeholder("Search a product, vendor or ID")
            search.fill("Power BI")
            page.wait_for_timeout(400)
            market_card = main.get_by_role("button", name=re.compile(r"Microsoft Power BI")).first
            expect(market_card).to_be_visible()
            market_roles = [text.strip() for text in market_card.locator(".dc-role-chip").all_inner_texts()]
            for role in ("MIS", "DSS-enabled", "ESS-enabled"):
                assert role in market_roles, f"Marketplace Power BI card missing {role} chip, saw {market_roles}"
            checks.append("marketplace: derived DSS/ESS role chips on Power BI card")

            # Close round 2 so the round record (and Debrief) has DSS/ESS enabled.
            close_round(staff, 2)
            staff.close()
            checks.append("instructor closed round 2")

            view = api(page, "GET", f"/instances/{iid}/transformation")["data"]
            roles = {row["key"]: row for row in view["system_types"]["roles"]}
            assert {key: roles[key]["status_text"] for key in ("tps", "mis", "dss", "ess", "kms")} == {
                "tps": "Active", "mis": "Active", "dss": "Enabled", "ess": "Enabled", "kms": "Active",
            }, roles
            nodes = {node["id"]: node for node in view["map"]["nodes"]}
            assert nodes["opt:power_bi"]["cluster"] == "analytics"
            edges = {(edge["from"], edge["to"], edge["label"]) for edge in view["map"]["edges"]}
            assert ("opt:warehouse", "opt:power_bi", "Cleansed data feed") in edges, edges

            # Enterprise map diagnostics strip includes system roles and data -> BI node.
            page.reload()
            page.wait_for_timeout(1200)
            page.get_by_role("link", name="Enterprise map", exact=True).click()
            page.wait_for_timeout(1400)
            strip = page.locator("[aria-label='Supply-chain, CRM and system-role diagnostics']")
            expect(strip).to_be_visible()
            expect(strip.get_by_text("System roles", exact=False)).to_be_visible()
            expect(strip.get_by_text("DSS: Enabled", exact=False)).to_be_visible()
            expect(strip.get_by_text("ESS: Enabled", exact=False)).to_be_visible()
            expect(page.get_by_text("Microsoft Power BI", exact=False).first).to_be_visible()
            checks.append("enterprise map: system-role diagnostics and Power BI node")

            # Debrief explains enabled roles and prerequisites.
            page.get_by_role("link", name="Debrief", exact=True).click()
            page.wait_for_timeout(1000)
            main = page.locator("main").first
            expect(main.get_by_text("System roles", exact=False).first).to_be_visible()
            expect(main.get_by_text("DSS · Enabled", exact=False).first).to_be_visible()
            expect(main.get_by_text("ESS · Enabled", exact=False).first).to_be_visible()
            expect(main.get_by_text("Executive presentation live", exact=False).first).to_be_visible()
            expect(main.get_by_text("TPS, MIS and KMS", exact=False).first).to_be_visible()
            responsive.extend(no_overflow(page, "debrief system roles"))
            checks.append("debrief: system roles and prerequisites")
        except Exception:
            page.screenshot(path="/tmp/ch2-fail.png", full_page=True)
            raise
        finally:
            browser.close()

    extra_console_409 = diag["console_409"][diag["expected_auth_409"]:]
    diag["console_errors"].extend(extra_console_409)
    diagnostics = diag["page_errors"] + diag["console_errors"] + diag["http_errors"]
    if diagnostics:
        raise SystemExit("browser diagnostics were not clean: " + repr(diagnostics[:5]))
    print("ch2 proof passed")
    print(f"{len(checks)} checks, {len(responsive)} responsive measurements, clean diagnostics")
    for row in checks:
        print("·", row)


if __name__ == "__main__":
    main()
