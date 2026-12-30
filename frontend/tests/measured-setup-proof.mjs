// Offline instructor form and optional company proof. Pass {view,history} from
// a disposable v8 or v9 section's transformation and company-history endpoints.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { build } from "esbuild";
import { chromium } from "playwright";

const fixture = process.argv[2] && JSON.parse(await readFile(process.argv[2], "utf8"));
const bundle = await build({
  stdin: {
    contents: `
      import { createRoot } from "react-dom/client";
      import { MemoryRouter } from "react-router-dom";
      import InstructorSetup from "./src/pages/InstructorSetup.jsx";
      import InvoiceOperations from "./src/design/InvoiceOperations.jsx";
      import { mapLive } from "./src/design/marketLive.js";
      const root = createRoot(document.querySelector("main"));
      window.setup = measured => {
        window.available = measured;
        window.sent = null;
        root.render(<MemoryRouter><InstructorSetup key={String(measured)}/></MemoryRouter>);
      };
      window.company = ({view,history,workspace}) => root.render(<InvoiceOperations key={String(workspace)} workspace={workspace}
        live={mapLive(view)} instanceId={1} apiClient={{ get: async () => ({ data:history }) }}
        close={() => {}} save={(value, key) => { window.saved = {value, key}; }} />);
    `, loader:"jsx", resolveDir:process.cwd(),
  },
  plugins: [{ name:"mock-setup", setup(builder) {
    builder.onResolve({filter:/\/(AppShell|RosterImport)\.jsx$/}, () => ({path:"shell",namespace:"mock"}));
    builder.onResolve({filter:/\/api\/client\.js$/}, () => ({path:"api",namespace:"mock"}));
    builder.onLoad({filter:/.*/, namespace:"mock"}, ({path}) => ({
      contents: path === "shell" ? "export default ({children}) => children ?? null;" : `
        const response = data => async () => ({data});
        export const getCurrentUser=response({}), clearAccessToken=()=>{},
          listInstructorCourses=response([{id:1}]), listCasepacks=response([]),
          getInstanceTeams=response([]), getSectionRoster=response([]),
          getCourseSetup=response({sections:[{id:1,instance:{instance_id:1,status:"setup"}}]});
        export const apiClient = {
          get:async () => ({data:{instance_id:1,ready:true,teams:[{team_id:1,name:"Firm"}],strategies:[{key:"cost",label:"Cost"}],
            blocked_reasons:[],invoice_pilot_available:true,people_pilot_available:true,
            measured_pilot_available:window.available>=8,control_pilot_available:window.available===9}}),
          post: async (_, body) => { window.sent = body; }
        };`
    }));
  }}],
  jsx:"automatic", bundle:true, minify:true, outdir:"mock", write:false,
});
const browser = await chromium.launch();
try {
  for (const width of [360,1280]) {
    const page = await browser.newPage({viewport:{width,height:800}, offline:true});
    const errors = [];
    page.on("pageerror",e=>errors.push(e.message));
    page.setDefaultTimeout(4000);
    await page.setContent('<main></main>');
    for (const f of bundle.outputFiles) {
      if (f.path.endsWith(".css")) await page.addStyleTag({content:f.text});
      else await page.addScriptTag({content:f.text});
    }
    for (const [version, limited] of [[7,false],[8,false],[9,false],[9,true]]) {
      await page.evaluate(v=>window.setup(v),version);
      const catalogue = page.getByLabel("Technology catalogue");
      await catalogue.waitFor();
      const measured = catalogue.locator('option[value="measured"]');
      const control = catalogue.locator('option[value="control"]');
      if (version === 9) await control.waitFor({state:"attached"});
      if (version === 8) await measured.waitFor({state:"attached"});
      assert.equal(await control.count(),Number(version === 9));
      assert.equal(await measured.count(), Number(version >= 8));
      await catalogue.selectOption(limited ? "limited" : version === 9 ? "control" : version === 8 ? "measured" : "people");
      assert.equal(await page.getByText(/Use solo sessions for practice/).count(),Number(version === 8));
      assert.equal(await page.getByText(/Recommended for groups/).count(), Number(version === 9));
      await page.getByLabel("Starting strategy for Firm").selectOption("cost");
      await page.getByRole("button",{name:"Start simulation"}).click();
      const confirm = page.getByRole("dialog");
      if (version === 9) assert.match(await confirm.innerText(),limited ? /Limited IT support/ : /Invoice controls · 8 systems · v9/);
      if (version === 8) assert.match(await confirm.innerText(),/Measured performance · 8 systems · v8/);
      await confirm.getByRole("button",{name:"Confirm start"}).click();
      const sent = await page.evaluate(()=>window.sent);
      assert.equal(!!sent.limited_support,limited);
      const flags = Object.keys(sent).filter(k=>k.endsWith("_pilot") && sent[k]);
      const expected = ["invoice","workforce","stock","sales","people"];
      if (version >= 8) expected.push("measured");
      if (version === 9) expected.push("control");
      assert.deepEqual(flags,expected.map(k=>k+"_pilot"));
    }
    if (fixture) {
      assert.match(fixture.view.competition.score_evidence.profile,/^invoice_operations_v[89]$/);
      const v9 = fixture.view.competition.score_evidence.profile === "invoice_operations_v9";
      // Stress the last snapshot and copies stored in thousandths.
      const scenario = structuredClone(fixture);
      scenario.view.total_rounds = scenario.history.through_round;
      const book = scenario.view.competition.payables;
      const last = book.periods.at(-1);
      const ref = book.register.items[0].ref;
      const id = "INV_" + ref.replaceAll("-", "_");
      last.delivery.pending = [{ ref, quantity: 4853, period: 1, reason: "failed" }];
      last.delivery.recovered = [{ ref: "1-01-002", quantity: 2719, period: 1, via: "file" }];
      if (v9) Object.assign(last.controls, { pending_incorrect: 1, incorrect: 1, approvals: 1, reversed: 0 });
      if (v9) {
        book.support_base = 60;
        last.it_support = { available:60, required:120, coverage:0.5 };
        last.migration = { action:"parallel", source:"erp", target:"kingdee", compared:1,
          comparison_cents:500, fee:0, minutes:120, probe:{ period:last.period, host:"kingdee", route:"integration", issue:"failed" } };
      }
      await page.evaluate(data=>window.company(data),scenario);
      await page.locator("summary",{hasText:"Finance guide access"}).click();
      await page.getByLabel("Finance guide access").selectOption("limited");
      await page.getByRole("button",{name:"Save guide access"}).click();
      assert.deepEqual(await page.evaluate(()=>window.saved),{key:"guide_access",value:"limited"});
      await page.locator("summary",{hasText:"AI policy"}).click();
      assert.match(await page.getByLabel("AI approval policy").innerText(),v9 ? /80 or above/ : /85 or above/);
      await page.locator("summary",{hasText:"Standard collections"}).click();
      await page.getByText(/Standard collections have no fee/).waitFor();
      await page.locator("summary",{hasText:"Invoice transfer"}).click();
      await page.locator("summary",{hasText:"Open register"}).click();
      await page.getByLabel("Search open invoices",{exact:true}).fill(id);
      assert.equal(await page.locator(".ap-doc > summary:visible",{hasText:"INV-" + ref}).count(),1);
      assert.equal(await page.getByText(/Company data · Records/).count(),0);
      await page.evaluate(data=>window.company({...data,workspace:true}),scenario);
      assert.equal(await page.getByLabel("AI approval policy").count(),0);
      if (v9) {
        await page.locator("summary",{hasText:"Finance workload"}).click();
        await page.getByText(/50.0% covered/).waitFor();
        await page.getByText(/Switching risks missing receipts/).waitFor();
      }
      await page.locator("summary",{hasText:"Company data"}).click();
      await page.locator("summary",{hasText:"Investigate productivity"}).waitFor();
      await page.locator("summary",{hasText:"Investigate productivity"}).click();
      assert.equal(await page.getByText(/The simulation is complete/).count(),1);
      assert.equal(await page.getByLabel(/prediction ·/).count(),0);
      await page.locator("summary",{hasText:"Receipt history"}).click();
      await page.getByText(/4.853 units received/).waitFor();
      await page.getByText(/2.719 units received/).waitFor();
      await page.locator("summary",{hasText:"Finance productivity"}).click();
      for (const label of ["Search Finance tasks","Search invoices"]) {
        await page.getByLabel(label,{exact:true}).fill(id);
      }
      assert.equal(await page.locator(".ap-doc > summary:visible",{hasText:"INV-" + ref}).count(),2);
      if (v9) await page.getByText(/1 of those still await verification/).waitFor();
      assert.equal(await page.getByText("K15 · Invoice processing and controls").count(), Number(v9));
      await page.getByRole("combobox", {name:"Table",exact:true}).selectOption("round_results");
      assert.equal(await page.getByRole("columnheader",{name:"Raw first-pass rate"}).count(), Number(v9));
      if (v9) {
        await page.getByRole("combobox", {name:"Table",exact:true}).selectOption("ap_controls");
        const table = page.getByRole("table").filter({hasText:"K15 combined score"});
        await table.waitFor();
        assert.doesNotMatch(await table.innerText(), /NaN|undefined|Infinity/);
        const head = await table.locator("th").allInnerTexts();
        const raw = await table.locator("tbody tr").first().locator("td").nth(head.indexOf("Raw first-pass rate")).innerText();
        assert.match(raw, /%$/);
      }
      assert.ok(await page.locator(".company-panel").evaluate(el=>el.scrollWidth<=el.clientWidth));
    }
    assert.deepEqual(errors,[]);
    await page.close();
    console.log(width,"px setup verified",fixture ? "with guide controls and company data" : "");
  }
} finally { await browser.close(); }
