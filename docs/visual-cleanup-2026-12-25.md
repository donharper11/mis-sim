# Visual cleanup — 2026-12-25

Follow-up cleanup after the corrected Applications/Rollout flow. No page structure was
changed except the Strategy page, which now separates Strategy and Objectives with tabs.
Backend code and pack content are unchanged.

## What changed

### 1–4. Images that fit, long names, and the desktop fallback

- `frontend/src/visuals/deviceGlyphSvg.js` was replaced with a classifier plus ~50
  purpose-drawn SVG illustrations. Item names are no longer drawn inside pictures; only
  short category marks (for example `SHEETS`, `SRV`, `AI`, `EDGE`, `PROGRAM`-specific
  art) appear, so long names such as **Automated assembly line and 2 robot cells**,
  **Microsoft Exchange email**, **Microsoft Excel and Access** and **Inherited on-the-job
  learning** cannot overflow or clip inside an image.
- The old default of falling back to a desktop monitor for nearly everything is gone.
  Plants, phones, laptops/desktops, racks, networks, email/collaboration, cloud,
  warehouses/lakes/marts, databases, ERP/MES/SCM/CRM/HCM, BI/forecast/AI/vision,
  spreadsheets, training, rollout, each IT Lab module and each IT Powerhouse program now
  map to their own illustration. Unknown items fall back to a generic application window.
- The new renderer is shared by the Applications, IT Infrastructure, Training and Rollout
  lists, modals, Add/Create wizard option cards and selected-system summaries. Long card
  names now wrap inside cards and wizard options instead of squeezing or clipping.
- **IT Lab**: LB-01..LB-04 list cards and the module detail header now carry their own
  illustrations (server virtualisation, edge box, edge vision, quantum chemistry).
- **IT Powerhouse** and **Marketplace** cards and detail popups also use the new
  illustrations; see sections 8–9 below.

### Microsoft Excel and Access

Kept as one inherited baseline application in `quellis_transformation@0.9.0`. The 0.9.0
pack is digest-bound to existing instances; splitting `spreadsheets` into separate Excel
and Access baseline assets would change the pack digest and require a new pack version,
baseline-map/edge migration and new tests. The UI now gives it a dedicated spreadsheet
illustration and lets the full name wrap on cards. A pack-level split remains a possible
future content change, not a visual cleanup.

### 5. Strategy page — tabs Strategy | Objectives

- `frontend/src/components/CompetitionCockpit.jsx` (the live 0.9.0 Strategy screen) and
  the 0.8/non-competition `frontend/src/design/screens/Strategy.dc.html` live block now
  show a **Strategy | Objectives** tab bar. The default tab is **Strategy**; switching tabs
  shows only the relevant choices and actions (strategy cards / objective-fit table), while
  the shared header, coherence score and “Why strategy matters” note stay visible.
- This is the only structural page change; the sidebar still exposes a single Strategy
  item.

### 6. IT Lab images

- Live Lab list cards and the module detail header show the new module artwork; the
  underlying cards, lifecycle steps, prerequisites and replay flow are unchanged.

### 7. Rollout labels

- Rollout landing cards now read **View existing rollout plans** and **+ Plan a new
  rollout**. The guide dialog, empty-state CTA and guide copy were renamed to match.
  Rollout remains limited to newly planned systems and still links to Applications / IT
  Infrastructure; it did not gain a purchase wizard.

### 8. IT Powerhouse

- **Buy a program** became **Implement a new program** on the landing card, Programs page,
  Programs on the calendar page and the empty-state copy; remaining purchase wording
  (“bought”, “buying”) in both live and sample copy was changed to committed/implementing.
- Program cards were reduced to essential information: illustration, code, asset type,
  name, cost, duration and committed count. Cards are smaller (about 221×158 px at 1440).
  Clicking a card opens a larger **Program details** dialog (920 px wide) with the image
  carried into the header and the full description, involves list, effect, target
  selector, timing, budget and actions.

### 9. Marketplace

- Product cards were reduced to essential information: product illustration, availability
  badge, name, vendor, type, role chips and a compact price line (for example
  `$300k upfront · $100k / round`). Cards are about 221×207 px at 1440.
- Full product details—description, facts, needs, current use, reviews and the round
  configuration controls—remain in the existing detail dialog, which now shows the
  product illustration and role chips in its header and is 1120 px wide.

