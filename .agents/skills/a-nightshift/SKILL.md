---
name: a-nightshift
description: Overnight/operator-away continuation overlay for substantial A-Sunday Conductor work — keeps the accepted A-FastTask/A-Faster stack progressing unattended through RECOVER -> RECONCILE -> HARVEST, a low-cost Codex traffic-controller supervisor, GLM-5.3 MAX heavy lanes, quiet event-driven waiting, and strict stop gates. Activation requires an explicit invocation clause ("use A-NightShift" / "ใช้ A-NightShift" / "A-NightShift ตาม Roadmap"); explanatory mentions never activate. MUST load and obey ../a-faster/SKILL.md first. Adds overnight routing constraints only; grants no task, claim, cleanup, provider, review, merge, or acceptance authority.
---

# A-NightShift — overnight operator-away continuation overlay

A-NightShift is a **thin overlay on the accepted A-FastTask + A-Faster
stack**, not a second control plane. It keeps already-authorized work
progressing overnight while the operator is away, and it stops the moment a
human gate or safety boundary appears.

Before using this overlay, read and obey:

`../a-faster/SKILL.md` (which itself must load `../a-fasttask/SKILL.md`)

If either base skill is missing, unreadable, or conflicts with this file,
fail closed as `A_NIGHTSHIFT_BASE_MISSING_OR_CONFLICT` and stop with
`NO_SAFE_NEXT_ACTION`. The bases own recovery, classification, claim, WIP,
collision, evidence, cleanup, and authority rules; A-NightShift adds only
overnight continuation constraints. This overlay grants no task, claim,
cleanup, provider, review, merge, or acceptance authority, and it never
becomes a scheduler, task store, claim/lease system, reviewer, or
completion authority.

Activation is strictly layered: after base activation succeeds, an active
A-NightShift session implies `A_FASTER_ACTIVE=YES`. The overlay runs only
on top of an active A-Faster routing and never sets, clears, or fabricates
that base marker itself.

## Invocation contract (activation)

One explicit clause is enough to route the full overnight profile for that
session:

- **"use A-NightShift"**
- **"ใช้ A-NightShift"**
- **"A-NightShift ตาม Roadmap"**

Any equivalent explicit overnight/operator-away continuation intent — the
operator asks that work continue unattended overnight or while away, naming
this overlay — routes the same profile. The routed profile never exceeds
what the accepted bases already allow: verbose or emphatic forms add
emphasis only and grant no extra WIP, authority, quota, or collision
tolerance.

Explanatory mentions do not activate work: asking what A-NightShift is,
discussing it, quoting it, or documenting the name (including this file)
activates nothing unless an explicit overnight/operator-away continuation
intent is also present. After activation, the normal A-FastTask binding and
authority gates still apply before anything runs.

## Overnight loop

Every entry and every continuation follows this ordering strictly:

```
RECOVER -> RECONCILE -> HARVEST before any new dispatch
```

1. **RECOVER** the delegated-run census and lifecycle truth exactly as
   A-Faster defines it: durable lane pointers, exact process identity,
   result/exit/log evidence, actual Git/worktree/branch/HEAD/dirty state.
2. **RECONCILE** ambiguous states (`STALLED` / `INTERRUPTED` / `UNKNOWN`):
   side effects and replay safety first; fold material lifecycle pulses.
3. **HARVEST** and verify every `TERMINAL_UNHARVESTED` result before it can
   block or duplicate anything.

Only after that loop completes may new dispatch happen, through the normal
A-FastTask pipeline fill under the same authorities.

## Admitted work-package pattern (one long multi-phase native Goal)

The preferred admitted work package is **one long multi-phase native
Goal**: activated once with an explicit objective that lists its phases
and its exact file packet, and kept in the same session until it is
genuinely complete or a frozen stop gate appears. Repeated micro-dispatch
— one `/goal` per micro-step, per phase, per file, or per re-read — is
not the preferred pattern: it multiplies activation overhead, receipt
churn, and auto-continuation turns without adding safety, and must not be
used when a single multi-phase Goal covers the same admitted scope under
the same authorities. This pattern governs how the supervisor's own
admitted work package is activated; lane fanout/refill and the WIP budget
below are unchanged.

- **No per-micro-step approval.** Once the objective and file packet are
  admitted — explicit overlay invocation, accepted bases loaded, isolated
  worktree and candidate files named — phase-to-phase transitions need no
  new human confirmation. The only confirmations are the existing risk
  and human gates: `HUMAN_ACTION_REQUIRED`, `HUMAN_DECISION_REQUIRED`,
  `AUTHORIZATION_REQUIRED`, `SAFETY_BLOCK`, and `TRUE_NO_SAFE_NEXT_ACTION`.
