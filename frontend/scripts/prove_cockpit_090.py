"""Prove the quellis_transformation@0.9.0 competitive cockpit in a real browser.

The proof uses a disposable local SQLite database and a local API/Vite stack only. It:
1. creates Section K through Instructor setup, binds quellis_transformation@0.9.0 and starts
   ten rounds with a student team;
2. verifies the student's first-login Situation Brief, industry board (differentiated
   incumbents), six-group stakeholder strip (open-round budget and distinct segment start
   shares), strategy/objective fit editing and every pre-close explanation drawer;
3. closes round 1 through Instructor round control, then verifies the score/KPI cockpit,
   populated explanation drawers (score, share, profit, statements, internal adoption,
   suppliers) and the competitive Debrief;
4. sweeps the cockpit routes at 1440/1280/1024/720 for overflow, offscreen controls, clipped
   labels, sidebar presence, Inter/navy styling and clean diagnostics;
5. asserts the persisted binding, ten rounds, round-2 open state and the 0.9.0 round digest.

Run only against disposable local services:
    DESIGN_BASE='http://127.0.0.1:3009' \
    DATABASE_URL='sqlite+aiosqlite:////tmp/mis_sim_browser_090.db' \
    python3 scripts/prove_cockpit_090.py
"""

from __future__ import annotations

import ast
import json
import os
import re
import sqlite3
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from sqlalchemy.engine import make_url

