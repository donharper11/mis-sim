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
        expect(page.get_by_text("Competition cockpit", exact=True)).to_be_visible()

        brief = page.locator("section[aria-label='Situation brief']")
        expect(brief).to_be_visible()
        expect(brief.get_by_text("Round 1 situation brief", exact=True)).to_be_visible()
        expect(brief.get_by_role("heading", name="Your starting position", exact=True)).to_be_visible()
        expect(brief.get_by_text("Opening baseline", exact=True)).to_be_visible()
        expect(brief.get_by_text("Teams with identical starting profiles begin level.", exact=False)).to_be_visible()
        expect(brief.get_by_text("Transformation budget each round", exact=False)).to_be_visible()
        brief.get_by_role("button", name="Dismiss brief", exact=True).click()
        expect(brief).to_be_hidden()
        expect(page.get_by_role("heading", name="Round 1 is open", exact=True)).to_be_visible()
        check_populated = page.get_by_role("heading", name="Round 1 is open", exact=True)
        expect(check_populated).to_be_visible()
        checks.append("first login showed the Situation Brief with opening baseline and budget, dismissible to the open-round card")

        board = page.locator("section[aria-label='Industry board']")
        expect(board).to_be_visible()
        expect(board.get_by_role("heading", name="Where every firm stands", exact=True)).to_be_visible()
        expect(board.get_by_text("Meridian Energy Group", exact=True)).to_be_visible()
        expect(board.get_by_text("Atlas Power Cells", exact=True)).to_be_visible()
        expect(board.get_by_text("Ampfield Energy", exact=True)).to_be_visible()
        expect(board.get_by_text("Northstar Cell Works", exact=True)).to_be_visible()
        expect(board.get_by_text("Volume cost leader", exact=True)).to_be_visible()
        expect(board.get_by_text("Innovation and exclusive-product specialist", exact=True)).to_be_visible()
        if board.get_by_text("Incumbent", exact=True).count() < 2:
            raise SystemExit("industry board did not show two incumbent rows")
        if board.locator("tbody tr").count() < 4:
            raise SystemExit("industry board did not include both student teams plus incumbents")
        expect(board.get_by_text("Same balanced scorecard for every firm", exact=False)).to_be_visible()
        expect(board.get_by_text("identical starting profiles begin level", exact=False)).to_be_visible()
        expect(board.get_by_text("Round 1 has not closed yet", exact=False)).to_be_visible()
        checks.append("industry board showed Ampfield Energy and Northstar Cell Works opening portfolios plus two differentiated incumbents")

        strip = page.locator("section[aria-label='Stakeholders']")
        expect(strip).to_be_visible()
        for group in ("Customers", "Suppliers", "Employees", "Internal units", "Owners and board", "Regulators and community"):
            expect(strip.get_by_role("heading", name=group, exact=True)).to_be_visible()
        owners = strip.locator("article.cc-stakeholder-card").filter(has_text="Owners and board")
        expect(owners.get_by_text("Statements start after round 1", exact=False)).to_be_visible()
        expect(owners.get_by_text("Budget available this round", exact=False)).to_be_visible()
        expect(owners.get_by_text("$1.50M", exact=False).first).to_be_visible()
        customers = strip.locator("article.cc-stakeholder-card").filter(has_text="Customers")
        chips = [text.strip() for text in customers.locator(".cc-mini-list .cc-chip").all_inner_texts()]
        if len(chips) != 4 or len(set(chips)) < 2:
            raise SystemExit(f"stakeholder segment chips were missing or flat: {chips}")
        checks.append(f"stakeholder strip showed six groups, open budget $1.50M and distinct segment start shares {chips}")

        pre_close_drawers = [
            ("Explain score", "Why the firm score moved"),
            ("Share bridge", "Why market share moved"),
            ("Profit bridge", "Why profit moved"),
            ("Statements", "Financial statements"),
            ("Internal adoption", "Internal adoption"),
            ("Suppliers", "Supplier allocation"),
        ]
        for button, title in pre_close_drawers:
            page.get_by_role("button", name=button, exact=True).click()
            drawer = page.get_by_role("dialog", name=title, exact=True)
            expect(drawer).to_be_visible()
            expect(drawer.get_by_text("No round has closed yet", exact=False).first).to_be_visible()
            drawer.get_by_role("button", name="Close", exact=True).click()
            expect(drawer).to_be_hidden()
        checks.append("all six explanation drawers opened and showed the pre-close empty state, then closed")

        # Strategy fit editing: choose an objective, save, and change strategy while free.
        page.get_by_role("link", name="Strategy", exact=True).first.click()
        page.wait_for_function("() => location.pathname === '/strategy'")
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

        # Student sees round-1 results and populated explanation surfaces.
        page.goto(f"{BASE}/")
        expect(page.get_by_text("Round 1 results", exact=True)).to_be_visible()
        expect(page.get_by_role("heading", name=re.compile("firm index")).first).to_be_visible()
        if page.locator(".cc-kpi").count() < 10:
            raise SystemExit("score summary did not render the KPI grid")
        page.get_by_role("button", name="Why did my score move?", exact=True).click()
        score_drawer = page.get_by_role("dialog", name="Why the firm score moved", exact=True)
        expect(score_drawer).to_be_visible()
        expect(score_drawer.get_by_role("heading", name="Measure drivers", exact=True)).to_be_visible()
        expect(score_drawer.get_by_role("heading", name="Standing", exact=True)).to_be_visible()
        if score_drawer.locator("tbody tr").count() < 3:
            raise SystemExit("score explanation did not list measure drivers")
        score_drawer.get_by_role("button", name="Close", exact=True).click()
        expect(score_drawer).to_be_hidden()

        for button, title, marker in (
            ("Share bridge", "Why market share moved", "Why share changed"),
            ("Profit bridge", "Why profit moved", "Profit bridge"),
            ("Statements", "Financial statements", "Round 1 financial statements"),
            ("Internal adoption", "Internal adoption", "Using new way"),
            ("Suppliers", "Supplier allocation", "Allocation share"),
        ):
            page.get_by_role("button", name=button, exact=True).click()
            drawer = page.get_by_role("dialog", name=title, exact=True)
            expect(drawer).to_be_visible()
            expect(drawer.get_by_text(marker, exact=False).first).to_be_visible()
            if button == "Statements":
                expect(drawer.get_by_text("Balance sheet balances", exact=True)).to_be_visible()
                expect(drawer.get_by_text("Cash flow reconciles", exact=True)).to_be_visible()
            if button == "Suppliers":
                expect(drawer.get_by_text("Northfield Cathode", exact=True)).to_be_visible()
            drawer.get_by_role("button", name="Close", exact=True).click()
            expect(drawer).to_be_hidden()
        owners = page.locator("article.cc-stakeholder-card").filter(has_text="Owners and board")
        expect(owners.get_by_text("Round 1 budget left", exact=False)).to_be_visible()
        expect(owners.get_by_text("Budget available this round", exact=False)).to_be_visible()
        checks.append("round-1 results showed KPI grid, statement balance/reconciliation and populated score/share/profit/units/suppliers drawers")

        page.get_by_role("link", name="Debrief", exact=True).first.click()
        page.wait_for_function("() => location.pathname === '/debrief'")
        expect(page.get_by_role("heading", name=re.compile(r"Round 1 · firm score")).first).to_be_visible()
        expect(page.locator("nav[aria-label='Simulation screens']").get_by_text("Decisions", exact=True)).to_be_visible()
        for tab in ("Why the score moved", "Why share moved", "Profit bridge", "Statements", "Decisions and diagnostics"):
            expect(page.get_by_role("button", name=tab, exact=True)).to_be_visible()
        page.get_by_role("button", name="Statements", exact=True).click()
        expect(page.get_by_text("Round 1 financial statements", exact=False).first).to_be_visible()
        page.get_by_role("button", name="Decisions and diagnostics", exact=True).click()
        expect(page.get_by_role("heading", name="What was saved this round", exact=True)).to_be_visible()
        expect(page.get_by_role("heading", name="What it meant", exact=True)).to_be_visible()
        checks.append("competitive Debrief showed score/share/profit/statements/trace tabs with the Decisions sidebar")

        # Responsive sweep across the 0.9 cockpit routes.
        for width in (1440, 1280, 1024, 720):
            height = 900 if width >= 1280 else 1000
            page.set_viewport_size({"width": width, "height": height})
            for path in ("/", "/strategy", "/debrief"):
                page.goto(f"{BASE}{path}")
                page.wait_for_timeout(950)
                info = page.evaluate(MEASURE)
                name = path.strip("/") or "dashboard"
                page.screenshot(path=str(OUT / f"{name}-{width}.png"), full_page=False)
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
                responsive.append({"width": width, "path": path, **info, "problems": row_problems})
        checks.append(f"responsive sweep passed for {len(responsive)} cockpit route/viewport checks at 1440/1280/1024/720")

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