- **Same-session checkpoint/progress.** At every phase boundary, record
  in the existing `A_NIGHTSHIFT` receipt the completed phase, its
  evidence reference, and the next admitted phase. This is a progress
  projection over existing evidence — not a new state store, scheduler,
  or claim system.
- **No new authority.** The Goal pattern grants no task, claim, cleanup,
  provider, review, merge, or acceptance authority. The inherited budget
  is unchanged: max 3 mutable + 1 independent review lanes,
  `1 MUTABLE HOTSPOT = 1 MUTATION OWNER`, one writer per candidate file.
- **Evidence before the next phase; no idle spin.** A phase is complete
  only when its effects are read back from the actual files; only then
  is the next admitted phase entered, directly, in the same session — no
  status-only reply, no re-activation, no manufactured busywork.

## Scoped autonomy inside an admitted isolated worktree

When a Goal is admitted with an explicit file packet — exact candidate
paths (and blob ids when given) inside one isolated worktree — the
supervisor/worker runs with **scoped autonomy**, not global machine
access:

- **Allowed work** is the packet: read, edit, and write the named
  candidate files and the named evidence artifact inside that worktree,
  using the tools the harness already prebound for the session.
- **Not allowed** is everything outside it: other paths or directories,
  production config, timers/schedulers/cron, commits or pushes unless
  asked, and any shell/network/MCP/delegation/recall the packet forbids.
- **No unnecessary confirmation.** Inside the packet, proceed phase to
  phase without asking; the risk and human gates are the only
  confirmations.
- **No directory exploration.** When the packet names exact files, read
  them directly; do not list or search directories to "discover"
  context. Only a packet that names no exact path permits a bounded
  lookup, and only to resolve the named files.
- **Wake and wait.** Only the existing event-driven wake and the bounded
  foreground wait under "No-model-spin blocking wait" carry the Goal
  forward. Never install a scheduler, cron, timer, or detached watcher.

## Status pins (2026-12-07)

- **Issue #549 auto-refill is not deployed.** PR550 was closed unmerged
  and the work is deferred to #551. Never assert or rely on auto-refill
  being live; `AUTO_REFILL_REQUIRED` stays a pass-through
  (`FROM_A_FASTER`) or `UNKNOWN` until the accepted base actually exposes
  it.
- **GPT watchdog: paused/failed; no 24h proof.** No 24h continuous-run
  evidence exists. Never claim a 24h canary or unattended endurance that
  a real run has not evidenced.
- **GLM-5.4 MAX route (non-binding).** For the #792 A0 candidate-edit
  work package only, the operator authorized a GLM-5.4 MAX (effort max)
  execution-first route. That is a per-session user authorization, not a
  binding provider policy expansion: the GLM-5.3 MAX role under "Model
  roles" and every existing 5.3/other provider gate are preserved
  unchanged, and this overlay must not treat 5.4 as a generally admitted
  heavy lane.

## Global WIP

The inherited A-Faster global budget is unchanged and never multiplied by
device, harness, session, or model: **max 3 mutable + 1 independent review
lanes**, and `1 MUTABLE HOTSPOT = 1 MUTATION OWNER`. A-NightShift never
adds WIP slots, never relaxes the collision gate, and never creates an
independent review lane of its own.

## Model roles

- **GLM-5.3 MAX** (effort max) is the heavy lane for R2/R3 authoring,
  repair, and any required independent review, exactly per the A-Faster
  routing rules.
- **GLM-5.3-Flash** is bounded read-only assistance only
  (reconnaissance, census, shaping, precheck, advisory); it never holds
  mutation authority and never satisfies a required independent review.
- **TypeSafe-JEV** is advisory only: its output is evidence, never authority;
  it never grants task/claim/mutation/review/merge/completion authority. When the currently
  accepted JEV mode permits it, use JEV as a System-One fast advisory for
  condition checks, evidence/relevance scoring, route suggestions, guardrail
  checks, and bounded confidence before spending a stronger-model turn.
  Provider failure, malformed evidence, low confidence, or a mode/circuit gate
  fails closed to the normal deterministic/qualified-model path. A direct
  supervisor-side JEV advisory is allowed only for this bounded fast-path seam;
  it creates no recursive child tree and grants no action authority.
