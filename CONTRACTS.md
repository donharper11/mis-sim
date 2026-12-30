# Field & API Contracts

> **For any session (human or agent) about to touch a field listed here: read this file
> first. Quote the relevant entry in your work. Do not infer the format from nearby
> code** — it may be one of the producers or consumers below that has the wrong end of
> the contract.

Canonical source of truth for cross-cutting fields that have drifted, or are likely to.
Kept short by design.

**Last updated:** 2026-10-06 — host scope0012 and host lifecycle/reset v1 (migration0013), rollout commands and current capital reads. Previous update: 2026-09-15 — production engine input contract v1: scoped entity access and verified credit-eligible repair assessments. Previous update: 2026-09-14 — scorecard contract revision 1: explicit event points, normalized bounded runtime perspectives, persisted partial-financial status and versioned evidence. Previous history: 2026-08-21 (catch-up rework: `capital_remaining` entry added — one home, `budget`, with `review`'s second home eliminated as a schema change, finding `1.3-001` / CG-6; earlier 2026-08-21: 1.4 closeout CR-001/CR-002: `PolicyDecisionState` — archetype absence is exclusion not error, policy overrides unsupported and raise when non-empty; `TeamState.policy_decisions[]` / `PolicyDecisionState` runtime-snapshot contract added, and `PolicyOption.options` consumer moved from prospective to live — 1.4 closeout; earlier 2026-08-21: `PolicyOption.options` / `.default` ordinal-ordering contract added — rework finding `1.1-RA-002`; prior: 2026-07-27 design-token two-tier contract and status badge scale — finding `0.3-013`).
Entries marked **PROSPECTIVE** are contracts declared in advance; convert to normal
entries with producer/consumer lists as code lands.

---

## `instance_id` — PROSPECTIVE

**Canonical:** `integer`, FK → `simulation_instance.instance_id`. Present on **every**
runtime table without exception. Never nullable.

**Rule:** every query that reads or writes game state filters on it. A query without an
`instance_id` predicate is a defect, not an optimisation.

**Why:** two sections may run different casepacks simultaneously. BECSR retrofitted this
and carries the standing note *"No data should ever leak between sections."*

**Verify:** `GOVERNANCE.md §5` instance-isolation canary.

**Host scope extension (20261006_0012):** `HostPlatformMember` has nonnull `instance_id`.
Host `(team_id, instance_id)` references Team `(id, instance_id)`; member
`(platform_id, instance_id)` references host `(id, instance_id)`. Both host and member
also directly reference `SimulationInstance` by `instance_id`. These host relationships
use `ON DELETE CASCADE`, preserving the original host deletion behavior; the historical
nineteen-table `RESTRICT` contract remains separate. API member writes derive `instance_id`
from authorized context; all member queries and ORM parent loads constrain it. Asset-key
assignment and lifecycle semantics are unchanged by this scope migration.

Verify: `check_host_scope_schema.py`, `test_host_scope_guard.py`,
`test_host_scope_migration.py` (SQLite and explicit disposable PostgreSQL), and
`test_host_scope_api.py`. Contract dispatch acceptance is recorded in
`handoffs/readiness-2026-10-06/contract-independent-review.md`.

## Host lifecycle and setup reset — v1, 2026-10-06

Host `created_round` and member `assigned_round` derive from the editable, locked
`SimulationRunV1.current_round`, not the display-level instance pointer. New hosts remain
pending with `activated_round=created_round+1`. First successful advancement promotes only
same-instance/team pending hosts with valid positive timing and activation no later than the
new run pointer, atomically with result/checkpoint/run. A final-round host stays pending:
completion does not open another round. Null/malformed timing and retired hosts do not change.
Only pending hosts in an editable run permit rename/member changes. This grouping metadata
never changes scoring, asset arrival or immutable result/checkpoint evidence.

Migration0013 repairs valid overdue pending status against matching scoped runs, including
completed runs. It changes status only; its downgrade is intentionally a no-op on status.
Timing arithmetic widens before addition so malformed INTEGER extremes cannot abort repairs.

Setup reset clears every scoped schedule, host, versioned simulation, historical round and
grading row; sets display round0 and clears start/completion timestamps; preserves identities,
pack binding/digest, settings and roster. PostgreSQL instance NO KEY UPDATE, schedule, then
run locks serialize cleanup. Manual advancement performs a final refreshed instance-lock/run
snapshot check: a reset that already removed its runs yields409 without restoring status.
The manual multi-team batch remains a sequence of independent team transactions.

Producers: `SimulationService.advance`, host API, reset service and migration0013.
Consumers: host/rollout UI, manual round-control reconciliation and scheduler.
Verify: `test_host_lifecycle.py` on SQLite and dedicated PostgreSQL, independent browser/API
and backend evidence linked from `docs/host-lifecycle-2026-10-06.md`.

## Round scheduling (M2.3)

**Canonical:** `round_schedule` is keyed by `(instance_id, round_number)` and stores
timezone-aware UTC `start_at`, `deadline`, `grace_period_minutes`, `auto_advance`, the
original `lock_reason`, and terminal timestamps. `round_schedule_team` is an immutable
participant snapshot joined by `(schedule_id, instance_id, team_id)`; its participant
rows are instance-safe and are deleted with the schedule. A team cannot be deleted
while a snapshot row references it.

**Service boundary:** `Scheduler` resolves the registered `RuntimePackV1` for the
instance tuple and verifies `simulation_instance.pack_digest` before calling the
production `SimulationService`. It never calls the legacy `RoundRunner`.

**Time and concurrency:** `Scheduler.tick(now)` and manual `lock_now(..., at)` /
`advance_now(..., at)` require an aware timestamp supplied by the caller. Only the CLI
entrypoint may read the clock. A due schedule is claimed in the database with a unique
worker token and a fixed 60-second lease; participant writes and lease clearing require
that token, and production lock/advance calls lock and verify that claim inside their
mutation transaction. A competing worker returns a deterministic busy/no-op result, and
an expired lease is reclaimable.

**Producers:** `backend/app/scheduling/service.py` and
`backend/app/scheduling/entrypoint.py` (**M2.3**).

**Consumers:** future instructor scheduling controls and round progression packets;
`backend/tests/test_scheduling.py` and `docs/scheduling-operations.md` verify the
contract.

## Authenticated bearer token

**Canonical:** JWT claims `{sub: string user.id, role: global User.role, section_id: integer|null, instance_id: integer|null, iat: integer, exp: integer}`. Every request validates the claims, then performs a live active-user lookup. Student and staff context is checked against the path section or instance before access.

**Transport:** `Authorization: Bearer <token>`; the browser stores the token only in session storage under `mis_sim.access_token`.

---

## `placement` — PROSPECTIVE

**Canonical values:** `on_prem` · `cloud` · `saas`. Lower snake case. Exactly these three.

**NOT:** `on-prem`, `onprem`, `On-Premise`, `On-Premises`, `hybrid`.

**On hybrid:** hybrid is **not a placement value.** It is a derived condition — a firm is
hybrid when its shared services hold more than one distinct placement. Never store it.

**Display:** UI labels come from the casepack (`placement_labels`), not from the stored
value. mis_lite used "On-Premise" while BECSR-lineage screens say "On-Premises"; neither
is the storage format.

---

## `capability.required_roles[]` — PROSPECTIVE

**Canonical:** array of bare role keys, lower snake case.
e.g. `["transaction_store", "order_app", "client_access", "network_path"]`

**NOT** display names. **NOT** catalog item ids — a role is filled by *any* catalog item
declaring that role in `roles_filled[]`.

**Consumers:** coverage scorer (set difference against the team's graph), Applications
screen slot renderer, casepack validator.

**Display:** slot labels resolve through the casepack's `role_labels` map. A student must
never see `wms_integration` on screen — see `GOVERNANCE.md §2.1`.

---

## `entity.level_of_detail` — PROSPECTIVE

**Canonical:** a controlled vocabulary defined per casepack, ordered coarse → fine.
e.g. `["daily_store_total", "order_header", "order_line", "individual_transaction"]`

**Rule:** comparisons are **ordinal**, not string equality. A capability requiring
`order_line` is satisfied by anything at that level *or finer*.

**Never** call this "grain" in student-facing text. Business language: *"you can see
daily store totals — not individual baskets."*

---

## `PolicyOption.options` / `PolicyOption.default`

**Canonical (`options`):** an **ordered, ordinal** list of snake_case state keys — a policy
switch's value vocabulary.
e.g. `data_retention: [indefinite, standard_period, minimal]`

**Order is meaningful.** **Index 0 is the least constrained / most permissive** state; each
higher index is **progressively more restrictive**. The ordinal *distance* between two
indexes is a real quantity consumed downstream — the alignment scorer measures the distance
between a team's chosen index and a stakeholder's ideal index (see Consumers). As of the
2026-08-21 1.4 closeout the scorer reads it (live); the `PolicyDecisionState` runtime
snapshot it reads is a separate entry below.

**NOT** an unordered set, and **NOT** strict-first. Listing the permissive value anywhere
but index 0 contradicts this contract. `staff_monitoring` runs the **same** direction as
every other switch: its index-0 permissive end is `untracked` (low surveillance), and "more
constrained" means the firm watches its own people more (`design/07 §3.5a`). That is the
ordering applied to a switch that constrains people rather than data — not an exception.

**`default`:** the single state a team holds by **not deciding** — where the pack starts a
team. When `options` is non-empty, `default` **must** be a member of it — enforced at the
model (`PolicyOption.default_is_a_declared_option`; a pack whose `default` is outside its
own `options` fails to load). `default` may sit at **any** index, not only 0: a pack may
legitimately start a team already compliant.

**`default` is NOT `obligation_rules.permissive_value`.** Frequently the same string, but
distinct concepts in distinct files:

| | Lives in | Means |
|---|---|---|
| `default` | `policies.yaml` | **where a team starts** — the position held by not deciding |
| `permissive_value` | `obligation_rules.yaml` | **what obliges** — the position that leaves an obligation open |

When `default == permissive_value` the pack **starts permissive** (the obligation is open
from round 1 until a team moves the switch). When they differ the pack **starts compliant**
and a team must actively choose the exposure. Both are valid, deliberate authoring choices.
`permissive_value` should name a member of the policy's `options`.

**Invalid / ambiguous shapes:**
- `default` set but not a member of a non-empty `options` → **rejected at load** (model
  validator).
- `options` present but **not ordered permissive-first** → loads, but is a **content
  defect**: alignment distance is then measured on the wrong axis. Not yet caught by the
  validator — author permissive-first.
- `permissive_value` naming a state absent from that policy's `options` → points at nothing;
  validator check deferred to **1.2**.
- Both fields omitted → the **legacy shape**; the policy loads exactly as before either
  field existed (every pre-1.3 pack).

**Producers:** `backend/app/casepack/models.py` (`PolicyOption`); pack `policies.yaml`
(`backend/packs/riverside_grocery/policies.yaml` authors all six switches permissive-first).

**Consumers:** the loader (order-preserving, live today); the alignment scorer (**1.4**,
**live** as of the 2026-08-21 closeout — `backend/app/engine/management.py`
`policy_switch_alignment` consumes the ordinal distance between a team's chosen index and a
stakeholder's ideal index via the asymmetric formula in the 1.4 closeout §5.3a; see
`PolicyDecisionState` below for the runtime snapshot it reads); the validator's
`permissive_value`-in-`options` check (**1.2**, pending); the Security screen (**4.3**, will
render switch positions in order).

**Why it matters:** without an order a stakeholder's ideal can only be matched exactly, so a
team stricter than asked would score identically to one that ignored the ask — not a
defensible model of preference (`design/07 §3.5b`, ruled 2026-08-18). Its only sibling
per-pack vocabulary, `entity.level_of_detail`, is ordinal for the same reason.

---

## `TeamState.policy_decisions[]` (`PolicyDecisionState`)

Added by the **1.4 closeout** (2026-08-21). The immutable snapshot of the team's
information-policy switch selections that the scorer reads.

**Canonical:** a tuple of `PolicyDecisionState(policy, selected, actively_decided)`.
`policy` is a `PolicyOption.key`; `selected` is one of that policy's ordinal `options`
(a machine key, never prose); `actively_decided` is whether the team committed a choice
this round — including deliberately **retaining** the authored `default`, which is a
managed decision and is distinct from never opening the screen.

**Null path:** a pack policy absent from the tuple resolves to its `default` with
`actively_decided=False`. A policy with options but no default cannot resolve and raises.

**NOT** a place to encode strictness — strictness is `options` ordinality. **NOT** neutral
when empty: an untouched switch floors `policy_discipline` at `0.25` (closeout decision 7).

**Producer:** a runtime table owned by **1.6 / 2.x** — **deferred, not yet built**; when it
lands it carries `instance_id` like every runtime table. Until then the seed builder
(`backend/seeds/riverside_r3.py`) constructs the snapshot in pure Python.

**Consumer:** the **1.4** scorer — `management.policy_switch_alignment` and
`management.policy_discipline` (live as of the closeout). The scorer receives the snapshot;
it performs no I/O (invariant I2).

**Invalid / raises (`ValueError`, closeout decision 9):** a duplicate runtime decision for
one policy; an unknown `policy`; a `selected` outside the policy's `options`; a missing
default needed by the null path; a preference `ideal_posture` outside a policy's options;
and a **non-empty `preferences["policies"].overrides`** list (see below).

**Archetype presence (CR-001):** a stakeholder whose archetype has a policy-preference row
is scored; one with no row is **excluded** from the alignment denominator — no neutral row,
no weight — and this is **not** an error. The scorer does not classify absence as "known" vs
"unknown"; stakeholder-archetype vocabulary is validated upstream by **E08**
(`check_archetypes` against `checks.py ARCHETYPES`), so an off-vocabulary archetype cannot
reach a validated pack.

**Policy overrides (CR-002) — NOT consumed, unsupported.** `PreferenceDefaults.overrides`
exists on the `policies` domain but has no defined shape or precedence contract. The scorer
**raises** on a non-empty list rather than parsing, guessing, partially applying, or silently
ignoring it. Empty (`[]`) is the only supported state. Defining the typed override shape,
targeting, precedence, duplicate/conflict handling, validator coverage and scorer
consumption is a named future owner — `findings/OPEN-REGISTER.md` item *policy-preference
overrides*.

---

## `capital_remaining`

**One home, and it is `initial_state.budget.capital_remaining`.**

**Canonical:** `integer`, `>= 0`, on `RoundBudgetState` (`backend/app/casepack/models.py`).
It is the round's remaining capital, and it is the figure the capital strip at the top of
every screen displays.

**Derivation — the value is not free.** `capital_available - capital_committed`, both read
from `initial_state.review`. The validator's `E14` enforces it with **zero tolerance**: an
authored figure that contradicts the derivation is an error, not a rounding note.

**NOT** a field on `ReviewState`. It was one until the catch-up rework of 2026-08-21, and
that was one fact with two schema-required homes derived from the identical expression —
`SPEC_PROTOCOL §3`, *"never introduce a second home for the same state … prefer elimination
over reconciliation"*. A pack that still authors `review.capital_remaining` now **fails to
load** (`StrictModel` forbids extra keys), which is the intended migration signal: delete
the line, the value has not changed.

**A review block that needs the figure computes it** from the two fields it already
carries — `capital_available - capital_committed` — as `app/casepack/seed.py` and
`scripts/harvest_readback.py` do.

**Producers:** pack `pack.yaml` `initial_state.budget`.
**Consumers:** `E14` (`validate.py` `_derivations`), the seed reporter
(`app/casepack/seed.py`), the `I7` read-back (`scripts/harvest_readback.py`). No engine or
scoring path reads it.

**Standing conflict, declared not resolved:** the derived round-3 figure is `46000`;
**16 of the 18 Phase 0 mockups display `$44,000`** and two display both. `harvest_readback.py`
prints this as a *declared conflict* rather than reconciling it. Register item `B14`, ruled
**ACCEPT — superseded**: Phase 3 rebuilds those mockups and no engine path reads them.

---

## `decision_line.category` — PROSPECTIVE

**Canonical:** fixed enum shared by engine, UI, and every scorer.

```
platform_service · application · integration · lifecycle
training · process_redesign · communication · staffing
governance · policy · event_response · capital_request
```

**Why fixed:** portfolio discipline, the Run/Grow/Transform mix, and the maintenance
floor all aggregate on this. A new category added on one side silently breaks three
scorers.

**Adding a category requires:** an entry here, a version bump, and a stated effect on
each scorer that aggregates it.

---

## `signal.cleared_by[]` — PROSPECTIVE

**Canonical:** array of action-type keys, matched **exactly** by the responsiveness
scorer.
e.g. `["scale_node", "add_node", "move_to_cloud"]`

**Match key:** the action type, not the decision category, not the catalog item.

**Why this matters:** signal responsiveness is computed by asking whether a *resolving*
action was taken between `first_shown_round` and `fire_round`. A mismatch between the
key the UI writes and the key the watch rule declares silently produces a
responsiveness score of zero for a team that did everything right.

**Validator must check:** every `cleared_by` entry resolves to a real action type.

---

## `strategy.capability_weights{}` — PROSPECTIVE

**Canonical:** map of `capability_key → numeric`, summing to `1.0` per strategy.

**Validator must check** the sum, per strategy, to 3 decimal places. mis_lite's
equivalent (`component_strategy_fit.fit_multiplier`) was un-normalised multipliers
around 1.0 — a different scheme. **Do not mix the two.** Harvested multipliers are
converted on ingest, not stored raw.

---

## Casepack identifiers — PROSPECTIVE

**Canonical:** `pack_key` is lower snake case and stable forever
(e.g. `riverside_grocery`). `pack_version` is semver.

**Rule:** engine code **never** branches on `pack_key`. Enforced by the Phase 6 gate and
by the falsification check in `SPEC_PROTOCOL.md §4`.

---

## Design tokens — two-tier — PROSPECTIVE

Canonical: components reference SEMANTIC ROLES only (`--surface-page`, `--text-muted`,
`--status-danger-bg`). Never primitives (`--p-slate-100`, `--p-navy-900`), never raw
values.

Roles resolve to primitives in exactly one step. A role defined as another role is a
defect — it reintroduces the aliasing this replaced.

Producers: `frontend/src/styles/theme.css` — the only file that may declare either tier.
Consumers: every component, every mockup.

Adding a role: entry here + spec change. Adding a primitive: `theme.css` only.

---

## Status badge scale — PROSPECTIVE

**Canonical: four values, four DISTINCT role tokens.** Used by every screen, and the
acceptance contract for module 0.5's `StatusBadge`.

```
Complete          --status-ok-bg / -text / -marker        green    done, nothing needed
Partly done       --status-info-bg / -text / -marker      blue     underway, on track
Needs attention   --status-warn-bg / -text / -marker      amber    action needed this round
Not started       --status-neutral-bg / -text / -marker   grey     nothing here yet
```

**NOT** `Partly done` sharing `--status-ok-*` with `Complete`. That was finding `0.3-013`:
a capability at 25% realised and explicitly throttled carried the same green as one at
5/5, so colour-scanning could not distinguish them.

**Signal severity is a SEPARATE scale** and must not be conflated:
`Critical → --status-danger-*` · `Warning → --status-warn-*`. An item's *status* and a
signal's *severity* answer different questions.

**Rule:** every status-bearing item shows a badge. An item with a status and no badge is a
defect — inconsistent application is how `0.3-013` hid.

---

## Selected state — PROSPECTIVE

**Two named patterns. No third.** The earlier version of this entry named tokens without
naming a grammar, and three files each invented one — finding `0.4-001`. A contract that
specifies a palette is not a contract.

**Which pattern applies is determined by the option's shape, not by the author's taste.**

### Pattern A — option row
*A list of mutually exclusive choices, each a single line of text.*

```
selected     ● label · detail          --text-primary · marker --action-primary
unselected   ○ label · detail          --text-secondary · marker --border-default
disabled     ○ label · reason          --action-disabled-text, reason stated
```

Filled and hollow circle glyphs, `●` / `○`. Applies to: Services tiers, Rollout mix
(training · process · communication), Challenges rationale tags, any radio-shaped choice.

### Pattern B — option card
*Choices carrying more than one line — a price, a lead time, a warning.*

```
selected     2px --border-focus outline · --surface-row-highlight fill · check mark
unselected   1px --border-default · --surface-card
disabled     --action-disabled bg · --action-disabled-text · reason stated on the card
```

Applies to: Strategy options, the wizard's deployment modes, Fund/Defer/Reject.

### Rules

1. **One line of text → Pattern A. Multiple lines → Pattern B.** No judgement call.
2. **A choice with no visible selection is a defect** — findings `B9`, `0.3-025`.
3. **A commit action stays disabled until every required choice has a selection**, and
   states why. `--action-disabled` / `--action-disabled-text`.
4. **Where the mockups and this entry disagree, this entry wins.** The 0.3 and 0.4 mockups
   predate it; module 0.5 implements the contract, not the files.

---

## Row opens detail — PROSPECTIVE

**Canonical:** in any table whose rows open a detail view, the row carries a visible
affordance — a trailing chevron plus `--text-link` on the first cell, and a hover state
using `--surface-row-highlight`.

**Rule:** a clickable row that looks unclickable is a defect. Found as `0.3` finding
**B3** — nothing on the Components table signalled that a row opened anything.

---

## Harvested mis_lite content — NOTE, not a contract

- Every mis_lite table carries a `trialNNN char(1)` column, uniformly `'T'`. It is a
  software-migration carryover. **Drop on harvest. Never model it.** BECSR's `CLAUDE.md`
  carries the same instruction for the CSR database.
- mis_lite `component_types_master` (45 rows) is a **Chapter 5 vocabulary list**, not a
  parts list. Only ~19 entries are buildable catalog items; the rest are concepts and
  belong in curriculum reference, not the catalog. See `design/01-mis_lite-harvest.md §3`.

---

## `WatchRule.metric` / the `METRICS` registry — LIVE (1.5, `app/engine/metrics.py`)

**Canonical:** `metric` is one of a **closed five-key vocabulary**: `capacity_utilisation` ·
`rollout_without_support` · `missing_identity_access` · `availability_shortfall` ·
`data_coverage_gap` (`1.5 spec.md:107-110`). Each resolves through an engine `METRICS` registry
to a pure function `metric(state: TeamState, pack: Casepack, rule: WatchRule) -> float | bool`.

**Rules:** threshold metrics return `float`, presence metrics return `bool`. Threshold
comparison is **strict `>`** (exactly-at-threshold does not raise). A metric measuring a
property of an existing serving path returns `0.0` (no raise) when the capability has no path
or non-positive capacity — "no path" is a coverage failure, not an operational signal. Stored
`value` rounds to 4 dp; comparison runs on the unrounded float. An **unknown metric key raises
`UnknownMetricError`** — it never evaluates false (`1.5 spec.md:110`).

**NOT** a free string the engine silently ignores; **NOT** clipped to `[0,1]` (utilisation can
exceed 1.0 — over-saturation is the point, distinct from 1.4's clipped `capacity` sub-factor).

**Formulas frozen in** `handoffs/1.5-event-signal-engine/contract-spec.md §4`.
**Producer:** the 1.5 engine (metric functions). **Consumer:** the watch-rule evaluator + ledger.

---

## `LedgerSignal` — the signal ledger row — LIVE (1.5, `app/engine/ledger.py`)

**Canonical:** a frozen record `{key · episode_id: int · capability · metric · metric_kind ·
value: float · severity · status ∈ {open,cleared,fired} · first_shown_round: int ·
cleared_round: int|None · fire_round: int|None · cleared_by: tuple · was_actionable: bool ·
cheapest_fix_when_raised: int|None}` (`1.5 spec.md:135-141` + `episode_id`).

**Episode identity is `(key, episode_id)`.** History is **append-only and immutable**; a re-raise
of a cleared condition opens `episode_id + 1` and never overwrites a prior episode
(`1.5 spec.md:105-106`). `lead_time = cleared_round − first_shown_round`, and `cleared_round` **is**
the round the resolving action was locked (reconciling `design/02:62`'s two-timestamp pair).

**The 1.4 scorer does NOT read `LedgerSignal` directly — it reads the projection.** The 4-field
`SignalState(key, capability, actionable, acted_before_fire)` (`state.py:104-109`) is frozen as a
projection: `actionable = was_actionable`; `acted_before_fire = cleared_round is not None and
(fire_round is None or cleared_round <= fire_round)`. **A timely clear that PREVENTS a fire
(`fire_round is None`) is the MOST responsive case and IS credited** — the earlier
`fire_round is not None`-required form gave it no credit and drove the pin to `0.0` (1.5
contract-spec CC-A-001). A clear *after* fire earns nothing (O3). This seam keeps the 1.4 pin
(`test_engine_scoring.py`: tech `0.792458`, org `0.496349`, mgmt `0.752292`, realised `0.295903`)
byte-identical: the seeded R1–R3 history projects to `acted=1 / actionable=3 → 0.333333`.

**Producer:** the 1.5 engine (pure output). **Consumers:** the `SignalState` projection → 1.4
scorer; persistence → 1.6 (`signal` table, `1.6 spec.md:103`).

---

## `signal.cleared_by[]` — historical clearing-price lookup — extends the entry above (1.5)

The generic price/funds lookup below remains the compatibility path when
`TeamState.repair_assessments` is absent. Production inputs v1 use the separately described
verified credit-eligible assessments; action matching and its original timestamps remain
the same in both paths.

The existing `signal.cleared_by[]` entry covers the responsiveness match. **1.5 adds the price
lookup** for `cheapest_fix_when_raised` / `was_actionable` (O1): `cleared_by` action-type keys
carry **no price** (`checks.py ACTION_TYPES`). The cost is the **minimum, at the raise round,
among the EFFECTFUL pack options performing any listed action type for the signal's capability** —
`scale_node`/`add_node`/`move_to_cloud`/`upgrade_component` → cheapest `catalog.deployment_modes.capex`
(a `saas capex 0` mode is effectful — zero capex, real effect);
`add_training` → cheapest `training_options.cost` **where `coverage > 0`** (**the `training.none`
`cost 0 / coverage 0` option is EXCLUDED** — it trains no one, `catalog.yaml:58,80`; 1.5
contract-spec CC-A-002); `add_service_tier` → `platform` tier cost; `add_policy` → `policies.cost`;
`redesign_process` → `process_option.cost` when non-null; `retire_component`/`fund_response`
→ 0 / event-option cost. **Ties** collapse under `min`; **no effectful candidates** → `None` and the
signal is excluded from the responsiveness denominator. **Which committed action clears which signal**
is decided by `TeamState.action_history` (`ActionRecord`: type, `locked_round`, capability/target,
cost): a match requires `action_type ∈ cleared_by`, capability match, and
`first_shown_round ≤ locked_round ≤ round`. `was_actionable` is TRUE if `cheapest_fix_when_raised ≤
available_funds_by_round[r-1]` in **any** round the signal was open — `available_funds_by_round` is
*remaining* capital (committed spend already deducted, `pack.yaml:612`). **Producers:**
`action_history` / `available_funds_by_round` — 1.6 round evolution. **Consumer:** the 1.5 clearing +
actionability computation (LIVE, `app/engine/ledger.py`: `cheapest_effectful_fix`,
`matching_clear_actions`, `was_actionable`).

---

## Outage-duration constants — NEW (1.5 engine + 1.1 schema)

**Canonical:** `duration_hours = round(base_rto_hours(node) × failover_factor × staffing_modifier, 1)`.

- `base_rto_hours` — a `CatalogItem` field (`models.py`; folded into the 1.5 engine build per
  GOVERNANCE §6.3, was owner 1.1), hours, `gt=0`, default `None`; engine default `8.0` if absent;
  exact values `TODO: calibrate` (**1.7**). `Capability.agreed_availability` (`gt=0, le=1`, default
  `0.99`) lands in the same schema step for `availability_shortfall`.
- `failover_factor` = `1.0` if a `failover`-kind edge yields a surviving path for the affected
  capability after node removal, else `no_failover_multiplier` = **`3.0`** (NEW engine constant,
  `TODO: calibrate` 1.7).
- `staffing_modifier` = `1.0 + max(0.0, load_fte/staff_fte − 1.0)` (G1, `design/04:33-39`; NEW
  formula — G1 states only the direction). `staff_fte == 0` → `UNDERSTAFFED_MULTIPLIER = 4.0`.

**NOT** authored per event (I6 forbids authoring blast radius/duration results); computed from
graph + staffing. **Producer:** the 1.5 engine (LIVE, `app/engine/events.py`: `outage_duration`,
`failover_exists`, `failed_node`; constants `NO_FAILOVER_MULTIPLIER=3.0`,
`UNDERSTAFFED_MULTIPLIER=4.0`, `DEFAULT_BASE_RTO_HOURS=8.0`). **Consumer:** 1.6
`RoundResult.events[]` (`1.6 spec.md:141`). Frozen in `contract-spec.md §8`.

---

## `EventOutcome.scorecard` / `RoundResult.payload.scorecard` — LIVE, scorecard contract v1

Event deltas use signed integer **scorecard points on a 100-point headline**, on the
closed keys `financial`, `customer`, `internal_process`, `learning_growth`. One point
equals `0.01` in a runtime perspective. Omitted delta map defaults to `{}`; missing
dimensions contribute zero. Explicit null, unknown keys, bools, strings and floats
(including integral floats) are rejected. Values and aggregate division by 100 must
be finitely representable; overflow is invalid, not a clipped endpoint. `revenue_loss`
remains a separate money field, never an automatic scorecard adjustment.

The runtime `scorecard` contains exactly four finite 0–1 numbers. Per dimension:
`round(clamp(engine_base + sum(current_fired_event_points)/100, 0, 1), 6)`. Aggregate
before conversion and clamp once; no strategy reweighting or compounding. Base values
must already be finite and in 0–1; do not repair invalid bases. Duplicate event records
are invalid. No event mutates the pure scorer's Tech/Org/Mgmt or firm score through
this reporting adjustment.

**NEW `payload.scorecard_meta`:** `{version: 1, score_unit: "fraction",
event_delta_unit: "scorecard_points", financial_partial: bool, base: four-number map,
event_delta_points: four-integer map}`. Version/unit values are fixed for v1. `base`
and `financial_partial` copy the engine output; totals derive from current fired-event
evidence and include zeros. The final map is authoritative; metadata reconciles by
the equation above and is immutable alongside it. Current Financial scoring remains
the strategic-alignment/portfolio-discipline proxy, marked partial even when cost
ledgers are present. Full Financial scoring remains separately owned by M4.

Producers: `casepack.models.EventOutcome` validates authoring;
`engine.rollup.BalancedScorecard` produces base/status;
`round.runner` validates, converts once and persists the final map/evidence. Consumers:
the JSON `RoundResult` row and calibration report/digest; future readers must check
metadata version before interpreting its semantics. Runtime pack outcomes are checked
before round writes; derived output is checked before result/ledger publication.
Unknown model vocabulary uses E18; numeric load-error diagnostic refinement remains
OS-D1/M2. No new validation code or label vocabulary is introduced.

Compatibility: missing metadata means an unversioned historical result, with unknown
persisted units/status. Never rescale, infer complete Financial scoring, or backfill
metadata on read. New results use v1. This version is independent of casepack
schema_version 1, whose valid integer event maps remain compatible while permissive
coercions/unknown keys are now rejected. `InitialState.scorecard` is separate authored
0–100 context and is unchanged; `TeamScore.record().balanced_scorecard` is unchanged.
Full calibration digest changes are expected and recorded beside, never over, old
evidence. See `handoffs/recovery/scorecard-contract/spec.md` for null/error cases.

**Changelog — 2026-09-14:** Scorecard contract v1 added by recovery/scorecard-contract; valid pack bytes and historical result payloads unchanged.

---

## `ArchNode` runtime inputs — LIVE, engine input contract v1

**M1 engine inputs v1.** ArchNode may carry an immutable
`capacity_by_capability` mapping and positive finite `base_rto_hours`. An absent capacity
map preserves historical scalar throughput. A present map forbids scalar throughput;
finite nonnegative entries are unit-specific ceilings, zero is an outage, and None or an
omitted key means no ceiling for that capability. Graph, technology, metrics and event
bottleneck consumers must pass capability context for mapped nodes. The runtime projection
is the sole production producer and validates pack capability keys. Explicit RTO wins;
absence retains historical catalog-key lookup and8-hour fallback. One physical node keeps
one placement/failure identity. This adds no scorecard-v1 field or scoring formula.

The planned Simulation v1 projection will produce these fields; P0 implements only their
engine boundary. Construction copies the capacity mapping and refuses malformed containers,
keys, booleans, nonnumeric, nonfinite, negative or overflowing values. Explicit RTO also
refuses zero. Mapped-path queries without capability context raise ValueError; a supplied
capability absent from a map has no ceiling. Existing scalar snapshots remain compatible.
Producer/consumer cases and checks are frozen in
[the P0 specification](handoffs/recovery/decision-evolution/engine-inputs/spec.md).

**Changelog — 2026-09-14:** Engine input contract v1 adds optional unit-specific capacity
and explicit physical-node RTO. Historical complete 24-result payloads and scoring pins
are unchanged; Simulation v1 producers remain a later M1 packet.

---

## `TeamState` production inputs — LIVE, production engine input contract v1

**Production engine inputs v1.** Optional TeamState entity_access grants expose one
original source-owned entity to one declared receiving capability through a mandatory
live receiver/integration path. Ownership, roles, serves, currency membership and physical
identity remain original. Per-entity access provenance lives at
TechResult.evidence.data_adequacy.entities[entity].access_via under this packet's exact
sorted/valid-grant/production-empty/legacy-omitted contract. Serving capacity, SPOF, blast and failover queries use the same
exclusions, so receiver failure cannot be bypassed by an unrelated physical shortcut.
Optional repair_assessments replace legacy generic actionability estimates only for
production. A verified candidate has real effect/price/horizon/affordability evidence;
unassessed means no candidate verified in the bounded catalogue, not no repair exists.
Episode initial quotes/timestamps remain frozen, and later verified opportunities update
only current/persistent actionability. Absent optional inputs preserve exact legacy24
results. Simulation projection/consequence preparation are sole production producers.

P0b implements these immutable engine inputs and their graph/ledger consumers. Simulation
projection and consequence preparation remain planned M1 producers. Each repair candidate
must also qualify under the original watch's clearing-action vocabulary and commitment
window. A physical repair without that eligibility is excluded from the assessed minimum;
the production producer will report it separately. Structural engine validation does not
replace verification of candidate commands and live content by those producers.

The complete record shapes, strict exclusions, per-entity evidence, current assessment
coverage, frozen episode quotes and compatibility cases are defined in the
[P0b specification](handoffs/recovery/decision-evolution/production-inputs/spec.md).
No new scoring formula, physical ownership rule or scorecard-v1 field is introduced.

**Changelog — 2026-09-15:** Production engine input contract v1 adds optional immutable
entity access and verified credit-eligible repair assessments. Absent-input historical
payloads remain unchanged. The production transition and candidate generator remain M1 work.

---

## Rollout draft projection — 2026-10-06

`RolloutTeamOut.selected_commands` is a list of the current team's persisted strict
`CommandV1` payloads, or `[]` without a sheet. It is scoped by authorized instance/team.
It describes draft choices; deployment adoption/trained counts still describe the latest
checkpoint. `replace_categories` continues to replace an entire named category. A client
editing one application must preserve other assets' commands in that category, and preserve
other business units' communication commands. Revision and lock checks remain mandatory.
There is no arbitrary `budget` field on train/set_process/communicate; costs are authored
options consumed by the existing reducers. Rollout capex/opex metadata are catalog placement
prices, not a claim about historical paid or config-adjusted costs.

Producer: `api/runtime_rollout.py`; consumer: `components/RolloutSlider.jsx`.
Readiness tests and browser proof are in `tests/test_rollout_runtime_api.py` and
`frontend/tests/readiness-proof.mjs`. No engine score or command shape changed.

## Dashboard current capital — 2026-10-06

For an active modern run, dashboard `capital_remaining` is the current-round capital after
its grant and saved commitments, computed by `SimulationService.read_budget` through the
same `prepare_effects` reducers as Review. It is not simply the previous checkpoint's closing
balance. Completed runs retain their closing balance; absent runtime evidence remains null.
Budget reads validate scope, pack/checkpoint digest and command payloads and do not enumerate
repair candidates, write state or produce scores. The browser proof reconciles it to Review;
the service regression verifies parity and no full-preview call.

## Instructor start and runtime generation — 2026-10-07

`GET /api/instructor/instances/{id}/start-readiness` returns scoped advisory eligibility,
registered `{key,label}` strategies, `{team_id,name,student_count}` teams, pinned digest and
blocked reasons. `POST .../start` requires `confirm_instance_id`, `expected_pack_digest` and
exactly one `{team_id,strategy_key}` per current team. No strategy defaults. Owner instructor
or admin only. Server eligibility, initialization and activation share one transaction;
start creates only run/checkpoint0/sheet1 per team. Repeat/non-setup start conflicts409;
invalid authored choice on eligible setup returns422. Preserve scoring and the authored horizon.

`SimulationInstance.started_at` identifies a started generation. Production mutation callers
capture it at request/operation entry and pass `expected_started_at` into SimulationService
patch/lock/reopen/advance. Compare a fresh scalar value under the run lock before mutation,
normalizing naive/aware UTC. ExplicitNone is an expected pre-start generation; it is distinct
from the omitted legacy-call sentinel. Do not acquire an instance row lock while holding a
run lock. Metadata written after a service transaction needs its own generation fence.
Start/setup mutations lock section→instance; reset locks instance→schedule→run. SQLite uses
scoped no-op updates for writer reservation where PostgreSQL uses row locks.

Mismatch is `round_state/generation` (HTTP409 for manual APIs); scheduler records a controlled
failure without changing the replacement generation. This protects in-flight requests only;
new requests from stale tabs require separately owned client tokens (READY-START-CLIENT).
Producers: instructor/platform services, runtime mutation APIs, Scheduler. Consumers:
SimulationService, host metadata guard, scheduler/review publication and InstructorSetup.
[Accepted contract](handoffs/readiness-2026-10-06/instructor-start-contract.md).

## How to add an entry

Add when a field is consumed in more than one place and its format could plausibly be
guessed wrong. Include: canonical format, explicit NOTs, producers, consumers, and why
it matters. Keep it short — this file only stays useful if it stays readable.

## Optional invoice catalogue · v1 through v3

* Instructor start readiness adds `invoice_pilot_available` when the case supports the profile. Start accepts optional strict boolean `invoice_pilot`, default false. The existing start transaction pins `settings.operations_profile` to `invoice_operations_v3` when selected. Stored `invoice_operations_v2` sections retain supplier credit without receipt queues. Stored `invoice_operations_v1` sections retain immediate settlement. New starts clear any copied selection unless explicitly reselected. Standard sections omit the pin. Closed competitive state must match the configured profile on reload.
* Pilot transformation views use `options[].allowed_addons`. An empty array permits no add-ons. Absence retains standard need exclusions. The server enforces positive add-on levels, product eligibility and live prerequisites independently. `competition.payables.dictionary` carries versioned field and system definitions only. No SQL schema migration.
* See [pilot guide](docs/invoice-pilot.md) and [design checklist](design/20-operational-data.md). The existing K15 definition applies to newly processed lots only.

* In v2 and v3, the existing transformation sheet accepts at most one `model_ap_transfer` with `choice` equal to `kingdee` or `custom_erp`. It authorizes the profile’s verified mapping to a different live ERP. Omit the command to defer or cancel before lock. The server derives the source, fixed scope, fee and mapping from the team state. Revision and lock rules apply.
* `competition.payables.register` projects the current team’s open items, cost, planned destination and read-only trials. Its history in `periods[].credit` includes opening, recognized, closing, payments, supplier controls, owner and optional transfer evidence. Money is USD cents. In v2 and v3 `settled` means payments actually made that round. [Rules and walkthrough](docs/invoice-transfer.md).

* In v3, `model_ap_transfer.target` selects `onprem` or `cloud` for custom ERP. Required when both are live, inferred for a single live host and refused for managed ERP. The optional `model_ap_route` uses `choice` equal to `auto` or `manual`. One command per sheet, effective on close, retained until changed. Omission retains the last closed choice. No SQL schema change.
* `register.delivery` projects live hosts, selected and planned hosting, route preference, connector availability and pending count. Each closed `periods[].delivery` reports actual route, host, queue movements, last complete rounds, recovery and delivery minutes. Rows add `window`, `receipt_path`, `interruption` and `extra`. Retry time is included once in period minutes, separately from new invoice rows. [Receipt rules and scenarios](docs/receipt-delivery.md).

## Company history · schema 1

* Invoice profiles v3 through v9 expose this read model. Under `/api/instances/{instance_id}/transformation/company-history`, GET the base path for a snapshot or GET `/export` for a download. Both accept optional `team_id` and `through_round`. Resolve access afresh through the platform instance and team dependencies. A student may only request their active enrollment's team. Authorized staff must select a team when there are several. Omission of the round selects the team's latest committed close, including the last round after completion. Round zero returns the handover with `opening: true` and a `basis` note. The case, original strategies and roster determine the inherited records and reference measures. The opening tables defined in `company_opening.py` are separate from closed transactions. The no-decision dashboard benchmark does not seed stock, cash, receivables or payables. No data from pending sheets or a section clearing awaiting this team's advance.
* The response has `schema_version`, opaque `snapshot_id`, inclusive `through_round`, `tables` and `controls`. Each table has `key`, `label`, `columns`, `row_count` and `rows`. Controls contain total `invoice_count`, cumulative `paid_cents` and closing `closing_cents`. The ID binds versioned visible content to section, instance, team, start time and pack digest. An old close is reproducible after later closes. The ID provides no access rights.
* The column contract is `app/transformation/company_history.py::COLUMNS` and the display names are in `company_snapshot.LABELS`. Tables are `events`, `invoices`, `payments`, `receipt_history`, `round_results`. A document or event ID is local to the authorized run and team. Preserve as text. Hyphens become underscores, with literal underscores escaped first. Amounts use USD cents, quantities thousandths, minutes whole numbers and proportions 0–1. Null means unavailable or inapplicable. Treat omitted CSV values as null. Event order within a round is derived, with no invented timestamps. See [grains and examples](docs/company-lab/history.md).
* Export requires `snapshot_id`. Supply the same round and team to reproduce a selection. Supply `table` for one UTF-8 CSV. Omit it to receive a ZIP with one CSV per table, including headers for empty tables, plus `manifest.json` with snapshot metadata, controls and per-file name, columns, count and SHA-256. Formula-like text is quoted with a leading apostrophe. Search and pagination are local. All rows for the selected snapshot are exported. The server rechecks the selection and snapshot at download time.
* 401 for missing authentication, 403 for mismatched or inaccessible team/section, 404 for unsupported profile, 409 for missing selection or run, future close, unreconciled records or stale snapshot, 422 for invalid parameters including negative round and unknown table. Successful responses use private, no-store caching. The student transformation endpoint omits the former internal `competition.section_state` field in all competitive profiles. Its history reads are bounded by the team's advanced round. Competitive comparisons remain available through the existing summaries. No change to persisted round data or score rules.

## Finance staffing and migration · schema 2

New competitive sections supporting invoice operations may set both invoice_pilot and workforce_pilot true at start, binding invoice_operations_v4. The staffing flag alone is invalid. The existing invoice flag alone retains v3. No in-place upgrade. See [the instructor exercise and parameters](docs/workforce-pilot.md).

* Replace the current draft using its expected revision. Omit a command to clear its draft. model_ap_staff selects lean, standard or support. One migration action may accompany it. model_ap_parallel and model_ap_transfer select kingdee or custom_erp, with target identifying the host for custom_erp. model_ap_lifecycle selects cancel, rollback or retire. Cancel ends an existing comparison. Server checks apply at save and close.
* Process scheduled payments under the opening owner before moving open balances. Switch requires a previous parallel close for the same ERP and host. Rollback converts current data to the standby format. Never restore an old checkpoint. One register posts. Finance keeps unfinished verification work across changes of owner. Retarget outstanding receipt copies. Block retirement while pre-switch receipts, unverified invoices or open balances remain. Exclude retired registers from future choices.
* Store workforce, unverified and migration in the team checkpoint. At close accrue all receipts to inventory and receipt_accrual. Release verified amounts to trade_payable at their original terms. Pay half rounded down next quarter and the remainder the following quarter. Pay missed amounts at the first payment run after verification. Outstanding principal due through the close includes unfinished reviews. All document amounts use cents, ledger amounts use millions of dollars and effort uses whole minutes.
* Company history schema 2 retains the five tables. Invoice rows include received value, verification round and remaining work as of the selected close. Recognition events occur in the verification quarter. Round results include staffing, time, backlog, accrual, overdue and migration measures. Comparison and transfer values have no cash effect. Migration event amount includes fees and standby. Replay the allocator and compare accrual, AP, payment and capacity controls before export. Version 3 sections retain schema 1.

## Purchasing and stock · schema 3

A new eligible section sets stock_pilot, workforce_pilot and invoice_pilot true to pin invoice_operations_v5. Omit stock_pilot for the previous choices. A v5 draft accepts one model_stock_count with choice count. Omission clears the scheduled count. A count applies once at close. The next plan uses the corrected record. No existing section changes profile.

The compact register stores stock alongside the AP queues. Only the posting system changes during migration. One supplier delivery produces one signed receipt per invoice lot. The signed amount enters inventory through the receipt accrual. Issues transfer value internally. Only sales release material cost to COGS. Production and spot purchase principal cannot post a second inventory debit or cash payment. Reject missing or duplicate journals, inconsistent openings, negative physical stock, and mismatched units. Reconcile before publishing a close.

Company history schema 3 adds the stock table and warehouse_milli to invoices. The stock table uses period as its key. Quantities use thousandths, count_cost and all monetary amounts use cents. Opening and closing raw quantities are recorded quantities. variance_milli is null without a count and signed when counted. Physical raw balances remain internal. Earlier profiles retain their own schemas and cannot download the stock table. See [inventory guide and audit](docs/company-lab/inventory.md).

## Order to cash · schema 4

New eligible sections may set sales_pilot, stock_pilot, workforce_pilot and invoice_pilot true at start to select invoice_operations_v6. Reject a missing prerequisite profile. An optional model_collections command selects standard or followup. Omission continues the committed policy. Section profile remains fixed. See [E4 class guide and assumptions](docs/company-lab/order-to-cash.md).

Keep open customer orders and unpaid sales invoices in the team checkpoint. Closing units reconcile as opening orders plus new demand less shipments and cancellations. Transfer only gross shipped units out of finished stock. A damaged return produces a credit within its invoice. Every shipment has one invoice. Opening trade receivables plus net sales less customer payments equals closing trade receivables. Sales debit receivables. Collections debit cash once. The prior immediate cash sale entry is excluded. Earlier profiles retain their compact ledger shape when receivables are zero.

Schema 4 adds customer_orders, sales_invoices, collections and sales_results. Rebuild the selected prefix from market demand, stock movements, dispatch conditions and payment policy. Reject discrepancies against documents, receivables, sales or journal entries before export. Preserve the team and run scope of each snapshot. A historical invoice may have a payment only in a later prefix.

## Finance productivity · schema 5

The eligible instructor start request sets people_pilot with the four previous pilot flags. The immutable profile is invoice_operations_v7. Previous profiles retain their catalogues and schemas. A single model_guide_access choice shared, limited or offline persists until replaced. Limited permits only the quantity guide. The access setting has no effect without live knowledge capability. Collaboration remains independent.

Compute task savings before Finance allocates minutes. Preserve the original duration, source, channel and saved minutes at creation. Carry unfinished minutes in the existing queue. Post no separate savings entry. Reconcile effective capability, cost journals, completion order and remaining time before exporting. Schema 5 appends work_tasks, productivity and work_summary. The evidence_ids sequence binds each successive analysis prefix to the authorized section, run, team, pack and measured summaries. The notebook uses local files. An unavailable BI client cannot block a close. See [E5 guide](docs/company-lab/productivity.md).

## FCLI evidence review · E6

For invoice_operations_v7 only, the competitive student view adds `competition.score_evidence` for the latest closed quarter. Before any close or in other profiles the key is absent. A failed reconciliation yields only `{round_no, unavailable: true}`. The operation reads one firm's closed prefix and the corresponding section checkpoint. It has no write path. No grade, checkpoint, snapshot schema, command, scoring weight or pack definition changes.

On success the object contains round_no, firm_score, weights, perspectives and rows. Each row has a unique key, name, owner, perspective, kind, source, formula, status, raw, numerator, denominator, value, low, high, index, weight and points. Ratios without meaningful component counts have null components. Explicit zero denominators retain the case fallback with a status. Revenue and share use the firm's opening levels as denominators. Value is the input after this adjustment. Low and high denote zero and full credit even when lower values are better. The index is the position between them clipped to [0, 1]. Weight is within perspective. Points = 100 × index × weight × perspective weight. All other scores are fractions. Raw values include applicable external effects. AP interventions affect document processing upstream.

The pinned scale in backend/app/transformation/score_evidence.py is a second calculation for comparison. Any new scoring profile needs an independently reviewed scale and reconstruction before enabling this presentation. A mismatch suppresses the drilldown and does not replace a recorded grade. Tests cover discarded evidence, altered amounts, thresholds, perspective weights, duplicated AP effects, team identity and zero-volume carry-forward.

For v7 student edits, SimulationService.patch_sheet additionally checks the database clock at the write boundary against the instance and round deadline. Locked or expired schedules reject a mutation with the existing locked error, including before the next scheduler poll. Grace delays advancement only. An expired date still blocks edits after unlocking. Unscheduled rounds retain manual lock control. Scheduler tick time remains caller-supplied. See tests/test_score_evidence.py and docs/company-lab/replay.md.

## Measured company performance · E7

An instructor starts a fresh compatible competitive section with `measured_pilot: true` plus all five prior pilot flags. Readiness exposes `measured_pilot_available` alongside productivity. The pinned operations profile is `invoice_operations_v8`. A measured request without its dependencies is rejected. Omission retains the earlier selection. The full catalogue is the default. Checkpoint and section profiles must match. No active class conversion, migration or pack edit is part of E7.

The section owns the market clock. At each close the v8 record adds `outlook` with period, forecast_milli and recent_weight. It is computed from current new order quantities, the current frozen forecast and effective capabilities. It is never an input to the same quarter. The closing round has no playable successor. The student view hides that projection. A new close requires a complete matching team history and an unchanged plan at every boundary. Before publication the candidate must reconcile all KPIs, perspective totals and the firm score. The v7 invoice document and schema 5 snapshot remain unchanged. Only the new profile replaces the scored inputs, supply stability signal, forecast for production and old inventory cost assumption.

The latest closed competition.score_evidence adds profile for v8. Six rows additionally expose details, an array of flat named records. Students can filter and export their own closed evidence. The order and stock observer reconstructs all earlier commitments deterministically. It withholds future arrivals. Evidence can include a shipment already assessed when its later confirmation arrives, with no second credit. Invalid evidence suppresses the drilldown. The existing grade service reads persisted grades, including final and average modes. Measure detail and a trial AP scale never replace the stored grade.

The [v8 teaching guide](docs/company-lab/measured-performance.md) records scales, release checks, scope and exclusions. Reproduce with backend/scripts/e7_review.py and the measured profile of backend/scripts/review_staging.py.

## Invoice controls and single-firm markets · v9

Instructor readiness exposes `control_pilot_available` for supported cases. The start request accepts strict boolean `control_pilot`, default false, requiring `measured_pilot` and every earlier module. The section persists `operations_profile=invoice_operations_v9`. The section and the configured competition block must agree on restore. Keep the case digest and all earlier profiles intact. For one student firm only, creation and restore use the [single-plant market](docs/company-lab/single-market.md). The dashboard reads the resulting section pack. Student headcount does not enter the calculation.

V9 keeps the version 7 payable documents and adds `payables.controls`. The first-pass fraction remains in `payables.rate`, and `ap_last_rate` still tracks the last observed raw fraction. Only in v9, `kpis.ap_match` and `kpi_indices.ap_match` hold the [combined control score](docs/company-lab/invoice-controls.md) on a 0–1 scale. The no-decision snapshot supplies the opening K15. Before any invoices arrive the fallback is 0.5. With no new volume automation and efficiency carry forward and completed prior checks can improve safety. Recompute from the historical invoice rows and retry effort before accepting score evidence. Reject a mismatch or a mixture of scoring profiles.

The schema 6 company snapshot retains schema 5 tables and adds `ap_controls` with period, counts, minutes, rates, score and first_pass. In round_results, ap_match is the raw rate for the quarter and ap_index is the scored value. The CSV uses the same fields. Evidence IDs include the schema version. The score evidence AP row contains the earned and available weights as numerator and denominator, one summary record then one record per new invoice and per completed earlier task. Incorrect approvals appear first. No new database columns are needed.

Full-catalogue competitive sections start with ap_version 0 unless they select an invoice profile. Restoration uses the saved firm version, including untagged prototype checkpoints. Completed runs use the last committed period across the competition dashboard, company history, invoice reports and grade exports. The final sheet is never applied a second time.

V9 uses the licensed audience for purchased-system training, includes paid retraining in active adoption, preserves the original order's segment quote and uses prior paid and overdue principal for supplier payment standing. The delegated threshold is 80 for v9 and remains 85 for earlier invoice profiles. V9 K15 uses correct automation, cumulative safe handling and time saved with fixed weights 40/40/20. Safe handling advances once per correct automatic decision or completed manual verification. Earlier task closures have dated evidence. Reversals never turn an incorrect approval into a correct one.

### Operating company follow-up · 30 December 2026

The optional start flag `limited_support` requires `control_pilot`. Instance setting `limited_it_support` selects a 60-hour base by overlaying the v9 case at load time. Its absence preserves standard capacity. The student payables view includes `support_base`. New v9 periods report `it_support` in hours and fractional coverage. An active parallel run stores the last test receipt as `migration.shadow.probe` and copies it into the corresponding period's `migration.probe`. An absent probe means untested and a null issue means received. Probe results do not alter purchase or switch eligibility.

Instructor grades expose `comparison_group` and invoice-profile exports append that CSV column. Legacy CSV columns retain their order. See the [exercise and verification notes](docs/company-lab/operating-limits.md).

### Company handover and operating history

The instructor UI requests `operating_history: true` for both v9 scenarios. Other profiles reject the flag. Omitting it retains the original start behavior. New starts with this flag persist `operating_history: 4` in settings and one pack-bound `company_handover` row in the start transaction. Reset removes that row. Existing courses retain their original behavior unless explicitly converted before any lock or close.

The engine runs the original roster and strategies together, using the inherited stack, normal seasonal demand, credit terms, workforce, delivery and stock rules, with no student commands or transformation grants. The four periods −3, −2, −1, 0 mean 2025 Q1 through Q4. H1–H4 in identifiers distinguish documents from the positive student rounds starting in 2026. The first inherited quarter starts from case balances. Historical activity covers modeled processes and uses the case's base market before student-round growth and aging begin.

Q4 closes into the opening ledger, stock records, orders, forecast, customer and supplier credit, outstanding tasks, payment standing and market state. Q4 revenue and share are the reference values for student growth measures. The original demand seed remains available to verify all forecast commitments. The historical scorecard is descriptive. No graded rounds or student result rows are written. Cumulative K15 volume and safety restart at Round 1. Previously unfinished invoices still consume staff time and can trigger cash payments. Grading comparison groups distinguish sections with inherited history.

`competition.history_quarters` reports the prefix length. Only the team's own operational periods precede its playable periods in `payables.periods`. Student score trends still start at handover. Company snapshot schema 6 with `history_quarters: 4` includes all prior transactions and quarterly financial tables through the requested close. `through_round=0` retrieves the original year, inherited master data and opening ledger even after later closes. CSV periods are signed integers. The ZIP manifest describes the mapping. The investigation for Round 1 uses `opening_evidence_id`, while later evidence IDs retain their round indexing. Firm records remain subject to the company history endpoint's enrollment checks.

Regression tests are in `backend/tests/test_handover.py` and `frontend/tests/workspace-proof.mjs`.

### Company administration v1

An instructor start with operating history now also selects `company_administration: 1`. The opening state carries a personnel register, the output meter and the fractional remainder of expected departures. Runs created with the earlier opening format continue on their original cost model. The comparison group distinguishes these assumptions. The four historical quarters and each playable quarter use the same posting rules.

* The Quellis case's 273 departmental users represent regular positions. The register uses synthetic company-scoped IDs. Departing employees receive the quarter's pay, leave at close and are replaced at the next opening. Expected departures equal the existing turnover model times regular headcount, with the fractional remainder carried forward. A deterministic ordering selects the individual IDs. IT hiring decisions add continuing specialist contracts at their catalogue prices. They follow the existing IT budget and capacity rules. Temporary AP assistance is a service cost. The Finance duty officer receives the quarter's AP overtime.
* The initial loaded regular payroll uses 70% of the former unit-run budget, adjusted for the firm's cost multiplier. Department weights are Technology 135, Finance 110, Operations 95, Service 90 and 100 elsewhere. Base pay includes a salary component and an employer contribution in the ratio 100 to 8. Employee withholding is 15% of salary plus overtime. Salary, rounding residuals, deductions and remittances use integer cents. These are simplified teaching assumptions. There are no employee tax brackets, local filing rules, benefits elections or student-directed dismissals.
* Recurring office costs retain the existing financial close time driver. A provision at the case's 4.5% turnover benchmark is removed before charging recruiting costs per actual departure. The rate is the previous turnover cost coefficient divided by regular headcount with the firm cost multiplier applied. The former fixed plant budget is divided into lease (55%), maintenance (25%) and power at reference output (20%). Power scales with produced units relative to original case demand. Downtime uses the case's existing cost and uptime. These entries replace the former operating aggregates. AP overtime, temporary help, inventory counts, collection follow-up and IT appointments retain their own postings.
* Corporate income tax is charged on positive quarterly pre-tax income under the case rate (20% in Quellis). Payroll and taxes settle at quarter end. Employee deductions are part of gross pay. Employer contributions are part of the cost of employment. The taxes table provides a second view of those cash movements. Do not add the three tables to calculate expenses.
* Company history exports add `employees`, `staff_events`, `staffing`, `payroll`, `overhead`, `facilities` and `taxes`. A null employee entry period means an inherited worker, and a null exit means still active at the selected close. The register is reconstructed only through the requested period. Employee IDs link appointments, exits and pay. Invoices, salaries, plant bills, tax and general ledger amounts use the same cents convention. Validation rejects duplicate payments, inconsistent worker identities, headcount discontinuities, unexplained costs and meter breaks.

The integration tests cover quarter-zero exports, subsequent closes and ERP migration. See `backend/tests/test_administration.py`, `backend/tests/test_handover.py` and `frontend/tests/workspace-proof.mjs`.

## Workspace supplier invoice ownership (v9)

The student transformation view adds `competition.payables.workspace` for invoice controls v9. Version 1 returns `through_round` from the committed register and `supplier_invoices`. The latter includes one active register, a nullable secondary register, retired product IDs, and counts of pending receipt copies and unverified items. Counts describe distinct queues.

Each register carries product, phase, host and fields with stable business key, local field and format. Host is the inherited server, selected custom host or managed product ID. The secondary event_round is the latest comparison quarter for parallel or the switch quarter for standby. Active event_round is null. Readiness and draft choices remain in the existing decision payload. This projection grants no additional record access. See [implementation plan](design/23-workspace-implementation.md).

The supplier invoice receipt_route comes from the matching close (file or integration), or null if unavailable. last_complete and last_feed give the most recent complete receipt delivery and integrated delivery periods for this owner. A route alone does not establish success.

## Enterprise operating company

Start readiness includes enterprise_available on compatible packs. The strict boolean enterprise_catalogue defaults to false at the API. The instructor UI selects it for new compatible sections. Start requires the full control_pilot chain and operating_history. The server freezes the choice in instance settings, keeps the pack digest unchanged and identifies the catalogue in grading comparisons. Existing instances keep their settings.

Only this exercise includes competition.payables.portfolio. An empty list means no products contributed to a completed operating round. Each entry contains product key and name, kind, area, tables, measure, effective capabilities, go_live round and optional demand plan. Operational tables remain team-scoped. The portfolio grants no write privileges. The register manifest identifies the active supplier invoice system and any secondary copy. SAP and NetSuite are additionally eligible when offered, purchased and ready. The dictionary supplies grouped prerequisites for this exercise. A group needs one live alternative and all groups must be satisfied.

See design/23-workspace-implementation.md and docs/workspace-catalogue.md for the scope and assumptions.

### Module implementation v1

New enterprise starts pin `module_implementation=4` and checkpoint `operating_value_version=4`. The administration register and student implementation outcomes include six keyed `department_work` rows per close. The company export includes one flat row per department and period, with time in minutes and USD in cents. Earlier versions keep their existing behavior and exports. See [W13](design/29-workforce-capacity.md). Version 3 applies the strategy margin rule to new offers and records outside-service savings on explicit retirement of inherited registers. See [W12](design/28-investment-economics.md) for assumptions and comparisons. Existing v2 sections retain their matching tag and behavior. Existing v1 sections keep untagged checkpoints. Resuming across version boundaries fails. Grade comparison groups include the module version. See [W10](design/26-operating-value.md) for the operating assumptions, optional result fields and replay checks. An absent setting preserves the earlier exercise. The student projection under `competition.payables.implementations` includes books, services, pending commands and action history. Portfolio go_live describes technical availability. Deployed services and independent application owners also expose deployed. An ERP can own multiple registers at different times.

Submit `model_implementation` with a command key, module (orders, receivables, inventory, employees or service), target product key, choice and mapping. A test maps each required destination field ID to a source field ID. Other choices use an empty mapping. Use deploy after a reconciled close, cancel for a trial, rollback or retire for the standby product, and activate for a service. Only one action is accepted per register or service per round. Supplier invoices retain the AP command family.

Company history and CSV/ZIP downloads accept optional scope values `book:<module>`, `archive:<module>` and `product:<key>`. The server resolves the team, committed ownership, permitted tables and effective period at the requested close. Unavailable scopes return 403. Use requested_round and the same scope and snapshot ID on download. through_round may be earlier for an archive or delayed feed. Omitting scope preserves team-wide company reports.

W8 exposes `competition.payables.implementations.outcomes` in chronological order after student closes. The array excludes inherited quarters and drafts. Monetary fields use USD cents, quantities with a milli suffix use thousandths and shares and scores are fractions. Ratios without observations are null. The optional per-close training snapshot preserves historical deployed licence coverage. Earlier closes without this snapshot report null for that measure. See design/24-workspace-calibration.md.
