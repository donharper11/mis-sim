// Offline instructor form and optional company proof. Pass {view,history} from
// a disposable v8 section's transformation and company-history endpoints.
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
      window.company = ({view,history}) => root.render(<InvoiceOperations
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
            measured_pilot_available:window.available}}),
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
    for (const enabled of [false,true]) {
      await page.evaluate(v=>window.setup(v),enabled);
      const catalogue = page.getByLabel("Technology catalogue");
      await catalogue.waitFor();
      const measured = catalogue.locator('option[value="measured"]');
      if (enabled) await measured.waitFor({state:"attached"});
      assert.equal(await measured.count(), Number(enabled));
      await catalogue.selectOption(enabled ? "measured" : "people");
      assert.equal(await page.getByText(/Use solo sessions for practice/).count(),Number(enabled));
      await page.getByLabel("Starting strategy for Firm").selectOption("cost");
      await page.getByRole("button",{name:"Start simulation"}).click();
      const confirm = page.getByRole("dialog");
      if (enabled) assert.match(await confirm.innerText(),/Measured performance · 8 systems · v8/);
      await confirm.getByRole("button",{name:"Confirm start"}).click();
      const sent = await page.evaluate(()=>window.sent);
      const flags = Object.keys(sent).filter(k=>k.endsWith("_pilot") && sent[k]);
      const expected = ["invoice","workforce","stock","sales","people"];
      if (enabled) expected.push("measured");
      assert.deepEqual(flags,expected.map(k=>k+"_pilot"));
    }
    if (fixture) {
      assert.equal(fixture.view.competition.score_evidence.profile,"invoice_operations_v8");
      await page.evaluate(data=>window.company(data),fixture);
      await page.locator("summary",{hasText:"Finance guide access"}).click();
      await page.getByLabel("Finance guide access").selectOption("limited");
      await page.getByRole("button",{name:"Save guide access"}).click();
      assert.deepEqual(await page.evaluate(()=>window.saved),{key:"guide_access",value:"limited"});
      await page.locator("summary",{hasText:"Company data"}).click();
      await page.locator("summary",{hasText:"Investigate productivity"}).waitFor();
      assert.ok(await page.getByRole("dialog").evaluate(el=>el.scrollWidth<=el.clientWidth));
    }
    assert.deepEqual(errors,[]);
    await page.close();
    console.log(width,"px setup verified",fixture ? "with guide controls and company data" : "");
  }
} finally { await browser.close(); }