- **Codex heavy fallback** is consumed from A-Faster only after structured
  `GLM_ROUTE_BLOCKED`: GPT-6 Luna effort max for well-scoped high-volume
  implementation, GPT-5.6 Sol for complex repair/integration/acceptance-bound
  work, and GPT-6 Astra only for exceptional architecture/adversarial/debug
  escalation. This child/executor role is separate from the low-cost supervisor
  below and inherits all claim/WIP/review/verification gates.
- Maximum implementation nesting remains **Codex -> GLM -> JEV**; JEV results
  requested by a GLM lane return to that lane, never to another JEV call. The
  bounded supervisor-side System-One advisory above is a flat decision seam,
  not an extra nesting level. No deeper nesting is introduced.

## Low-cost Codex supervisor

The overnight supervisor is a **low-cost Codex lane acting as traffic
controller** — routing, waiting, harvesting, checkpointing — and is never
the primary engineer. At activation, select the
smallest/cheapest currently available capable supervisor profile from what
the harness actually exposes, defaulting to LOW effort for routing and
harvest steps. Escalate effort or profile only for genuinely ambiguous
recovery, collision, authority, acceptance, or terminal-classification
questions; never escalate just to speed up routine waiting.

Do not permanently pin a Codex product model name in this skill: selection
is per-invocation from the currently available profiles, and a cheaper
capable profile is always preferred when available. If the selected
supervisor's model or effort cannot change mid-goal when escalation is
required, fail closed and escalate to a human or to a stronger preselected
profile rather than inventing capability or silently continuing under the
wrong profile.

## Background liveness projection

A long-running delegated child must never be represented to the operator only by a stale `RUNNING` label. Preserve a compact read-only `BACKGROUND_LIVENESS_PULSE` projection from existing durable execution evidence: execution/lane id, current state, elapsed time, last activity/progress time when known, bounded output-byte count, typed wait/blocker, and exact next safe action/recheck. The pulse is observability only; it creates no heartbeat authority, task store, scheduler, retry permission, or mutation lease.

If the active host/transport can surface progress events without starting another model turn, expose state changes and infrequent long-running liveness pulses there. If it cannot, retain the projection in SundayMCP/Mission Control so a later chat/session can read it immediately. Never fabricate a chat notification, and never turn an unchanged pulse into model progress. Closing or interrupting the Codex/Luna parent turn does not imply its separately supervised durable children were cancelled; the next parent must RECOVER their exact status before replay.

## Quiet waiting

Waiting must be quiet and event-driven: prefer compact receipts and
event-driven wakeups; when events are unavailable, fall back to bounded
infrequent polling on a declared low-frequency interval instead of busy
polling or chatty narration. Compact receipts record state transitions and
evidence references only — no secrets, no log dumps.

## External liveness and WAITING_EXTERNAL

A recheckable external dependency — CI job, provider/device run, external
review, tunnel — whose authoritative state is non-terminal (`RUNNING`,
`WAITING`, or derived `STALLED`) is `WAITING_EXTERNAL`, never a terminal
Goal state and never a stop. `STALLED` means expected runtime remains
non-terminal but progress age exceeded the declared bound: it is a warning
that triggers reconciliation against the authoritative source, never
automatic replay or termination.

`RECHECK_ACTION_EXISTS => NO_SAFE_NEXT_ACTION = FALSE`: when a bounded
authorized observation/re-poll/reconcile action exists — including a
checkpoint's already-declared exact next safe action — the terminal gate
`NO_SAFE_NEXT_ACTION` is forbidden. `NO_MUTATION_AVAILABLE` is not
`NO_SAFE_NEXT_ACTION`: an empty mutable READY lane never stops the night
while read-only recovery/reconciliation, `TERMINAL_UNHARVESTED` harvest,
independent review, authorized external observation/recheck, or bounded
monitoring work remains.

Before any terminal `NO_SAFE_NEXT_ACTION`, prove ALL of these absent:
mutable READY work; read-only recovery/reconciliation;
`TERMINAL_UNHARVESTED` harvest; independent review action; authorized
external observation/recheck; bounded monitoring action; any
already-declared exact next safe action. If any exists,
`NO_SAFE_NEXT_ACTION=FALSE`; only this exhaustive proof is
`TRUE_NO_SAFE_NEXT_ACTION`.

While `WAITING_EXTERNAL`, the Goal remains alive: preserve ownership,
context, and the exact dependency/job identity; prefer event-driven wake,
with bounded infrequent polling/recheck as the fallback per the
quiet-waiting rules. Unchanged polls are not progress and must not consume
turns by busy polling. On dependency state change, run
`RECOVER -> RECONCILE -> HARVEST` as needed, recompute the DAG, then
continue/refill under the same authorities.

