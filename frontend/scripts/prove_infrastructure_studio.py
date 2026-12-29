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
5. Shared platform component bench (Amazon S3).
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
POC_STRINGS = ("VMware vSphere", "Wix", "Add a new infrastructure", "View existing infrastructure")
GROUP_NAMES = [
    "SERVERS AND CLOUD COMPUTING",
    "DATA MANAGEMENT",
    "SYSTEMS INTEGRATION",
    "COLLABORATION AND KNOWLEDGE MANAGEMENT",
    "EDGE COMPUTING AND IOT",
    "SUPPLIER NETWORKS",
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
        expect(page.locator(".studio-modebar button")).to_have_count(2)
        expect(page.locator(".studio-modebar").get_by_role("button", name="View estate", exact=True)).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".firm-explorer")).to_be_visible()
        expect(page.locator(".firm-canvas canvas")).to_have_count(1)
        expect(page.locator(".firm-panel")).to_have_count(0)
        canvas_box = page.locator(".firm-canvas canvas").first.bounding_box()
        if not canvas_box or canvas_box["width"] < 1000 or canvas_box["height"] < 560:
            problems.append(f"View estate building canvas is not dominant/large enough with the panel closed: {canvas_box}")
        body = page.locator("body").inner_text()
        found_poc = [text for text in POC_STRINGS if text in body]
        if found_poc:
            problems.append(f"retired POC catalogue strings still rendered: {found_poc}")
        if "Quellis Energy Systems" in body:
            problems.append("hardcoded legacy firm sign text still appears in View estate")
        expect(page.locator(".firm-overlay-top .firm-kicker")).to_contain_text("Ampfield Energy")
        zone_names = [row.strip().upper() for row in page.locator(".firm-zonechip").all_inner_texts()]
        for zone_label in ("SERVERS AND CLOUD", "DATA MANAGEMENT", "SYSTEMS INTEGRATION", "COLLABORATION", "EDGE AND IOT", "SUPPLIER NETWORKS"):
            if zone_label not in " ".join(zone_names):
                problems.append(f"estate rack-room zone missing: {zone_label}")
        if page.locator(".studio-module").count():
            problems.append("View estate unexpectedly shows module configuration controls")
        view_keys = page.locator(".firm-a11y-btn").evaluate_all("els => els.map((el) => el.getAttribute('data-key'))")
        if "opt:cloud" in view_keys:
            problems.append(f"View estate shows unowned available platform cloud: {view_keys}")

        # A real pointer click on a 3D component must open the right panel (selection + zoom).
        picked = None
        for gy in range(3, 17):
            for gx in range(3, 21):
                x = canvas_box["x"] + canvas_box["width"] * gx / 22
                y = canvas_box["y"] + canvas_box["height"] * gy / 18
                page.mouse.click(x, y)
                page.wait_for_timeout(40)
                if page.locator(".firm-panel").count():
                    picked = page.locator(".firm-panel h2").inner_text()
                    break
            if picked:
                break
        if not picked:
            problems.append("clicking a 3D estate component did not open the inspector panel")
        else:
            page.wait_for_timeout(600)
            open_box = page.locator(".firm-canvas canvas").bounding_box()
            if not open_box or open_box["width"] >= canvas_box["width"] - 80:
                problems.append(f"right panel did not give way to the building canvas: closed={canvas_box} open={open_box}")
            page.get_by_role("button", name="Close details", exact=True).click()
            page.wait_for_timeout(500)
            expect(page.locator(".firm-panel")).to_have_count(0)
            closed_again = page.locator(".firm-canvas canvas").bounding_box()
            if not closed_again or closed_again["width"] < 1000:
                problems.append(f"closing the inspector did not restore full-width building canvas: {closed_again}")

        # As-built hosting platform (via accessible component button) and close-up.
        page.locator('.firm-a11y-btn[data-key="opt:hybrid_plat"]').evaluate("el => el.click()")
        page.wait_for_timeout(600)
        expect(page.locator(".firm-panel h2")).to_have_text("Lenovo ThinkSystem + Amazon EC2")
        expect(page.locator(".firm-panel")).to_contain_text("Online · Ready")
        expect(page.locator(".firm-panel")).to_contain_text("As-built configuration")
        expect(page.locator(".firm-panel")).to_contain_text("Live integrations")
        expect(page.get_by_role("button", name="Open Applications", exact=True)).to_be_visible()
        close_btn = page.locator(".firm-panel__close")
        expect(close_btn).to_be_visible()
        expect(close_btn).to_contain_text("Close")
        close_box = close_btn.bounding_box()
        close_bg = close_btn.evaluate("el => getComputedStyle(el).backgroundColor")
        if not close_box or close_box["height"] < 24 or close_bg in ("rgba(0, 0, 0, 0)", "transparent"):
            problems.append(f"inspector close button is not visibly styled: box={close_box} bg={close_bg}")
        panel_text = page.locator(".firm-panel").inner_text()
        if "Sage 300" in panel_text:
            problems.append("View estate right rail still lists individual hosted applications")
        page.get_by_role("button", name="Close details", exact=True).click()
        page.wait_for_timeout(400)
        page.locator('.firm-a11y-btn[data-key="opt:integration"]').evaluate("el => el.click()")
        page.wait_for_timeout(600)
        expect(page.locator(".firm-panel h2")).to_have_text("MuleSoft Anypoint Platform")
        expect(page.locator(".firm-panel")).to_contain_text("As-built configuration")
        if "Master data management" in page.locator(".firm-panel").inner_text():
            problems.append("right rail shows an on-order platform as a live integration")
        page.get_by_role("button", name="Inspect close-up", exact=True).click()
        page.wait_for_timeout(700)
        expect(page.locator(".firm-closeup__stage canvas")).to_have_count(1)
        expect(page.locator(".firm-closeup__bar")).to_contain_text("Close-up · read-only as-built")
        page.get_by_role("button", name="Back to building", exact=True).first.click()
        page.wait_for_timeout(500)
        expect(page.locator(".firm-canvas canvas")).to_have_count(1)
        page.get_by_role("button", name="Close details", exact=True).click()
        page.wait_for_timeout(400)
        expect(page.locator(".firm-panel")).to_have_count(0)
        checks.append(f"View estate rack-room building shows {len(view_keys)} owned/provisioning platforms in 6 zones with no default panel; 3D click opened {picked} and enlarged it, close restored {round(canvas_box['width'])}×{round(canvas_box['height'])} canvas, Hybrid Online · Ready as-built/apps summary, live-only integrations and read-only close-up")

        # Switch to Add or upgrade: the existing close-up configuration workbench.
        page.locator(".studio-modebar").get_by_role("button", name="Add or upgrade", exact=True).click()
        page.wait_for_timeout(900)
        expect(page.locator(".studio-command")).to_be_visible()
        expect(page.locator(".workbench-stage canvas")).to_have_count(1)
        expect(page.locator(".studio-console")).to_be_visible()
        expect(page.locator(".studio-tray")).to_be_visible()
        canvas_box = page.locator(".workbench-stage canvas").first.bounding_box()
        if not canvas_box or canvas_box["width"] < 560 or canvas_box["height"] < 480:
            problems.append(f"3D workbench canvas is not dominant/large enough at desktop fit: {canvas_box}")
        # Add/upgrade console is closeable and re-openable, giving the workbench the freed width.
        console_close = page.locator(".studio-console__close")
        expect(console_close).to_be_visible()
        expect(console_close).to_contain_text("Close")
        console_close_box = console_close.bounding_box()
        console_close_bg = console_close.evaluate("el => getComputedStyle(el).backgroundColor")
        if not console_close_box or console_close_box["height"] < 24 or console_close_bg in ("rgba(0, 0, 0, 0)", "transparent"):
            problems.append(f"Add/upgrade console close button is not visibly styled: box={console_close_box} bg={console_close_bg}")
        open_canvas_width = canvas_box["width"]
        console_close.click()
        page.wait_for_timeout(700)
        expect(page.locator(".studio-console")).to_have_count(0)
        wide_box = page.locator(".workbench-stage canvas").first.bounding_box()
        if not wide_box or wide_box["width"] <= open_canvas_width + 80:
            problems.append(f"closing Add/upgrade console did not give the workbench more width: open={open_canvas_width} closed={wide_box}")
        page.get_by_role("button", name="Show configuration", exact=True).click()
        page.wait_for_timeout(600)
        expect(page.locator(".studio-console")).to_be_visible()
        expect(page.locator(".studio-console__title")).to_have_text("Amazon EC2")
        # Large optional settings dialog from the right rail.
        expand_btn = page.get_by_role("button", name="Open settings in large panel", exact=True)
        expect(expand_btn).to_be_visible()
        expand_box = expand_btn.bounding_box()
        rail_close_box = page.locator(".studio-console__close").bounding_box()
        if not expand_box or not rail_close_box or expand_box["x"] + expand_box["width"] > rail_close_box["x"] + 1:
            problems.append(f"rail Close button overlaps the Open settings button: expand={expand_box} close={rail_close_box}")
        expand_btn.click()
        page.wait_for_timeout(400)
        modal = page.get_by_role("dialog", name="Platform settings")
        expect(modal).to_be_visible()
        modal_box = modal.bounding_box()
        rail_box = page.locator(".studio-console").bounding_box()
        if not modal_box or not rail_box or modal_box["width"] < rail_box["width"] + 300:
            problems.append(f"settings modal is not substantially wider than rail: modal={modal_box} rail={rail_box}")
        expect(modal.locator(".studio-module")).to_have_count(4)
        modal_columns = modal.locator(".studio-modules").evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length")
        if modal_columns != 2:
            problems.append(f"settings modal module grid is not two columns: {modal_columns}")
        modal.get_by_role("button", name="Close settings", exact=True).click()
        page.wait_for_timeout(300)
        expect(page.locator(".studio-settings-modal")).to_have_count(0)
        expect(page.locator(".studio-console")).to_be_visible()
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
        if page.locator(".studio-part__meta").count():
            problems.append("platform cards still show category/risk descriptor lines")
        expected_card_labels = {
            "onprem": "Lenovo ThinkSystem",
            "warehouse": "Alibaba Cloud MaxCompute",
            "nosql_store": "MongoDB",
            "hadoop_platform": "Apache Hadoop",
            "collab": "Microsoft 365",
            "knowledge": "Confluence",
            "edge_kit": "Siemens Industrial Edge",
            "supplier_exchange": "SAP Business Network",
        }
        for key, label in expected_card_labels.items():
            actual = page.locator(f'.studio-part[data-option-key="{key}"] .studio-part__name').inner_text()
            if actual != label:
                problems.append(f"platform card label mismatch for {key}: {actual!r} != {label!r}")
        card_lines = page.locator(".studio-part__name").evaluate_all("""els => els.map((el) => {
            const range = document.createRange();
            range.selectNodeContents(el);
            return { text: el.innerText, rects: range.getClientRects().length,
                     clipped: el.scrollWidth > el.clientWidth + 1, white: getComputedStyle(el).whiteSpace };
        })""")
        bad_cards = [row for row in card_lines if row["rects"] > 3 or row["clipped"]]
        if bad_cards:
            problems.append(f"product names clipped or longer than three lines: {bad_cards}")
        expect(page.locator(".studio-console__title")).to_have_text("Amazon EC2")
        expect(page.locator(".workbench-state")).to_contain_text("Proposed setup · ready round")
        expect(page.locator(".workbench-apps")).to_contain_text("Applications unlock when this platform is online")
        expect(page.get_by_role("button", name="Add to plan", exact=True)).to_be_visible()
        rail_text = page.locator(".studio-console").inner_text()
        for legacy in ("Chassis tier", "Rollout & plan fields", "Dependencies & gates", "Platform facts", "People trained", "Licences"):
            if legacy in rail_text:
                problems.append(f"Add/upgrade right rail still shows legacy section/item: {legacy}")
        if page.locator(".studio-console").get_by_role("button", name="Add to plan", exact=True).count():
            problems.append("Add to plan is still inside the add-ons rail instead of the workbench header")
        rail_scroll = page.locator(".studio-console").evaluate("el => el.scrollHeight - el.clientHeight")
        if rail_scroll > 2:
            problems.append(f"Add/upgrade add-ons rail still needs vertical scrolling: {rail_scroll}px")
        checks.append(f"Add or upgrade opens the close-up configuration workbench: {part_count} platforms in {len(GROUP_NAMES)} locked groups, base hosting = {sorted(base_keys)}, data mart stays an application, no POC strings; Add canvas {round(canvas_box['width'])}×{round(canvas_box['height'])} px")

        # Shared data platform bench.
        page.locator('.studio-part[data-option-key="lake"]').click()
        page.wait_for_timeout(600)
        expect(page.locator(".studio-console__title")).to_have_text("Amazon S3")
        expect(page.locator(".workbench-state")).to_contain_text("Proposed setup · ready round")
        expect(page.locator(".studio-module")).to_have_count(5)
        expect(page.locator(".workbench-apps")).to_contain_text("Application hosting uses a base platform")
        checks.append("shared platform (Amazon S3) opens a large component bench with its 5 installable add-on modules, separate from base hosting apps")

        # Base hosting server: click-to-install in 3D, level bands, tier, save/lifecycle.
        page.locator('.studio-part[data-option-key="cloud"]').click()
        page.wait_for_timeout(600)
        expect(page.locator(".studio-console__title")).to_have_text("Amazon EC2")
        expect(page.locator(".workbench-state")).to_contain_text("Proposed setup · ready round")
        expect(page.locator(".studio-module")).to_have_count(4)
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
        header_small = " ".join(page.locator(".studio-module__head small").all_inner_texts())
        if "$" in header_small or "capital" in header_small:
            problems.append(f"module descriptions still contain static cost references: {header_small}")
        int_card = page.locator(".studio-module").filter(has_text="Data integration and MDM")
        ana_card = page.locator(".studio-module").filter(has_text="Analytics and AI")
        expect(int_card.locator(".studio-module__cost")).to_contain_text("Cost at 0%: $0 capital · $0 per round")
        int_card.locator(".studio-addon-toggle").click()
        page.wait_for_timeout(200)
        expect(int_card.locator(".studio-module__cost")).to_contain_text("Cost at 50%: $30,000 capital · $3,000 per round")
        ana_card.locator(".studio-addon-toggle").click()
        page.wait_for_timeout(200)
        expect(ana_card.locator(".studio-module__cost")).to_contain_text("Cost at 50%: $40,000 capital · $4,000 per round")
        page.get_by_label("Analytics and AI level").fill("75")
        page.wait_for_timeout(200)
        expect(ana_card.locator(".studio-module__cost")).to_contain_text("Cost at 75%: $60,000 capital · $6,000 per round")
        expect(page.locator(".studio-console")).to_contain_text("75% · Advanced")
        expect(page.locator(".workbench-legend")).to_contain_text("Data integration and MDM 50%")
        expect(page.locator(".workbench-legend")).to_contain_text("Analytics and AI 75%")
        # The large panel mirrors the same live settings and closes with Done.
        page.get_by_role("button", name="Open settings in large panel", exact=True).click()
        page.wait_for_timeout(400)
        modal = page.get_by_role("dialog", name="Platform settings")
        expect(modal).to_be_visible()
        expect(modal.locator(".studio-module")).to_have_count(4)
        expect(modal.locator(".studio-module").filter(has_text="Data integration and MDM").locator(".studio-module__cost")).to_contain_text("Cost at 50%: $30,000 capital · $3,000 per round")
        expect(modal.locator(".studio-module").filter(has_text="Analytics and AI").locator(".studio-module__cost")).to_contain_text("Cost at 75%: $60,000 capital · $6,000 per round")
        modal.get_by_role("button", name="Done", exact=True).click()
        page.wait_for_timeout(300)
        expect(page.locator(".studio-settings-modal")).to_have_count(0)
        checks.append(f"base server setup: 3D canvas click installed a module at {clicked_3d}; DOM toggles/sliders install Integration 50% (cost $30k/$3k) and Analytics 75% (cost $60k/$6k) at 0% $0; optional large settings modal opens 2-column modules with live costs and closes with Done; rail contains add-ons only; existing apps stay locked until online")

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
            if buy.get("tier") != "standard":
                problems.append(f"saved cloud default tier mismatch: {buy.get('tier')}")
            if buy.get("addons") != {"integration": 50, "analytics": 75}:
                problems.append(f"saved cloud add-ons mismatch: {buy.get('addons')}")
            if buy.get("rollout") != "role" or buy.get("cutover") != "phased":
                problems.append(f"saved cloud hidden rollout/cut-over defaults mismatch: rollout={buy.get('rollout')} cutover={buy.get('cutover')}")
            if abs(float(buy.get("train", 0)) - 1.0) > 0.001 or abs(float(buy.get("licences", 0)) - 1.0) > 0.001:
                problems.append(f"saved cloud hidden train/licences defaults mismatch: {buy}")
        after_preserved = non_infra_commands(after.get("decisions"), infra_keys)
        dropped = [row for row in before_preserved if row not in after_preserved]
        if dropped:
            problems.append(f"saving the studio dropped existing non-infrastructure decisions: {dropped[:2]}")
        checks.append("save persisted model_buy (cloud, default standard tier, hidden role/phased/100%/100% purchase fields, integration 50, analytics 75); server moved to Provisioning · ready round; apps stayed locked; existing decisions preserved")

        page.locator(".studio-modebar").get_by_role("button", name="View estate", exact=True).click()
        page.wait_for_timeout(900)
        expect(page.locator(".firm-explorer")).to_be_visible()
        expect(page.locator('.firm-a11y-btn[data-key="opt:cloud"]')).to_have_count(1)
        page.locator('.firm-a11y-btn[data-key="opt:cloud"]').evaluate("el => el.click()")
        page.wait_for_timeout(700)
        expect(page.locator(".firm-panel h2")).to_have_text("Amazon EC2")
        expect(page.locator(".firm-panel")).to_contain_text("Provisioning")
        expect(page.locator(".firm-panel")).to_contain_text("Advanced")
        expect(page.locator(".firm-panel")).to_contain_text("Data integration and MDM")
        expect(page.locator(".firm-panel")).to_contain_text("75% · Advanced")
        expect(page.locator(".firm-panel")).to_contain_text("Applications unlock when this platform is online")
        page.reload()
        page.wait_for_timeout(2300)
        expect(page.locator(".studio-modebar").get_by_role("button", name="View estate", exact=True)).to_have_attribute("aria-pressed", "true")
        expect(page.locator('.firm-a11y-btn[data-key="opt:cloud"]')).to_have_count(1)
        page.locator(".studio-modebar").get_by_role("button", name="Add or upgrade", exact=True).click()
        page.wait_for_timeout(900)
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
        page.locator(".studio-modebar").get_by_role("button", name="View estate", exact=True).click()
        page.wait_for_timeout(700)
        expect(page.locator(".firm-panel")).to_have_count(0)
        if page.locator('.firm-a11y-btn[data-key="opt:cloud"]').count():
            problems.append("removed cloud buy still appears in View estate")
        checks.append("View estate showed saved Amazon EC2 as Provisioning with as-built Integration 50% and Analytics 75%, and apps locked; reload kept it; remove + save persisted removal without dropping other decisions")

        # Responsive sweep: View estate and Add/upgrade modes.
        for width, height in ((1440, 1000), (1366, 768), (1280, 900), (1024, 820), (720, 900)):
            page.set_viewport_size({"width": width, "height": height})
            page.goto(BASE + "/infrastructure")
            page.wait_for_timeout(2300)
            for mode_name in ("view", "add"):
                if mode_name == "add":
                    page.locator(".studio-modebar").get_by_role("button", name="Add or upgrade", exact=True).click()
                    page.wait_for_timeout(1000)
                measure = page.evaluate(MEASURE)
                responsive.append({"route": f"/infrastructure ({mode_name})", "width": width, "height": height, **measure})
                if measure["overflow"] > 0 or measure["bodyOverflow"] > 0:
                    problems.append(f"/infrastructure {mode_name} overflow at {width}: {measure}")
                if measure["offscreen"]:
                    problems.append(f"/infrastructure {mode_name} offscreen controls at {width}: {measure['offscreen'][:4]}")
                if measure["clipped"]:
                    problems.append(f"/infrastructure {mode_name} clipped text at {width}: {measure['clipped'][:4]}")
                canvas_selector = ".firm-canvas canvas" if mode_name == "view" else ".workbench-stage canvas"
                if page.locator(canvas_selector).count() != 1:
                    problems.append(f"/infrastructure {mode_name} 3D canvas missing at {width}")
                if mode_name == "view" and width >= 1280:
                    fit = page.evaluate("""() => {
                        const w = document.querySelector('.design-shell__workspace');
                        return { page: document.documentElement.scrollHeight - window.innerHeight,
                                 workspace: w ? w.scrollHeight - w.clientHeight : 0 };
                    }""")
                    if fit["page"] > 2 or fit["workspace"] > 2:
                        problems.append(f"View estate still requires desktop scrolling at {width}x{height}: {fit}")
        checks.append("View estate and Add/upgrade responsive sweeps passed at 1440/1280/1024/720 with no overflow, offscreen controls or clipped text")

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
        expect(fallback_page.locator(".firm-fallback")).to_be_visible()
        if fallback_page.locator(".firm-canvas canvas").count():
            problems.append("WebGL fallback still rendered a building canvas")
        fallback_page.locator(".firm-a11y-visible button").filter(has_text="MuleSoft Anypoint Platform").first.click()
        fallback_page.wait_for_timeout(400)
        expect(fallback_page.locator(".firm-panel h2")).to_have_text("MuleSoft Anypoint Platform")
        fallback_page.locator(".studio-modebar").get_by_role("button", name="Add or upgrade", exact=True).click()
        fallback_page.wait_for_timeout(900)
        expect(fallback_page.locator(".studio-fallback")).to_be_visible()
        fallback_page.locator(".studio-fallback button").filter(has_text="Amazon EC2").first.click()
        fallback_page.wait_for_timeout(300)
        fallback_page.locator(".studio-fallback button").filter(has_text="Data integration and MDM").first.click()
        fallback_page.wait_for_timeout(300)
        expect(fallback_page.locator(".studio-console__title")).to_have_text("Amazon EC2")
        expect(fallback_page.locator('.studio-addon-toggle[aria-pressed="true"]')).to_have_count(1)
        expect(fallback_page.locator(".studio-console")).to_contain_text("Add-ons")
        expect(fallback_page.locator(".studio-console")).not_to_contain_text("Rollout & plan fields")
        checks.append("WebGL fallback keeps View estate selection usable and Add/upgrade platform list + add-on controls functional")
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
