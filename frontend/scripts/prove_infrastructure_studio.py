"""Prove the Phase 3 IT Infrastructure Studio on the live option payload.

Run against disposable local services built from the seeded 0.9 demo database:
    DESIGN_BASE='http://127.0.0.1:3004' \\
    RESPONSIVE_OUT='/tmp/mis-sim-responsive-studio' \\
    python3 scripts/prove_infrastructure_studio.py

The proof uses Section F (0.9 seeded demo), student M2-101. It checks:
1. live infrastructure options grouped by live needs, no POC catalogue;
2. live/locked/available inspection and existing dependency/gate text;
3. existing purchase fields, validation, draft plan, tier/add-ons, save contract;
4. persistence, non-infrastructure decisions preserved, remove + save;
5. Now / Plan / At go-live modes;
6. responsive sweep at 1440/1280/1024/720 and WebGL fallback workbench.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("DESIGN_BASE", "http://127.0.0.1:3004")
OUT = Path(os.environ.get("RESPONSIVE_OUT", "/tmp/mis-sim-responsive-studio"))
OUT.mkdir(parents=True, exist_ok=True)
STUDENT = os.environ.get("STUDIO_STUDENT", "M2-101")
PASSWORD = os.environ.get("STUDIO_PASSWORD", "StudentPass!2026")
SECTION_NAME = os.environ.get("STUDIO_SECTION", "Section F (0.9.0 Seeded Demo)")
POC_STRINGS = ("VMware vSphere", "Wix", "Amazon EC2", "Add a new infrastructure", "View existing infrastructure")

MEASURE = r"""() => {
  const vis = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none';
  };
  const label = (el) => ((el.getAttribute('aria-label') || el.innerText || el.getAttribute('placeholder') || el.tagName || '') + '')
    .trim().replace(/\s+/g, ' ').slice(0, 80);
  const inScroller = (el) => {
    let parent = el.parentElement;
    while (parent) {
      const cs = getComputedStyle(parent);
      if (['auto', 'scroll'].includes(cs.overflowX) && parent.scrollWidth > parent.clientWidth + 1) return true;
      parent = parent.parentElement;
    }
    return false;
  };
  const interactive = [...document.querySelectorAll('button, a, input, select, textarea, [role="button"]')].filter(vis);
  const offscreen = interactive.filter((el) => {
    const r = el.getBoundingClientRect();
    return (r.right > innerWidth + 1 || r.left < -1) && !inScroller(el);
  }).map((el) => {
    const r = el.getBoundingClientRect();
    return { tag: el.tagName, text: label(el), left: Math.round(r.left), right: Math.round(r.right) };
  });
  const directText = (el) => [...el.childNodes].some((node) => node.nodeType === 3 && node.textContent.trim());
  const clipped = [...document.querySelectorAll('h1,h2,h3,h4,h5,p,span,td,th,button,label,strong')]
    .filter(vis)
    .filter((el) => {
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return directText(el) && (cs.overflow === 'hidden' || cs.textOverflow === 'ellipsis')
        && el.scrollWidth > el.clientWidth + 2 && r.width > 10 && label(el);
    })
    .map((el) => ({ tag: el.tagName, text: label(el), scroll: el.scrollWidth, client: el.clientWidth }))
    .slice(0, 10);
  return {
    overflow: document.documentElement.scrollWidth - innerWidth,
    bodyOverflow: document.body.scrollWidth - innerWidth,
    offscreen,
    clipped,
  };
}"""


def sign_in(page):
    page.goto(BASE + "/login")
    page.get_by_label("Student ID").fill(STUDENT)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_timeout(1100)
    button = page.get_by_role("button", name=SECTION_NAME, exact=True)
    if not button.count():
        raise SystemExit(f"Seeded section '{SECTION_NAME}' was not offered after login")
    button.first.click()
    page.wait_for_timeout(900)
    page.wait_for_function("() => location.pathname !== '/login'")
    page.wait_for_timeout(600)


def transformation_path(captured):
    if not captured:
        raise SystemExit("No transformation GET was captured for the studio proof")
    return re.sub(r"^https?://[^/]+", "", captured[0])


def fetch_transformation(page, path):
    return page.evaluate(
        """async (url) => {
            const token = sessionStorage.getItem('mis_sim.access_token');
            const response = await fetch(url, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
            if (!response.ok) throw new Error('transformation fetch failed ' + response.status);
            return await response.json();
        }""",
        path,
    )


def canonical(rows):
    return sorted(json.dumps(row, sort_keys=True) for row in rows)


def non_infra_commands(decisions, infra_keys):
    kept = []
    for command in decisions or []:
        if command.get("op") == "model_buy" and command.get("option") in infra_keys:
            continue
        kept.append(command)
    return canonical(kept)


def main():
    checks = []
    problems = []
    responsive = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = context.new_page()
        page_errors = []
        page.on("pageerror", lambda error: page_errors.append(str(error)[:400]))
        captured = []

        def on_response(response):
            if response.request.method == "GET" and re.search(r"/api/instances/\d+/transformation(?:\?.*)?$", response.url):
                if response.status == 200 and response.url not in captured:
                    captured.append(response.url)

        page.on("response", on_response)
        sign_in(page)
        page.goto(BASE + "/infrastructure")
        page.wait_for_timeout(2400)
        expect(page.get_by_role("heading", name="IT infrastructure", exact=True)).to_be_visible()
        expect(page.locator(".studio-command")).to_be_visible()
        expect(page.locator(".studio-stage canvas")).to_have_count(1)
        expect(page.locator(".studio-console")).to_be_visible()
        expect(page.locator(".studio-tray")).to_be_visible()
        body = page.locator("body").inner_text()
        found_poc = [text for text in POC_STRINGS if text in body]
        if found_poc:
            problems.append(f"retired POC catalogue strings still rendered: {found_poc}")
        groups = page.locator(".studio-group h2").all_inner_texts()
        for need in ("PLATFORM", "SUPPLY CHAIN", "DATA"):
            if need not in [row.upper() for row in groups]:
                problems.append(f"live need group missing: {need}")
        parts = page.locator(".studio-part")
        part_count = parts.count()
        statuses = parts.evaluate_all("els => els.map((el) => el.getAttribute('data-status'))")
        if part_count < 10:
            problems.append(f"too few live infrastructure options: {part_count}")
        for status in ("available", "live", "locked"):
            if status not in statuses:
                problems.append(f"live option status absent: {status}")
        infra_keys = set(parts.evaluate_all("els => els.map((el) => el.getAttribute('data-option-key'))"))
        checks.append(f"studio lists {part_count} live infrastructure options in need groups {groups}, statuses {sorted(set(statuses))}, no POC catalogue strings")

        # Live option inspection.
        page.locator('.studio-part[data-option-key="integration"]').click()
        page.wait_for_timeout(500)
        expect(page.locator(".studio-console__title")).to_have_text("Integration platform")
        expect(page.locator(".studio-console .studio-badge")).to_have_text("Live")
        if page.locator(".studio-deps li").count() < 1:
            problems.append("live option shows no existing dependency edges")
        if page.get_by_role("button", name="Add to plan", exact=True).count():
            problems.append("live option offers Add to plan")
        if page.get_by_role("group", name="Rollout").count():
            problems.append("live option offers purchase fields")
        console_text = page.locator(".studio-console").inner_text()
        for invented in ("ROI", "latency", "throughput", "probability"):
            if invented.lower() in console_text.lower():
                problems.append(f"console shows fabricated metric: {invented}")
        checks.append("live option (Integration platform) shows existing dependency edges and status, no purchase action and no fabricated metrics")

        # Locked option inspection.
        locked = page.locator('.studio-part[data-status="locked"]').first
        locked_key = locked.get_attribute("data-option-key")
        locked.click()
        page.wait_for_timeout(400)
        expect(page.locator(".studio-console .studio-badge")).to_have_text("Locked")
        if page.get_by_role("button", name="Add to plan", exact=True).count():
            problems.append("locked option offers Add to plan")
        gate_text = page.locator(".studio-gate").inner_text()
        if "strategy gate" not in gate_text.lower():
            problems.append(f"locked option does not show its existing Strategy gate: {gate_text[:160]}")
        expect(page.get_by_role("button", name="Open in Strategy", exact=True)).to_be_visible()
        checks.append(f"locked option ({locked_key}) shows its existing Strategy gate and cannot be added")

        # Available option: validation, purchase fields, draft plan, modes, save.
        available_keys = page.locator('.studio-part[data-status="available"]').evaluate_all("els => els.map((el) => el.getAttribute('data-option-key'))")
        option_key = "lake" if "lake" in available_keys else (available_keys[0] if available_keys else None)
        if not option_key:
            raise SystemExit("No available infrastructure option in the seeded studio")
        page.locator(f'.studio-part[data-option-key="{option_key}"]').click()
        page.wait_for_timeout(500)
        option_title = page.locator(".studio-console__title").inner_text()
        expect(page.locator(".studio-console .studio-badge")).to_have_text("Available")
        expect(page.locator(".studio-console").get_by_role("group", name="Rollout")).to_be_visible()
        expect(page.locator(".studio-console").get_by_role("group", name="Cut-over")).to_be_visible()
        expect(page.get_by_label("People trained, percent")).to_be_visible()
        expect(page.get_by_label("Licences, percent")).to_be_visible()
        if page.locator(".studio-console").get_by_role("group", name="Tier").count() < 1:
            problems.append("existing tier decision fields are not shown")
        addons = page.locator(".studio-addon input[type=range]")
        if addons.count() < 1:
            problems.append("existing add-on decision fields are not shown")
        page.get_by_role("button", name="Add to plan", exact=True).click()
        page.wait_for_timeout(200)
        expect(page.locator(".studio-error")).to_contain_text("Choose a rollout")
        page.locator(".studio-console").get_by_role("group", name="Rollout").get_by_role("button").first.click()
        page.locator(".studio-console").get_by_role("group", name="Cut-over").get_by_role("button").first.click()
        page.get_by_label("People trained, percent").fill("60")
        page.get_by_label("Licences, percent").fill("80")
        tier_group = page.locator(".studio-console").get_by_role("group", name="Tier")
        if tier_group.count():
            standard = tier_group.get_by_role("button").filter(has_text="Standard")
            if standard.count():
                standard.first.click()
        addon_key = None
        if addons.count():
            addon_key = addons.first.get_attribute("aria-label")
            addons.first.fill("50")
        page.get_by_role("button", name="Add to plan", exact=True).click()
        page.wait_for_timeout(300)
        expect(page.get_by_role("button", name="Update plan item", exact=True)).to_be_visible()
        plan_item = page.locator(f'.studio-plan-list li[data-option-key="{option_key}"]')
        expect(plan_item).to_contain_text("Draft")
        expect(page.get_by_role("button", name="Save plan", exact=True)).to_be_enabled()

        # Modes: Now / At go-live / Plan.
        page.get_by_role("button", name="At go-live", exact=True).click()
        expect(page.get_by_role("button", name="At go-live", exact=True)).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".studio-golive")).to_contain_text("Scheduled go-live:")
        expect(page.locator(".studio-stage canvas")).to_have_count(1)
        page.get_by_role("button", name="Now", exact=True).click()
        expect(page.get_by_role("button", name="Now", exact=True)).to_have_attribute("aria-pressed", "true")
        page.get_by_role("button", name="Plan", exact=True).click()
        expect(page.get_by_role("button", name="Plan", exact=True)).to_have_attribute("aria-pressed", "true")
        checks.append(f"available option ({option_title}) validates required rollout/cut-over/train/licences, shows existing tier/add-ons, drafts in plan tray and switches Now/Plan/At go-live")

        before = fetch_transformation(page, transformation_path(captured))
        before_preserved = non_infra_commands(before.get("decisions"), infra_keys)

        page.get_by_role("button", name="Save plan", exact=True).click()
        page.wait_for_timeout(1500)
        expect(page.locator(".studio-status")).to_contain_text("Saved for this round")
        expect(plan_item).to_contain_text("In plan")
        expect(page.locator(".studio-console .studio-badge")).to_have_text("On order")

        after = fetch_transformation(page, transformation_path(captured))
        buys = [row for row in (after.get("decisions") or []) if row.get("op") == "model_buy" and row.get("option") == option_key]
        if len(buys) != 1:
            problems.append(f"saved infrastructure buy not found exactly once for {option_key}: {len(buys)}")
        else:
            buy = buys[0]
            for field in ("rollout", "cutover", "train", "licences"):
                if buy.get(field) in (None, ""):
                    problems.append(f"saved buy missing required field {field}: {buy}")
            if abs(float(buy.get("train", 0)) - 0.6) > 0.001 or abs(float(buy.get("licences", 0)) - 0.8) > 0.001:
                problems.append(f"saved buy train/licences mismatch: {buy}")
            if buy.get("tier") != "standard":
                problems.append(f"saved buy tier mismatch: {buy.get('tier')}")
            if not buy.get("addons"):
                problems.append(f"saved buy did not persist add-on levels: {buy}")
        after_preserved = non_infra_commands(after.get("decisions"), infra_keys)
        dropped = [row for row in before_preserved if row not in after_preserved]
        if dropped:
            problems.append(f"saving the studio dropped existing non-infrastructure decisions: {dropped[:2]}")
        checks.append("studio save persisted the existing model_buy contract (rollout, cut-over, train, licences, tier, add-ons) and preserved non-infrastructure decisions")

        # Reload persistence and remove + save.
        page.reload()
        page.wait_for_timeout(2300)
        expect(page.locator(f'.studio-plan-list li[data-option-key="{option_key}"]')).to_contain_text("In plan")
        page.locator(f'.studio-part[data-option-key="{option_key}"]').click()
        page.wait_for_timeout(400)
        expect(page.locator(".studio-console .studio-badge")).to_have_text("On order")
        page.get_by_role("button", name="Remove from plan", exact=True).click()
        page.wait_for_timeout(250)
        page.get_by_role("button", name="Save plan", exact=True).click()
        page.wait_for_timeout(1500)
        expect(page.locator(".studio-status")).to_contain_text("Saved for this round")
        if page.locator(f'.studio-plan-list li[data-option-key="{option_key}"]').count():
            problems.append("removed infrastructure buy still appears in the plan tray")
        after_remove = fetch_transformation(page, transformation_path(captured))
        if any(row.get("op") == "model_buy" and row.get("option") == option_key for row in (after_remove.get("decisions") or [])):
            problems.append("removed infrastructure buy still persisted")
        remove_preserved = non_infra_commands(after_remove.get("decisions"), infra_keys)
        dropped = [row for row in before_preserved if row not in remove_preserved]
        if dropped:
            problems.append(f"removing the infrastructure buy dropped existing non-infrastructure decisions: {dropped[:2]}")
        checks.append("reload showed the saved plan; remove + save persisted removal without touching other decisions")

        # Responsive sweep.
        for width, height in ((1440, 1000), (1280, 900), (1024, 820), (720, 900)):
            page.set_viewport_size({"width": width, "height": height})
            page.goto(BASE + "/infrastructure")
            page.wait_for_timeout(2300)
            measure = page.evaluate(MEASURE)
            responsive.append({"route": "/infrastructure", "width": width, "height": height, **measure})
            if measure["overflow"] > 0 or measure["bodyOverflow"] > 0:
                problems.append(f"/infrastructure overflow at {width}: {measure}")
            if measure["offscreen"]:
                problems.append(f"/infrastructure offscreen controls at {width}: {measure['offscreen'][:4]}")
            if measure["clipped"]:
                problems.append(f"/infrastructure clipped text at {width}: {measure['clipped'][:4]}")
            if page.locator(".studio-stage canvas").count() != 1:
                problems.append(f"/infrastructure 3D canvas missing at {width}")
        checks.append("studio responsive sweep passed at 1440/1280/1024/720 with no overflow, offscreen controls or clipped text")

        if page_errors:
            problems.append(f"page errors during studio checks: {page_errors[:4]}")
        context.close()

        # WebGL fallback workbench.
        fallback_context = browser.new_context(viewport={"width": 1440, "height": 1000})
        fallback_page = fallback_context.new_page()
        fallback_page.add_init_script(
            """(() => {
                const original = HTMLCanvasElement.prototype.getContext;
                HTMLCanvasElement.prototype.getContext = function (type, ...args) {
                    if (String(type).startsWith('webgl')) return null;
                    return original.call(this, type, ...args);
                };
            })();"""
        )
        sign_in(fallback_page)
        fallback_page.goto(BASE + "/infrastructure")
        fallback_page.wait_for_timeout(2300)
        expect(fallback_page.locator(".studio-fallback")).to_be_visible()
        if fallback_page.locator(".studio-stage canvas").count():
            problems.append("WebGL fallback still rendered a canvas")
        fallback_page.locator(".studio-fallback button").filter(has_text="Data lake").first.click()
        fallback_page.wait_for_timeout(400)
        expect(fallback_page.locator(".studio-console__title")).to_have_text("Data lake")
        expect(fallback_page.locator(".studio-console").get_by_role("group", name="Rollout")).to_be_visible()
        checks.append("WebGL fallback workbench renders current estate and blueprint bay and keeps live selection + purchase fields usable")
        fallback_context.close()
        browser.close()

    (OUT / "responsive-results.json").write_text(json.dumps(responsive, indent=2))
    if problems:
        print("studio proof problems:")
        for problem in problems:
            print(" -", problem)
        raise SystemExit(1)
    print("infrastructure studio proof passed")
    for index, check in enumerate(checks, 1):
        print(f"{index}. {check}")


if __name__ == "__main__":
    main()
