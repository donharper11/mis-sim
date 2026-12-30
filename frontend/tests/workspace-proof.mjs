// Run in frontend after building, with a disposable v9 {view,history} and a Round 0 snapshot.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { chromium } from "playwright";

const read = async path => JSON.parse(await readFile(path, "utf8"));
const fixture = await read(process.argv[2]);
const opening = await read(process.argv[3]);
const dist = process.argv[4] || "dist";
const demos = await read("../backend/packs/quellis_transformation_090/learning/vendor-demos.json");
const browser = await chromium.launch();
try {
  for (const width of [1280, 390]) {
    const page = await browser.newPage({viewport:{width,height:850}});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.setDefaultTimeout(5000);
    const view = structuredClone(fixture.view);
    if (!opening.history_quarters) view.competition.payables.periods = [];
    view.locked = false;
    view.revision = 0;
    const requests = [];
    await page.route("**/*", route => {
      const req = route.request();
      const path = new URL(req.url()).pathname;
      if (path.startsWith("/api/")) {
        if (req.method() === "PATCH") {
          const body = req.postDataJSON();
          requests.push(body);
          view.decisions = body.commands;
          view.revision++;
        }
        const json = path.endsWith("/company-history") ? opening
          : path.endsWith("/auth/me") ? {instance_id:1,role:"student",name:"Sample"}
          : path.endsWith("/transformation") ? view
          : path.endsWith("/demos") ? demos
          : path.endsWith("/dashboard") ? {selected_team_id:1,teams:[{id:1,name:"Demo"}]}
          : {instance_id:1,status:"active",current_round:1,total_rounds:10};
        return route.fulfill({json});
      }
      if (path === "/applications" || path.startsWith("/assets/")) {
        return route.fulfill({path:dist + (path === "/applications" ? "/index.html" : path)});
      }
      return route.abort();
    });
    await page.goto("http://localhost/applications");
    const link = name => page.getByRole("link",{name,exact:true}).first();
    await link("Workspace").waitFor();
    assert.equal(await page.getByText("Orders and invoices",{exact:true}).count(),0);
    await link("Workspace").click();
    await page.getByRole("table",{name:opening.history_quarters ? /Transaction history/ : /Inherited systems/}).waitFor();
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth <= window.innerWidth));
    await page.getByRole("combobox",{name:"Table",exact:true}).selectOption("vendors");
    await page.getByRole("table",{name:/Supplier register/}).waitFor();
    if (opening.history_quarters) {
      const select = page.getByRole("combobox",{name:"Closed round"});
      assert.deepEqual(await select.locator("option").allTextContents(), ["2025 Q1","2025 Q2","2025 Q3","2025 Q4"]);
      await select.selectOption("0");
      await page.getByText("Supplier invoices · 2025 Q1",{exact:true}).waitFor();
      await page.getByRole("combobox",{name:"Table",exact:true}).selectOption("income_statement");
      await page.getByRole("table",{name:/Income statement/}).waitFor();
      if (opening.tables.some(t=>t.key==="payroll")) {
        const choose = page.getByRole("combobox",{name:"Table",exact:true});
        await choose.selectOption("employees");
        await page.getByRole("table",{name:/Employee register/}).getByRole("button",{name:/^E-/}).first().click();
        await page.getByRole("table",{name:/Payroll and deductions/}).waitFor();
        for (const key of ["staff_events","staffing","taxes","overhead","facilities"]) {
          await choose.selectOption(key);
          await page.getByRole("table",{name:new RegExp(opening.tables.find(t=>t.key===key).label)}).waitFor();
        }
      }
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth <= window.innerWidth));
    }
    assert.equal(requests.length,0);
    await link("Operations").click();
    await page.getByText(/Finance guide access/).first().click();
    assert.equal(await page.getByText(/Records and downloads/).count(),0);
    await page.getByLabel("Finance guide access").selectOption("limited");
    await page.getByRole("button",{name:"Save guide access"}).click();
    await page.getByText("Guide access saved.").waitFor();
    assert.equal(requests[0].expected_revision,0);
    assert.equal(requests[0].commands.find(c=>c.op==="model_guide_access").choice,"limited");
    await page.getByText("View Workspace →",{exact:true}).click();
    await page.getByRole("table",{name:opening.history_quarters ? /Transaction history/ : /Inherited systems/}).waitFor();
    assert.deepEqual(errors,[]);
    console.log(width,"px · Workspace, handover, Operations and save verified");
    await page.close();
  }
} finally {
  await browser.close();
}
