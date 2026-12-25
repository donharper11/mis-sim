# Competitive 0.9.0 — human acceptance brief (remediation candidate)

Date: 2026-12-22 (record updated 2026-12-25). Status: **independent audit PASS on release
commit `010e95788e55e3d3f863edd0f89301daacf141f4`** (confirmation note
`mis-sim-audit-cw-e0a191a/findings/competitive-wiring-2026-12-22-010e957.md`): finding 005
is closed and findings `AUD-CW-2026-12-20-001..007` and
`AUD-CW-2026-12-22-001..004` remain closed. No findings are open. **On 2026-12-25 the user
accepted the 0.9 model semantics, plant constants and calibration outcomes, authorized
deployment of the exact audited commit `010e957`, and authorized Option C for Section D
(archive unplayed/unshared D; create a fresh 0.9.0 section for continued demo/observation).
The release was executed on 2026-12-25 — see the
[release record](competitive-0.9.0-release-record-2026-12-25.md). QA-05 and the observed
human pilot remain external/open.**
Companion documents (prepared on the isolated release-prep branch):

- [Deployment and rollback runbook](competitive-0.9.0-remediation-deployment-rollback-2026-12-22.md)
- [Audit evidence map](competitive-0.9.0-audit-evidence-map-2026-12-22.md)
- [Live Section D disposition options](competitive-0.9.0-section-d-disposition-2026-12-22.md)

## 1. What is being accepted

`quellis_transformation@0.9.0` is a deterministic competitive causal model for the Quellis
transformation pack: closed customer/supplier/internal pools, deterministic policy agents,
double-entry derived statements, a common balanced-scorecard index, and the
`CompetitionCockpit`. The pack bytes are frozen:

- content digest `ae8ba6c4f7e0cb70b55f10af80fe17a5eac7c7c2e41efd276337bf20f20ec66f`
- `transformation.yaml` sha256 `eaa262e7f5c3766c5f076c6ca9313fd9046952cad71086ba6fc1b2e33f3cd46f`
- 10 rounds; pack 0.7.0/0.8.0 remain byte-frozen.

The remediation candidate is `e0a191a1d1d950e36e7994029d56db052df7914a` on
`build/competitive-remediation-20261222`; the gated product/proof commit is
`5e8da8fc80584d5491521c19aff67f8cb6c3aef3` (HEAD adds only docs/evidence). The only
product changes since the re-audited `994306e` baseline are the four remediation items below;
there are **no database migrations** and no changes to pack content.

## 2. What the 2026-12-22 re-audit findings were and what remediation changes

| Finding | Plain-language problem | Remediation now in `e0a191a` | What an acceptor should still keep in mind |
|---|---|---|---|
| `AUD-CW-2026-12-22-001` | Only six exact team names received opening company portfolios. **Create team** minted `Team N`, which produced identical default boards; setup had no rename field. | Competitive readiness publishes the company order; **Create team** assigns the next unused company (`Ampfield Energy` → `Cellmark Power` → … → `Brimstone Cells`, then a unique `Team N`). Setup has a name/company field backed by the setup-only rename route. Board caption is conditional on profiled vs. generic teams. | Profiles still attach by exact company display name. Renaming a team to an unrelated name intentionally yields a generic portfolio; instructors should use the six names or accept neutral portfolios. |
| `AUD-CW-2026-12-22-002` | A hidden baseline-only 44.1% shift moved the index on an empty close; strategy affinity was applied twice for profiled firms; incumbents held ~40% in a six-team section but ~67% in a two-team section; empty six-team close produced negative margins for some profiles. | Baseline is scored by the same scorecard used in every round, aligned to the deterministic no-decision opening snapshot, so an empty first close leaves each team’s opening index unchanged. Affinity is applied exactly once. Profiled incumbent opening utility is calibrated to **40% combined opening share for any team count**. Profile/neutral opening cost multipliers are recalibrated; plant constants stay `conversion_fixed = 1.4`, `unit_run_base = 2.9`. | Opening indices now differ genuinely where opening portfolios/strategies differ; identical starting profiles + strategies begin level. This changes the previous “all firms equal 44.1%” presentation and captions accordingly. Calibration remains a human acceptance item. |
| `AUD-CW-2026-12-22-003` | Double-clicking **Create team** could store duplicate `Team 1`; the button stayed enabled and the notice appeared before roster reload. | Create team uses a synchronous ref guard plus disabled busy state; it waits for roster reload before its notice. The team service trims names and rejects case-insensitive duplicates on create and rename. | Direct API callers also get 409 on duplicate names; existing non-competitive sections keep `Team N` fallback naming. |
| `AUD-CW-2026-12-22-004` | After a close, incumbent `Share now` updated but incumbent segment chips stayed on the opening mix. | Presenter builds incumbent segment chips from latest per-segment share history, so `Share now` and chips update together after a close. | Incumbent revenue and operating margin remain null by design (non-player leaders). |

No pack YAML or frozen 0.9.0 bytes changed; all remediation is engine/API/UI/tests.

## 3. Builder evidence available for the acceptance decision

