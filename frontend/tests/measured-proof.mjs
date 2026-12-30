// node tests/measured-proof.mjs /tmp/e7/score.json /tmp/e7/measured.html
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { build } from "esbuild";
import { chromium } from "playwright";

const [, , input, output] = process.argv;
const score = JSON.parse(await readFile(input, "utf8"));
assert.equal(score.profile, "invoice_operations_v8");
const measured = score.rows.filter(row => Array.isArray(row.details));
assert.ok(measured.some(row => row.key === "ap_match"));
assert.ok(measured.some(row => row.key === "forecast_accuracy"));
const bundle = await build({
  stdin: {
    contents: `
      import { createRoot } from "react-dom/client";
      import ScoreEvidence from "./src/components/ScoreEvidence.jsx";
      import "./src/components/CompetitionCockpit.css";
      const score = JSON.parse(document.getElementById("data").textContent);
      const competition = { latest: {round: score.round_no}, score_evidence: score };
      createRoot(document.getElementById("root")).render(<>
        <p>Measured performance · Round {score.round_no}</p>
        <h1>What changed the firm’s score?</h1>
        <p>Inspect the records behind each measure. Compare forecast demand with actual orders or check how Finance handled invoice exceptions.</p>
        <ScoreEvidence competition={competition}/>
      </>);
    `, loader: "jsx", resolveDir: process.cwd(),
  },
  jsx: "automatic", minify: true, bundle: true, outdir: "preview", write: false,
});
const asset = ext => bundle.outputFiles.find(f => f.path.endsWith(ext)).text;
const encode = data => JSON.stringify(data).replaceAll("<", "\\u003c");
const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Measured performance · Round ${score.round_no}</title>
<style>${asset(".css")}body{background:#f4f6fa;padding:4vw 2vw}main.cc-page{max-width:680px;margin:auto;background:white;padding:4%;font:16px/1.5 system-ui;color:#172b4d;border-radius:16px}main>h1{font-size:24px}</style>
<main class="cc-page" id="root"></main>
<script type="application/json" id="data">${encode(score)}</script>
<script>${asset(".js").replace(/<\/script/gi,"<\\/script")}</script></html>`;
await writeFile(output, html);

const browser = await chromium.launch();
try {
  for (const width of [360, 1280]) {
    const mobile = width === 360;
    const page = await browser.newPage({ viewport: {width, height: 780}, isMobile: mobile, hasTouch: mobile, offline: true });
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.setDefaultTimeout(5000);
    await page.goto(pathToFileURL(output).href);
    const trigger = page.getByRole("button", {name:"View score evidence"});
    const activate = async node => {
      if (mobile) await node.tap();
      else { await node.focus(); await page.keyboard.press("Enter"); }
    };
    await activate(trigger);
    const dialog = page.getByRole("dialog");
    const topics = dialog.locator(".se-topics button");
    assert.equal(await topics.count(), measured.length);
    for (const [i, row] of measured.entries()) {
      await activate(topics.nth(i));
      const records = dialog.getByRole("region", {name: row.name + " records"});
      await records.waitFor();
      const panel = records.locator("..");
      const text = await panel.innerText();
      assert.ok(text.includes(row.source));
      if (row.status) assert.ok(text.includes(row.status));
      assert.equal(await records.locator("dl").count(), Math.min(3, row.details.length));
      assert.ok(await dialog.evaluate(node => node.scrollWidth <= node.clientWidth));
      if (row.details.length > 3) {
        await activate(records.getByRole("button", {name:"Next"}));
        assert.match(await records.getByRole("status").innerText(), /^4–/);
        await records.getByRole("searchbox").fill("no-such-record-at-all");
        assert.equal(await records.locator("dl").count(), 0);
        const download = page.waitForEvent("download");
        await activate(records.getByRole("button", {name:/Download all/}));
        const file = await download;
        const csv = await readFile(await file.path(), "utf8");
        assert.equal(csv.split("\r\n").length, row.details.length + 1);
        for (const key of Object.keys(row.details.at(-1))) assert.ok(csv.includes(key));
        await records.getByRole("searchbox").clear();
      }
    }
    await page.keyboard.press("Escape");
    await dialog.waitFor({ state:"hidden" });
    assert.deepEqual(errors, []);
    await page.close();
    console.log(width, "px", measured.length, "record views tested");
  }
} finally { await browser.close(); }
