"""Prove the 2026-12-25 dashboard and interactive decision-visual refinements.

Runs against a disposable local seeded 0.9.0 stack (Section F, M2-101), for example:

    DESIGN_BASE='http://127.0.0.1:3010' \
    REFINE_OUT='findings/visual-refinements-2026-12-25/browser' \
    python3 scripts/prove_visual_refinements.py

It verifies:
1. The 0.9 dashboard renders a firm-index gauge, all-firm round trend (firm index and
   market share including incumbents), perspective/operating meters and a firm bar chart,
   with no overflow, clipped labels or offscreen controls at 1440/1280/1024/720.
2. IT infrastructure and Applications show their navigational landing cards first, then a
   compact gated-systems notice, then the interactive 3D studio. The HP EliteDesk and
   Dell PowerEdge cards, power toggles, 3D canvas and add/remove plan actions all work.
3. The Enterprise Map keeps its 2D default and adds a working 3D view: orbitable canvas,
   node selection opening the existing drawer, and a return to the 2D map.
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


def shadow_snapshot(page, script):
    return page.evaluate(script)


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
        gauge_text = gauge.inner_text()
        if not re.search(r"\d+(?:\.\d+)?%", gauge_text):
            problems.append("firm index gauge did not render a percentage")
        expect(page.locator(".dash-trend-card")).to_be_visible()
        expect(page.locator(".dash-perspective-meters .dash-meter")).to_have_count(4)
        expect(page.locator(".dash-bars-card")).to_be_visible()
        team_legend = page.locator(".dash-legend-item").count()
        if team_legend < 6:
            problems.append(f"trend chart showed only {team_legend} firms in the firm-index view")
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
        # 2. IT infrastructure: landing-first order, 3D studio, power and plan actions
        # ------------------------------------------------------------------
        page.goto(f"{BASE}/infrastructure")
        page.wait_for_selector(".vis-studio")
        page.wait_for_timeout(900)
        order = page.evaluate("""() => {
          const roots=[document]; const walk=r=>{for(const el of r.querySelectorAll('*')){if(el.shadowRoot){roots.push(el.shadowRoot);walk(el.shadowRoot);}}}; walk(document);
          const all=s=>roots.flatMap(r=>[...r.querySelectorAll(s)]);
          const landing=all('.big')[0]?.getBoundingClientRect();
          const gated=all('.dc-card').find(d=>(d.innerText||'').includes('Strategic objectives unlock specialized systems'))?.getBoundingClientRect();
          const studio=all('.vis-studio')[0]?.getBoundingClientRect();
          return { landingTop: landing?.top, gatedTop: gated?.top, gatedHeight: gated?.height, studioTop: studio?.top };
        }""")
        if order["landingTop"] is None or order["gatedTop"] is None or order["studioTop"] is None:
            problems.append(f"infrastructure landing/gated/studio order was incomplete: {order}")
        elif not (order["landingTop"] < order["gatedTop"] < order["studioTop"]):
            problems.append(f"infrastructure landing cards were not first: {order}")
        if (order["gatedHeight"] or 0) > 100:
            problems.append(f"gated-systems notice was still a big card ({order['gatedHeight']}px)")
        expect(page.locator(".vis-stage canvas")).to_be_visible()
        canvas_box = page.locator(".vis-stage canvas").bounding_box()
        if not canvas_box or canvas_box["width"] < 200 or canvas_box["height"] < 150:
            problems.append(f"infrastructure 3D stage canvas was missing or too small: {canvas_box}")
        infra_names = page.locator(".vis-device-card .vis-card-name").all_inner_texts()
        for expected in ("HP EliteDesk desktop PCs", "Dell PowerEdge servers"):
            if expected not in infra_names:
                problems.append(f"infrastructure studio did not show {expected}")
        hp = page.locator(".vis-device-card").filter(has_text="HP EliteDesk desktop PCs").first
        hp.locator(".vis-device-select").click()
        page.wait_for_timeout(250)
        expect(page.locator(".vis-inspector")).to_contain_text("HP EliteDesk desktop PCs")
        hp_power = hp.locator(".vis-card-actions .vis-btn--power")
        expect(hp_power).to_have_attribute("aria-pressed", "true")
        hp_power.click()
        expect(hp_power).to_have_attribute("aria-pressed", "false")
        expect(hp.locator("svg.vis-glyph")).to_have_class(re.compile(r"is-off"))
        hp_power.click()
        expect(hp_power).to_have_attribute("aria-pressed", "true")
        infra_card = page.locator(".vis-device-card").filter(
            has=page.locator(".vis-card-actions").get_by_role("button", name="Add to plan", exact=True)
        ).first
        added_name = infra_card.locator(".vis-card-name").inner_text()
        infra_card.locator(".vis-card-actions").get_by_role("button", name="Add to plan", exact=True).click()
        expect(page.locator(".vis-msg--ok").filter(has_text="added to the plan for this round")).to_be_visible()
        added_card = page.locator(".vis-device-card").filter(
            has=page.locator(".vis-card-name", has_text=added_name)
        ).first
        expect(added_card.locator(".vis-card-actions").get_by_role("button", name="Remove", exact=True)).to_be_visible()
        added_card.locator(".vis-card-actions").get_by_role("button", name="Remove", exact=True).click()
        expect(page.locator(".vis-msg--ok").filter(has_text="removed from the plan")).to_be_visible()
        # Configure options opens the existing add wizard and closing it restores the studio.
        restored_card = page.locator(".vis-device-card").filter(
            has=page.locator(".vis-card-name", has_text=added_name)
        ).first
        restored_card.locator(".vis-device-select").click()
        page.locator(".vis-inspector").get_by_role("button", name="Configure options", exact=True).click()
        wizard = page.get_by_role("dialog", name="Add a new infrastructure")
        expect(wizard).to_be_visible()
        wizard.get_by_role("button", name="Close add wizard", exact=True).click()
        expect(page.locator(".vis-studio")).to_be_visible()
        page.locator(".vis-studio").screenshot(path=str(OUT / "infrastructure-studio.jpg"), type="jpeg", quality=80)
        checks.append(f"IT infrastructure showed landing cards first, a {round(order['gatedHeight'] or 0)}px gated notice and a live 3D studio with HP EliteDesk/Dell PowerEdge cards, power preview, add/remove of {added_name} and Configure options returning to the studio")
        problems.extend(check_responsive(page, responsive, "infrastructure", widths=(1440, 1024, 720)))

        # ------------------------------------------------------------------
        # 3. Applications: same layout and actions with application systems
        # ------------------------------------------------------------------
        page.goto(f"{BASE}/applications")
        page.wait_for_selector(".vis-studio")
        page.wait_for_timeout(900)
        app_order = page.evaluate("""() => {
          const roots=[document]; const walk=r=>{for(const el of r.querySelectorAll('*')){if(el.shadowRoot){roots.push(el.shadowRoot);walk(el.shadowRoot);}}}; walk(document);
          const all=s=>roots.flatMap(r=>[...r.querySelectorAll(s)]);
          const landing=all('.big')[0]?.getBoundingClientRect();
          const gated=all('.dc-card').find(d=>(d.innerText||'').includes('Strategic objectives unlock specialized systems'))?.getBoundingClientRect();
          const studio=all('.vis-studio')[0]?.getBoundingClientRect();
          return { landingTop: landing?.top, gatedTop: gated?.top, gatedHeight: gated?.height, studioTop: studio?.top };
        }""")
        if not (app_order["landingTop"] < app_order["gatedTop"] < app_order["studioTop"]):
            problems.append(f"applications landing cards were not first: {app_order}")
        if (app_order["gatedHeight"] or 0) > 100:
            problems.append(f"applications gated notice was still a big card ({app_order['gatedHeight']}px)")
        expect(page.locator(".vis-stage canvas")).to_be_visible()
        app_names = page.locator(".vis-device-card .vis-card-name").all_inner_texts()
        for expected in ("Sage 300", "Microsoft Excel and Access"):
            if expected not in app_names:
                problems.append(f"applications studio did not show {expected}")
        sage = page.locator(".vis-device-card").filter(has_text="Sage 300").first
        sage.locator(".vis-device-select").click()
        expect(page.locator(".vis-inspector")).to_contain_text("Sage 300")
        sage_power = sage.locator(".vis-card-actions .vis-btn--power")
        sage_power.click()
        expect(sage_power).to_have_attribute("aria-pressed", "false")
        sage_power.click()
        expect(sage_power).to_have_attribute("aria-pressed", "true")
        app_card = page.locator(".vis-device-card").filter(
            has=page.locator(".vis-card-actions").get_by_role("button", name="Add to plan", exact=True)
        ).first
        app_name = app_card.locator(".vis-card-name").inner_text()
        app_card.locator(".vis-card-actions").get_by_role("button", name="Add to plan", exact=True).click()
        expect(page.locator(".vis-msg--ok").filter(has_text="added to the plan for this round")).to_be_visible()
        added_app = page.locator(".vis-device-card").filter(
            has=page.locator(".vis-card-name", has_text=app_name)
        ).first
        added_app.locator(".vis-card-actions").get_by_role("button", name="Remove", exact=True).click()
        expect(page.locator(".vis-msg--ok").filter(has_text="removed from the plan")).to_be_visible()
        page.locator(".vis-studio").screenshot(path=str(OUT / "applications-studio.jpg"), type="jpeg", quality=80)
        checks.append(f"Applications showed landing cards first, a compact gated notice and a live 3D studio with Sage 300/Excel cards, power preview and add/remove of {app_name}")
        problems.extend(check_responsive(page, responsive, "applications", widths=(1440, 1024, 720)))

        # ------------------------------------------------------------------
        # 4. Enterprise Map: 2D default plus 3D view and node selection
        # ------------------------------------------------------------------
        page.goto(f"{BASE}/map")
        page.wait_for_selector(".em-node")
        nodes_2d = page.locator(".em-node").count()
        if nodes_2d < 20:
            problems.append(f"2D enterprise map showed only {nodes_2d} nodes")
        page.get_by_role("button", name="Explore in 3D", exact=True).click()
        page.wait_for_selector(".em-3d-wrap canvas")
        page.wait_for_timeout(1200)
        map_canvas = page.locator(".em-3d-wrap canvas").bounding_box()
        if not map_canvas or map_canvas["width"] < 500 or map_canvas["height"] < 300:
            problems.append(f"enterprise map 3D canvas was missing or too small: {map_canvas}")
        drawer_opened = False
        drawer_title = ""
        for fy in (0.5, 0.45, 0.55, 0.4, 0.6, 0.32, 0.68):
            for fx in (0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74):
                page.mouse.click(map_canvas["x"] + map_canvas["width"] * fx, map_canvas["y"] + map_canvas["height"] * fy)
                page.wait_for_timeout(160)
                if page.locator(".em-drawer").count():
                    drawer_opened = True
                    drawer_title = page.locator(".em-drawer-title").inner_text()
                    break
            if drawer_opened:
                break
        if not drawer_opened:
            problems.append("clicking a 3D node in the enterprise map did not open the drawer")
        else:
            page.locator(".em-drawer-close").click()
            page.wait_for_timeout(200)
        page.screenshot(path=str(OUT / "enterprise-map-3d.jpg"), type="jpeg", quality=80)
        page.get_by_role("button", name="2D map", exact=True).click()
        page.wait_for_selector(".em-node")
        if page.locator(".em-node").count() != nodes_2d:
            problems.append("returning from 3D did not restore the 2D enterprise map")
        checks.append(f"Enterprise Map kept its {nodes_2d}-node 2D default and its 3D view rendered orbitable nodes, opened the inspector drawer on a 3D node click ({drawer_title or 'hit'}), and returned to 2D")
        problems.extend(check_responsive(page, responsive, "enterprise-map-3d", widths=(1440, 1024)))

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
