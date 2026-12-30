// Run in frontend after building, with a disposable v9 {view,history} and a Round 0 snapshot.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { chromium } from "playwright";

const read = async (path) => JSON.parse(await readFile(path, "utf8"));
const fixture = await read(process.argv[2]);
const opening = process.argv[3] === "embedded" ? fixture.opening : await read(process.argv[3]);
const dist = process.argv[4] || "dist";
const demos = await read("../backend/packs/quellis_transformation_090/learning/vendor-demos.json");
const browser = await chromium.launch();
try {
  for (const width of [1280, 390]) {
    const page = await browser.newPage({ viewport: { width, height: 850 } });
    const errors = [];
    page.on("pageerror", (e) => {
      console.error(e);
      errors.push(e.message);
    });
    page.on("console", (msg) => {
      if (msg.type() === "error") console.error(msg.text().slice(0, 300));
    });
    page.setDefaultTimeout(5000);
    let view = structuredClone(fixture.view);
    let history = opening;
    let archived;
    if (!opening.history_quarters) view.competition.payables.periods = [];
    view.locked = false;
    view.revision = 0;
    const requests = [];
    await page.route("**/*", (route) => {
      const req = route.request();
      const path = new URL(req.url()).pathname;
      if (path.startsWith("/api/")) {
        if (req.method() === "PATCH") {
          const body = req.postDataJSON();
          requests.push(body);
          view.decisions = body.commands;
          view.revision++;
        }
        const scope = new URL(req.url()).searchParams.get("scope");
        if (scope && path.endsWith("/company-history")) {
          assert.ok(fixture.scopes?.[scope], scope);
          return route.fulfill({ json: fixture.scopes[scope] });
        }
        const json = path.endsWith("/company-history")
          ? new URL(req.url()).searchParams.get("through_round") === "3" && archived
            ? archived
            : history
          : path.endsWith("/auth/me")
            ? { instance_id: 1, role: "student", name: "Sample" }
            : path.endsWith("/transformation")
              ? view
              : path.endsWith("/demos")
                ? demos
                : path.endsWith("/dashboard")
                  ? { selected_team_id: 1, teams: [{ id: 1, name: "Demo" }] }
                  : { instance_id: 1, status: "active", current_round: view.round || 1, total_rounds: 10 };
        return route.fulfill({ json });
      }
      if (path === "/applications" || path === "/workspace" || path.startsWith("/assets/")) {
        return route.fulfill({ path: dist + (!path.startsWith("/assets/") ? "/index.html" : path) });
      }
      return route.abort();
    });
    await page.goto("http://localhost/applications");
    const link = (name) => page.getByRole("link", { name, exact: true }).first();
    await link("Workspace").waitFor();
    assert.equal(await page.getByText("Orders and invoices", { exact: true }).count(), 0);
    await link("Workspace").click();
    const shot = async (id) => {
      if (process.env.WORKSPACE_SHOTS)
        await page.screenshot({ path: process.env.WORKSPACE_SHOTS + "/" + id + width + ".jpg", quality: 85 });
    };
    const button = (name) => page.getByRole("button", { name, exact: true }).first();
    await page.getByRole("main", { name: "Workspace" }).waitFor();
    await page.waitForTimeout(400);
    if (view.competition.payables.implementations && [5, 6].includes(opening.through_round)) {
      await link("Operations").click();
      const results = page.locator(".im-results");
      await results.locator("summary").click();
      await results.getByLabel("Compare with").selectOption("1");
      await results.getByRole("columnheader", { name: "R1", exact: true }).waitFor();
      const outcome = view.competition.payables.implementations.outcomes.at(-1);
      assert.equal(
        await results
          .getByRole("row", { name: /Overall/ })
          .locator("td")
          .last()
          .innerText(),
        (100 * outcome.score).toFixed(2),
      );
      assert.ok(await results.evaluate((el) => el.scrollWidth <= el.clientWidth + 1));
      await results.evaluate((el) => el.scrollIntoView({ block: "start" }));
      await shot("implementation-results");
      await results.locator("summary").click();
      const book = page.locator(".im-book").filter({ hasText: "Customer orders" }).first();
      await book.locator("summary").click();
      if (opening.through_round === 5) {
        await book.getByLabel("Destination").selectOption("salesforce");
        const mapping = { order_id: "order_id", customer: "customer", open_milli: "open_milli" };
        for (const [i, v] of Object.keys(mapping).entries())
          await book.locator(".im-field select").nth(i).selectOption(v);
        await shot("mapping");
        await book.getByRole("button", { name: /Run parallel test/ }).click();
        await page.locator(".im-section [role=status]").filter({ hasText: /saved/ }).waitFor();
        assert.deepEqual(requests.at(-1).commands.find((c) => c.module === "orders").mapping, mapping);
      } else {
        await book.getByText(/Reconciled/).waitFor();
        await shot("comparison");
        await book.getByRole("button", { name: /Deploy/ }).click();
        await page.locator(".im-section [role=status]").filter({ hasText: /saved/ }).waitFor();
        assert.equal(requests.at(-1).commands.find((c) => c.module === "orders").choice, "deploy");
      }
      assert.deepEqual(errors, []);
      console.log(width, "Operations round", view.round, "passed");
      await page.close();
      continue;
    }
    if (view.competition.payables.portfolio?.length) {
      const active = page.locator(".wd-window.active");
      const closeActive = () => active.getByLabel("Close", { exact: true }).click();
      const apps = view.competition.payables.portfolio.filter((m) => m.kind !== "register");
      if (view.competition.payables.implementations) {
        await button("Registers").click();
        await active.getByText("Company registers").waitFor();
        await shot("registers");
        await active
          .getByRole("button", { name: /Standby · Excel/ })
          .first()
          .click();
        await active.getByText(/Standby copy/).waitFor();
        await active.getByRole("button", { name: "Employees", exact: true }).click();
        await active.getByText("Worker ID", { exact: true }).waitFor();
        await closeActive();
      }
      await shot("portfolio");
      for (const product of apps) {
        console.log(width, product.key);
        await button("Launcher").click();
        await page.getByLabel("Find apps or tables").fill(product.name);
        await page.locator(".wd-menu").getByRole("button", { name: product.name, exact: true }).click();
        await active.getByRole("heading", { name: product.area, exact: true }).waitFor();
        await active.locator(".wd-metrics button").first().waitFor();
        assert.ok(
          await active.locator(".wd-scroll").evaluate((e) => e.scrollWidth <= e.clientWidth + 1),
          product.key,
        );
        if (["salesforce", "mysql"].includes(product.key)) {
          await shot(product.key);
          await active
            .locator(product.key === "mysql" ? ".wd-linkrow" : ".wd-accounts button")
            .first()
            .click();
          const input = active.getByPlaceholder("Document ID or keyword");
          await input.waitFor();
          assert.ok((await input.inputValue()).startsWith(product.key === "mysql" ? "SO-" : "C-"));
          if (view.competition.payables.implementations)
            await active.getByRole("button", { name: "Overview" }).click();
          else await closeActive();
        }
        await active.locator(".wd-metrics button").first().click();
        await active
          .getByRole("table")
          .or(active.getByText("No matching records.", { exact: true }))
          .first()
          .waitFor();
        if (!view.competition.payables.implementations && product.key === "ai_invoice") await closeActive();
        await closeActive();
      }
      assert.deepEqual(errors, []);
      console.log(width, apps.length, "Workspace product views passed");
      await page.close();
      continue;
    }
    await shot("home");
    await button("Launcher").click();
    await page.getByLabel("Find apps or tables").fill("Excel");
    await page.getByLabel("Find apps or tables").press("Enter");
    if (opening.history_quarters) {
      await page.locator(".wd-window.active th button").first().click();
      await page.locator("th[aria-sort=ascending]").waitFor();
    }
    if (width > 760) {
      await button("Maximize").click();
      await button("Restore").click();
    }
    await button("Close").click();
    if (opening.history_quarters) {
      await button("Sage 300").click();
      await page.getByRole("heading", { name: "Accounts receivable" }).waitFor();
      await shot("finance");
      await page.getByLabel("Invoice status").selectOption("Overdue");
      await page.locator(".wd-line[aria-pressed]").first().click();
      await button("Open Shared files").click();
      await page.getByRole("table", { name: /Customer orders and shipments/ }).waitFor();
      await shot("dispatch");
      assert.ok((await page.getByRole("searchbox").last().inputValue()).startsWith("SO-"));
      await page.locator(".wd-window.active").getByLabel("Close", { exact: true }).click();
      await page.locator(".wd-window.active").getByLabel("Minimize").click();
    }
    await button("Shared files").click();
    await page
      .getByRole("table", { name: opening.history_quarters ? /Transaction history/ : /Inherited systems/ })
      .waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    await page.getByRole("combobox", { name: "Table", exact: true }).selectOption("vendors");
    await page.getByRole("table", { name: /Supplier register/ }).waitFor();
    if (opening.history_quarters) {
      await page.locator(".wd-window.active").getByLabel("Minimize").click();
      await button("Reports").click();
      const select = page.getByRole("combobox", { name: "Closed round" });
      assert.deepEqual(await select.locator("option").allTextContents(), [
        "2025 Q1",
        "2025 Q2",
        "2025 Q3",
        "2025 Q4",
      ]);
      await select.selectOption("0");
      await page.getByText("Supplier invoices · 2025 Q1", { exact: true }).waitFor();
      await page.locator(".wd-window.active").getByLabel("Close", { exact: true }).click();
      await button("Shared files").click();
      await page.getByRole("combobox", { name: "Table", exact: true }).selectOption("income_statement");
      await page.getByRole("table", { name: /Income statement/ }).waitFor();
      if (opening.tables.some((t) => t.key === "payroll")) {
        const choose = page.getByRole("combobox", { name: "Table", exact: true });
        await choose.selectOption("employees");
        await page
          .getByRole("table", { name: /Employee register/ })
          .getByRole("button", { name: /^E-/ })
          .first()
          .click();
        await page.getByRole("table", { name: /Payroll and deductions/ }).waitFor();
        for (const key of ["staff_events", "staffing", "taxes", "overhead", "facilities"]) {
          await choose.selectOption(key);
          await page
            .getByRole("table", { name: new RegExp(opening.tables.find((t) => t.key === key).label) })
            .waitFor();
        }
      }
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    }
    assert.equal(requests.length, 0);
    await page.locator(".wd-window.active").getByLabel("Close", { exact: true }).click();
    await link("Operations").click();
    await page
      .getByText(/Finance guide access/)
      .first()
      .click();
    assert.equal(await page.getByText(/Records and downloads/).count(), 0);
    await page.getByLabel("Finance guide access").selectOption("limited");
    await page.getByRole("button", { name: "Save guide access" }).click();
    await page.getByText("Guide access saved.").waitFor();
    assert.equal(requests[0].expected_revision, 0);
    assert.equal(requests[0].commands.find((c) => c.op === "model_guide_access").choice, "limited");
    await page.getByText("View Workspace →", { exact: true }).click();
    await button("Shared files").click();
    await page
      .getByRole("table", { name: opening.history_quarters ? /Transaction history/ : /Inherited systems/ })
      .waitFor();
    if (process.argv[5]) {
      const loadERP = async (number) => {
        const sample = await read(process.argv[5] + number + ".json");
        view = sample.view;
        history = sample.opening;
        await page.reload();
        if (new URL(page.url()).pathname !== "/workspace") await link("Workspace").click();
        await page.getByRole("main", { name: "Workspace" }).waitFor();
      };
      await loadERP(3);
      archived = history;
      await button("Kingdee ERP").click();
      await page.getByRole("heading", { name: "Supplier register" }).waitFor();
      await page.getByText(/Parallel comparison/).waitFor();
      await loadERP(6);
      await button("Sage archive").click();
      await page.getByText("Archived at Round 3").waitFor();
      await page.locator(".wd-window.active").getByLabel("Close", { exact: true }).click();
      await button("Kingdee ERP").click();
      await page.locator(".wd-line[aria-pressed]").first().click();
      await page.getByRole("heading", { name: "Order to cash" }).waitFor();
      await shot("erp");
      await page.locator(".wd-flow button").nth(1).click();
      await page.getByRole("table", { name: /Customer orders and shipments/ }).waitFor();
      await page.locator(".wd-window.active").getByLabel("Close", { exact: true }).click();
      await page.getByText("Transfer history", { exact: false }).click();
      await page.getByRole("heading", { name: /Round 4 · Switch/ }).waitFor();
      await shot("transfer");
    }
    assert.deepEqual(errors, []);
    console.log(width, "px · Workspace, handover, Operations and save verified");
    await page.close();
  }
} finally {
  await browser.close();
}