## Verification (builder/local)

All browser evidence was captured against disposable SQLite stacks.

| Check | Result |
|---|---|
| `npm run lint` / `npm run build` | Clean; build succeeds (Three.js remains a lazy chunk). |
| `prove_visual_refinements.py` | Passed: 5 functional checks + 36 responsive checks at 1440/1280/1024/720; zero overflow/clipping. Covers new images on Applications/Infrastructure list, modal and wizard, Rollout dual cards/guide, Enterprise Map, dashboard. |
| `prove_powerhouse.py` | Passed 11 checks + 6 responsive measurements (bugfix rerun); **Implement a new program** labels, 9 program cards on 0.9, larger modal, repeat/active/expired lifecycle, Debrief, plus image checks on shop cards, existing rows, calendar cards and post-save shop cards. |
| `prove_lab.py` | Passed 10 checks + 6 responsive measurements; LB-01..LB-04 images, lifecycle, prerequisites, replay, map diagnostics and Debrief. |
| `prove_objectives.py` | Passed 9 checks + 9 responsive measurements; Strategy/Objectives tab switching, save/reload, gates, derived advantage on Strategy/Dashboard/Debrief. |
| `prove_cockpit_090.py` | Passed 10 functional + 12 responsive checks; 0.9 cockpit Strategy/Objectives tabs, save objective and strategy change, round close, drawers and Debrief. |
| `prove_ch2.py` | Passed 9 checks + 6 responsive measurements; Marketplace role chips still render on the compact Power BI card. |
| `prove_rollout.py` | Passed; new Rollout labels, list modal, no sample data. |
| Image/card DOM sweep | All card images loaded; no full item names rendered inside SVG pictures; no horizontal overflow on Applications, Infrastructure, Training, Lab, Powerhouse or Marketplace cards at 1440; modal widths: Powerhouse 920 px, Marketplace 1120 px. |
| Backend | Unchanged; no new backend tests required. Full `make check` gate from the previous release remains valid for backend. |

Evidence: `findings/visual-cleanup-2026-12-25/` (`SUMMARY.md`, logs, responsive JSON and
screenshots in `browser/`).

## Follow-up bugfix — 2026-12-26 (`35b1561`)

After review, three defects were fixed:

1. **Rollout guide 404.** The guide dialog and Strategy/Applications links in shared live
   markup still used prototype filenames (`Applications.dc.html`, `Platform.dc.html`,
   `Strategy.dc.html`). The guide now uses real SPA routes (`/applications`,
   `/infrastructure`) and the Strategy/Marketplace links use `/strategy`, `/applications`
   and `/infrastructure`. `prove_visual_refinements.py` now clicks both guide links and
   asserts the real Applications and IT infrastructure landing pages load.
2. **Powerhouse label.** All user-visible calls to action now read **Implement a new
   program** (landing card, Programs page, calendar page, empty states and sample copy).
   No purchase wording remains in the Powerhouse UI.
3. **Powerhouse images.** Saving a program replaced `props.live.programs` with the raw API
   response, dropping the client-side `glyphSrc` values; the same overwrite existed for IT
   Lab saves. `savePrograms` and `saveLab` now re-enrich the response with
   `programsWithGlyphs` / `labWithGlyphs`, so card, modal, table and calendar images stay
   visible after saves. In addition, the **View programs** table and **Programs on the
   firm calendar** cards now carry their program illustrations (shop cards and detail
   popup already did).

Verification for the bugfix: `prove_visual_refinements.py` passed (now including guide
link navigation), `prove_powerhouse.py` passed with new assertions that all shop cards,
existing table rows, calendar cards and post-save shop cards have loaded images, and
`prove_lab.py` passed after the save-merge fix. A local browser sweep confirmed `Implement
a new program` on the landing page, 9/9 shop images, 3/3 existing-row images, 1/1
calendar-card image, and `/applications` + `/infrastructure` navigation without 404 or
page errors.

## Production release

- Code release **`2fbdbb4`** was deployed with `deploy/deploy.sh` on **2026-12-26
  14:33:29 +08:00** (production was `5a90501`). Backend was unchanged, so the API was not
  rebuilt; the relay backup is `/var/www/backups/mis-sim-20261226-143335.tgz`.
