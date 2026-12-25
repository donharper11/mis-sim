/** Browser proof for AI-01–03 student surfaces on a disposable seeded 0.9 section. */
import assert from 'node:assert/strict';
import {mkdir, writeFile} from 'node:fs/promises';
import {chromium} from 'playwright';

const base = process.env.BASE_URL || 'http://127.0.0.1:3005';
assert.equal(new URL(base).hostname, '127.0.0.1');
assert.equal(process.env.MIS_SIM_DISPOSABLE, '1');
const out = process.env.ARTIFACT_DIR || '/tmp/mis-sim-ai-coach-proof';
await mkdir(out, {recursive: true});

const browser = await chromium.launch();
const page = await browser.newPage({viewport: {width: 1280, height: 1000}});
page.setDefaultTimeout(60000);
const errors = [];
const checks = [];
let completed = false;
page.on('pageerror', (error) => errors.push(error.message));
page.on('console', (message) => {
  if (message.type() !== 'error') return;
  // A multi-section student gets one expected 409 before choosing Section F.
  if (message.text().includes('409 (Conflict)')) return;
  errors.push(message.text());
});
page.on('response', (response) => {
  if (response.status() === 409 && response.url().endsWith('/api/auth/login')) return;
  if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`);
});
function pass(label) { checks.push(label); console.log(`PASS ${label}`); }

try {
  await page.goto(`${base}/login`);
  await page.getByLabel('Student ID').fill('M2-101');
  await page.getByLabel('Password', {exact: true}).fill('StudentPass!2026');
  await page.getByRole('button', {name: 'Sign in', exact: true}).click();
  const sectionChoice = page.getByRole('button', {name: 'Section F (0.9.0 Seeded Demo)'});
  await sectionChoice.waitFor();
  await sectionChoice.click();
  await page.waitForURL(`${base}/`);
  pass('Seeded 0.9 student signs in');

  await page.goto(`${base}/coach`);
  await page.getByRole('heading', {name: 'Ask for an explanation, not a recommendation'}).waitFor();
  assert.ok(await page.getByRole('tab', {name: 'Textbook coach'}).isVisible());
  pass('Coach route and tabs render for the student');

  await page.getByLabel('Ask a concept question').fill('How do databases reduce data redundancy?');
  await page.getByRole('button', {name: 'Ask the coach', exact: true}).click();
  await page.getByRole('article', {name: 'Coach answer'}).waitFor();
  const coachText = (await page.locator('.coach-answer-text').first().innerText()).trim();
  assert.ok(coachText.length > 10, coachText);
  assert.ok((await page.locator('.coach-badge').first().innerText()).length > 0);
  pass('Textbook coach returns a typed answer/fallback');

  await page.getByLabel('Ask a concept question').fill('What should we buy this round?');
  await page.getByRole('button', {name: 'Ask the coach', exact: true}).click();
  await page.getByRole('article', {name: 'Coach answer'}).waitFor();
  const refusal = (await page.locator('.coach-answer-text').first().innerText()).toLowerCase();
  assert.ok(refusal.includes('cannot recommend') || refusal.includes('cannot tell you what to buy'), refusal);
  pass('Advisor prompt is refused in the student coach UI');

  await page.getByRole('tab', {name: /Stakeholder interviews/}).click();
  const rosterButtons = page.locator('.coach-persona');
  assert.ok(await rosterButtons.count() >= 3);
  await rosterButtons.first().click();
  await page.getByRole('article', {name: 'Stakeholder reply'}).waitFor();
  const personaText = (await page.locator('.coach-persona-panel .coach-answer-text').innerText()).trim();
  assert.ok(personaText.length > 10, personaText);
  pass('Scoped stakeholder roster and grounded interview turn render');

  await page.setViewportSize({width: 720, height: 1000});
  await page.screenshot({path: `${out}/coach-720.png`, fullPage: true});
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth) <= 1);
  await page.setViewportSize({width: 1280, height: 1000});

  await page.goto(`${base}/debrief`);
  await page.getByRole('heading', {name: /what the computed evidence shows/i}).waitFor();
  const noteText = (await page.locator('.dn-text').innerText()).trim();
  assert.ok(noteText.length > 20, noteText);
  const links = page.locator('.dn-link');
  assert.ok(await links.count() >= 1);
  await page.screenshot({path: `${out}/debrief-narration.png`, fullPage: true});
  pass('Debrief narration renders with causal summary and textbook chapter links');

  assert.deepEqual(errors, []);
  pass('No browser console or HTTP errors');
  completed = true;
} finally {
  await writeFile(`${out}/results.json`, JSON.stringify({status: completed ? 'pass' : 'fail', checks, errors}, null, 2));
  await browser.close();
}
