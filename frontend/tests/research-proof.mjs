// Research process walks: renders, plays, switches process, flags and checks a stop, saves progress.
// Usage: BASE=http://localhost:3000 SHOTS=/path node tests/research-proof.mjs
import { chromium } from "playwright";
const BASE = process.env.BASE || "http://localhost:3000";
const SHOTS = process.env.SHOTS || "/tmp";
const STUDENT = process.env.STUDENT || "M2-101", PASS = process.env.PASS || "StudentPass!2026";
const fail = (m) => { console.log("FAIL", m); process.exitCode = 1; };
const ok = (m) => console.log("PASS", m);

const login = await fetch(`${BASE}/api/auth/login`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ student_id: STUDENT, password: PASS }) });
const { access_token: token } = await login.json();
if (!token) { fail("student login"); process.exit(1); }
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
const errors = [];
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
page.on("pageerror", (e) => errors.push(String(e)));
await page.goto(`${BASE}/login`);
await page.evaluate((t) => window.sessionStorage.setItem("mis_sim.access_token", t), token);
await page.goto(`${BASE}/research`);
await page.getByRole("heading", { name: /Process walk: Procure-to-pay/ }).waitFor({ timeout: 20000 });
ok("research page opens with procure-to-pay");
(await page.getByRole("link", { name: "Research" }).count()) ? ok("sidebar link") : fail("sidebar link");
await page.screenshot({ path: `${SHOTS}/r1-units.png`, fullPage: true });
await page.getByRole("tab", { name: /The process/ }).click();
await page.getByRole("button", { name: "Play the order" }).click();
await page.waitForTimeout(9000);
await page.screenshot({ path: `${SHOTS}/r2-playing.png` });
const tokenText = await page.locator(".pw-token").innerText();
ok("playing, token: " + tokenText);
await page.getByRole("button", { name: "Pause" }).click();
await page.getByRole("button", { name: "Order-to-cash" }).click();
await page.getByRole("heading", { name: /Order-to-cash/ }).waitFor();
ok("switched to order-to-cash");
await page.getByRole("button", { name: /Step 7:/ }).click();
await page.waitForTimeout(1800);
await page.screenshot({ path: `${SHOTS}/r3-o2c-step7.png` });
await page.getByRole("tab", { name: /Walk the floor/ }).click();
await page.getByRole("button", { name: "Start the walk again" }).click();
await page.getByRole("button", { name: /List \$296 a pack/ }).click();
await page.getByRole("button", { name: /Account owner/ }).click();
await page.getByRole("button", { name: "Check this stop" }).click();
const verdicts = await page.locator(".pw-verdict > strong").allInnerTexts();
verdicts.length === 4 ? ok("verdicts " + verdicts.join(" | ")) : fail("verdicts " + verdicts.length);
await page.screenshot({ path: `${SHOTS}/r4-walk.png`, fullPage: true });
await page.waitForTimeout(1500);
const saved = await page.evaluate(async (t) => { const me = await (await fetch("/api/auth/me", { headers: { Authorization: "Bearer " + t } })).json(); const r = await fetch(`/api/instances/${me.instance_id}/learning`, { headers: { Authorization: "Bearer " + t } }); return r.ok ? (await r.json()).items : "status " + r.status; }, token);
saved && saved["walk.o2c"] && saved["walk.o2c"].checked["1"] ? ok("progress saved " + JSON.stringify(saved["walk.o2c"])) : fail("progress saved: " + JSON.stringify(saved));
await page.reload();
await page.getByRole("heading", { name: /Process walk/ }).waitFor({ timeout: 20000 });
await page.getByRole("button", { name: "Order-to-cash" }).click();
await page.getByRole("tab", { name: /Walk the floor/ }).click();
(await page.locator(".pw-verdict").count()) === 4 ? ok("progress restored after reload") : fail("progress restored after reload");
for (const w of [390, 768]) { await page.setViewportSize({ width: w, height: 900 }); await page.waitForTimeout(400); await page.screenshot({ path: `${SHOTS}/r5-${w}.png` }); }
// The app shell's top bar overflows at 768 on every page (pre-existing); check the walk content only.
const overflow = await page.evaluate(() => { const el = document.querySelector(".pw-page"); return el.scrollWidth - el.clientWidth; });
overflow <= 1 ? ok("walk content fits at 768") : fail("walk content overflows by " + overflow);
errors.length ? fail("console errors: " + errors.slice(0, 3).join(" / ")) : ok("no console errors");
await browser.close();