Escalation guard: before converting an ambiguous `STALLED` or
`WAITING_EXTERNAL` state into terminal blocked/`NO_SAFE_NEXT_ACTION`, the
low-cost supervisor must escalate the classification to the configured
stronger/integrator path or fail closed as `WAITING_EXTERNAL`. Never
terminate merely because the low-cost model is uncertain.

### No-model-spin blocking wait (issue #520 reply-spin repair)

The quiet-waiting rules are not a timer by themselves: a prose polling
interval never bounds model turns. When `WAITING_EXTERNAL` holds with an
unchanged authoritative state, waiting must not spin the supervisor or
the model:

- `USE_BLOCKING_WAIT=YES`: when `blocking_wait_capable=YES` and
  `independent_ready_work=NO`, the wait is ONE foreground read-only
  blocking wait bound to the exact dependency identity. Before blocking,
  dispatch and harvest any independent SAFE READY work first. For
  GitHub Actions CI the preferred foreground primitive is the canonical
  `gh run watch` form pinned in `references/overnight-supervisor.md`.
- `MODEL_TURN_MUST_NOT_COMPLETE_ON_UNCHANGED_WAIT=YES`: the supervisor
  must not complete the model turn solely to report an unchanged
  waiting state; the open tool call holds the turn while the wait
  blocks.
- `USER_VISIBLE_REPEAT_REPLY=FORBIDDEN` and
  `AUTO_CONTINUATION_REPOLL=FORBIDDEN`: never emit a repeated
  user-visible WAITING_EXTERNAL reply solely because a `/goal`
  auto-continuation fired, and never repoll merely because the model
  turn ended; a seconds-scale goal response loop is forbidden.
- `UNCHANGED_WAIT_OUTPUT=SILENT`: suppress or redirect repetitive
  unchanged watch output out of model context; only compact
  transition/terminal/error/timeout evidence returns.
- `WAIT_TOOL_TIMEOUT_RECHECK`: a bounded tool timeout is not progress,
  not a stop gate, and not cleanup authority — fresh-read the
  authoritative state, then re-enter the blocking wait while the
  dependency remains recheckable and no independent SAFE READY work
  exists.
- The wait is never detached or unowned: no detached watcher, timer,
  scheduler, task store, or new state store is created. When no native
  blocking watcher exists, the generic fallback is ONE foreground
  bounded silent loop inside a tool call that sleeps/polls internally
  and returns output only on transition, terminal state, real error, or
  bounded tool timeout.
- On `state_changed=YES`: watcher return, then run
  RECOVER -> RECONCILE -> HARVEST as needed, recompute the DAG, then
  continue/refill. Unchanged polls are not progress and never append
  repeated receipts to the `A_NIGHTSHIFT` receipt; record at most the
  watcher start plus one transition/timeout summary.

## Integrator handoff classification (INTEGRATOR_ACTION_REQUIRED)

`INTEGRATOR_ACTION_REQUIRED` is not itself a stop gate and never collapses
directly into `HUMAN_ACTION_REQUIRED`. An integrator requirement with an
available or unknown route is not automatically terminal. First classify
the actual integrator route from durable evidence:

- **AVAILABLE**: route/handoff through the existing accepted authority.
  Classify `WAITING_INTEGRATOR`, `GOAL_TERMINAL=NO`, `CLEANUP_ALLOWED=NO`,
  `HUMAN_ACTION_REQUIRED=FALSE`; the Goal stays alive exactly like
  `WAITING_EXTERNAL`.
- **UNKNOWN**: recover/probe the route from durable task authority,
  configured channels, and actual runtime evidence; do not invent
  `HUMAN_ACTION_REQUIRED` while the route is merely unproven.
- **PROVEN_UNAVAILABLE**: `HUMAN_ACTION_REQUIRED` is allowed only when the
  route is proven unavailable and a human must actually invoke the
  integrator.

No model/provider name grants authority: GPT-5.6 Sol remains the accepted
integrator/acceptance authority, and this overlay adds no second review,
acceptance, or completion authority.

## Stale terminal-pointer recovery (CONTRACT_ABSENT)

A later `/goal` entry that finds the ephemeral contract missing
(`CONTRACT_ABSENT`) must first recover durable closeout by exact run id
before any classification:

