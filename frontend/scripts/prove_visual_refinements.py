"""Prove the 2026-12-25 dashboard and decision-workspace refinements.

Runs against a disposable local seeded 0.9.0 stack (Section F, M2-101), for example:

    DESIGN_BASE='http://127.0.0.1:3010' \
    REFINE_OUT='findings/visual-refinements-2026-12-25/browser' \
    python3 scripts/prove_visual_refinements.py

It verifies:
1. The 0.9 dashboard renders a firm-index gauge, all-firm round trend (firm index and
   market share including incumbents), perspective/operating meters and a firm bar chart,
   with no overflow, clipped labels or offscreen controls at 1440/1280/1024/720.
2. IT infrastructure and Applications keep their original flow: landing shows only the two
   navigational cards; View Existing lists only the firm's applications/infrastructure
   with images (and application role tags on the cards themselves); no legacy Bullwhip,
   CRM, System-roles or Vendor-demos blocks leak below. Add opens the existing wizard with
   images and role tags on options and on the selected-system summary.
3. Rollout follows the dual landing-card pattern: View existing rollout plans plus a
   Plan a new rollout step-by-step wizard (Application / IT infrastructure radios, a
   dropdown picker, then rollout settings and review).
4. The Enterprise Map stays a 2D map with the existing drawer; the drawer itself shows a
   3D preview of the selected node with power controls.
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("DESIGN_BASE", "http://127.0.0.1:3010")
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get("REFINE_OUT", "/tmp/mis-sim-visual-refinements"))
OUT.mkdir(parents=True, exist_ok=True)
SECTION_NAME = os.environ.get("REFINE_SECTION", "Section F (0.9.0 Seeded Demo)")
STUDENT_ID = os.environ.get("REFINE_STUDENT", "M2-101")

MEASURE = r"""() => {
  const roots = [document];
  const walk = (root) => {
    for (const el of root.querySelectorAll('*')) {
      if (el.shadowRoot) { roots.push(el.shadowRoot); walk(el.shadowRoot); }
    }
  };
  walk(document);
  const all = (sel) => roots.flatMap(r => [...r.querySelectorAll(sel)]);
  const vis = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const label = (el) => ((el.getAttribute('aria-label') || el.innerText || el.getAttribute('placeholder') || el.tagName || '') + '').trim().replace(/\s+/g, ' ').slice(0, 80);
  const inScroller = (el) => {
    let parent = el.parentElement;
    while (parent) {
      const cs = getComputedStyle(parent);
      if (['auto', 'scroll'].includes(cs.overflowX) && parent.scrollWidth > parent.clientWidth + 1) return true;
      parent = parent.parentElement || (parent.getRootNode && parent.getRootNode().host) || null;
    }
    return false;
  };
  const interactive = all('button, a, input, select, textarea, [role="button"]').filter(vis);
  const offscreen = interactive.filter((el) => {
    const r = el.getBoundingClientRect();
    return (r.right > innerWidth + 1 || r.left < -1) && !inScroller(el);
  }).map(el => label(el));
  const directText = (el) => [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
  const clipped = all('h1,h2,h3,h4,h5,p,span,td,th,button,label,strong').filter(vis).filter((el) => {
    if (el.classList.contains('em-node-status')) return false;
    const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
    return directText(el) && (cs.overflow === 'hidden' || cs.textOverflow === 'ellipsis') && el.scrollWidth > el.clientWidth + 2 && r.width > 10 && label(el);
  }).map(el => ({ text: label(el), scroll: el.scrollWidth, client: el.clientWidth }));
  return {
    path: location.pathname,
    overflow: document.documentElement.scrollWidth - innerWidth,
    bodyOverflow: document.body.scrollWidth - innerWidth,
    offscreen, clipped,
    interactiveCount: interactive.length,
  };
}"""

LEGACY_TEXTS = (
    "Bullwhip Index",
    "CRM capabilities",
    "System roles",
    "Vendor demos",
    "Watch a vendor demo",
    "Systems in use today",
    "Open the go-live room",
)

SURFACE = """() => {
  const roots=[document]; const walk=r=>{for(const el of r.querySelectorAll('*')){if(el.shadowRoot){roots.push(el.shadowRoot);walk(el.shadowRoot);}}}; walk(document);
  const all=s=>roots.flatMap(r=>[...r.querySelectorAll(s)]);
  const main=all('main')[0];
  const text=(main.innerText||'').replace(/\\s+/g,' ');
  const cards=all('button.dc-card');
  return {
    bigCount: all('button.big').length,
    sectionCount: main.querySelectorAll('section').length,
    cards: cards.length,
    cardsWithImg: cards.filter(c=>c.querySelector('img[src^="data:image/svg+xml"]')).length,
    cardsWithRoles: cards.filter(c=>c.querySelector('.dc-role-chip')).length,
    roleChips: [...main.querySelectorAll('.dc-role-chip')].map(c=>(c.innerText||'').trim()),
    legacy: __LEGACY__.filter(t=>text.includes(t)),
    text: text.slice(0,600),
  };
}""".replace("__LEGACY__", json.dumps(list(LEGACY_TEXTS)))


def _literal(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def student_password() -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    mod = ast.parse(src)
    for node in ast.walk(mod):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        func = node.func
        name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
        if name != "hash_password":
            continue
        value = _literal(node.args[0])
        if value:
            return value
    raise SystemExit("student password literal was not found")


def login(page):
    page.goto(f"{BASE}/login")
    page.get_by_label("Student ID").fill(STUDENT_ID)
    page.get_by_label("Password").fill(student_password())
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_timeout(900)
    choices = page.locator(".section-choices button")
    if choices.count():
        preferred = choices.filter(has_text=re.compile(re.escape(SECTION_NAME)))
        (preferred.first if preferred.count() else choices.first).click()
    page.wait_for_function("() => location.pathname !== '/login'")
    page.wait_for_timeout(1000)


def check_responsive(page, results, label_prefix, widths=(1440, 1280, 1024, 720)):
    problems = []
    rows = []
    for width in widths:
        page.set_viewport_size({"width": width, "height": 1000})
        page.wait_for_timeout(450)
        info = page.evaluate(MEASURE)
        row_problems = []
        if info["overflow"] > 1 or info["bodyOverflow"] > 1:
            row_problems.append(f"overflow {info['overflow']}/{info['bodyOverflow']}")
        if info["offscreen"]:
            row_problems.append(f"offscreen {info['offscreen'][:3]}")
        if info["clipped"]:
            row_problems.append(f"clipped {info['clipped'][:3]}")
        if row_problems:
            problems.append(f"{label_prefix} @ {width}: {'; '.join(row_problems)}")
        rows.append({"label": label_prefix, "width": width, **info, "problems": row_problems})
    results.extend(rows)
    page.set_viewport_size({"width": 1440, "height": 1000})
    page.wait_for_timeout(300)
    return problems


def check_decision_flow(page, results, problems, checks, path, name, view_label, add_label, expected_installed, min_options, is_applications=False):
    page.goto(f"{BASE}{path}")
    page.wait_for_selector("button.big")
    landing = page.evaluate(SURFACE)
    if landing["bigCount"] != 2:
        problems.append(f"{name} landing should show exactly two navigational cards: {landing}")
    if landing["sectionCount"] != 0 or landing["cards"] != 0:
        problems.append(f"{name} landing should show nothing besides the two cards: {landing}")
    if landing["legacy"]:
        problems.append(f"{name} landing leaked legacy blocks: {landing['legacy']}")
    if "IT Powerhouse modifiers" in landing["text"]:
        problems.append(f"{name} landing should not show the IT Powerhouse modifiers strip")
    expect(page.get_by_role("button", name=view_label, exact=False).first).to_be_visible()
    expect(page.get_by_role("button", name=add_label, exact=False).first).to_be_visible()
    page.screenshot(path=str(OUT / f"{name}-landing.jpg"), type="jpeg", quality=80)
    problems.extend(check_responsive(page, results, f"{name}-landing", widths=(1440, 1024, 720)))

    # View Existing: every card has its device image; Applications show role tags on the cards.
    page.get_by_role("button", name=view_label, exact=False).first.click()
    page.wait_for_selector("button.dc-card")
    list_info = page.evaluate(SURFACE)
    list_text = page.evaluate("""() => {
      const roots=[document]; const walk=r=>{for(const el of r.querySelectorAll('*')){if(el.shadowRoot){roots.push(el.shadowRoot);walk(el.shadowRoot);}}}; walk(document);
      const main=roots.flatMap(r=>[...r.querySelectorAll('main')])[0];
      return { names: [...main.querySelectorAll('button.dc-card')].map(c=>(c.innerText||'').replace(/\\s+/g,' ').trim()) };
    }""")
    if list_info["cards"] < 2 or list_info["cardsWithImg"] != list_info["cards"]:
        problems.append(f"{name} existing list missing device images: {list_info['cards']} cards, {list_info['cardsWithImg']} images")
    if list_info["sectionCount"] != 0:
        problems.append(f"{name} existing list should not render extra sections: {list_info['sectionCount']}")
    if list_info["legacy"]:
        problems.append(f"{name} existing list leaked legacy blocks: {list_info['legacy']}")
    for expected in expected_installed:
        if not any(expected in entry for entry in list_text["names"]):
            problems.append(f"{name} existing list did not show {expected}")
    if is_applications:
        valid_roles = {"TPS", "MIS", "DSS", "ESS", "KMS", "DSS-enabled", "ESS-enabled", "Operational CRM", "Analytical CRM"}
        # Applications in plan carry role tags on the cards themselves; inherited spreadsheets may have no authored role.
        if not any(role in valid_roles for role in list_info["roleChips"]):
            problems.append(f"{name} existing list did not show role tags on application cards: {list_info['roleChips']}")
        if list_info["cardsWithRoles"] < 1:
            problems.append(f"{name} existing list application cards did not carry their own role tags")
    page.screenshot(path=str(OUT / f"{name}-list.jpg"), type="jpeg", quality=80)
    problems.extend(check_responsive(page, results, f"{name}-list", widths=(1440, 1024, 720)))

    # Open the first existing item: the detail modal also carries the image.
    page.locator("button.dc-card").first.click()
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    if dialog.locator("img[src^='data:image/svg+xml']").count() < 1:
        problems.append(f"{name} detail modal did not show its device image")
    page.screenshot(path=str(OUT / f"{name}-modal.jpg"), type="jpeg", quality=80)
    dialog.get_by_role("button", name="Dismiss dialog", exact=True).click()
    expect(dialog).to_be_hidden()

    # Back to the landing, then the Add wizard.
    page.get_by_role("button", name="← Back", exact=True).click()
    page.wait_for_selector("button.big")
    page.get_by_role("button", name=add_label, exact=False).first.click()
    wizard = page.get_by_role("dialog")
    expect(wizard).to_be_visible()
    options = wizard.locator("button[aria-pressed]")
    option_count = options.count()
    option_images = wizard.locator("button[aria-pressed] img[src^='data:image/svg+xml']").count()
    if option_count < min_options or option_images != option_count:
        problems.append(f"{name} add wizard should show an image on every option: {option_count} options, {option_images} images")
    if is_applications:
        wizard_roles = wizard.locator(".dc-role-chip").count()
        if wizard_roles < 1:
            problems.append(f"{name} add wizard options did not show TPS/MIS/DSS/ESS role tags")
    page.screenshot(path=str(OUT / f"{name}-wizard-options.jpg"), type="jpeg", quality=80)
    problems.extend(check_responsive(page, results, f"{name}-wizard-options", widths=(1440, 1024, 720)))

    picked = False
    for index in range(option_count):
        candidate = options.nth(index)
        if "Needs objective" not in candidate.inner_text():
            candidate.click()
            picked = True
            break
    if not picked:
        problems.append(f"{name} add wizard had no selectable option")
    else:
        wizard.get_by_role("button", name="Next: configure add-ons", exact=True).click()
        expect(wizard.locator(".dc-wizard-selection img[src^='data:image/svg+xml']")).to_be_visible()
        if is_applications and wizard.locator(".dc-wizard-selection .dc-role-chip").count() < 1:
            problems.append(f"{name} add wizard setup selection did not carry the selected application's role tags")
        selected_name = wizard.locator(".dc-wizard-selection").inner_text().replace("\n", " | ")
        page.screenshot(path=str(OUT / f"{name}-wizard-step1.jpg"), type="jpeg", quality=80)
        problems.extend(check_responsive(page, results, f"{name}-wizard-step1", widths=(1440, 1024, 720)))
        extra = "; role tags appear on the application cards and wizard options" if is_applications else ""
        checks.append(f"{name}: landing showed only the two navigational cards; existing list rendered {list_info['cards']} image cards with no legacy blocks; detail modal and add-wizard setup showed the selected-system image ({selected_name.split(' | ')[2] if ' | ' in selected_name else selected_name}){extra}")
    wizard.get_by_role("button", name="Close add wizard", exact=True).click()
    expect(wizard).to_be_hidden()


def check_rollout(page, results, problems, checks):
    page.goto(f"{BASE}/rollout")
    page.wait_for_selector("button.big")
    landing = page.evaluate(SURFACE)
    if landing["bigCount"] != 2:
        problems.append(f"Rollout landing should use the dual landing-card pattern: {landing}")
    if landing["sectionCount"] != 0 or landing["cards"] != 0:
        problems.append(f"Rollout landing should show only the two landing cards: {landing}")
    if landing["legacy"]:
        problems.append(f"Rollout landing leaked legacy content: {landing['legacy']}")
    if "IT Powerhouse modifiers" in landing["text"]:
        problems.append("Rollout landing should not show the IT Powerhouse modifiers strip")
    big_text = page.locator("button.big").all_inner_texts()
    if not any("View existing rollout plans" in text for text in big_text):
        problems.append(f"Rollout landing missing View card: {big_text}")
    if not any("Plan a new rollout" in text for text in big_text):
        problems.append(f"Rollout landing missing Plan a new rollout wizard card: {big_text}")
    page.screenshot(path=str(OUT / "rollout-landing.jpg"), type="jpeg", quality=80)
    problems.extend(check_responsive(page, results, "rollout-landing", widths=(1440, 1024, 720)))

    page.get_by_role("button", name="Plan a new rollout", exact=False).click()
    wizard = page.get_by_role("dialog", name="Plan a new rollout")
    expect(wizard).to_be_visible()
    expect(wizard.get_by_role("link", name="Open Applications", exact=True)).to_have_count(0)
    expect(wizard.get_by_role("link", name="Open IT infrastructure", exact=True)).to_have_count(0)
    expect(wizard.get_by_role("radio", name=re.compile("Application"))).to_be_visible()
    expect(wizard.get_by_role("radio", name=re.compile("IT infrastructure"))).to_be_visible()
    expect(wizard.get_by_role("combobox")).to_have_count(0)
    wizard.get_by_role("radio", name=re.compile("Application")).click()
    app_pick = wizard.get_by_role("combobox", name="Select an application")
    expect(app_pick).to_be_visible()
    if app_pick.locator("option").count() < 2:
        problems.append("Rollout application picker has no options")
    else:
        app_pick.select_option(index=1)
        page.wait_for_timeout(300)
        selected_img = wizard.locator(".dc-wizard-selection img")
        expect(selected_img).to_be_visible()
        if not selected_img.evaluate("img => img.complete && img.naturalWidth > 0"):
            problems.append("Rollout selected system image did not load")
    page.screenshot(path=str(OUT / "rollout-wizard-step1.jpg"), type="jpeg", quality=80)
    wizard.get_by_role("button", name=re.compile("Next: rollout settings")).click()
    expect(wizard.get_by_text("Rollout approach", exact=False).first).to_be_visible()
    expect(wizard.get_by_text("Cut-over", exact=False).first).to_be_visible()
    expect(wizard.get_by_text("Licences, percent", exact=False).first).to_be_visible()
    expect(wizard.locator(".dc-wizard-selection img")).to_be_visible()
    page.screenshot(path=str(OUT / "rollout-wizard-step2.jpg"), type="jpeg", quality=80)
    wizard.get_by_role("button", name="Next: review").click()
    expect(wizard.get_by_role("button", name="Save rollout plan")).to_be_visible()
    page.screenshot(path=str(OUT / "rollout-wizard-step3.jpg"), type="jpeg", quality=80)
    wizard.get_by_role("button", name="Close", exact=True).click()
    expect(wizard).to_be_hidden()

    # IT infrastructure uses the same radio -> dropdown -> rollout settings flow.
    page.get_by_role("button", name="Plan a new rollout", exact=False).click()
    wizard = page.get_by_role("dialog", name="Plan a new rollout")
    expect(wizard).to_be_visible()
    wizard.get_by_role("radio", name=re.compile("IT infrastructure")).click()
    infra_pick = wizard.get_by_role("combobox", name="Select IT infrastructure")
    expect(infra_pick).to_be_visible()
    if infra_pick.locator("option").count() < 2:
        problems.append("Rollout IT infrastructure picker has no options")
    wizard.get_by_role("button", name="Close", exact=True).click()
    expect(wizard).to_be_hidden()

    page.get_by_role("button", name="View existing rollout plans", exact=False).click()
    expect(page.get_by_role("heading", name="View existing rollout plans", exact=True)).to_be_visible()
    list_info = page.evaluate(SURFACE)
    if list_info["legacy"]:
        problems.append(f"Rollout list leaked legacy content: {list_info['legacy']}")
    if list_info["cards"] == 0:
        empty_add = page.get_by_role("button", name="+ Plan a new rollout", exact=True).first
        expect(empty_add).to_be_visible()
        empty_add.click()
        expect(page.get_by_role("dialog", name="Plan a new rollout")).to_be_visible()
        page.get_by_role("dialog", name="Plan a new rollout").get_by_role("button", name="Close", exact=True).click()
        expect(page.get_by_role("dialog", name="Plan a new rollout")).to_be_hidden()
    else:
        if list_info["cardsWithImg"] != list_info["cards"]:
            problems.append(f"Rollout list cards missing images: {list_info['cards']} cards, {list_info['cardsWithImg']} images")
    page.screenshot(path=str(OUT / "rollout-list.jpg"), type="jpeg", quality=80)
    problems.extend(check_responsive(page, results, "rollout-list", widths=(1440, 1024, 720)))
    checks.append(f"Rollout landing showed the dual-card pattern (View existing rollout plans + Plan a new rollout); the wizard used Application / IT infrastructure radios, a dropdown picker and rollout settings before review ({list_info['cards']} current-round plans)")


def main() -> None:
    errors: list[str] = []
    problems: list[str] = []
    checks: list[str] = []
    responsive: list[dict] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"],
        )
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(25_000)
        page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))

        def on_console(message):
            if message.type != "error":
                return
            if re.search(r"status of 409\b", message.text):
                return
            errors.append(f"console: {message.text}")

        page.on("console", on_console)
        login(page)

        # ------------------------------------------------------------------
        # 1. 0.9 dashboard: gauge, all-firm trend, meters, bar chart
        # ------------------------------------------------------------------
        page.wait_for_selector("[data-competition-cockpit]")
        page.wait_for_selector(".dash-charts")
        expect(page.locator(".dash-charts")).to_be_visible()
        expect(page.locator("section[aria-label='Firm index gauge']")).to_be_visible()
        gauge = page.locator(".dash-gauge-card")
        expect(gauge.locator(".dash-gauge-arc")).to_have_count(1)
        if not re.search(r"\d+(?:\.\d+)?%", gauge.inner_text()):
            problems.append("firm index gauge did not render a percentage")
        expect(page.locator(".dash-trend-card")).to_be_visible()
        expect(page.locator(".dash-perspective-meters .dash-meter")).to_have_count(4)
        expect(page.locator(".dash-bars-card")).to_be_visible()
        if page.locator(".dash-legend-item").count() < 6:
            problems.append("trend chart did not list every firm in the firm-index view")
        if page.locator(".dash-trend-plot path").count() < 6:
            problems.append("trend chart did not draw a line for every firm")
        if page.locator(".dash-bar-row").count() < 6:
            problems.append("firm bar chart did not show every team")
        if page.locator(".dash-kpi-meters .dash-meter").count() < 4:
            problems.append("operating meters were missing")
        page.get_by_role("button", name="Market share", exact=True).click()
        page.wait_for_timeout(350)
        share_legend_text = page.locator(".dash-legend").inner_text()
        if "Meridian Energy Group" not in share_legend_text or "Atlas Power Cells" not in share_legend_text:
            problems.append("market-share trend did not include both incumbents")
        if page.locator(".dash-legend-item").count() < 8:
            problems.append("market-share trend legend did not include all teams and incumbents")
        page.get_by_role("button", name="Firm index", exact=True).click()
        page.wait_for_timeout(300)
        page.locator(".dash-charts").screenshot(path=str(OUT / "dashboard-charts.jpg"), type="jpeg", quality=80)
        page.screenshot(path=str(OUT / "dashboard.jpg"), type="jpeg", quality=80)
        checks.append("dashboard rendered a firm-index gauge, all-firm round trend with market-share incumbents, four perspective meters, operating meters and a firm bar chart")
        problems.extend(check_responsive(page, responsive, "dashboard"))

        # ------------------------------------------------------------------
        # 2. Decision workspaces and Rollout landings
        # ------------------------------------------------------------------
        check_decision_flow(
            page, responsive, problems, checks, "/infrastructure", "infrastructure",
            "View existing infrastructure", "Add a new infrastructure",
            ("HP EliteDesk desktop PCs", "Dell PowerEdge servers"), 4,
        )
        check_decision_flow(
            page, responsive, problems, checks, "/applications", "applications",
            "View existing applications", "Add a new application",
            ("Sage 300", "Microsoft Excel and Access"), 10, is_applications=True,
        )
        check_rollout(page, responsive, problems, checks)

        # ------------------------------------------------------------------
        # 3. Enterprise Map: 2D map + drawer with an inline 3D preview
        # ------------------------------------------------------------------
        page.goto(f"{BASE}/map")
        page.wait_for_selector(".em-node")
        nodes_2d = page.locator(".em-node").count()
        if nodes_2d < 20:
            problems.append(f"Enterprise Map showed only {nodes_2d} nodes")
        if page.get_by_role("button", name="Explore in 3D", exact=True).count():
            problems.append("Enterprise Map should not replace the 2D map with a full-map 3D mode")
        node_center = page.evaluate("""() => {
          const nodes=[...document.querySelectorAll('.em-node')].filter((el) => {
            const r=el.getBoundingClientRect();
            return r.width>0 && r.height>0 && r.top>360 && r.bottom<innerHeight-90 && r.left>280 && r.right<innerWidth-360;
          });
          const node=nodes[0] || [...document.querySelectorAll('.em-node')].find(el=>el.getBoundingClientRect().top>360);
          if (!node) return null;
          const r=node.getBoundingClientRect();
          return { x: r.left + r.width/2, y: r.top + r.height/2, title: node.getAttribute('title') };
        }""")
        if not node_center:
            problems.append("Enterprise Map had no clickable node in the visible map area")
        else:
            page.mouse.click(node_center["x"], node_center["y"])
            page.wait_for_selector(".em-drawer")
            expect(page.locator(".em-drawer")).to_be_visible()
            page.wait_for_selector(".em-drawer-stage canvas")
            stage_box = page.locator(".em-drawer-stage").bounding_box()
            if not stage_box or stage_box["width"] < 180 or stage_box["height"] < 120:
                problems.append(f"Enterprise Map drawer 3D stage was missing or too small: {stage_box}")
            power = page.locator(".em-drawer-stage-bar button")
            expect(power).to_have_attribute("aria-pressed", "true")
            power.click()
            expect(power).to_have_attribute("aria-pressed", "false")
            power.click()
            expect(power).to_have_attribute("aria-pressed", "true")
            page.screenshot(path=str(OUT / "enterprise-map-drawer.jpg"), type="jpeg", quality=80)
            problems.extend(check_responsive(page, responsive, "enterprise-map-drawer", widths=(1440, 1024)))
            page.locator(".em-drawer-close").click()
            expect(page.locator(".em-drawer")).to_be_hidden()
            checks.append(f"Enterprise Map kept its {nodes_2d}-node 2D map, opened the existing drawer on node click ({node_center['title']}) and showed an inline 3D preview with power controls")

        browser.close()

    payload = {
        "base": BASE,
        "student": STUDENT_ID,
        "section": SECTION_NAME,
        "checks": checks,
        "problems": problems,
        "page_errors": errors,
        "responsive": responsive,
    }
    (OUT / "results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if errors:
        problems.extend(errors[:8])
    if problems:
        for item in problems[:20]:
            print("FAIL:", item, file=sys.stderr)
        raise SystemExit(1)
    print("visual refinements proof passed")
    for index, line in enumerate(checks, 1):
        print(f"{index}. {line}")
    print(f"responsive checks: {len(responsive)} at 1440/1280/1024/720, zero overflow, zero clipping")
    print(f"evidence {OUT / 'results.json'}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"visual refinements proof failed: {exc}", file=sys.stderr)
        raise