- Post-deploy checks: `/version.json` returned
  `{"commit":"2fbdbb4","built_at":"2026-12-26T14:33:35+08:00"}`, `/api/health` 200,
  `/login` 200, and the served `DesignScreen`, `Powerhouse.dc` and `Market.dc` assets
  contained the new labels/templates (`View existing rollout plans`, compact Marketplace
  markup).
- **Follow-up bugfix release `35b1561`** was deployed with `deploy/deploy.sh` on
  **2026-12-26 15:30:58 +08:00** (production before: `6698909`); backend unchanged, relay
  backup `/var/www/backups/mis-sim-20261226-153105.tgz`. `/version.json` = `35b1561`,
  `/api/health` 200, `/login` 200; the served `DesignScreen` asset contains
  `href="/applications"` and `href="/infrastructure"` and the `Powerhouse.dc` asset
  contains 10 `Implement a new program` labels, 0 purchase labels, and the
  `glyphByKey`/`glyphSrc` enrichment for list and calendar images. The docs/evidence sync
  commit was deployed after this record and `deploy/deploy.sh --check` reports in sync.
  AI flags remain disabled; Northgate remains unregistered/unbound; OPS alert destination
  remains unconfigured.

## Follow-up — Rollout planning wizard and Lab detail illustration (2026-12-26, `8dc9009`)

After review, two follow-up items were implemented:

1. **IT Lab detail illustration.** Selecting a Lab module now carries its illustration
   onto the module detail screen as a large 190 px banner (166 px artwork) below the
   header, replacing the 116 × 72 thumbnail. The image comes from the existing
   `glyphSrc` enrichment (`labWithGlyphs`), so it also persists after Lab saves.
   `prove_lab.py` now asserts every opened module detail shows a loaded illustration of
   at least 100 px height.
2. **Rollout `Plan a new rollout` wizard.** The guide dialog and its links to
   Applications / IT infrastructure were removed. **+ Plan a new rollout** now opens a
   three-step wizard directly inside Rollout:
   - **Step 1:** radio buttons choose **Application** or **IT infrastructure**; choosing
     one reveals a dropdown picker of systems available to plan this round (plus systems
     already planned this round, labelled accordingly).
   - **Step 2:** configure rollout approach, cut-over, licences and complementary rollout
     assets, with training coverage noted as managed on Training.
   - **Step 3:** review and **Save rollout plan**. Saving adds or updates the round's
     `model_buy` decision (preserving tier, add-ons and training fields when updating an
     already-planned system), so the plan appears in **View existing rollout plans** with
     its image and editable modal. Rollout remains tied to systems planned this round;
     inherited and already-live systems are not rollout plans.

Verification: `prove_visual_refinements.py` passed 5 functional + 36 responsive checks
(Rollout wizard radios, dropdown, settings, review, close; no Applications / IT
infrastructure links); `prove_rollout.py` passed including a full wizard save on the 0.7
stack, verifying the saved card image and modal; `prove_lab.py` passed 11 checks + 6
responsive measurements including the detail illustration assertion; `npm run lint` and
`npm run build` passed. Backend unchanged.

## Production release `8dc9009`

- Code release **`8dc9009`** was deployed with `deploy/deploy.sh` on **2026-12-26
  17:27:23 +08:00** (production before: `c3cea1b`). Backend was unchanged, so the API was
  not rebuilt; relay backup `/var/www/backups/mis-sim-20261226-172729.tgz`. Log:
  `findings/visual-cleanup-2026-12-25/deploy-8dc9009.log`.
- Post-deploy smoke: `/version.json` returned
  `{"commit":"8dc9009","built_at":"2026-12-26T17:27:29+08:00"}`, `/api/health` 200,
  `/login` 200; deployed `DesignScreen-Cnjn8pCF.js` served 200 and contained
  `Save rollout plan`, `Select an application` and `Select IT infrastructure` (and no
  `Open Applications` / `Open IT infrastructure` guide links), `Rollout.dc` and
  `Lab.dc` served 200, and `Lab.dc-BCVGzcHQ.js` contained `Lab illustration`.
  Smoke log: `findings/visual-cleanup-2026-12-25/smoke-8dc9009.log`.
- The docs/evidence sync commit was deployed after this record and
  `deploy/deploy.sh --check` reports in sync. AI flags remain disabled; Northgate remains
  unregistered/unbound; OPS alert destination remains unconfigured.