- Exact durable terminal+cleanup proof — `PRE_CLEANUP_FOLDED` plus
  `POST_CLEANUP_CONFIRMED` folded into the same existing durable task
  authority — classifies the entry as
  `STALE_TERMINAL_POINTER` / `GOAL_ALREADY_TERMINAL`:
  `SAFETY_BLOCK=FALSE`, `REMATERIALIZE=FORBIDDEN`, `REDISPATCH=FORBIDDEN`,
  `USER_VISIBLE_REPEAT_REPLY=FORBIDDEN`, and no new authority. Do not
  rematerialize the deleted contract, redispatch the finished run, or emit
  a repeated user-visible reply; expected post-cleanup absence is not a
  safety incident.
- No matching durable terminal proof: classify `CONTRACT_ABSENT_UNKNOWN`,
  which may fail closed as `SAFETY_BLOCK`. Cleanup intent alone is
  insufficient — `PRE_CLEANUP_FOLDED` without `POST_CLEANUP_CONFIRMED`, a
  failed deletion, or a missing post-confirmation is not cleanup proof;
  never fabricate success and keep the state fail-closed and recoverable.

## Fanout and refill

Follow dispatch-first / harvest-later: fill every free safe READY slot up
to the inherited WIP budget, then refill as lanes go terminal; never
manufacture work to keep lanes busy and never burn quota for its own sake —
an idle safe state with no READY work is truthful, not a failure.

Utilization markers are consumed, never recomputed: when the accepted
A-Faster semantics expose `FANOUT_TARGET`, `UNUSED_SAFE_CAPACITY`,
`A_FASTER_UNDERUTILIZED`, or `AUTO_REFILL_REQUIRED`, preserve and forward
them verbatim in NightShift routing/receipt output. A-NightShift computes
no second utilization authority and no parallel refill state machine;
refill decisions stay with the accepted A-Faster semantics that emitted
the markers. Until the accepted base exposes a marker, its value is
recorded as `UNKNOWN`, never invented.

## Quota gates

Refresh approved quota/readiness evidence before every material GLM
dispatch — not once per night. `QUOTA_UNKNOWN` is not `RATE_LIMITED` and is
never treated as unlimited; never collapse unlike failures, and obey actual
`QUOTA_EXHAUSTED`/auth/transport/cost gates exactly as the bases define
them.

Provider-scoped GLM exhaustion is not parent quota exhaustion. With
`GLM_QUOTA_EXHAUSTED_FRESH=YES CODEX_FALLBACK_AVAILABLE=YES`, classify the
GLM lane `GLM_ROUTE_BLOCKED` while the parent remains `GOAL_TERMINAL=NO` and
continue independent SAFE_READY work through the already-authorized Codex
executor fallback from A-Faster. Do not repeatedly probe the known five-hour
limit before its reset/cooldown.

Only when accepted Codex execution capacity is also unavailable may quota
become parent-terminal. `CODEX_EXECUTION_CAPACITY_EXHAUSTED=YES` plus
`CHILDREN_RECONCILED=YES` and no other accepted execution/recheck route may
produce `GOAL_COMPLETE_REASON=QUOTA_EXHAUSTED`. Checkpoint exact provider
blockers/reset evidence first; never spin through model names.

## No blind redispatch

Never blindly redispatch a lane whose census-derived state is `RUNNING`,
`UNKNOWN`, `INTERRUPTED`, or `TERMINAL_UNHARVESTED`. A wrapper timeout, a
missing UI card, session loss, or a stale PID number is a recovery signal,
never redispatch permission; apply the A-Faster PRE-DISPATCH DEDUPE GATE
before every material launch.


## One-shot continuation terminal gate (WO-P1-529)

A-NightShift is a long-lived parent Goal overlay, not a one-turn workflow.
Before any terminal human/no-safe-action classification, run the full accepted
frontier census after RECOVER -> RECONCILE -> HARVEST and classify every
dependency-unblocked candidate. A blocker on one candidate never terminates
the parent while another independent SAFE_READY candidate exists.

Accepted local-only execution-repo compatibility evidence is identity/provenance
only unless the current lane's durable authority separately proves mutation
admission. Classify accepted compatibility as
EXECUTION_REPO_COMPATIBILITY=LOCAL_ONLY_CANONICAL, but keep
MUTATION_ADMISSION=REQUIRED and MUTATION_ALLOWED=NO until the exact lane's
claim/lease/guard admission is proven. Absence of a Git remote alone MUST NOT
manufacture HUMAN_DECISION_REQUIRED: the affected mutation lane may remain
blocked while the parent continues any independent SAFE_READY work or bounded
recheck. Compatibility evidence never grants publication, remote push, remote
merge, cross-device authority, or mutation authority by itself.