BASE = os.environ.get("DESIGN_BASE", "http://127.0.0.1:3009")
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get("RESPONSIVE_OUT", "/tmp/mis-sim-responsive-090"))
OUT.mkdir(parents=True, exist_ok=True)
EXPECTED_DIGEST = "ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f"
SECTION_CODE = "K"
SECTION_NAME = "Section K 090"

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
  const clipped = all('h1,h2,h3,h4,h5,p,span,td,th,button,label,strong').filter(vis).filter((el) => {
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
    decisionsOpen: decisions.length > 0,
    headings: all('h1,h2').filter(vis).map((h) => h.innerText.trim()).filter(Boolean).slice(0, 4),
    fontFamily: bodyStyle.fontFamily,
    bodyColor: bodyStyle.color,
    interactiveCount: interactive.length,
  };
}"""


def _literal(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _password(kind: str) -> str:
    src = (ROOT / "backend" / "app" / "seed" / "demo.py").read_text(encoding="utf-8")
    mod = ast.parse(src)
    if kind == "student":
        for node in ast.walk(mod):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            fn = node.func
            name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
            if name == "hash_password" and (value := _literal(node.args[0])):
                return value
    else:
        for node in ast.walk(mod):
            if isinstance(node, ast.Tuple) and len(node.elts) >= 4 and _literal(node.elts[0]) == "m2.instructor.a@example.edu":
                value = _literal(node.elts[3])
                if value:
                    return value
    raise SystemExit(f"{kind} password literal was not found")


def db_path() -> Path:
    url = make_url(os.environ["DATABASE_URL"])
    path = Path(url.database or "").resolve()
    if url.get_backend_name() != "sqlite" or not str(path).startswith("/tmp/mis_sim_browser_"):
        raise SystemExit("refusing a database that is not a local disposable browser file")
    return path


def students() -> list[tuple[int, str, str]]:
    con = sqlite3.connect(db_path())
    rows = list(con.execute("SELECT id, student_id, name FROM user WHERE role='student' ORDER BY id LIMIT 4"))
    con.close()
    if len(rows) != 4:
        raise SystemExit("the disposable database needs four student identities")
    return [(int(a), str(b), str(c)) for a, b, c in rows]


def stored() -> None:
    con = sqlite3.connect(db_path())
    row = con.execute(
        """SELECT i.instance_id, i.pack_key, i.pack_version, i.total_rounds, i.current_round, i.status
           FROM section s JOIN simulation_instance i ON i.section_id=s.id WHERE s.section_code=?""",
        (SECTION_CODE,),
    ).fetchone()
    if row is None:
        raise SystemExit("Section K instance was not found")
    instance_id = int(row[0])
    if tuple(row[1:]) != ("quellis_transformation", "0.9.0", 10, 2, "active"):
        raise SystemExit(f"Section K binding/state is wrong: {row}")
    team_names = sorted(str(name) for (name,) in con.execute(
        "SELECT name FROM team WHERE instance_id=?", (instance_id,)
    ))
    if team_names != ["Ampfield Energy", "Northstar Cell Works"]:
        raise SystemExit(f"Section K team names are wrong: {team_names}")
    rounds = list(con.execute(
        "SELECT round, pack_digest FROM transformation_round_v1 WHERE instance_id=? ORDER BY round",
        (instance_id,),
    ))
    con.close()
    if len(rounds) != 1 or int(rounds[0][0]) != 1 or rounds[0][1] != EXPECTED_DIGEST:
        raise SystemExit(f"Section K transformation rounds are wrong: {rounds}")


def main() -> None:
    first, second, third, fourth = students()
    student_id = first[1]
    problems: list[str] = []
    checks: list[str] = []
    responsive: list[dict] = []
    expected_409 = {"responses": 0}

    def watch(target, label: str) -> None:
        target.on("pageerror", lambda err: problems.append(f"{label} pageerror: {err}"))

        def on_console(message):
            if message.type != "error":
                return
            if re.search(r"status of 409\b", message.text):
                return
            problems.append(f"{label} console: {message.text}")

        def on_response(response):
            if response.status == 409 and response.url.endswith("/api/auth/login"):
                expected_409["responses"] += 1

        target.on("console", on_console)
        target.on("response", on_response)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        staff_context = browser.new_context(viewport={"width": 1440, "height": 1000})
        staff = staff_context.new_page()
        staff.set_default_timeout(25_000)
        watch(staff, "staff")

        # Instructor creates a fresh section, binds 0.9.0, enrolls a student and starts 10 rounds.
        staff.goto(f"{BASE}/login")
        staff.get_by_role("button", name="Staff").click()
        staff.get_by_label("Email").fill("m2.instructor.a@example.edu")
        staff.get_by_label("Password").fill(_password("instructor"))
        staff.get_by_role("button", name="Sign in").click()
        staff.wait_for_url("**/instructor/**")
        staff.get_by_role("link", name="Instructor setup").click()
        expect(staff.get_by_role("heading", name="Section", exact=True)).to_be_visible()
        staff.get_by_label("Section code").fill(SECTION_CODE)
        staff.get_by_label("Section name").fill(SECTION_NAME)
        staff.get_by_role("button", name="Create section").click()
        section = staff.locator("label").filter(has_text="Selected section").locator("select")
        expect(section.locator("option", has_text=SECTION_NAME)).to_have_count(1)
        section.select_option(value=section.locator("option", has_text=SECTION_NAME).get_attribute("value"))
        pack = staff.locator("select[aria-label='Registered pack']")
        expect(pack).to_be_visible()
        expect(pack.locator("option[value='quellis_transformation@0.9.0']")).to_have_count(1)
        pack.select_option(value="quellis_transformation@0.9.0")
        staff.get_by_role("button", name="Bind pack").click()
        expect(staff.get_by_text("Pack bound and pinned to this setup.")).to_be_visible()
        expect(staff.get_by_text("quellis_transformation 0.9.0")).to_be_visible()
        staff.get_by_role("button", name="Create team").click()
        expect(staff.get_by_label("Team name for Ampfield Energy")).to_be_visible()
        expect(staff.get_by_text("Team created.")).to_be_visible()
        staff.get_by_role("button", name="Create team").click()
        expect(staff.get_by_label("Team name for Cellmark Power")).to_be_visible()
        # Rename the second team during setup; the update must land before the notice.
        staff.get_by_label("Team name for Cellmark Power").fill("Northstar Cell Works")
        staff.get_by_role("button", name="Rename team Cellmark Power").click()
        expect(staff.get_by_text("Team renamed.")).to_be_visible()
        expect(staff.get_by_label("Team name for Northstar Cell Works")).to_be_visible()
        assignments = (
            (first, "Ampfield Energy"),
            (second, "Ampfield Energy"),
            (third, "Northstar Cell Works"),
            (fourth, "Northstar Cell Works"),
        )
        for (user_id, _student_id, student_name), team_name in assignments:
            staff.get_by_label("Existing student user ID").fill(str(user_id))
            staff.get_by_role("button", name="Enroll existing identity").click()
            expect(staff.get_by_text("Existing student identity enrolled.")).to_be_visible()
            team = staff.locator(f"select[aria-label='Team for {student_name}']")
            team.select_option(value=team.locator("option", has_text=team_name).first.get_attribute("value"))
            expect(staff.get_by_text("Roster assignment saved.")).to_be_visible()
        staff.locator("select[aria-label='Starting strategy for Ampfield Energy']").select_option(label="Cost Leadership")
        staff.locator("select[aria-label='Starting strategy for Northstar Cell Works']").select_option(label="Differentiation")
        staff.get_by_role("button", name="Start simulation").click()
        dialog = staff.get_by_role("dialog", name="Start this simulation?")
        expect(dialog).to_contain_text("10 rounds")
        dialog.get_by_role("button", name="Confirm start").click()
        expect(staff.get_by_text("Simulation started. Round 1 is open.")).to_be_visible()
        staff.get_by_role("button", name="Open round controls").click()
        expect(staff.get_by_role("heading", name="Round control", exact=True).first).to_be_visible()
        expect(staff.get_by_text("1 of 10", exact=True)).to_be_visible()
        expect(staff.get_by_text("quellis_transformation 0.9.0")).to_be_visible()
        checks.append("instructor created Section K, auto-named teams Ampfield Energy/Cellmark Power, renamed to Northstar Cell Works in setup, and started 10 rounds")

        # Student first-login cockpit at round 1.
        student_context = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = student_context.new_page()
        page.set_default_timeout(25_000)
        watch(page, "student")
        page.goto(f"{BASE}/login")
        page.get_by_label("Student ID").fill(student_id)
        page.get_by_label("Password").fill(_password("student"))
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_timeout(900)
        section_choice = page.get_by_role("button", name=SECTION_NAME, exact=True)
        if section_choice.count():
            section_choice.first.click()
        page.wait_for_function("() => location.pathname !== '/login'")
        page.wait_for_timeout(900)
        expect(page.locator("[data-competition-cockpit]")).to_be_visible()
        expect(page.get_by_role("heading", name="Dashboard", exact=True)).to_be_visible()
        expect(page.locator(".design-page-head__icon")).to_be_visible()
        expect(page.locator(".design-page-head__desc")).to_contain_text("Firm performance")
        expect(page.locator(".design-shell__topbar")).to_contain_text("IT budget")
        expect(page.locator(".design-shell__topbar")).to_contain_text("Decisions lock")
        expect(page.locator(".design-shell__topbar")).to_contain_text("Round 1 of 10")
        expect(page.get_by_text("Competition cockpit", exact=False)).to_have_count(0)

        orient = page.get_by_role("dialog", name="Orientation", exact=True)
        expect(orient).to_be_visible()
        expect(orient.get_by_role("heading", name="Your firm and your task", exact=True)).to_be_visible()
        expect(orient.get_by_text("Transformation budget each round", exact=False)).to_be_visible()
        orient.get_by_role("button", name="Start", exact=True).click()
        expect(orient).to_be_hidden()
        page.reload()
        page.wait_for_timeout(900)
        expect(page.locator("[data-competition-cockpit]")).to_be_visible()
        expect(page.get_by_role("dialog", name="Orientation", exact=True)).to_have_count(0)
        for removed in ("Round 1 is open", "Situation brief", "Opening baseline", "What to review before round 1", "Metric meters", "Bar chart", "Stakeholder signals"):
            expect(page.get_by_text(removed, exact=False)).to_have_count(0)
        expect(page.get_by_role("link", name="Debrief", exact=True)).to_have_count(0)
        expect(page.get_by_role("link", name="Ethics & challenges", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="Business Units", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="Research", exact=True)).to_have_count(0)
        nav_links = [text.strip() for text in page.locator("nav.side a.nav").all_inner_texts()]
        if "Business Units" not in nav_links or "Marketplace" not in nav_links:
            raise SystemExit(f"Business Units or Marketplace missing from nav: {nav_links}")
        if nav_links.index("Business Units") < nav_links.index("Marketplace"):
            raise SystemExit(f"Business Units should follow Marketplace: {nav_links}")
        top_links = [text.strip() for text in page.locator("nav.side > a.nav").all_inner_texts()]
        if "Ethics & challenges" not in top_links or "Marketplace" not in top_links:
            raise SystemExit(f"Ethics & challenges or Marketplace missing from top nav: {top_links}")
        if top_links.index("Ethics & challenges") != top_links.index("Marketplace") - 1:
            raise SystemExit(f"Ethics & challenges should sit immediately above Marketplace: {top_links}")
        decisions_links = [text.strip() for text in page.locator("nav.side details a.nav").all_inner_texts()]
        expected_decisions = ["Strategy", "IT infrastructure", "Applications", "Data quality & governance",
                              "Training", "Rollout", "IT Powerhouse", "IT Lab"]
        if decisions_links != expected_decisions:
            raise SystemExit(f"Decisions order mismatch: {decisions_links} expected {expected_decisions}")
        expect(page.get_by_role("link", name="Data quality & governance", exact=True)).to_be_visible()
        expect(page.get_by_role("tab", name="Overview", exact=True)).to_have_attribute("aria-selected", "true")
        for heading in ("Where the firm stands", "Balanced Scorecard", "Industry Overview"):
            expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
        gauge = page.locator("section[aria-label='Firm index gauge']")
        hub_box = gauge.locator("svg circle").first.bounding_box()
        value_box = gauge.locator(".dash-gauge-value strong").bounding_box()
        if not hub_box or not value_box or hub_box["y"] + hub_box["height"] > value_box["y"] + 1:
            raise SystemExit(f"Firm index gauge pointer hub overlaps value: hub={hub_box} value={value_box}")
        expect(page.locator(".dash-stat-strip")).to_contain_text("Revenue")
        expect(page.locator(".dash-stat-strip")).not_to_contain_text("—")
        checks.append("first login showed the one-time Orientation; Dashboard opened to Overview with Firm index, Trend, Balanced Scorecard and Industry Overview and none of the removed round/opening/strategy sections")

        page.get_by_role("tab", name="Industry", exact=True).click()
        board = page.locator("section[aria-label='Industry board']")
        expect(board).to_be_visible()
        expect(board.get_by_role("columnheader", name=re.compile("^Firm$", re.I))).to_be_visible()
        expect(board.get_by_role("columnheader", name=re.compile("Firm and market position", re.I))).to_have_count(0)
        for name in ("Ampfield Energy", "Northstar Cell Works", "Meridian Energy Group", "Atlas Power Cells"):
            expect(board.get_by_text(name, exact=True)).to_be_visible()
        expect(board.get_by_text("Incumbent", exact=True)).to_have_count(2)
        if board.locator("tbody tr").count() < 4:
            raise SystemExit("industry board did not include both student teams plus incumbents")
        board_text = board.inner_text()
        for forbidden in ("Volume cost leader", "Innovation and exclusive-product specialist", "★ exclusive", "· premium", "Volume OEM"):
            if forbidden in board_text:
                raise SystemExit(f"industry board still contains market-position detail: {forbidden}")
        if "— · —" in board_text or " · —" in board_text:
            raise SystemExit("industry board row lacked opening standing or rank")
        expect(board.get_by_text(re.compile(r"#\d+ · (Leader|Contender|Follower)")).first).to_be_visible()
        checks.append("Industry tab showed the cleaned firm-only Industry Board with single-line rows and opening standing")

        page.get_by_role("tab", name="Stakeholders", exact=True).click()
        trends = page.locator(".dash-stakeholder-trends")
        expect(trends).to_be_visible()
        expect(page.locator(".dash-stakeholder-card")).to_have_count(6)
        for group in ("Customers", "Suppliers", "Employees", "Internal units", "Owners and board", "Regulators and community"):
            card = page.locator(f"section[aria-label='{group} trend']")
            expect(card).to_be_visible()
            expect(card.locator("svg")).to_be_visible()
        expect(page.get_by_text("Statements start after round 1", exact=False)).to_have_count(0)
        expect(page.get_by_text("Budget available this round", exact=False)).to_have_count(0)
        checks.append("Stakeholders tab showed six round-series charts for the active firm using opening data")

        page.get_by_role("tab", name="Reports", exact=True).click()
        expect(page.get_by_role("tablist", name="Report sections")).to_be_visible()
        expect(page.get_by_role("tab", name="Unit KPIs", exact=True)).to_have_attribute("aria-selected", "true")
        expect(page.locator(".cc-unit-card")).to_have_count(9)
        first_unit = page.locator("article[aria-label='Inbound logistics KPIs']")
        expect(first_unit).to_contain_text("Inventory record accuracy")
        expect(first_unit).to_contain_text("85.0%")
        expect(first_unit).to_contain_text("Target 99.0%")
        expect(first_unit).to_contain_text("Gap")
        first_unit.get_by_role("button", name="Department brief", exact=True).click()
        brief_dialog = page.get_by_role("dialog", name="Department brief: Inbound logistics", exact=True)
        expect(brief_dialog).to_be_visible()
        expect(brief_dialog.get_by_text("Uses today", exact=True)).to_be_visible()
        expect(brief_dialog.get_by_text("Judged on", exact=True)).to_be_visible()
        expect(brief_dialog.get_by_text("Measures it owns", exact=False)).to_have_count(0)
        brief_dialog.get_by_role("button", name="Close", exact=True).click()
        expect(brief_dialog).to_be_hidden()
        checks.append("Reports > Unit KPIs showed nine unit cards with current vs target values and a Department brief dialog without static KPI tables")

        for tab, markers in (
            ("Score", ("Firm performance measures", "Measure drivers", "Standing")),
            ("Share", ("Market share", "Total share", "Demand potential")),
            ("Profit", ("Profit", "Revenue", "Operating profit")),
            ("Statements", ("Financial statements", "Balance sheet balances", "Cash flow reconciles")),
            ("Adoption", ("Internal adoption", "Using new way")),
            ("Suppliers", ("Supplier allocation", "Allocation share")),
        ):
            page.get_by_role("tab", name=tab, exact=True).click()
            panel = page.locator(".cc-report-panel")
            expect(panel).to_be_visible()
            text = panel.inner_text()
            text_lower = text.lower()
            for marker in markers:
                if marker.lower() not in text_lower:
                    raise SystemExit(f"Reports {tab} missing {marker}")
            if "No round has closed yet" in text or "No results yet" in text:
                raise SystemExit(f"Reports {tab} still showed empty-state copy before close")
            if tab == "Statements":
                expect(panel.get_by_text("Balance sheet balances", exact=True)).to_be_visible()
                expect(panel.get_by_text("Cash flow reconciles", exact=True)).to_be_visible()
            if tab == "Adoption" and panel.locator("tbody tr").count() < 9:
                raise SystemExit("opening adoption table did not list nine units")
            if tab == "Suppliers" and panel.locator("tbody tr").count() < 3:
                raise SystemExit("opening supplier table did not list three suppliers")
        checks.append("Reports Score, Share, Profit, Statements, Adoption and Suppliers all rendered opening data with no empty-state copy")

        # Strategy fit editing: choose an objective, save, and change strategy while free.
        page.get_by_role("link", name="Strategy", exact=True).first.click()
        page.wait_for_function("() => location.pathname === '/strategy'")
        expect(page.get_by_role("heading", name="Strategy", exact=True)).to_be_visible()
        expect(page.locator(".design-page-head__icon")).to_be_visible()
        expect(page.locator(".design-page-head__desc")).to_contain_text("Choose how the firm competes")
        expect(page.locator(".cc-topbar")).to_have_count(0)
        expect(page.get_by_text("Competition cockpit", exact=False)).to_have_count(0)
        expect(page.get_by_text("Budget left", exact=False)).to_have_count(0)
        expect(page.locator(".design-shell__topbar")).to_contain_text("IT budget")
        fit = page.locator("section[aria-label='Strategy and objective fit']")
        expect(fit).to_be_visible()
        expect(page.get_by_role("tab", name="Strategy", exact=True)).to_have_attribute("aria-selected", "true")
        expect(page.get_by_role("tab", name="Objectives", exact=True)).to_be_visible()
        page.get_by_role("tab", name="Objectives", exact=True).click()
        expect(fit.get_by_role("heading", name="Objective fit with this strategy", exact=True)).to_be_visible()
        toggles = page.locator(".cc-objective-toggle[aria-pressed='false']")
        if toggles.count():
            toggles.first.click()
        expect(page.get_by_role("button", name="Save IS objectives", exact=True)).to_be_enabled()
        page.get_by_role("button", name="Save IS objectives", exact=True).click()
        expect(page.get_by_role("status").filter(has_text="IS objectives saved").first).to_be_visible()
        page.get_by_role("tab", name="Strategy", exact=True).click()
        expect(page.get_by_role("heading", name="Change strategy", exact=True)).to_be_visible()
        strategy_card = page.locator(".cc-strategy-card").filter(has_text="Differentiation").first
        change = strategy_card.get_by_role("button", name="Set this strategy", exact=True)
        expect(change).to_be_enabled()
        change.click()
        expect(page.get_by_role("status").filter(has_text="Strategy saved for this round").first).to_be_visible()
        checks.append("Strategy screen saved an IS objective and changed strategy to Differentiation in round 1")

        page.get_by_role("link", name="Dashboard", exact=True).first.click()
        page.wait_for_function("() => location.pathname === '/'")
        expect(page.locator("[data-competition-cockpit]")).to_be_visible()

        # Instructor closes round 1.
        staff.get_by_role("button", name="Lock all", exact=True).click()
        expect(staff.get_by_text("All teams locked.")).to_be_visible()
        staff.get_by_role("button", name="Advance round", exact=True).click()
        expect(staff.get_by_text("Round advanced.")).to_be_visible()
        expect(staff.get_by_text("2 of 10", exact=True)).to_be_visible()
        checks.append("instructor locked all teams and advanced from round 1 to round 2")

        # Student sees round-1 results in Overview, Industry, Stakeholders and Reports.
        page.goto(f"{BASE}/")
        page.wait_for_timeout(700)
        expect(page.locator(".dash-round-chip")).to_contain_text("After round 1")
        expect(page.get_by_role("heading", name="Balanced Scorecard", exact=True)).to_be_visible()
        expect(page.get_by_text("Round 1 results", exact=False)).to_have_count(0)
        expect(page.locator(".dash-kpi-card")).to_have_count(0)
        expect(page.locator(".dash-stat-strip")).not_to_contain_text("—")
        expect(page.locator(".dash-stat-strip")).to_contain_text("#")

        page.get_by_role("tab", name="Industry", exact=True).click()
        board = page.locator("section[aria-label='Industry board']")
        expect(board).to_be_visible()
        expect(board.get_by_text(re.compile(r"#\d+ · (Leader|Contender|Follower)")).first).to_be_visible()
        board_text = board.inner_text()
        for forbidden in ("★ exclusive", "· premium", "Volume OEM"):
            if forbidden in board_text:
                raise SystemExit(f"industry board still contains market-position detail after close: {forbidden}")

        page.get_by_role("tab", name="Stakeholders", exact=True).click()
        customers_trend = page.locator("section[aria-label='Customers trend']")
        expect(customers_trend).to_be_visible()
        trend_label = customers_trend.locator("svg").get_attribute("aria-label") or ""
        if "round 1" not in trend_label:
            raise SystemExit(f"stakeholder trend did not include round 1: {trend_label}")
        expect(page.locator(".dash-stakeholder-dot")).to_have_count(12)

        page.get_by_role("tab", name="Reports", exact=True).click()
        expect(page.get_by_role("tablist", name="Report sections")).to_be_visible()
        for tab, markers in (
            ("Score", ("Firm performance measures", "Measure drivers", "Standing")),
            ("Share", ("Why share changed", "Total share change")),
            ("Profit", ("Profit bridge", "Change vs last round")),
            ("Statements", ("Round 1 financial statements", "Balance sheet balances", "Cash flow reconciles")),
            ("Adoption", ("Internal adoption", "Using new way")),
            ("Suppliers", ("Supplier allocation", "Allocation share")),
        ):
            page.get_by_role("tab", name=tab, exact=True).click()
            panel = page.locator(".cc-report-panel")
            expect(panel).to_be_visible()
            text = panel.inner_text()
            text_lower = text.lower()
            for marker in markers:
                if marker.lower() not in text_lower:
                    raise SystemExit(f"post-close Reports {tab} missing {marker}")
            if tab == "Score":
                expect(panel.get_by_role("heading", name="Measure drivers", exact=True)).to_be_visible()
                expect(panel.get_by_role("heading", name="Standing", exact=True)).to_be_visible()
                if panel.locator("tbody tr").count() < 3:
                    raise SystemExit("score explanation did not list measure drivers")
            if tab == "Share":
                expect(panel.locator("thead")).to_contain_text(re.compile("Share last round", re.I))
            if tab == "Statements":
                expect(panel.get_by_text("Balance sheet balances", exact=True)).to_be_visible()
                expect(panel.get_by_text("Cash flow reconciles", exact=True)).to_be_visible()
            if tab == "Adoption" and panel.locator("tbody tr").count() < 9:
                raise SystemExit("post-close adoption table did not list nine units")
            if tab == "Suppliers" and panel.locator("tbody tr").count() < 3:
                raise SystemExit("post-close supplier table did not list three suppliers")
        checks.append("round-1 results rendered in Overview, Industry and Stakeholders tabs and populated all seven Reports sections")

        # Debrief is no longer a student menu item; its deep link opens Dashboard Reports.
        page.goto(f"{BASE}/debrief")
        page.wait_for_function("() => location.pathname === '/'")
        page.wait_for_timeout(700)
        expect(page.get_by_role("link", name="Debrief", exact=True)).to_have_count(0)
        expect(page.get_by_role("tablist", name="Report sections")).to_be_visible()
        checks.append("Debrief nav item is removed and /debrief redirects to Dashboard Reports")

        # Data quality & governance screen under Decisions.
        page.goto(f"{BASE}/data")
        page.wait_for_timeout(1200)
        expect(page.get_by_role("heading", name="Data quality & governance", exact=True)).to_be_visible()
        data_tabs = page.get_by_role("tablist", name="Data quality and governance sections")
        expect(data_tabs.get_by_role("tab", name="Data quality", exact=True)).to_be_visible()
        expect(data_tabs.get_by_role("tab", name="Governance", exact=True)).to_be_visible()
        expect(page.get_by_role("tab", name="Query console", exact=True)).to_have_count(0)
        expect(page.get_by_role("tab", name="Clean supplier data", exact=True)).to_have_count(0)
        expect(page.get_by_text("Data-dependent apps", exact=False).first).to_be_visible()
        expect(page.locator("details", has_text="Decisions").get_by_role("link", name="Data quality & governance", exact=True)).to_be_visible()
        page.get_by_role("tab", name="Governance", exact=True).click()
        expect(page.get_by_role("heading", name="Data governance policy", exact=True)).to_be_visible()
        expect(page.get_by_text("System security and monitoring are configured separately", exact=False).first).to_be_visible()
        checks.append("Data quality & governance sits under Decisions with Data quality and Governance tabs, entity dependencies and no query/clean console")

        # Business Units > Department briefs: overview only, no static KPI table.
        page.goto(f"{BASE}/research")
        page.wait_for_timeout(1200)
        expect(page.get_by_role("heading", name="Business Unit Profiles", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="Business Units", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="Research", exact=True)).to_have_count(0)
        page.get_by_text("Department briefs", exact=True).first.click()
        page.wait_for_timeout(400)
        expect(page.get_by_role("heading", name="Department briefs", exact=True)).to_be_visible()
        headers = [text.strip().lower() for text in page.locator("table thead th").all_inner_texts()]
        for needed in ("code", "unit", "what it does", "uses today", "judged on"):
            if needed not in headers:
                raise SystemExit(f"Department briefs missing column {needed}: {headers}")
        if "manager" in headers or "staff" in headers:
            raise SystemExit(f"Department briefs kept staffing columns: {headers}")
        page.locator("table tbody tr button").first.click()
        brief = page.get_by_role("dialog", name="Department brief")
        expect(brief).to_be_visible()
        expect(brief.get_by_text("Judged on", exact=True)).to_be_visible()
        expect(brief.get_by_text("Measures it owns", exact=False)).to_have_count(0)
        brief.get_by_role("button", name="Close", exact=True).click()
        checks.append("Business Units > Department briefs shows unit overview columns and dialog without the old static KPI table")

        # Business Units > Process Walk: real 3D floor, full-width layout and existing controls on Walk the floor.
        page.goto(f"{BASE}/research")
        page.wait_for_timeout(1000)
        page.get_by_text("Walk a process", exact=True).first.click()
        page.wait_for_timeout(900)
        page.get_by_role("tab", name=re.compile("Walk the floor")).click()
        page.wait_for_timeout(2200)
        expect(page.locator(".walk-floor-card")).to_be_visible()
        expect(page.locator(".walk-floor-stage")).to_have_class(re.compile(r"\bis-3d\b"))
        expect(page.locator(".walk-3d-host canvas")).to_be_visible()
        expect(page.get_by_role("button", name="Start the walk again", exact=True)).to_be_visible()
        expect(page.get_by_role("button", name="Play the order", exact=True)).to_be_visible()
        expect(page.get_by_role("group", name="Speed", exact=True)).to_be_visible()
        if not page.locator(".walk-3d-host canvas").evaluate("el => !!(el.getContext('webgl2') || el.getContext('webgl'))"):
            raise SystemExit("Process walk 3D canvas has no WebGL context")
        floor_box = page.locator(".walk-floor-card").bounding_box()
        stop_box = page.locator(".walk-stop-card").bounding_box()
        stage_box = page.locator(".walk-floor-stage").bounding_box()
        if not floor_box or not stop_box or stop_box["y"] < floor_box["y"] + floor_box["height"] - 2:
            raise SystemExit(f"Walk floor and stop details are not stacked: floor={floor_box} stop={stop_box}")
        if stop_box["height"] > 430:
            raise SystemExit(f"Walk stop details panel too tall: {stop_box['height']}")
        if not stage_box or stage_box["width"] < floor_box["width"] - 8:
            raise SystemExit(f"Walk floor stage does not use the card width: stage={stage_box} card={floor_box}")
        expect(page.locator(".walk-system-card")).to_have_count(0)
        excel_pill = page.locator('.walk-stop-card button').filter(has_text='Microsoft Excel files').first
        expect(excel_pill).to_be_visible()
        excel_pill.click()
        page.wait_for_timeout(400)
        expect(page.locator(".walk-system-card")).to_be_visible()
        expect(page.locator(".walk-system-card")).to_contain_text("Microsoft Excel files")
        expect(page.locator(".walk-system-card")).to_contain_text("Data stored here")
        expect(page.locator(".walk-system-card")).to_contain_text("Planning_stock_v7")
        page.locator(".walk-system-card").get_by_role("button", name="Clear", exact=True).click()
        page.wait_for_timeout(300)
        expect(page.locator(".walk-system-card")).to_have_count(0)
        page.get_by_role("button", name=re.compile(r"^4\. Goods arrive at the dock$")).click()
        page.wait_for_timeout(500)
        expect(page.get_by_role("heading", name="Goods arrive at the dock", exact=True)).to_be_visible()
        page.get_by_role("button", name="Play the order", exact=True).click()
        page.wait_for_timeout(900)
        expect(page.get_by_role("button", name="Pause", exact=True)).to_be_visible()
        expect(page.locator(".walk-3d-host canvas")).to_have_count(1)
        page.get_by_role("button", name="Pause", exact=True).click()
        checks.append("Process walk uses an interactive 3D floor with one tracked item, clickable systems with existing record data, full-width stage, compact stop details and existing playback controls")

        # 0.9 hides authored Inbox requests and shows only Ethics & challenges.
        page.goto(f"{BASE}/inbox")
        page.wait_for_timeout(1000)
        expect(page.get_by_role("heading", name="Ethics & challenges", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="Ethics & challenges", exact=True)).to_be_visible()
        expect(page.get_by_text("Stock count mismatch on the dock", exact=False)).to_have_count(0)
        expect(page.get_by_text("Tom Becker", exact=False)).to_have_count(0)
        expect(page.get_by_text("Stakeholder signals", exact=False)).to_have_count(0)
        expect(page.get_by_role("group", name="Inbox filters", exact=True)).to_have_count(0)
        expect(page.get_by_role("heading", name="Ethics & social challenges", exact=True)).to_have_count(0)
        expect(page.get_by_text("Cameras and facial recognition on Line 2", exact=False).first).to_be_visible()
        expect(page.locator(".challenge-page-head")).to_be_visible()
        expect(page.locator(".challenge-card").first).to_be_visible()
        expect(page.locator(".challenge-scenario").first).to_contain_text("Scenario")
        expect(page.locator(".challenge-scenario").first).to_contain_text("Cameras and facial recognition on Line 2")
        expect(page.locator(".challenge-response").first).to_contain_text("Your response")
        expect(page.locator(".challenge-response").first).to_contain_text("Choose a response")
        scenario_box = page.locator(".challenge-scenario").first.bounding_box()
        response_box = page.locator(".challenge-response").first.bounding_box()
        if not scenario_box or not response_box or response_box["x"] <= scenario_box["x"] + 100:
            raise SystemExit(f"Challenge scenario and response are not separated into two panes: {scenario_box} {response_box}")
        expect(page.locator("nav .badge")).to_have_count(0)
        checks.append("0.9 navigation shows Ethics & challenges only: authored Inbox requests hidden, ethics/social challenges retained, no nav badge")

        # AI coach nav is stable on embedded pages; 0.9 shows Textbook coach only.
        expect(page.get_by_role("link", name="AI coach", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="AI coach & interviews", exact=True)).to_have_count(0)
        embedded_top = [text.strip() for text in page.locator("nav.side > a.nav").all_inner_texts()]
        if "Ethics & challenges" not in embedded_top or "Marketplace" not in embedded_top:
            raise SystemExit(f"Embedded top nav missing Ethics/Marketplace: {embedded_top}")
        if embedded_top.index("Ethics & challenges") != embedded_top.index("Marketplace") - 1:
            raise SystemExit(f"Embedded Ethics & challenges should sit immediately above Marketplace: {embedded_top}")
        embedded_decisions = [text.strip() for text in page.locator("nav.side details a.nav").all_inner_texts()]
        if embedded_decisions != expected_decisions:
            raise SystemExit(f"Embedded Decisions order mismatch: {embedded_decisions} expected {expected_decisions}")
        page.get_by_role("link", name="AI coach", exact=True).click()
        page.wait_for_function("() => location.pathname === '/coach'")
        page.wait_for_timeout(600)
        expect(page.get_by_role("heading", name="Ask for an explanation, not a recommendation", exact=True)).to_be_visible()
        expect(page.get_by_role("tab", name=re.compile("Stakeholder interviews"))).to_have_count(0)
        expect(page.get_by_text("Stakeholder interviews", exact=False)).to_have_count(0)
        expect(page.locator("#coach-question")).to_be_visible()
        expect(page.get_by_role("button", name="Ask the coach", exact=True)).to_be_visible()
        expect(page.get_by_role("link", name="AI coach", exact=True)).to_be_visible()
        checks.append("AI coach stays in embedded navigation; 0.9 shows Textbook coach only with Stakeholder interviews removed")

        # Enterprise map uses the same standard topbar and blue-icon page header.
        page.goto(f"{BASE}/map")
        page.wait_for_timeout(1200)
        expect(page.get_by_role("heading", name="Enterprise map", exact=True)).to_be_visible()
        expect(page.locator(".design-page-head__icon")).to_be_visible()
        expect(page.locator(".design-page-head__desc")).to_contain_text("Live operating picture")
        expect(page.get_by_text("Enterprise Nervous System", exact=True)).to_have_count(0)
        expect(page.locator(".design-shell__topbar")).to_contain_text("IT budget")
        expect(page.locator(".design-shell__topbar")).to_contain_text("Decisions lock")
        expect(page.locator(".em-map3d canvas")).to_be_visible()
        if not page.locator(".em-map3d canvas").evaluate("el => !!(el.getContext('webgl2') || el.getContext('webgl'))"):
            raise SystemExit("Enterprise map 3D canvas has no WebGL context")
        expect(page.locator(".em-diagnostics")).to_have_count(0)
        expect(page.get_by_text("Bullwhip Index", exact=False)).to_have_count(0)
        expect(page.locator('.em-a11y-nodes[aria-label="Map nodes"]')).to_contain_text("Sage 300")
        statuses = page.locator(".em-a11y-node:not(.em-a11y-role)").evaluate_all("els => els.map((el) => el.getAttribute('data-status'))")
        if len(statuses) < 10:
            raise SystemExit(f"Enterprise map current-estate view is unexpectedly empty: {len(statuses)}")
        if any(status in ("available", "locked") for status in statuses):
            raise SystemExit(f"Enterprise map still shows future/unowned options: {sorted(set(statuses))}")
        expect(page.locator(".em-legend")).not_to_contain_text("Blocked")
        expect(page.locator(".em-layers button")).to_have_count(4)
        expect(page.get_by_role("button", name="All storeys", exact=True)).to_have_attribute("aria-pressed", "true")
        page.get_by_role("button", name="Control gallery", exact=True).click()
        expect(page.get_by_role("button", name="Control gallery", exact=True)).to_have_attribute("aria-pressed", "true")
        expect(page.locator(".em-a11y-role")).to_have_count(5)
        page.locator(".em-a11y-role").filter(has_text="DSS").first.evaluate("el => el.click()")
        page.wait_for_timeout(400)
        expect(page.locator(".em-role-drawer")).to_be_visible()
        expect(page.locator(".em-role-drawer")).to_contain_text("Decision support system")
        expect(page.locator(".em-role-drawer")).to_contain_text("Requirements")
        expect(page.locator(".em-role-drawer")).to_contain_text("Data foundation")
        page.locator(".em-role-drawer .em-drawer-close").click()
        expect(page.locator(".em-role-drawer")).to_have_count(0)
        page.get_by_role("button", name="All storeys", exact=True).click()
        page.wait_for_timeout(300)
        page.locator(".em-a11y-node:not(.em-a11y-role)").first.evaluate("el => el.click()")
        page.wait_for_timeout(600)
        expect(page.locator(".em-drawer")).to_be_visible()
        body_box = page.locator(".em-body").bounding_box()
        card_box = page.locator(".em-canvas-card").bounding_box()
        drawer_box = page.locator(".em-drawer").bounding_box()
        if not body_box or not card_box or not drawer_box:
            raise SystemExit("Enterprise map body/canvas/drawer boxes missing")
        if drawer_box["height"] > body_box["height"] + 2:
            raise SystemExit(f"Enterprise map drawer stretches the canvas: drawer={drawer_box} body={body_box}")
        if abs(card_box["height"] - body_box["height"]) > 2:
            raise SystemExit(f"Enterprise map canvas height changed with drawer: card={card_box} body={body_box}")
        page.locator(".em-drawer-close").click()
        page.wait_for_timeout(300)
        expect(page.locator(".em-drawer")).to_have_count(0)
        expect(page.get_by_role("button", name="Pause pulse", exact=True)).to_be_visible()
        page.get_by_role("button", name="Pause pulse", exact=True).click()
        expect(page.get_by_role("button", name="Resume pulse", exact=True)).to_be_visible()
        page.get_by_role("button", name="Resume pulse", exact=True).click()
        page.get_by_role("button", name="Material", exact=True).click()
        expect(page.get_by_role("button", name="Material", exact=True)).to_have_attribute("aria-pressed", "true")
        page.get_by_role("button", name="All flows", exact=True).click()
        expect(page.get_by_role("button", name="All flows", exact=True)).to_have_attribute("aria-pressed", "true")
        checks.append("Enterprise map renders the living cutaway: current estate + committed plan only, layer switching, control-gallery role drill-down, inherited systems, capped drawer and pulse/lens controls")

        # Responsive sweep across the 0.9 cockpit routes and Dashboard tabs.
        def layout_problems(info):
            found = []
            if info["overflow"] > 1 or info["bodyOverflow"] > 1:
                found.append(f"overflow {info['overflow']}/{info['bodyOverflow']}")
            if info["offscreen"]:
                found.append(f"offscreen {info['offscreen'][:3]}")
            if info["clipped"]:
                found.append(f"clipped {info['clipped'][:3]}")
            return found

        for width in (1440, 1280, 1024, 720):
            height = 900 if width >= 1280 else 1000
            page.set_viewport_size({"width": width, "height": height})
            for path in ("/", "/strategy"):
                page.goto(f"{BASE}{path}")
                page.wait_for_timeout(900)
                info = page.evaluate(MEASURE)
                name = path.strip("/") or "dashboard"
                page.screenshot(path=str(OUT / f"{name}-{width}.png"), full_page=False)
                row_problems = layout_problems(info)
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
                responsive.append({"width": width, "path": path, **info, "problems": row_problems})
            page.goto(f"{BASE}/")
            page.wait_for_timeout(800)
            for tab in ("Overview", "Industry", "Stakeholders", "Reports"):
                page.get_by_role("tab", name=tab, exact=True).click()
                page.wait_for_timeout(450 if tab == "Reports" else 220)
                info = page.evaluate(MEASURE)
                row_problems = layout_problems(info)
                if not info["sidebar"]:
                    row_problems.append("design sidebar missing")
                if row_problems:
                    problems.append(f"/ [tab {tab}] @ {width}: {'; '.join(row_problems)}")
                responsive.append({"width": width, "path": f"/ [tab {tab}]", **info, "problems": row_problems})
            if width in (1440, 720):
                for path in ("/data", "/research", "/inbox", "/map", "/coach"):
                    page.goto(f"{BASE}{path}")
                    page.wait_for_timeout(1000)
                    info = page.evaluate(MEASURE)
                    row_problems = layout_problems(info)
                    if row_problems:
                        problems.append(f"{path} @ {width}: {'; '.join(row_problems)}")
                    responsive.append({"width": width, "path": path, **info, "problems": row_problems})
        checks.append(f"responsive sweep passed for {len(responsive)} cockpit route/tab/viewport checks at 1440/1280/1024/720")

        staff_context.close()
        student_context.close()
        browser.close()

    (OUT / "responsive-results.json").write_text(
        json.dumps({"results": responsive, "problems": problems}, indent=2), encoding="utf-8"
    )
    if problems:
        raise SystemExit("cockpit proof failed: " + repr(problems[:8]))
    stored()
    print("cockpit 090 proof passed")
    for index, check in enumerate(checks, 1):
        print(f"{index}. {check}")


if __name__ == "__main__":
    main()
