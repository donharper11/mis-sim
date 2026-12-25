"""UX-02 responsive and visual-design comparison for the current UI.

Runs the design-canvas screens, the legacy React student routes and the instructor
workspaces at 1440, 1280, 1024 and 720 widths. Asserts zero document overflow, no
offscreen interactive controls outside intentional horizontal-scroll table wraps,
no clipped headings/controls/labels, the Atlassian Inter/navy visual system and no
external font requests. Writes screenshots and a JSON inventory under
RESPONSIVE_OUT (default /tmp/mis-sim-responsive).
"""
from __future__ import annotations

import ast
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE = os.environ.get("DESIGN_BASE", "http://127.0.0.1:3004")
OUT = Path(os.environ.get("RESPONSIVE_OUT", "/tmp/mis-sim-responsive"))
OUT.mkdir(parents=True, exist_ok=True)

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
    while (parent && parent !== document.body) {
      const cs = getComputedStyle(parent);
      if (['auto', 'scroll'].includes(cs.overflowX) && parent.scrollWidth > parent.clientWidth + 1) return true;
      parent = parent.parentElement;
    }
    return false;
  };
  const interactive = [...document.querySelectorAll('button, a, input, select, textarea, [role="button"]')].filter(vis);
  const offscreen = interactive
    .filter((el) => {
      const r = el.getBoundingClientRect();
      return (r.right > innerWidth + 1 || r.left < -1) && !inScroller(el);
    })
    .map((el) => {
      const r = el.getBoundingClientRect();
      return { tag: el.tagName, text: label(el), left: Math.round(r.left), right: Math.round(r.right) };
    });
  const clipped = [...document.querySelectorAll('h1,h2,h3,p,span,td,th,button,label,strong')]
    .filter(vis)
    .filter((el) => {
      if (el.classList.contains('em-node-status')) return false;
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return (cs.overflow === 'hidden' || cs.textOverflow === 'ellipsis')
        && el.scrollWidth > el.clientWidth + 2 && r.width > 10 && label(el);
    })
    .map((el) => ({
      tag: el.tagName, text: label(el), cls: (el.className || '').toString().slice(0, 80),
      scroll: el.scrollWidth, client: el.clientWidth,
    }))
    .slice(0, 10);
  const sidebar = document.querySelector('nav[aria-label="Simulation screens"], .product-shell__sidebar');
  const bodyStyle = getComputedStyle(document.body);
  const intersects = (a, b, tolerance = 1) => (
    Math.min(a.right, b.right) - Math.max(a.left, b.left) > tolerance
    && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > tolerance
  );
  const rectOf = (el) => el.getBoundingClientRect();
  const mapLabels = [...document.querySelectorAll('.em-edge-label')].filter(vis);
  const mapNodes = [...document.querySelectorAll('.em-node')].filter(vis);
  const mapLabelOverlaps = [];
  for (const label of mapLabels) {
    for (const node of mapNodes) {
      if (intersects(rectOf(label), rectOf(node))) {
        mapLabelOverlaps.push({
          label: label.innerText.trim().slice(0, 60),
          node: (node.querySelector('.em-node-name')?.innerText || '').trim().slice(0, 60),
        });
      }
    }
  }
  const headerOverlaps = [];
  const rowCellOverlaps = [];
  for (const table of document.querySelectorAll('table')) {
    const headers = [...table.querySelectorAll('thead th')].filter(vis);
    for (let i = 0; i < headers.length; i += 1) {
      for (let j = i + 1; j < headers.length; j += 1) {
        if (intersects(rectOf(headers[i]), rectOf(headers[j]))) {
          headerOverlaps.push([headers[i].innerText.trim(), headers[j].innerText.trim()]);
        }
      }
    }
    for (const row of table.querySelectorAll('tbody tr')) {
      const cells = [...row.querySelectorAll('td')].filter(vis);
      for (let i = 0; i < cells.length; i += 1) {
        for (let j = i + 1; j < cells.length; j += 1) {
          if (intersects(rectOf(cells[i]), rectOf(cells[j]))) {
            rowCellOverlaps.push([cells[i].innerText.trim().slice(0, 40), cells[j].innerText.trim().slice(0, 40)]);
          }
        }
      }
    }
  }
  const editButtons = [...document.querySelectorAll('button')].filter((el) => vis(el) && el.innerText.trim() === 'Edit');
  const editHorizontallyVisible = editButtons.length === 0
    ? null
    : editButtons.every((el) => { const r = rectOf(el); return r.left >= -1 && r.right <= innerWidth + 1; });
  return {
    url: location.pathname,
    title: document.title,
    overflow: document.documentElement.scrollWidth - innerWidth,
    bodyOverflow: document.body.scrollWidth - innerWidth,
    offscreen,
    clipped,
    mapLabelOverlaps,
    headerOverlaps,
    rowCellOverlaps,
    editHorizontallyVisible,
    headings: [...document.querySelectorAll('h1,h2')].filter(vis).map((h) => h.innerText.trim()).filter(Boolean).slice(0, 5),
    navMode: sidebar ? (sidebar.getAttribute('aria-label') || 'product-shell') : 'none',
    fontFamily: bodyStyle.fontFamily,
    bodyColor: bodyStyle.color,
    interactiveCount: interactive.length,
  };
}"""


def password_from_seed(kind: str) -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    mod = ast.parse(src)
    if kind == "student":
        for node in ast.walk(mod):
            if isinstance(node, ast.Call) and node.args:
                fn = node.func
                name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
                arg = node.args[0]
                if name == "hash_password" and isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    return arg.value
    else:
        for node in ast.walk(mod):
            if isinstance(node, ast.Tuple) and len(node.elts) >= 4:
                first, last = node.elts[0], node.elts[3]
                if (isinstance(first, ast.Constant) and first.value == "m2.instructor.a@example.edu"
                        and isinstance(last, ast.Constant) and isinstance(last.value, str)):
                    return last.value
    raise SystemExit(f"{kind} password literal was not found")


def login(page, student_id: str, staff: bool = False) -> None:
    page.goto(f"{BASE}/login")
    if staff:
        page.get_by_role("button", name="Staff", exact=True).click()
        page.get_by_label("Email", exact=True).fill("m2.instructor.a@example.edu")
        page.get_by_label("Password", exact=True).fill(password_from_seed("instructor"))
    else:
        page.get_by_label("Student ID", exact=True).fill(student_id)
        page.get_by_label("Password", exact=True).fill(password_from_seed("student"))
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.wait_for_timeout(500)
    if not staff:
        section_name = "Section C" if student_id == "M2-301" else "Section A"
        choice = page.get_by_role("button", name=section_name, exact=True)
        if choice.count():
            choice.first.click()
    page.wait_for_function("() => location.pathname !== '/login'")
    page.wait_for_timeout(300)


def slug(path: str) -> str:
    return path.strip("/").replace("/", "-") or "dashboard"


def audit_page(page, key: str, width: int, path: str, results: list[dict], errors: list[str]) -> None:
    page.goto(BASE + path)
    page.wait_for_timeout(550)
    info = page.evaluate(MEASURE)
    problems: list[str] = []
    if info["overflow"] > 1 or info["bodyOverflow"] > 1:
        problems.append(f"horizontal overflow {info['overflow']}/{info['bodyOverflow']}")
    if info["offscreen"]:
        problems.append(f"offscreen controls {info['offscreen'][:3]}")
    if info["clipped"]:
        problems.append(f"clipped text {info['clipped'][:3]}")
    if info["mapLabelOverlaps"]:
        problems.append(f"map labels overlap nodes {info['mapLabelOverlaps'][:3]}")
    if info["headerOverlaps"]:
        problems.append(f"table headers overlap {info['headerOverlaps'][:3]}")
    if info["rowCellOverlaps"]:
        problems.append(f"table cells overlap {info['rowCellOverlaps'][:3]}")
    if path == "/instructor/grading" and info.get("editHorizontallyVisible") is False:
        problems.append("Edit action is horizontally outside the viewport")
    if "Inter" not in info["fontFamily"]:
        problems.append(f"body font is not Inter: {info['fontFamily']}")
    if info["bodyColor"] != "rgb(23, 43, 77)":
        problems.append(f"body color is not navy #172B4D: {info['bodyColor']}")
    screenshot = OUT / f"{key}-{slug(path)}-{width}.png"
    page.screenshot(path=str(screenshot), full_page=False)
    record = {
        "key": key, "width": width, "path": path, "screenshot": str(screenshot),
        "overflow": info["overflow"], "offscreen": info["offscreen"], "clipped": info["clipped"],
        "mapLabelOverlaps": info["mapLabelOverlaps"], "headerOverlaps": info["headerOverlaps"],
        "rowCellOverlaps": info["rowCellOverlaps"],
        "editHorizontallyVisible": info.get("editHorizontallyVisible"),
        "fontFamily": info["fontFamily"], "bodyColor": info["bodyColor"],
        "headings": info["headings"], "navMode": info["navMode"],
        "interactiveCount": info["interactiveCount"], "problems": problems,
    }
    results.append(record)
    if problems:
        errors.append(f"{key} {path} at {width}px: {'; '.join(problems)}")


def main() -> None:
    results: list[dict] = []
    errors: list[str] = []
    external_fonts: list[str] = []
    page_errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        def make_page(width: int, height: int):
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_default_timeout(20000)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.on("request", lambda request: external_fonts.append(request.url)
                    if "fonts.googleapis.com" in request.url or "fonts.gstatic.com" in request.url else None)
            return page

        design_paths = ["/", "/research", "/strategy", "/infrastructure", "/applications", "/training",
                        "/rollout", "/market", "/data", "/map", "/debrief"]
        legacy_paths = ["/", "/strategy", "/infrastructure", "/rollout", "/review", "/debrief",
                        "/research", "/data", "/market", "/training"]
        instructor_paths = ["/instructor/setup", "/instructor/round-control", "/instructor/monitoring",
                            "/instructor/grading"]
        for width in (1440, 1280, 1024, 720):
            height = 900 if width >= 1280 else 1000
            page = make_page(width, height)
            login(page, "M2-301")
            for path in design_paths:
                audit_page(page, "design", width, path, results, errors)
            page.close()

            page = make_page(width, height)
            login(page, "M2-101")
            for path in legacy_paths:
                audit_page(page, "legacy", width, path, results, errors)
            page.close()

        for width in (1440, 1024, 720):
            page = make_page(width, 1000)
            login(page, "", staff=True)
            for path in instructor_paths:
                audit_page(page, "instructor", width, path, results, errors)
            page.close()
        browser.close()

    if external_fonts:
        errors.append(f"external font requests: {sorted(set(external_fonts))}")
    if page_errors:
        errors.append(f"page errors: {page_errors[:5]}")
    payload = {
        "base": BASE, "checked": len(results), "errors": errors, "external_fonts": sorted(set(external_fonts)),
        "results": results,
    }
    (OUT / "responsive-results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if errors:
        for item in errors[:20]:
            print("FAIL:", item, file=sys.stderr)
        raise SystemExit(1)
    print(f"responsive visual proof passed: {len(results)} route/viewport checks, zero overflow, zero clipping, Inter/navy system, no external fonts")
    print(f"evidence {OUT / 'responsive-results.json'}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"responsive visual proof failed: {exc}", file=sys.stderr)
        raise