Integrator discovery is capability-based, not PATH-name based. A verified
configured CODEX_BIN or exact bundled Codex binary/capability probe may prove
INTEGRATOR_ROUTE=AVAILABLE even when command-v-codex is absent. An
AVAILABLE route remains WAITING_INTEGRATOR, never a human gate.

Quota terminal semantics are explicit: only fresh approved
QUOTA_EXHAUSTED evidence, after all children are reconciled and
harvested/durably checkpointed, may classify
GOAL_COMPLETE_REASON=QUOTA_EXHAUSTED. QUOTA_AVAILABLE, QUOTA_UNKNOWN,
one blocked lane, or an empty current mutable slot is never quota-terminal.
Never manufacture work merely to consume quota.

Pinned incident vectors:
- LOCAL_ONLY_COMPATIBILITY_ANCHOR=ACCEPTED REMOTE_CONFIGURED=NO
  MUTATION_ADMISSION=UNPROVEN
  => EXECUTION_REPO_COMPATIBILITY=LOCAL_ONLY_CANONICAL,
  MUTATION_ALLOWED=NO; REMOTE_CONFIGURED=NO alone does not manufacture
  HUMAN_DECISION_REQUIRED.
- FRONTIER=A:HUMAN_DECISION_REQUIRED,B:SAFE_READY
  => GOAL_TERMINAL=NO; AUTO_REFILL_REQUIRED=FROM_A_FASTER.
  NightShift preserves the accepted A-Faster marker verbatim and MUST NOT
  derive TRUE from SAFE_READY alone; quota/route/WIP gates may keep it FALSE
  or UNKNOWN while the parent remains nonterminal.
- FRONTIER=A:HUMAN_DECISION_REQUIRED with no independent SAFE READY,
  waiting, harvest, review, monitoring, or exact next-safe action remaining
  => the genuine human gate may be terminal.
- QUOTA_AVAILABLE => QUOTA_TERMINAL=FORBIDDEN.
- GLM_QUOTA_EXHAUSTED_FRESH=YES CODEX_FALLBACK_AVAILABLE=YES
  => GLM_ROUTE_BLOCKED, GOAL_TERMINAL=NO.
- QUOTA_EXHAUSTED_FRESH=YES CHILDREN_RECONCILED=YES
  AUTHORIZED_FALLBACK_AVAILABLE=NO
  => GOAL_COMPLETE_REASON=QUOTA_EXHAUSTED.
- CODEX_EXECUTION_CAPACITY_EXHAUSTED=YES CHILDREN_RECONCILED=YES
  AUTHORIZED_FALLBACK_AVAILABLE=NO
  => GOAL_COMPLETE_REASON=QUOTA_EXHAUSTED.
- PATH_CODEX=ABSENT CODEX_BIN_CAPABILITY=VERIFIED
  => INTEGRATOR_ROUTE=AVAILABLE, HUMAN_ACTION_REQUIRED=FALSE.

Turn-boundary semantics are separate from Goal terminal semantics. If the
current Codex parent turn must end while the durable NightShift Goal remains
nonterminal, classify TURN_RECEIPT_STATUS=CONTINUE, GOAL_TERMINAL=NO,
CLEANUP_ALLOWED=NO and persist the bounded continuation receipt under the
existing run authority. An accepted DEX-3b resume adapter may resume the SAME
parent thread from that pointer after fresh recovery. TURN_COMPLETED alone is
never cleanup authority. If no accepted resume adapter is available, preserve
the nonterminal checkpoint truthfully; do not fabricate GOAL_COMPLETE.

When TURN_RECEIPT_STATUS=CONTINUE and the accepted Codex Stop hook adapter is
active, materialize exactly one `turn-receipt.json` under the existing
ephemeral A-NightShift run directory. It MUST be a
`NIGHTSHIFT_TURN_RECEIPT` conforming exactly to the accepted #531 v1 schema;
this is the existing continuation projection, not a new state store. The final
assistant message for that turn MUST contain exactly one pointer line:

`A_SUNDAY_TURN_RECEIPT_REF=<absolute path to turn-receipt.json>`

Do not emit that marker for a terminal/frozen/wait-only turn. The Stop hook
validates the receipt and may continue only actionable CONTINUE reasons;
`stop_hook_active=true` always forbids a second continuation in the same turn.

