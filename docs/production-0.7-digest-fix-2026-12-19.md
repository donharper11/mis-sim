# Production fix — 0.7.0 pack digest mismatch caused legacy-screen fallback

Date: 2026-12-19. Scope: production incident where the public student page for Sections
A/B/C kept showing the legacy React UI instead of the design-canvas screens, even though
each release was published with matching `version.json` and healthy API responses.

## Symptom and impact

- `deploy/deploy.sh --check` reported local/production/public in sync; `/api/health`
  returned `{"status":"ok"}` and `/version.json` matched the released commit.
- However, on production the student transformation endpoint
  `GET /api/instances/3/transformation` returned `{"enabled":false}` for Section C
  (`M2-301`) despite the instance being bound to `quellis_transformation` 0.7.0.
- `frontend/src/pages/Shell.jsx` only mounts `DesignScreen` when
  `transformation.enabled` is true; otherwise it renders the legacy AppShell/pages. That
  made the public site look like it had “reverted” to the old design after deployments.
- Production Sections A/B/C stayed on 0.7.0 round 1 active with 0 transformation results;
  no data was lost and the pack files themselves were untouched.

## Root cause

1. `GET /instances/{id}/transformation` resolves the instance's registered pack through
   `_runtime_pack`. That helper catches `RegistryError` and returns `None`, which makes the
   endpoint answer `{"enabled": false}` instead of surfacing the error.
2. Production registry row `quellis_transformation@0.7.0` has digest
   `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`.
   The API container computed `baf114c06031ddd39e86f22ed0a12528f8efc34e376885fd6c91169f6087e9f1`
   for the same on-disk pack and refused resolution with `RegistryIntegrityError`.
3. Canonical component comparison showed the transformation and runtime components were
   identical (`cdd0e46c…` and `c96ef633…`), but the parsed casepack JSON differed: the
   container included the optional 0.8.0 persona fields as `null`
   (`management_level`, `unit`, `function`, `communication_style`, `ground_facts`) while
   the local machine omitted them.
4. The 0.8.0 optional persona fields had been authored with Pydantic's
   `Field(exclude_if=lambda value: value is None)`. Local development/tests run
   **Pydantic 2.13.5**, which implements `exclude_if`; the production image pins
   **`pydantic==2.10.4`** in `backend/requirements.txt`, which does not. Under 2.10.4 the
   optional fields serialized as `null` in the casepack canonical JSON, changing the 0.7.0
   digest. The 0.8.0 pack was unaffected because every 0.8.0 persona has non-null roster
   metadata, so its digest matched (`2949fd8e…`).

## Fix

- Replaced the five `Field(..., exclude_if=...)` declarations in
  `backend/app/casepack/models.py`'s `PersonaContentV1` with a
  `@model_serializer(mode="wrap")` serializer that removes those optional keys when they
  are `None` (or absent). This works identically under Pydantic 2.10.4 and newer versions,
  including nested serialization through `Casepack.model_dump`.
- No pack files, registry rows or production section bindings were changed; the canonical
  digests stay:
  - `quellis_transformation@0.7.0`:
    `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`
  - `quellis_transformation@0.8.0`:
    `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`
- Added serialization guard assertions in `tests/test_transformation_inbox.py` for both
  direct `PersonaContentV1` dumps and nested `Casepack` dumps (0.7 optional keys absent,
  0.8 keys present).
- Verification now includes the transformation endpoint itself, not just health/version:
  production `/instances/3/transformation` must return `enabled: true` and the public login
  must render the design-canvas shell (Enterprise map navigation present, legacy shell
  absent).

## Verification evidence

- Local Pydantic 2.13.5 digests unchanged: 0.7 `76422d01…`, 0.8 `2949fd8e…`.
- Temporary Docker image built from the fixed backend with the production-pinned
  **Pydantic 2.10.4** produced both matching digests:
  [`findings/production-0.7-digest-fix-2026-12-19/pydantic-2.10.4-digests-after-fix.log`](../findings/production-0.7-digest-fix-2026-12-19/pydantic-2.10.4-digests-after-fix.log).
- Focused tests (`test_transformation_inbox.py`, `test_transformation_challenges.py`,
  `test_casepack_registry.py`, `test_simulation_content.py`): **33 passed**
  ([focused-tests.log](../findings/production-0.7-digest-fix-2026-12-19/focused-tests.log)).
- Full local gate (`make check`): **1044 passed, 49 skipped, all guards green**
  (details in [`findings/production-0.7-digest-fix-2026-12-19/`](../findings/production-0.7-digest-fix-2026-12-19/)).
- Before-fix component evidence:
  [local hashes](../findings/production-0.7-digest-fix-2026-12-19/local-component-hashes-before.log),
  [container hashes](../findings/production-0.7-digest-fix-2026-12-19/container-component-hashes-before.log).

## Deployment record (2026-12-19)

- Code release **`afba8c4`** was deployed with `deploy/deploy.sh`; the backend changed since
  `ac0390b`, so the script backed up the database and rebuilt the API container, then
  published the frontend. Release log:
  `live: local=afba8c4 production=afba8c4 public=afba8c4 api=200`.
- After the rebuild, the production container (Pydantic 2.10.4) computed the same digests as
  the registry:
  - 0.7.0 `76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3`
  - 0.8.0 `2949fd8e36ca2e6168f3b0f083c156bc7502845c0fc7a0b9441622c62456f6b1`
- Public `GET /api/instances/3/transformation` for `M2-301` (Section C, 0.7.0) returns
  HTTP 200 with `enabled: true`, round 1, budget `$1,500,000`, and `map` present (no 0.8-only
  blocks on this 0.7.0 section).
- The public design canvas is restored: the browser shows the design-canvas navigation
  (`Dashboard`, `Enterprise map`, `Debrief`, `Research`, `Strategy`, `IT infrastructure`,
  `Applications`, `Training`, `Rollout`, `Marketplace`, `Data hub`) and the public proof
  `prove_enterprise_map.py` against `https://mis-sim.camdani.com` passes
  (`enterprise map proof passed`).
- Public `/api/health` returns `{"status":"ok"}` and `/version.json` matches the release.
- Registry digests and production Sections A/B/C remain unchanged (0.7.0, round 1, active,
  transformation results 0). Evidence:
  [`findings/production-0.7-digest-fix-2026-12-19/production-verify.log`](../findings/production-0.7-digest-fix-2026-12-19/production-verify.log).
- The subsequent documentation/evidence commit is republished with
  `deploy/deploy.sh --if-changed` so repository HEAD and production stamps stay in sync.
