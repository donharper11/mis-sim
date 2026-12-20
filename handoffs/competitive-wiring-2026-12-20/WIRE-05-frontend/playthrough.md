# WIRE-05 — Playthrough / verification script

Run from repo root and `frontend/` on `build/WIRE-05-frontend`, after WIRE-03 is merged.
Use a local disposable stack; never write production.

## Part A — builder verification

1. **Baseline frontend checks**
   ```bash
   cd frontend
   npm run lint
   npm run build
   ```
   Expected: both exit 0.

2. **Payload fixture**
   Load the 0.9 student transformation view for a local test section with at least one
   completed round and one in-flight purchase. Save the payload under `dod.md` (keys +
   sample values) and confirm: `baseline`, `industry_board`, `stakeholder_strip`,
   `latest.income_statement`, `latest.balance_sheet`, `latest.cash_flow`,
   `latest.bridges`, `latest.diagnostics`, `history`.

3. **First-login Situation Brief proof**
   Log in as a fresh student on a 0.9 section; confirm the Situation Brief appears before
   Round 1 with: strategy/objectives status, baseline index, industry board with
   differentiated incumbent postures, budget envelope, stakeholder summary, checklist
   links. Capture screenshot; zero console errors.

4. **Strategy causality proof**
   From the Strategy screen, change/save strategy via `model_strategy`; select a mismatched
   objective mix; confirm the fit/coherence warning is visible with business wording and
   change-rule notice when relevant. Save, reload, confirm persistence. Attempt an invalid
   change (e.g. locked round) and confirm business-readable refusal. Capture output.

5. **Industry board + stakeholder strip proof**
   Compare every displayed number (firm index, ranks, shares, segment split, supplier/
   employee/internal/owner statuses) to the payload fixture. Capture screenshot.

6. **Explanation drawer proofs**
   Open drawers for:
   - a KPI that moved (drivers shown with numbers),
   - a share change showing own/rival/incumbent/inertia split,
   - a "didn't move" case (e.g. in-flight lag or rival outpace or support/change constraint)
     with diagnostic text,
   - supplier allocation and internal unit adoption.
   Verify each numeric value matches the payload; scan visible strings for engine keys
   (`K##`, `E_`, `"A_"`, raw JSON keys). Capture screenshots.

7. **Statements + Debrief proof**
   Open Dashboard/Debrief after a round: income statement (recurring operating profit,
   change expense, interest, tax, net income), balance sheet, cash flow; verify tie-out
   indicators and round selector. Trigger a survival-warning fixture if available and
   confirm the callout. Capture screenshot.

8. **Responsive sweep + console**
   Run the proof at 1440, 1280, 1024, 720 widths: no horizontal overflow; drawers usable;
   zero console errors. Save logs/screenshots under `screenshots/WIRE-05-frontend/`.

9. **0.7/0.8 regression smoke**
   Open an existing 0.8 section/student screen and confirm old views render unchanged
   (no Situation Brief competition payload assumptions). Capture proof output.

## Part B — independent check

Using only the screenshots and a local 0.9 section (not implementing code), walk first
login → Strategy → Dashboard → explanation drawer → Debrief. Compare displayed numbers to
the API payload. Confirm no engine vocabulary, no fabricated projections, and 0.8 sections
still render as before. Report any mismatch or silent missing state.