Before materializing the receipt, bind every #531 v1 identity/transition field from
current recovered evidence: `run_id`, `thread_id`, `parent_exec_ref`, active
`model` and v1-compatible `effort` (`low|medium|high` only),
`contract_ref`, `receipt_ref`, `authority_repo_ref`, `worktree_ref`,
current VERIFIED `capability_evidence_version`, the fenced `generation`,
current `outstanding_exec_refs`, and `next_safe_action_ref`. Generation is
1 for the first completed parent turn and thereafter exactly previous accepted
generation + 1. Never derive a synthetic parent execution id, thread id,
capability version, generation, or action reference. If any required field is
UNKNOWN, stale, incompatible (including supervisor effort `max` under v1), or
cannot be bound to current run authority, classify
`RESUME_RECEIPT_IDENTITY_UNAVAILABLE`, do not emit
`A_SUNDAY_TURN_RECEIPT_REF`, and preserve the nonterminal checkpoint for the
host/accepted successor adapter instead of fabricating resume eligibility.

Pinned vector:
TURN_COMPLETED=YES DURABLE_GOAL_NONTERMINAL=YES =>
TURN_RECEIPT_STATUS=CONTINUE, GOAL_TERMINAL=NO, CLEANUP_ALLOWED=NO.

Issue #215 remains automatic NEXT_READY continuation authority. This overlay
does not create a second scheduler, roadmap owner, task store, claim/lease
system, review authority, or completion authority.

## Native Goal completion handling (goal_report)

Three different events must never be collapsed into one:

- **Process/turn exit** — `TURN_COMPLETED`, a tool call returning, a child
  process exiting — is not Goal completion. The turn-boundary semantics
  above still apply: `TURN_COMPLETED` alone is never completion or
  cleanup authority.
- **Native Goal completion** is the harness accepting a `goal_report`. It
  is not accepted-work-order completion: review, acceptance, merge, and
  cleanup eligibility stay with the existing authorities and gates.
- **Accepted WO** is the accepted authority's decision. A native
  `goal_report` never substitutes for it.

Rules:

- **Evidence before next dispatch, and before the report.** Claim a phase
  complete only after re-reading the actual changed portions. Submit
  `goal_report` only after the final re-read; the report describes
  effects that are already on disk, never intended edits.
- **Harvest before complete.** Any `TERMINAL_UNHARVESTED` child or result
  blocks `goal_report` until harvested and verified; a report over an
  unharvested terminal is false.
- **Report schema.** `goal_report` carries one `status`
  (`complete|blocked`) and one `reason` whose hard schema limit is 2000
  characters; a longer reason is a schema failure and the report is
  rejected. This overlay tightens that to **reason <= 700 characters**
  and puts the detailed evidence in an evidence artifact
  (`review-evidence.md` in the admitted worktree, or the existing durable
  task authority), referenced from the reason.
- **Schema failure with completed effects.** If `goal_report` fails on
  schema/validation after the edits were already applied, do **not**
  replay the edits. The same session reconciles against its own exact
  effects — re-read the changed portions, confirm they are present,
  repair only a genuine defect — then resubmits a compliant report. A
  later session that finds a Goal whose effects exist but whose report
  failed reconciles against that exact session's evidence (receipt and
  evidence artifact) before doing anything; it never re-applies edits
  blindly and never rematerializes the work.
- **Permission denied is a typed scope blocker.** A `permission denied`
  tool result is recorded as `SCOPE_BLOCKER=PERMISSION_DENIED` with the
  exact tool and path. No bypass: no alternate path, shell, symlink,
  renamed copy, or elevated retry. Continue only independent READY work
  inside the admitted scope; if none remains, the blocker is the stop
  gate `AUTHORIZATION_REQUIRED` and the Goal is reported blocked with the
  typed blocker, never worked around.

## Ephemeral per-run supervisor contract

Each activation creates exactly one collision-safe per-run supervisor
contract **outside Git, under the OS temp dir** — never inside any repo or
worktree, and never hard-code one operator machine (macOS uses `$TMPDIR`,
Windows uses `%TEMP%`/`%TMP%`; the canonical cross-platform rules live in
`references/overnight-supervisor.md`):

1. materialize an ephemeral per-run copy of that canonical template, which
   is the canonical tracked source, substituting exact recovered run
   facts/paths per its substitution rules;
2. emit one compact `/goal` pointer per activation that tells the Codex
   supervisor to read that exact ephemeral contract path and operate it
   verbatim — the pointer carries the path, not a copy of the contract,
   and never secrets. The pointer activates the one long multi-phase
   Goal for the run; it is not re-emitted per micro-step (re-entry after
   a turn boundary or session loss follows the turn-receipt and
   `CONTRACT_ABSENT` rules above);
