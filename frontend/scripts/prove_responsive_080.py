"""Responsive/visual sweep for the pack 0.8.0 design-canvas screens (including Inbox, Lab,
Powerhouse, map and debrief) at 1440/1280/1024/720. Checks deep shadow-root content for
overflow, offscreen controls, clipped text and the shared design sidebar.
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE = os.environ.get("DESIGN_BASE", "http://127.0.0.1:3009")
OUT = Path(os.environ.get("RESPONSIVE_OUT", "/tmp/mis-sim-responsive-080"))
OUT.mkdir(parents=True, exist_ok=True)

MEASURE = r"""() => {
  const roots = [document];
  const walk = (root) => {
    for (const el of root.querySelectorAll('*')) {
      if (el.shadowRoot) { roots.push(el.shadowRoot); walk(el.shadowRoot); }
    }
  };
  walk(document);
  const all = (selector) => roots.flatMap((root) => [...root.querySelectorAll(selector)]);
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
      parent = parent.parentElement || (parent.getRootNode && parent.getRootNode().host) || null;
    }
    return false;
  };
  const interactive = all('button, a, input, select, textarea, [role="button"]').filter(vis);
  const offscreen = interactive.filter((el) => {
    const r = el.getBoundingClientRect();
    return (r.right > innerWidth + 1 || r.left < -1) && !inScroller(el);
  }).map((el) => {
    const r = el.getBoundingClientRect();
    return { tag: el.tagName, text: label(el), left: Math.round(r.left), right: Math.round(r.right) };
  });
  const directText = (el) => [...el.childNodes].some((node) => node.nodeType === 3 && node.textContent.trim());
  const clipped = all('h1,h2,h3,p,span,td,th,button,label,strong').filter(vis).filter((el) => {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    return directText(el) && (cs.overflow === 'hidden' || cs.textOverflow === 'ellipsis')
      && el.scrollWidth > el.clientWidth + 2 && r.width > 10 && label(el);
  }).map((el) => ({ tag: el.tagName, text: label(el), scroll: el.scrollWidth, client: el.clientWidth })).slice(0, 10);
  const sidebar = all('nav[aria-label="Simulation screens"]').filter(vis)[0] || null;
  const decisions = sidebar ? [...sidebar.querySelectorAll('details')].filter((d) => d.open && d.innerText.includes('Decisions')) : [];
  const bodyStyle = getComputedStyle(document.body);
  return {
    url: location.pathname,
    overflow: document.documentElement.scrollWidth - innerWidth,
    bodyOverflow: document.body.scrollWidth - innerWidth,
    offscreen, clipped,
    sidebar: !!sidebar,
    sidebarNav: sidebar ? (sidebar.getAttribute('aria-label') || '') : 'none',
    decisionsOpen: decisions.length > 0,
    headings: all('h1,h2').filter(vis).map((h) => h.innerText.trim()).filter(Boolean).slice(0, 4),
    fontFamily: bodyStyle.fontFamily,
    bodyColor: bodyStyle.color,
    interactiveCount: interactive.length,
  };
}"""


def password() -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        fn = node.func
        name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
        arg = node.args[0]
        if name == "hash_password" and isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    raise SystemExit("student password literal not found")


def main() -> None:
    paths = ["/", "/research", "/strategy", "/infrastructure", "/applications", "/training",
             "/rollout", "/market", "/data", "/map", "/debrief", "/inbox", "/lab", "/powerhouse"]
    results: list[dict] = []
    problems: list[str] = []
    console_errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        for width in (1440, 1280, 1024, 720):
            height = 900 if width >= 1280 else 1000
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_default_timeout(25000)
            page.on("pageerror", lambda err: console_errors.append(f"{width} pageerror: {err}"))
            page.on("console", lambda m: console_errors.append(f"{width} console: {m.text}") if m.type == "error" else None)
            page.goto(f"{BASE}/login")
            page.get_by_label("Student ID").fill("M2-601")
            page.get_by_label("Password").fill(password())
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_function("() => location.pathname !== '/login'")
            page.wait_for_timeout(500)
            for path in paths:
                page.goto(f"{BASE}{path}")
                page.wait_for_timeout(950)
                info = page.evaluate(MEASURE)
                page.screenshot(path=str(OUT / f"{path.strip('/').replace('/', '-') or 'dashboard'}-{width}.png"), full_page=False)
                row_problems = []
                if info["overflow"] > 1 or info["bodyOverflow"] > 1:
                    row_problems.append(f"overflow {info['overflow']}/{info['bodyOverflow']}")
                if info["offscreen"]:
                    row_problems.append(f"offscreen {info['offscreen'][:3]}")
                if info["clipped"]:
                    row_problems.append(f"clipped {info['clipped'][:3]}")
                if not info["sidebar"]:
                    row_problems.append("design sidebar missing")
                if not info["decisionsOpen"]:
                    row_problems.append("Decisions group not open")
                if "Inter" not in info["fontFamily"]:
                    row_problems.append(f"font not Inter: {info['fontFamily']}")
                if info["bodyColor"] != "rgb(23, 43, 77)":
                    row_problems.append(f"body color {info['bodyColor']}")
                if row_problems:
                    problems.append(f"{path} @ {width}: {'; '.join(row_problems)}")
                results.append({"width": width, "path": path, **info, "problems": row_problems})
            page.close()
        browser.close()
    (OUT / "responsive-results.json").write_text(json.dumps({"results": results, "problems": problems}, indent=2))
    if console_errors:
        print("diagnostics:", console_errors[:5])
        raise SystemExit(1)
    if problems:
        print("\n".join(problems[:20]))
        raise SystemExit(f"{len(problems)} responsive problems")
    print(f"responsive 0.8 proof passed: {len(results)} route/viewport checks, zero overflow/clipping, design sidebar present")


if __name__ == "__main__":
    main()
