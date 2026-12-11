"""Refuse an over-budget plan on the designed Marketplace, then read one closed round.

Does not know production ports. Passwords are read from the seed source and not printed.
The round is closed through the instructor advance API, not the instructor screens.
"""
from __future__ import annotations

import ast
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ["DESIGN_BASE"]
ROOT = Path(__file__).resolve().parents[2]
SHORTFALL = "These decisions cost $50,000 more than the transformation budget."
RAW_KEYS = ("firm_score", "learning_growth", "learning_and_growth")


def _literal(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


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
        value = _literal(node.args[0])
        if value:
            return value
    raise SystemExit("student password literal was not found")


def instructor_password() -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    mod = ast.parse(src)
    for node in ast.walk(mod):
        if not isinstance(node, ast.Tuple) or len(node.elts) < 4:
            continue
        if _literal(node.elts[0]) != "m2.instructor.a@example.edu":
            continue
        value = _literal(node.elts[3])
        if value:
            return value
    raise SystemExit("instructor password literal was not found")


def post_json(path: str, payload: dict, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(payload).encode(),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise SystemExit(f"{path} failed: {exc.code} {detail}") from exc


def advance_round(instance_id: int) -> None:
    login = post_json("/api/auth/staff-login", {
        "email": "m2.instructor.a@example.edu",
        "password": instructor_password(),
    })
    token = login.get("access_token")
    if not token:
        raise SystemExit("staff login did not return a token")
    result = post_json(f"/api/instances/{instance_id}/round-control/advance", {}, token)
    if result.get("next_round") != 2 or not result.get("advanced"):
        raise SystemExit(f"advance did not close round 1: next_round={result.get('next_round')}")


def add_system(page, name: str):
    # A slash inside a name regex breaks Playwright's selector parser.
    page.get_by_role("button", name=name).first.click()
    dialog = page.get_by_role("dialog", name=name)
    expect(dialog).to_be_visible()
    dialog.get_by_role("button", name="None, announcement only").click()
    dialog.get_by_role("button", name="Big bang").click()
    dialog.get_by_label("People trained, percent").fill("0")
    dialog.get_by_label("Licences, percent").fill("100")
    dialog.get_by_role("button", name="Add to this round").click()
    expect(dialog).to_contain_text("Added to this round")
    return dialog


def expect_saved_count(page, count: str) -> None:
    expect(page.get_by_text(re.compile(rf"^Saved this round\s+{count}$"))).to_be_visible()


def expect_reload_has_no_plan(page) -> None:
    expect_saved_count(page, "0")
    for name in ("SAP S/4HANA Cloud", "Custom ERP"):
        page.get_by_role("button", name=name).first.click()
        dialog = page.get_by_role("dialog", name=name)
        expect(dialog).to_be_visible()
        expect(dialog).not_to_contain_text("0% trained")
        expect(dialog).not_to_contain_text("100% licensed")
        dialog.get_by_role("button", name="Close", exact=True).click()
        expect(dialog).to_be_hidden()


def main() -> None:
    password = student_password()
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(30000)
        page.on("pageerror", lambda err: errors.append(str(err)))
        try:
            page.goto(f"{BASE}/login")
            page.get_by_label("Student ID").fill("M2-301")
            page.get_by_label("Password").fill(password)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_function("() => location.pathname !== '/login'")
            page.get_by_role("link", name="Marketplace", exact=True).click()
            expect(page.get_by_role("heading", name="Marketplace", exact=True)).to_be_visible()
            expect(page.get_by_text("record this round")).to_be_visible()

            sap = add_system(page, "SAP S/4HANA Cloud")
            sap.get_by_role("button", name="Close", exact=True).click()
            expect(sap).to_be_hidden()
            custom = add_system(page, "Custom ERP")
            custom.get_by_role("button", name="Save", exact=True).click()
            alert = custom.get_by_role("alert")
            expect(alert).to_have_text(SHORTFALL)
            expect(custom).not_to_contain_text("Saved for this round")
            expect(custom).not_to_contain_text("There is not enough capital for this decision.")
            custom.get_by_role("button", name="Close", exact=True).click()
            expect(custom).to_be_hidden()
            expect(page.get_by_role("alert")).to_have_text(SHORTFALL)
            expect_saved_count(page, "0")

            page.reload()
            expect(page.get_by_role("heading", name="Marketplace", exact=True)).to_be_visible()
            expect_reload_has_no_plan(page)

            instance_id = page.evaluate(
                """async () => {
                  const token = window.sessionStorage.getItem("mis_sim.access_token");
                  const response = await fetch("/api/auth/me", { headers: { Authorization: "Bearer " + token } });
                  if (!response.ok) throw new Error("identity " + response.status);
                  const body = await response.json();
                  if (!body.instance_id) throw new Error("missing instance");
                  return body.instance_id;
                }"""
            )
            advance_round(int(instance_id))

            page.goto(f"{BASE}/")
            expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
            expect(page.get_by_text("Round 2 of 10")).to_be_visible()
            expect(page.get_by_text("The result appears when the round closes.")).to_have_count(0)
            result = page.get_by_role("region", name="Round result")
            expect(result).to_be_visible()
            text = result.inner_text()
            if not re.search(r"Firm score\s+\d+\.\d%", text):
                raise SystemExit(f"firm score missing from round result: {text!r}")
            if not re.search(r"Revenue\s+\$[\d,]+", text):
                raise SystemExit(f"revenue missing from round result: {text!r}")
            if not re.search(r"Learning and growth\s+\d+\.\d%", text):
                raise SystemExit(f"learning and growth missing from round result: {text!r}")
            for name in ("Financial", "Customer", "Internal", "Learning and growth"):
                expect(result.get_by_text(name, exact=True)).to_be_visible()
            if "_" in text or re.search(r"\bK\d+\b", text) or any(key in text for key in RAW_KEYS):
                raise SystemExit(f"raw keys in round result: {text!r}")
            expect(page.get_by_text("Learning & growth")).to_have_count(0)
            expect(page.get_by_text("$15.2M")).to_have_count(0)

            page.get_by_role("button", name="Sign out").click()
            page.wait_for_url("**/login")
        except Exception:
            try:
                page.screenshot(path="/tmp/b1-proof-fail.png", full_page=True)
            except Exception:
                pass
            raise
        finally:
            browser.close()
    if errors:
        raise SystemExit("page errors: " + " | ".join(errors[:8]))
    print("b1 proof passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"b1 proof failed: {exc}", file=sys.stderr)
        raise