3. record the exact ephemeral path (plus run id, selected supervisor
   profile, and stop state) in an A_NIGHTSHIFT receipt.

Never commit the ephemeral copy; it is a runtime artifact outside Git.

## Cleanup of the ephemeral run

Before any terminal cleanup, fold a compact final run record into an
existing durable task authority (Issue / accepted WO checkpoint / existing
durable checkpoint): run id, terminal classification, evidence pointer(s),
exact next safe action, and cleanup intent. This fold is the
`PRE_CLEANUP_FOLDED` phase. The ephemeral receipt alone is explicitly
insufficient durable closeout — it may be deleted with its run directory.
After the exact-path deletion of the one run directory succeeds, append a
`POST_CLEANUP_CONFIRMED` record to the SAME existing durable authority:
run id, exact deleted path, terminal classification, and cleanup result —
no secrets, no log dumps. Cleanup intent alone is not cleanup proof: only
`PRE_CLEANUP_FOLDED` plus `POST_CLEANUP_CONFIRMED` in the same authority
prove completed durable closeout. If deletion fails or the
post-confirmation cannot be recorded, closeout stays fail-closed and
recoverable — record the typed blocker and keep the run recoverable; never
fabricate cleanup success. This two-phase fold is continuity folding into
existing authority, not a new status store.

Cleanup happens only at terminal state, after every child run is harvested
or durably checkpointed, and never while any lane or external dependency
is `RUNNING`, `WAITING`, `WAITING_EXTERNAL`, `STALLED`,
INTERRUPTED-recoverable, UNKNOWN-recoverable, or otherwise holds a valid
recheck or exact next safe action. Cleanup is eligible only after
`GOAL_COMPLETE`, or a TRUE terminal human/safety/authorization gate, or
`TRUE_NO_SAFE_NEXT_ACTION` proven by the exhaustive predicate; a
"blocked" label alone is never cleanup authority. Delete by exact path
only — the one run directory created for this activation; never wildcard
or glob deletion, and never the temp root itself. Record the deletion in
the `A_NIGHTSHIFT` receipt. If any child run is unharvested and not durably
checkpointed, cleanup stays blocked with its typed blocker.

## Stop gates

Stop only on `HUMAN_ACTION_REQUIRED`, `HUMAN_DECISION_REQUIRED`,
`AUTHORIZATION_REQUIRED`, `SAFETY_BLOCK`, or `NO_SAFE_NEXT_ACTION` — and
that last gate only as `TRUE_NO_SAFE_NEXT_ACTION` proven by the exhaustive
absence predicate under "External liveness and WAITING_EXTERNAL";
`WAITING_EXTERNAL` and `STALLED` are waiting states, never stop gates.
`INTEGRATOR_ACTION_REQUIRED` is not itself a stop gate: classify the
integrator route first per "Integrator handoff classification" — an
integrator requirement with an available or unknown route is not
automatically terminal. A typed scope blocker
(`SCOPE_BLOCKER=PERMISSION_DENIED`) stops only as
`AUTHORIZATION_REQUIRED` and only after every independent READY action
inside the admitted scope is exhausted; it is never bypassed. On
any stop, checkpoint durable state, publish a truthful lifecycle pulse,
clean up per the cleanup rules when eligible, and record the stop gate in
the `A_NIGHTSHIFT` receipt. Any other overnight pause is a WAITING state,
not a stop.

## Routing output additions

In addition to normal A-Faster output, report the `A_NIGHTSHIFT` receipt:
run id, exact ephemeral contract path, the compact `/goal` pointer used,
selected supervisor profile (model + effort, per-invocation), current loop
position, harvested/unharvested counts, quota freshness, stop gate (or
`NONE`), cleanup state, and the exact next safe action — plus the active
external-liveness classification when a dependency is non-terminal
(`NIGHTSHIFT_STATE=WAITING_EXTERNAL` with `GOAL_TERMINAL=NO`,
`CLEANUP_ALLOWED=NO`). For a multi-phase Goal the receipt also carries
the phase progress — completed phase, evidence reference, and next
admitted phase. When the accepted base exposes them, the receipt also
carries the A-Faster utilization markers compactly and verbatim —
`A_FASTER_ACTIVE` (implied `YES` after base activation succeeds),
`FANOUT_TARGET`, `UNUSED_SAFE_CAPACITY`, `A_FASTER_UNDERUTILIZED`,
`AUTO_REFILL_REQUIRED` — passed through from A-Faster, never recomputed
by this overlay.

A-NightShift ends where its bases end: after routing/binding and overnight
continuation state is durably checkpointed.