| Check | Result |
|---|---|
| Full disposable PostgreSQL `make check` on `5e8da8f` | **1172 passed, 366 warnings, 862.40s; 13 guard scripts green; exit 0** |
| 0.8 bind proof (`prove_bind_080.py`) | **PASS** — Section H binds 0.8.0, Create team still mints `Team 1`, 10 rounds start, student sees 0.8 canvas |
| 0.8 responsive proof (`prove_responsive_080.py`) | **PASS** — 56 route/viewport checks, zero overflow/clipping |
| 0.9 cockpit proof (`prove_cockpit_090.py`) on merged stack | **PASS** — 10 functional + 12 route/viewport checks |
| Calibration CLI | **41/41 checks** |
| Prototype reference suite | **18 passed** |
| Focused competitive/0.8 regression suite (earlier pre-gate run) | **140 passed, 1 skipped** |
| Frontend lint + production build | **PASS** |
| Pack invariants | No `backend/packs` changes vs `994306e`; 0.9.0 digest/bytes frozen |

Evidence logs are in `findings/competitive-remediation-2026-12-22/` and linked from
[the remediation summary](competitive-remediation-2026-12-22.md).

## 4. What the user is asked to accept (decision items)

1. **Model semantics:** genuine opening baseline (same scorecard every round; empty close
   preserves opening index), single affinity, 40% profiled incumbent opening share for any
   team count, profile/neutral opening cost calibration, setup naming/rename rules,
   duplicate-name refusal, and post-close incumbent chip updates.
2. **Plant constants:** `conversion_fixed = 1.4`, `unit_run_base = 2.9`, plus the
   41-check calibration outcomes.
3. **Release gate:** fresh independent re-audit of `e0a191a` (or exact audited successor)
   must be **PASS** before any deploy.
4. **Live Section D disposition:** choose one option in
   [Section D disposition options](competitive-0.9.0-section-d-disposition-2026-12-22.md).
   Recommended default if Section D has no meaningful student play: **after audit PASS and
   explicit authorization, deploy the audited code and create a fresh 0.9.0 section rather
   than continuing the pre-remediation persisted section** (see that document for the
   persisted-state reason).

## 5. Known limits / open items (not hidden by this brief)

- **Audit outcome: PASS on `010e957` (2026-12-22).** The earlier re-audit of `e0a191a`
  remains historical Partial (only doc finding 005 open). Its docs-only successor
  `010e957` is **Pass** (confirmation note
  `mis-sim-audit-cw-e0a191a/findings/competitive-wiring-2026-12-22-010e957.md`):
  `AUD-CW-2026-12-22-005` is closed, findings `AUD-CW-2026-12-20-001..007` and
  `AUD-CW-2026-12-22-001..004` remain closed, and no findings are open. Product code is
  identical to `e0a191a`; the 1172-test PostgreSQL gate, 13 guards and browser proof carry
  forward. No acceptance is self-awarded.
- QA-05 final acceptance remains external/user; no human pilot has accepted the 0.9
  competitive model yet.
- Production observation (read-only, 2026-12-22): build `994306e`; 0.9.0 registered;
  **Section D is active 0.9.0 round 1**; Sections A/B 0.8.0 active; C/S archived. The
  auditor did not register/bind Section D and this work did not touch production.
- **User confirmation (2026-12-22):** nobody has joined, played, or submitted in Section D,
  and it is not being shared with students at this stage. Replacing D with a fresh 0.9.0
  section after an authorized remediation deploy therefore has no data-loss or student
  disruption cost.
- Live Section D was created under pre-remediation `994306e`. Its persisted state lacks the
  new calibrated `incumbent_opening_scale` (loader falls back to legacy `0.78`) and retains
  the old persisted baseline snapshot. **Code deploy alone does not retrofit Section D into
  the remediated baseline semantics.** Plan on archiving/recreating it after deploy if clean
  remediation behavior is required.
- No mid-game rebinding of 0.8.0 Sections A/B/C/S; competitive model is not a neutral
  continuation of 0.8.0.
- Instructor-entered names other than the six company names intentionally get neutral
  portfolios and the generic caption.

## 6. Acceptance / decision record (recorded 2026-12-25)

- Audit report path / result: `mis-sim-audit-cw-e0a191a/findings/competitive-wiring-2026-12-22-010e957.md` — **PASS** (2026-12-22; finding 005 closed; no findings open)
- Release commit: `010e95788e55e3d3f863edd0f89301daacf141f4`
- Model semantics: [x] Accepted  [ ] Accepted with notes  [ ] Deferred
- Plant constants (1.4 / 2.9): [x] Accepted  [ ] Rejected  [ ] Deferred
- Calibration results (41/41): [x] Accepted
- Section D disposition: [x] Fresh section after deploy (Option C)
  [ ] Pause then fresh section  [ ] Deploy and continue D  [ ] Leave D as-is observation
- Fresh section use: [x] Continued demo/observation
- Deployment authorization (separate explicit step): [x] Authorized (2026-12-25)
- Decision owner / date: User authorization in builder session, 2026-12-25
- Notes/conditions: Deploy the exact audited commit `010e957`; archive the unplayed and
  unshared Section D; create a fresh 0.9.0 replacement section for continued demo/observation.
  Execution evidence is in the
  [release record](competitive-0.9.0-release-record-2026-12-25.md).
