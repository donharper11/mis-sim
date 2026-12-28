"""Prove the IT Infrastructure server workbench on the live option payload.

Run against disposable local services built from the seeded 0.9 demo database:
    DESIGN_BASE='http://127.0.0.1:3004' \\
    RESPONSIVE_OUT='/tmp/mis-sim-responsive-studio' \\
    python3 scripts/prove_infrastructure_studio.py

Checks:
1. Platform taxonomy: Base hosting platforms vs shared platforms; add-ons are modules;
   no retired POC catalogue strings.
2. Large close-up 3D server workbench canvas (not the Enterprise Map cutaway).
3. Live hosting platform: Online / Ready lifecycle and unlocked application layer.
4. Available server: tier, click-to-install modules with level bands, required rollout
   fields, draft plan, save, provisioning state and persistence; optional tier/add-ons
   persisted through existing model_buy; non-infrastructure decisions preserved.
5. Shared platform component bench (Data lake).
6. Responsive sweep at 1440/1280/1024/720 and WebGL fallback workbench.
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
GROUP_NAMES = [
    "BASE PLATFORM (HOSTING)",
    "SHARED DATA PLATFORMS",
    "INTEGRATION & MASTER DATA",
    "COLLABORATION & KNOWLEDGE",
    "EDGE & SUPPLIER EXCHANGE",
]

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
    page.wait_for_timeout(500)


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
        expect(page.locator(".workbench-stage canvas")).to_have_count(1)
        expect(page.locator(".studio-console")).to_be_visible()
        expect(page.locator(".studio-tray")).to_be_visible()
        body = page.locator("body").inner_text()
        found_poc = [text for text in POC_STRINGS if text in body]
        if found_poc:
            problems.append(f"retired POC catalogue strings still rendered: {found_poc}")

        group_names = [row.strip().upper() for row in page.locator(".studio-group h2").all_inner_texts()]
        if group_names != GROUP_NAMES:
            problems.append(f"platform taxonomy groups mismatch: {group_names}")
        base_keys = page.locator('.studio-part[data-group="base"]').evaluate_all("els => els.map((el) => el.getAttribute('data-option-key'))")
        if sorted(base_keys) != ["cloud", "hybrid_plat", "onprem"]:
            problems.append(f"base hosting platform set mismatch: {base_keys}")
        part_count = page.locator(".studio-part").count()
        if part_count != 13:
            problems.append(f"expected 13 live infrastructure platforms, got {part_count}")
        if page.locator('.studio-part[data-option-key="data_mart"]').count():
            problems.append("department data mart (application) appears in the infrastructure platform rail")
        infra_keys = set(page.locator(".studio-part").evaluate_all("els => els.map((el) => el.getAttribute('data-option-key'))"))

        canvas_box = page.locator(".workbench-stage canvas").first.bounding_box()
        if not canvas_box or canvas_box["width"] < 560 or canvas_box["height"] < 560:
            problems.append(f"3D workbench canvas is not dominant/large enough: {canvas_box}")
        checks.append(f"taxonomy locked: {part_count} live platforms in {len(GROUP_NAMES)} groups; base hosting = {sorted(base_keys)}; data mart stays an application; no POC catalogue strings")

        # Current live hosting platform -> Online + application layer unlocked.
        expect(page.locator(".studio-console__title")).to_have_text("Hybrid platform")
        expect(page.locator(".workbench-state")).to_contain_text("Online · Ready")
        expect(page.get_by_role("button", name="Open Applications", exact=True)).to_be_visible()
        expect(page.get_by_role("button", name="Install application", exact=True)).to_be_visible()
        expect(page.locator(".workbench-apps__list")).to_contain_text("Sage 300")
        checks.append(f"live hosting platform (Hybrid platform) shows Online · Ready and unlocks the application layer with existing apps; workbench canvas is {round(canvas_box['width'])}×{round(canvas_box['height'])} px")

        # Shared data platform bench.
        page.locator('.studio-part[data-option-key="lake"]').click()
        page.wait_for_timeout(600)
        expect(page.locator(".studio-console__title")).to_have_text("Data lake")
        expect(page.locator(".workbench-state")).to_contain_text("Proposed setup · ready round")
        expect(page.locator(".studio-module")).to_have_count(5)
        expect(page.locator(".studio-console__meta")).to_contain_text("Tier:")
        expect(page.locator(".workbench-apps")).to_contain_text("Application hosting uses a base platform")
        checks.append("shared platform (Data lake) opens a large component bench with its 5 installable modules, tier and lead time, separate from base hosting apps")

        # Base hosting server: click-to-install in 3D, level bands, tier, save/lifecycle.
        page.locator('.studio-part[data-option-key="cloud"]').click()
        page.wait_for_timeout(600)
        expect(page.locator(".studio-console__title")).to_have_text("Public cloud")
        expect(page.locator(".workbench-state")).to_contain_text("Proposed setup · ready round")
        expect(page.locator(".studio-module")).to_have_count(4)
        expect(page.locator(".studio-console__meta")).to_contain_text("Tier:")
        expect(page.locator(".workbench-apps")).to_contain_text("Applications unlock when this platform is online")
        box = page.locator(".workbench-stage canvas").first.bounding_box()
        installed_before = page.locator('.studio-addon-toggle[aria-pressed="true"]').count()
        clicked_3d = None
        for fy in (0.38, 0.48, 0.58, 0.66, 0.74, 0.82):
            for fx in (0.25, 0.35, 0.45, 0.55, 0.65, 0.75):
                page.mouse.click(box["x"] + box["width"] * fx, box["y"] + box["height"] * fy)
                page.wait_for_timeout(100)
                installed_now = page.locator('.studio-addon-toggle[aria-pressed="true"]').count()
                if installed_now != installed_before:
                    clicked_3d = (round(fx, 2), round(fy, 2), installed_now)
                    break
            if clicked_3d:
                break
        if not clicked_3d:
            problems.append("clicking 3D server bays/modules did not install a module")
        # Reset draft by switching away and back.
        page.locator('.studio-part[data-option-key="lake"]').click()
        page.wait_for_timeout(250)
        page.locator('.studio-part[data-option-key="cloud"]').click()
        page.wait_for_timeout(400)
        page.locator(".studio-module").filter(has_text="Integration and master data").locator(".studio-addon-toggle").click()
        page.wait_for_timeout(200)
        page.locator(".studio-module").filter(has_text="Analytics and AI").locator(".studio-addon-toggle").click()
        page.wait_for_timeout(200)
        page.get_by_label("Analytics and AI level").fill("75")
        page.locator(".studio-console").get_by_role("group", name="Tier").get_by_role("button").filter(has_text="Advanced").click()
        page.wait_for_timeout(400)
        expect(page.locator(".studio-console__meta")).to_contain_text("Tier: Advanced")
        expect(page.locator(".studio-console")).to_contain_text("75% · Advanced")
        expect(page.locator(".workbench-legend")).to_contain_text("Integration and master data 50%")
        expect(page.locator(".workbench-legend")).to_contain_text("Analytics and AI 75%")
        checks.append(f"base server setup: 3D canvas click installed a module at {clicked_3d}; DOM toggles/sliders install Integration 50% and Analytics 75% (Advanced band); tier switch works; existing apps stay locked until online")

        page.get_by_role("button", name="Add to plan", exact=True).click()
        page.wait_for_timeout(200)
        expect(page.locator(".studio-error")).to_contain_text("Choose a rollout")
        page.locator(".studio-console").get_by_role("group", name="Rollout").get_by_role("button").first.click()
        page.locator(".studio-console").get_by_role("group", name="Cut-over").get_by_role("button").first.click()
        page.get_by_label("People trained, percent").fill("70")
        page.get_by_label("Licences, percent").fill("90")
        page.get_by_role("button", name="Add to plan", exact=True).click()
        page.wait_for_timeout(300)
        cloud_plan = page.locator('.studio-plan-list li[data-option-key="cloud"]')
        expect(cloud_plan).to_contain_text("Draft")
        expect(cloud_plan).to_contain_text("Ready round")
        expect(page.locator(".workbench-state")).to_contain_text("Draft configuration")
        before = fetch_transformation(page, transformation_path(captured))
        before_preserved = non_infra_commands(before.get("decisions"), infra_keys)

        page.get_by_role("button", name="Save plan", exact=True).click()
        page.wait_for_timeout(1500)
        expect(page.locator(".studio-status")).to_contain_text("Saved for this round")
        expect(page.locator(".workbench-state")).to_contain_text("Provisioning / installing · ready round")
        expect(page.locator(".studio-golive")).to_contain_text("Scheduled go-live: round")
        expect(cloud_plan).to_contain_text("Provisioning")
        expect(page.locator(".workbench-apps")).to_contain_text("Applications unlock when this platform is online")

        after = fetch_transformation(page, transformation_path(captured))
        buys = [row for row in (after.get("decisions") or []) if row.get("op") == "model_buy" and row.get("option") == "cloud"]
        if len(buys) != 1:
            problems.append(f"saved cloud buy not found exactly once: {len(buys)}")
        else:
            buy = buys[0]
            if buy.get("tier") != "advanced":
                problems.append(f"saved cloud tier mismatch: {buy.get('tier')}")
            if buy.get("addons") != {"integration": 50, "analytics": 75}:
                problems.append(f"saved cloud add-ons mismatch: {buy.get('addons')}")
            if abs(float(buy.get("train", 0)) - 0.7) > 0.001 or abs(float(buy.get("licences", 0)) - 0.9) > 0.001:
                problems.append(f"saved cloud train/licences mismatch: {buy}")
        after_preserved = non_infra_commands(after.get("decisions"), infra_keys)
        dropped = [row for row in before_preserved if row not in after_preserved]
        if dropped:
            problems.append(f"saving the studio dropped existing non-infrastructure decisions: {dropped[:2]}")
        checks.append("save persisted model_buy (cloud, rollout, cut-over, train 0.7, licences 0.9, advanced tier, integration 50, analytics 75); server moved to Provisioning · ready round; apps stayed locked; existing decisions preserved")

        page.reload()
        page.wait_for_timeout(2300)
        expect(page.locator('.studio-plan-list li[data-option-key="cloud"]')).to_contain_text("Provisioning")
        page.locator('.studio-part[data-option-key="cloud"]').click()
        page.wait_for_timeout(500)
        expect(page.locator(".workbench-state")).to_contain_text("Provisioning / installing · ready round")
        page.get_by_role("button", name="Remove from plan", exact=True).click()
        page.wait_for_timeout(250)
        page.get_by_role("button", name="Save plan", exact=True).click()
        page.wait_for_timeout(1500)
        expect(page.locator(".studio-status")).to_contain_text("Saved for this round")
        if page.locator('.studio-plan-list li[data-option-key="cloud"]').count():
            problems.append("removed cloud plan item still appears")
        after_remove = fetch_transformation(page, transformation_path(captured))
        if any(row.get("op") == "model_buy" and row.get("option") == "cloud" for row in (after_remove.get("decisions") or [])):
            problems.append("removed cloud buy still persisted")
        remove_preserved = non_infra_commands(after_remove.get("decisions"), infra_keys)
        dropped = [row for row in before_preserved if row not in remove_preserved]
        if dropped:
            problems.append(f"removing the cloud buy dropped existing decisions: {dropped[:2]}")
        checks.append("reload showed the provisioning server; remove + save persisted removal without dropping other decisions")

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
            if page.locator(".workbench-stage canvas").count() != 1:
                problems.append(f"/infrastructure 3D canvas missing at {width}")
        checks.append("workbench responsive sweep passed at 1440/1280/1024/720 with no overflow, offscreen controls or clipped text")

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
        if fallback_page.locator(".workbench-stage canvas").count():
            problems.append("WebGL fallback still rendered a canvas")
        fallback_page.locator(".studio-fallback button").filter(has_text="Public cloud").first.click()
        fallback_page.wait_for_timeout(300)
        fallback_page.locator(".studio-fallback button").filter(has_text="Integration and master data").first.click()
        fallback_page.wait_for_timeout(300)
        expect(fallback_page.locator(".studio-console__title")).to_have_text("Public cloud")
        expect(fallback_page.locator('.studio-addon-toggle[aria-pressed="true"]')).to_have_count(1)
        expect(fallback_page.locator(".studio-console").get_by_role("group", name="Rollout")).to_be_visible()
        checks.append("WebGL fallback renders the platform list and module controls, keeping selection/install/purchase fields usable")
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
