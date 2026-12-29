// From frontend, pass the calibration script's --preview JSON and an output HTML path.
// node tests/score-evidence-proof.mjs /tmp/e6/pairs.json /tmp/e6/score.html
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { build } from "esbuild";
import { chromium } from "playwright";

const [, , input, output] = process.argv;
assert.ok(input && output, "Provide score evidence JSON and an HTML output path");
const pairs = JSON.parse(await readFile(input, "utf8"));
assert.equal(Object.keys(pairs).length, 3);
const score = Object.values(pairs)[0].live;
assert.ok(score.rows.length);
const total = score.rows.reduce((sum, row) => sum + row.points, 0);
assert.ok(Math.abs(total - score.firm_score * 100) < 1e-6);

const bundle = await build({
  stdin: {
    contents: `
      import { createRoot } from "react-dom/client";
      import ScoreEvidence from "./src/components/ScoreEvidence.jsx";
      import { MetricMeter } from "./src/components/CompetitionDashboardCharts.jsx";
      import "./src/components/CompetitionCockpit.css";
      import {useState} from "react";
      const pairs = JSON.parse(document.getElementById("data").textContent);
      function Lab() {
      const [firm,choose]=useState(Object.keys(pairs)[0]);
      const [mode,setMode]=useState("live");
      const score = pairs[firm][mode];
      const c = pairs[firm].comparison;
      const names = { financial: "Financial", customer: "Customer", internal: "Internal process", learning: "Learning and growth" };
      const competition = { latest: {round: score.round_no}, score_evidence: score };
      return <>
        <header><h1>What did invoice AI change?</h1>
        <p>Round 5 · Two copies of the same firm, with identical orders and costs for the software. Only the invoice service changes.</p>
        <label>Company and market<select value={firm} onChange={e=>choose(e.target.value)}>
          {Object.keys(pairs).map(k=><option key={k}>{k}</option>)}
        </select></label>
        <table><thead><tr><th>Finance</th><th>Offline</th><th>Available</th></tr></thead>
        <tbody>{[
          ["First pass",k=>c["matched_"+k]+" / "+c.invoices],
          ["Work required",k=>c["required_minutes_"+k]+" min"],
          ["Overtime",k=>"$"+(c["overtime_cents_"+k]/100).toFixed(2)],
          ["Firm score",k=>(c["score_"+k]*100).toFixed(2)]
        ].map(([label,show])=><tr key={label}><th>{label}</th><td>{show("down")}</td><td>{show("live")}</td></tr>)}</tbody></table>
        <p aria-live="polite">Finance saved {c.required_minutes_down-c.required_minutes_live} minutes. {c.score_points>0 ? "The firm gained "+c.score_points.toFixed(2)+" points." : "Both match rates fell below 60%, so the score stayed the same."}</p>
        <label>Show the score with AI<select value={mode} onChange={e=>setMode(e.target.value)}>
          <option value="live">Available</option><option value="down">Offline</option>
        </select></label>
        </header>
        <section className="dash-perspective-card" aria-label="Balanced Scorecard">
          <div className="dash-card-heading"><div>
            <p className="dash-eyebrow">Round {score.round_no} · Closed</p>
            <h2>Balanced Scorecard</h2>
            <p className="dash-muted">Firm score {(100 * score.firm_score).toFixed(2)} / 100</p>
          </div></div>
          <div className="dash-perspective-meters">
            {Object.entries(score.perspectives).map(([key, value], i) =>
              <MetricMeter key={key} label={names[key]} value={value} tone={["blue","teal","purple","green"][i]}/>)}
          </div>
          <ScoreEvidence competition={competition}/>
        </section></>;
      }
      createRoot(document.getElementById("root")).render(<Lab/>);
    `, loader: "jsx", resolveDir: process.cwd(),
  },
  jsx: "automatic", minify: true, bundle: true, outdir: "preview", write: false,
});
const asset = ext => bundle.outputFiles.find(f => f.path.endsWith(ext)).text;
const encode = data => JSON.stringify(data).replaceAll("<", "\\u003c");
const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Balanced Scorecard · Round ${score.round_no}</title>
<style>${asset(".css")}body{background:#f4f6fa;padding:4vw 2vw}main{margin:auto;max-width:700px}header{font:15px/1.5 system-ui;color:#172b4d;background:white;border-radius:14px;padding:4%;margin-bottom:12px}h1{font-size:22px;margin:0}select{display:block;width:100%;min-height:44px;margin-top:4px;border:1px solid #789;border-radius:6px;background:white;color:#0649a4;font:inherit}table{width:100%;font-size:14px;text-align:right;border-collapse:collapse;margin-top:16px}th:first-child{text-align:left}td,th{padding:6px 2px;border-bottom:1px solid #ddd}td:last-child{color:#085746;font-weight:bold}</style>
<main class="cc-page" id="root"></main>
<script type="application/json" id="data">${encode(pairs)}</script>
<script>${asset(".js").replace(/<\/script/gi,"<\\/script")}</script></html>`;
await writeFile(output, html);
const browser = await chromium.launch();
try {
  for (const width of [1280, 360]) {
    const mobile = width === 360;
    const page = await browser.newPage({ viewport: {width, height: 760}, isMobile: mobile, hasTouch: mobile, offline: true });
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.setDefaultTimeout(4000);
    await page.goto(pathToFileURL(output).href);
    const trigger = page.getByRole("button", {name: "View score evidence"});
    const dialog = page.getByRole("dialog");
    if (mobile) await trigger.tap();
    else {
      await page.keyboard.press("Tab");
      await page.keyboard.press("Tab");
      await page.keyboard.press("Tab");
      assert.ok(await trigger.evaluate(node => node === document.activeElement));
      await page.keyboard.press("Enter");
    }
    await dialog.waitFor();
    const close = dialog.getByRole("button", {name: "Close"});
    assert.ok(await close.evaluate(node => node === document.activeElement));
    const options = dialog.getByRole("group").getByRole("button");
    const keys = Object.keys(score.perspectives);
    assert.equal(await options.count(), keys.length);
    for (const [i, key] of keys.entries()) {
      const choice = options.nth(i);
      if (mobile) await choice.tap();
      else {
        await choice.focus();
        await page.keyboard.press("Space");
      }
      assert.equal(await choice.getAttribute("aria-pressed"), "true");
      const measures = dialog.locator("details");
      const rows = score.rows.filter(row => row.perspective === key);
      assert.equal(await measures.count(), rows.length);
      for (const [j, row] of rows.entries()) {
        const item = measures.nth(j);
        const summary = item.locator("summary");
        if (mobile) await summary.tap();
        else {
          await summary.focus();
          await page.keyboard.press("Enter");
        }
        assert.ok(await item.evaluate(node => node.open));
        const text = await item.innerText();
        for (const value of [row.name, row.source, row.formula, row.status, row.points.toFixed(2)]) {
          assert.ok(text.includes(value), value);
        }
        assert.doesNotMatch(text, /NaN|Infinity|undefined/);
        assert.ok(await dialog.evaluate(node => node.scrollWidth <= node.clientWidth));
      }
    }
    if (mobile) await close.tap();
    else await page.keyboard.press("Escape");
    await dialog.waitFor({state:"hidden"});
    if (!mobile) assert.ok(await trigger.evaluate(node => node === document.activeElement));
    for (const [name, pair] of Object.entries(pairs)) {
      await page.locator("select").first().selectOption(name);
      for (const mode of ["down","live"]) {
        await page.locator("select").last().selectOption(mode);
        await trigger.click();
        await dialog.getByRole("heading",{name:"Firm score · "+(pair[mode].firm_score*100).toFixed(2)+" / 100"}).waitFor();
        await close.click();
        assert.ok(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth));
      }
    }
    const unavailable = { ...score, unavailable: true, rows: [] };
    await page.setContent(html.replace(encode(score), encode(unavailable)));
    await page.getByText("Score evidence is unavailable", { exact: false }).waitFor();
    assert.equal(await trigger.count(), 0);
    assert.equal(await page.locator(".se-measure").count(), 0);
    assert.deepEqual(errors, []);
    console.log(width, "px", score.rows.length, "measures verified offline");
    await page.close();
  }
} finally { await browser.close(); }
