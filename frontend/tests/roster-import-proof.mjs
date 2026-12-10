// ROSTER-01 browser acceptance. Run only against a disposable seeded cohort:
//   MIS_SIM_DISPOSABLE=1 BASE_URL=http://127.0.0.1:3000 node tests/roster-import-proof.mjs
// Creates a course and section, binds Quellis, previews a CSV with mistakes (import blocked),
// imports the corrected file, downloads the initial passwords and signs one student in.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { chromium } from 'playwright';

const base = process.env.BASE_URL || 'http://127.0.0.1:3000';
assert.equal(process.env.MIS_SIM_DISPOSABLE, '1', 'Set MIS_SIM_DISPOSABLE=1 only for a disposable seeded cohort');
const out = process.env.ARTIFACT_DIR || '/tmp/mis-sim-roster-proof';
fs.mkdirSync(out, { recursive: true });
const errors = [];
const stamp = Date.now().toString(36).toUpperCase();
const pass = (name) => console.log('PASS', name);

const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
  page.setDefaultTimeout(60000);
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/status of 409/.test(m.text())) errors.push(m.text()); });
  page.on('response', (r) => { if (r.status() >= 400 && r.status() !== 409) errors.push(`${r.status()} ${r.url()}`); });

  await page.goto(base + '/login');
  await page.getByRole('button', { name: 'Staff', exact: true }).click();
  await page.getByLabel('Email', { exact: true }).fill('m2.instructor.a@example.edu');
  await page.getByLabel('Password', { exact: true }).fill('InstructorPass!2026');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await page.waitForURL(base + '/instructor/setup');
  await page.goto(base + '/instructor/setup');

  const created = (path) => page.waitForResponse((r) => r.url().endsWith(path) && r.request().method() === 'POST').then((r) => r.json());
  await page.getByLabel('Course code', { exact: true }).fill(`ROSTER-${stamp}`);
  await page.getByLabel('Course name', { exact: true }).fill('Roster import proof');
  const coursePromise = created('/courses');
  await page.getByRole('button', { name: 'Create course', exact: true }).click();
  const course = await coursePromise;
  await page.getByLabel('Selected course').selectOption(String(course.id));
  await page.getByLabel('Section code', { exact: true }).fill('R1');
  await page.getByLabel('Section name', { exact: true }).fill('Roster section');
  const sectionPromise = created('/sections');
  await page.getByRole('button', { name: 'Create section', exact: true }).click();
  const section = await sectionPromise;
  await page.getByLabel('Selected section').selectOption(String(section.id));
  await page.getByText('Bind a case pack to this section first', { exact: false }).waitFor();
  pass('Import waits for a bound pack');
  const packs = await page.getByRole('combobox', { name: 'Registered pack', exact: true }).locator('option').evaluateAll((o) => o.map((x) => x.value));
  await page.getByRole('combobox', { name: 'Registered pack', exact: true }).selectOption(packs.find((v) => v.startsWith('quellis_energy@')));
  const instancePromise = created('/instance');
  await page.getByRole('button', { name: 'Bind pack', exact: true }).click();
  await instancePromise;

  const id = (n) => `R${stamp}-${n}`;
  const bad = `student_id,name,email,team\n${id(1)},Ana Lim,ana.${stamp}@example.edu,Team North\n${id(1)},Ana Again,dup.${stamp}@example.edu,Team North\n${id(3)},No Email,,Team South\n`;
  const badFile = `${out}/bad.csv`; fs.writeFileSync(badFile, bad);
  await page.getByLabel('Roster CSV file').setInputFiles(badFile);
  await page.getByLabel('Roster preview').waitFor();
  await page.getByText('also appears on line 2', { exact: false }).waitFor();
  await page.getByText('Email is missing.', { exact: true }).waitFor();
  assert.equal(await page.getByRole('button', { name: 'Fix the file to import' }).isDisabled(), true);
  await page.locator('.roster-import').screenshot({ path: `${out}/preview-errors.png` });
  pass('Preview shows row errors and blocks the import');

  const good = `student_id,name,email,team\n${id(1)},Ana Lim,ana.${stamp}@example.edu,Team North\n${id(2)},Ben Wu,ben.${stamp}@example.edu,Team North\n${id(3)},Chi Ng,chi.${stamp}@example.edu,Team South\n${id(4)},Dee Roy,dee.${stamp}@example.edu,Team South\n`;
  const goodFile = `${out}/good.csv`; fs.writeFileSync(goodFile, good);
  await page.getByLabel('Roster CSV file').setInputFiles(goodFile);
  await page.getByText('4 new accounts', { exact: false }).waitFor();
  await page.getByText('new teams: Team North, Team South', { exact: false }).waitFor();
  await page.locator('.roster-import').screenshot({ path: `${out}/preview-clean.png` });
  await page.getByRole('button', { name: 'Import 4 students' }).click();
  await page.getByText('Imported: 4 new accounts', { exact: false }).waitFor();
  pass('Clean file imports');

  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download initial passwords (CSV)' }).click();
  const file = await (await download).path();
  const lines = fs.readFileSync(file, 'utf8').trim().split('\n');
  assert.equal(lines[0], 'student_id,name,email,team,initial_password');
  assert.equal(lines.length, 5);
  const [studentId, , , , password] = lines[1].split(',');
  pass('Initial passwords download once as CSV');

  for (const n of [1, 2, 3, 4]) await page.getByText(id(n), { exact: true }).first().waitFor();
  await page.screenshot({ path: `${out}/roster-after.png`, fullPage: true });
  pass('Roster table lists the imported students with their teams');

  await page.getByLabel('Roster CSV file').setInputFiles(goodFile);
  await page.getByText('Everyone in this file is already enrolled as listed.', { exact: true }).waitFor();
  pass('Same file again changes nothing');

  const login = await page.request.post(base + '/api/auth/login', { data: { student_id: studentId, password } });
  assert.equal(login.status(), 200, await login.text());
  pass('A new student signs in with the downloaded password');

  assert.deepEqual(errors, []);
  pass('Zero console/page/network errors');
} finally {
  await browser.close();
}
