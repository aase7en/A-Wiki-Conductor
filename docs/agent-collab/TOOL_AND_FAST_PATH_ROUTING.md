# Tool and Fast-Path Routing

Status: BINDING ROUTING ADDENDUM
Introduced by: WO-P1-228
Extended by: WO-P1-251 (repo-role topology, cross-repo lane binding, exact-SHA compatibility sets, global cross-repo WIP, durable Windows no-console rule)
Purpose: keep ChatGPT Project Instructions short while preserving the core execution surfaces and reducing delivery latency without weakening repository authority.

This file extends, but does not replace:

- `00-AGENT-ENTRY.md`
- `AGENTS.md`
- `PROJECT-GRAPH.yaml`
- `docs/agent-collab/FAST_EXECUTION_PROTOCOL.md`
- `docs/agent-collab/COLLAB_PROTOCOL.md`
- `docs/agent-collab/CAPABILITY_MATRIX.md`

If there is conflict, the higher-authority repository policy and actual runtime/Git evidence win.

## 1. Core surfaces ordinary GPT Chat must remember

The compact ChatGPT Project Instruction should explicitly preserve these as the main project execution surfaces:

| Surface | Primary use | Authority limit |
|---|---|---|
| SunDay lanes (`SunDay-Worker 1`..`N` naming) | scoped implementation, semantic code navigation, symbol/reference work, test generation, repair, read/write local project files when the lane has a verified per-lane execution-context binding (repo/worktree/branch/HEAD/claim) | lane output is a claim until reconciled with Git/durable state/tests/review; no mutable global Active Project |
| `Remote Desktop Commander` | multi-device filesystem, shell, process, runtime, logs, local builds/tests, repo-wide inspection, fallback local file operations | RDC online does not imply safe repo/Worker/runtime mutation |
| `GitHub` | remote repository truth, branches, PRs, diffs, issues, exact SHAs, Actions/CI, post-merge evidence | GitHub evidence does not override safety, claims, or local dirty-state protection |

These three are CORE. For every substantial project/engineering session, attempt a lightweight READ-ONLY discovery of all three before mutable work. Trivial Q&A and obvious no-routing work bypass this bootstrap. Do not assume previous session mappings are still valid.

### Substantial-session bootstrap rules

- RDC: identify the exact device/runtime before using filesystem, shell, process, log, build/test or local Git evidence. `RDC ONLINE != SAFE_TO_MUTATE`.
- GitHub: refresh the target repo/default branch, relevant Issue/PR, exact remote SHA and CI/review/post-main evidence when material.
- SunDay lanes: probe exposed lanes read-only first. Each lane carries an explicit execution-context binding (repo/worktree/branch/HEAD/claim) verified against its executor process/context; Worker 1..N is lane naming only and there is no mutable global Active Project. A context mismatch fails closed as `CONTEXT_DRIFT` and blocks only that lane.
- Classify unavailable/busy/mismatched surfaces with the existing typed failure vocabulary. A failed tool blocks only dependent work.
- Before any mutation, the normal mutation gate (`docs/agent-collab/COLLAB_PROTOCOL.md` section 2) still applies.

The future SunDayMCP product may collapse this UX into one facade. The accepted pivot (WO-P1-247 / PR #332) keeps A-Sunday Conductor as the sole control plane with the SunDay Runtime as an execution substrate only; until that implementation is accepted these remain separate core surfaces and the same authority gates apply.

### Lane execution rule

For substantial work, GPT-5.6 Sol activates lanes by explicit per-lane
execution-context binding — repo/worktree/branch/HEAD/claim — verified against
each executor process/context, then assigns non-overlapping lane roles from the
task DAG. Useful roles include implementation owner, GLM task-packet or
dispatch assistant, deterministic verifier, adversarial read-only reviewer,
and recovery/reserve. Lanes may be active while fewer hold work.

This per-lane binding (recomposed 2026-09-17) replaces the earlier standing
rule that every exposed Worker binds to the same Active Project. A context
mismatch fails closed as `CONTEXT_DRIFT` and blocks only that lane.

Lanes may help launch or supervise accepted Kilo/Claude GLM work only after
the normal quota/provider/task gates pass. Material GLM outputs should be
challenged by independent read-only checks when capacity permits. Lane
consensus is not acceptance evidence by itself: GPT-5.6 Sol reconciles
reports against Git, runtime, tests, claims and exact-SHA evidence, and
retains final acceptance.

This rule never expands WIP or allows overlapping writers. Lane roles are
logical assignments, not extra lanes: only the independent read-only review
lane capacity allowed by the WIP budget (`FAST_EXECUTION_PROTOCOL.md` section 8)
may run at a time; other lanes stay standby or perform deterministic checks
inside already-owned lanes/native-tool paths unless an active Work Order
explicitly changes WIP. `1 MUTABLE HOTSPOT = 1 MUTATION OWNER` remains binding.

### Repo-role topology — single definition home (WO-P1-251)

These three topology values are defined once here. Every other repository
file or skill projects them by reference and must not redefine, rename, or
fork them:

- `CONTROL_PLANE_ONLY` — all mutation lanes of the work item live in the
  authority repository. Ordinary single-repo work is this by default.
- `EXECUTION_SUBSTRATE_ONLY` — mutation lanes live in one or more execution
  substrate repositories, while task/claim/WIP/review/acceptance authority
  remains governed by the authority repository.
- `CROSS_REPO` — mutation spans both repo roles and is accepted as one
  exact-SHA compatibility set.

Topology is declared by the active work order, never inferred from tool
reach or executor location.

### Full per-lane binding tuple

Every mutable lane binds exactly one repository through the full tuple:

`repo -> worktree -> branch -> HEAD -> task/claim -> scope`

- each lane binds exactly one repository; multiple non-overlapping lanes may
  share a repository when the active Work Order permits and the global WIP
  budget still has capacity;
- every tuple element is verified against the executor process/context
  before mutation; any mismatch fails closed as `CONTEXT_DRIFT` and blocks
  only that lane;
- the tuple identifies and pins the lane; it never grants mutation,
  transfer, review, or acceptance authority by itself;
- other files project this tuple by reference to this home; they do not
  fork it.

### Exact-SHA compatibility set and set-level completion

A CROSS_REPO work item freezes one exact candidate head per member repo:

`{AUTHORITY_REPO@SHA_AUTH, EXECUTION_REPO@SHA_EXEC}`

- any member head drift invalidates the whole set until re-pin plus focused
  review of the affected delta;
- completion is set-level, never per-repo: member repositories may merge
  sequentially only in the declared merge order, but no member is considered
  accepted or complete solely because its own merge succeeded. The authority
  repository's active work order is the single completion pointer and must
  record the final merged SHA pair,
  CI/deterministic-fallback evidence, the independent-review reference, and
  the global WIP ledger before closure;
- merge order is authority repo first, then execution repo(s); post-main
  verification runs on both.

### Global cross-repo WIP accounting

The WIP budget (`FAST_EXECUTION_PROTOCOL.md` section 8; numeric source
`PROJECT-GRAPH.yaml` `rules.default_wip`) counts lanes globally across every
repo in the compatibility set: one budget for the whole set, never multiplied
per repository. `1 MUTABLE HOTSPOT = 1 MUTATION OWNER` holds per
path across repos. Only an active work order may change the budget.

### Durable Windows no-console rule

Binding for execution routing that launches or supervises processes on
Windows:

- invoke the exact installed executable directly wherever possible;
- when PowerShell is unavoidable, launch it hidden, with no new console
  window;
- background child processes use `CREATE_NO_WINDOW` / `windowsHide`;
- never change global shell settings or profiles;
- process termination targets an exact PID with verified command identity
  only; broad process kill remains forbidden.

## 2. Conditional accelerator surfaces

Use these only when the task needs them:

| Surface | Use when | Do not use for |
|---|---|---|
| `OpenAI Developers` | OpenAI API, Agents SDK/API, ChatGPT Apps, tool-calling integration, provider-specific OpenAI implementation | project state authority or secret storage |
| `Vercel` | web Control Center preview, branch/PR preview deploys, deployment logs, post-deploy smoke evidence | merge/acceptance authority |
| `PostHog` | runtime observability, product analytics, feature flags, error/log evidence, LLM analytics when explicitly integrated | task/claim/lease authority |
| `Supabase` | approved backend/auth/storage/realtime architecture | second scheduler/job/claim/lease/retry/review authority |
| `Figma/Product Design` | UI/UX/design-system/prototype work | automatic source mutation without repo gate |

Domain plugins such as Bigdata, Elicit, Metricool, Binance, Alpaca, HeyGen and Canva are not ordinary A-Conductor engineering bootstrap tools. Use them only for their domain-specific tasks.

## 2A. GLM labor-offload assessment

Every individual `SAFE_READY` task receives exactly one `GLM_OFFLOAD_ASSESSMENT` after the normal task/dependency/claim/exact-scope/WIP/permission gates pass. Do not skip the assessment merely because the task is small or because GPT/Luna (GPT-5.6 Sol) is the supervisor. GPT/Luna remains the supervisor for decomposition, trust/authority/architecture, integration, final adjudication/acceptance, and continues useful non-overlapping integrator work while delegated lanes run.

Use the current evidence-based order:
1. Kilo CLI + CoinTH GLM-5.3 MAX is the default first executor to try for useful bounded reasoning, implementation, repair, tests, and eligible independent review whenever task fit and the exact route are admitted (exact executable/provider/model, authorization, permission profile, fresh proxy-quota evidence, no already-observed throttle on that exact route). GLM-5.3 Flash stays bounded read-only. Proxy AVAILABLE permits a useful real request; no separate upstream READY/smoke prerequisite is required.
2. Claude Code CLI + GLM-5.3 only after exact route/model/auth/liveness is proven on the current runtime.
3. SunDay lane executors / transitional lane-local Serena for lightweight semantic/local repository operations.
4. deterministic/native tools when inference is unnecessary.
5. GPT/Luna (GPT-5.6 Sol) directly only with a recorded GLM blocker (`BLOCKED`), or for work that policy keeps with the supervisor: decomposition, trust/authority/architecture, integration, final adjudication/acceptance.
6. GPT-6 Astra only for material unresolved architecture/trust ambiguity, contradictory high-impact findings, or difficult repeated failure after root-cause work.

A route-scoped execution-first policy for the authorized CoinTH GLM-5.4
route is recorded as an operator decision in
docs/work-orders/WO-P1-792-cointh-hermes-admission.md; its canonical change
sequence is not yet admitted. Until it is accepted into
docs/runbooks/cointh-glm-quota.md, the quota paragraph below applies to
every GLM route.

For Kilo, bind the exact executable and explicit claimed `--dir`; make the task prompt the first positional argument after `kilo run`, before flags such as `--model`, `--variant`, `--dir`, or `--file`. Do not require `kilo roll-call` or a separate upstream smoke/READY assertion before useful work; only an explicit failure from the actual request establishes that route's current throttle/unavailability. Immediately before every material GLM dispatch, make one fresh no-cache GET to `https://cointh.com/glm/api/quota` with `x-api-key` sourced only from the already-bound `COINTH_GLM_AUTH_TOKEN` environment variable. A complete consistent HTTP 200 tuple with `remaining_5h > 0` and no positive expiry flag is `PROXY_QUOTA_STATE=AVAILABLE`, including when `window_source=stale`; preserve that metadata but do not use it as a veto. `remaining_5h == 0` is `EXHAUSTED`; unavailable credentials, transport/non-200 errors, expired or malformed/inconsistent tuples are `UNKNOWN`. HTTP 401/403 is auth/entitlement evidence, never quota exhaustion. Do not infer upstream failure from proxy counters. Let the real authorized GLM request establish the route for that attempt; only an explicit upstream rate-limit response with reset evidence blocks that provider/model route until reset. Harvest/reconcile terminal delegated work before retry. Independent-review gates remain independent, and never silently substitute a different or paid model/provider. See `docs/runbooks/cointh-glm-quota.md`.

Parallel GLM lanes require independent READY work, explicit owners, known worktrees/branches/HEADs, valid non-overlapping claims/leases (a repository claim — issue + work order + claim comment — is not a runtime worker lease; name the one a sentence means), declared result destinations and a fan-in plan. `1 MUTABLE HOTSPOT = 1 MUTATION OWNER`.

Record one compact routing result: `GLM_OFFLOAD = DISPATCHED | NOT_BENEFICIAL | BLOCKED`, with bounded reason and safe harness/provider/model/quota-readiness/task/scope/result facts when material. `NOT_BENEFICIAL` must carry a concrete deterministic/no-inference reason; `BLOCKED` must carry a typed route/claim/WIP/permission reason. No empty prompts, manufactured tasks, redundant calls, or quota burning for token consumption alone; use available quota productively for real READY work. This record is routing evidence, not a new task/provider authority, and it never relaxes exact claim, mutation-owner, GLM task scope, independent R3 review identity, or GPT acceptance gates.

## 2B. Dispatch-first / harvest-later throughput rule

For substantial work, GPT-5.6 Sol should decompose the dependency DAG early,
bind independent READY lanes through the existing claim/lease authority (see
section 2A for the repository-claim versus runtime-lease distinction), and
dispatch eligible GLM-5.3 labor as soon as each lane is safe. Do not serialize
independent lanes merely to read the previous GLM report first. Sol remains an
active integrator: while delegated lanes run, continue non-overlapping
architecture, integration, deterministic verification, blocker diagnosis, and
routing of the next READY lane. Harvest GLM results later at material fan-in
points, reconcile them against Git/runtime/durable evidence, then repair or
integrate in bounded batches.

This rule optimizes accepted throughput, not agent count or token minimization.
Use available authorized quota productively, but never exceed WIP/provider
capacity, paid-cost approvals, claim/scope boundaries, or `1 MUTABLE HOTSPOT =
1 MUTATION OWNER`. Quota-state semantics and pre-dispatch quota mechanics are
defined once in section 2A and `docs/runbooks/cointh-glm-quota.md`; apply them
by reference instead of restating them here. Do not repeat probes before reset
without material evidence change. Harvest terminal executions before any retry
under the existing claim/WIP/ownership rules.

JEV remains a bounded advisory only. The quota PreToolUse guard never calls it. That Codex PreToolUse registration is a quota guard only: it performs the one fresh secret-safe CoinTH GET and passes/denies the single matching GLM call. It never selects models, creates tasks, or dispatches work, and it is not a second scheduler/model authority. The accepted A-Faster `FANOUT_TARGET`/`AUTO_REFILL_REQUIRED` markers and the global WIP budget remain the capacity authorities.
At the task-routing seam, an explicitly admitted JEV family may suggest or rank
only among candidates already eligible under deterministic capability,
quota, authority, and WIP checks. JEV cannot decide those facts or grant route,
claim, mutation, review, or completion authority. The current default is OFF;
the model/executor-selection family has no separate admission in the current
runbook, so use the deterministic capability matrix until that gate changes.

Harness-native commands such as `/goal`, `/plan`, `/init`, skills loops, or
similar Kilo/Claude Code/ZCode features may be used when the exact installed
harness proves support. These commands are execution accelerators only; they do
not replace the durable WO/task packet, claim/lease, result destination,
verification, or GPT acceptance authority.

## 3. Fast path principle

Optimize for accepted outcomes, not number of active agents.

Default delivery:

```text
RECOVER MINIMUM STATE
-> CLASSIFY RISK
-> CLAIM NON-OVERLAPPING SCOPE
-> IMPLEMENT IN ONE COHERENT BATCH
-> TARGETED VERIFY
-> FREEZE CANDIDATE
-> PARALLEL REVIEW + CI AS RISK REQUIRES
-> BATCH REPAIR CONFIRMED FINDINGS
-> ACCEPT / MERGE / POST-MAIN VERIFY / CHECKPOINT
```

Do not run the maximum-assurance loop for every task. Use the lowest risk tier that truthfully covers blast radius.

`FAST_EXECUTION_PROTOCOL.md` (sections 2-4) remains the authority for each risk tier's verification floor, including what R2 requires before merge. Fast-path routing may remove redundant ceremony, but it must not weaken that floor.

## 4. Normal fast path

Use for R0/R1/R2 work that matches no `R3` escalation trigger in `FAST_EXECUTION_PROTOCOL.md` section 2.

```text
1. Recover only the entry files selected by PROJECT-GRAPH.
2. Verify the mutation gate defined by `docs/agent-collab/COLLAB_PROTOCOL.md` section 2.
3. Assign one executor: GPT, Worker, ZCode/GLM, or native tools.
4. Let the executor continue through safe micro-steps, or through one admitted multi-phase Goal per `FAST_EXECUTION_PROTOCOL.md` section 3, without asking the user for "continue".
5. Run targeted + directly related verification.
6. Run the risk-tier adversarial batch before freeze when the tier floor requires it.
7. Freeze one candidate SHA.
8. Start independent read-only review and CI in parallel according to the tier floor.
9. Batch all confirmed findings into one repair pass.
10. Rereview only changed/high-risk boundaries unless the repair broadens scope.
11. Merge only after exact-SHA evidence satisfies repository policy.
```

## 5. High-risk path

Use R3 when the work matches the `R3` escalation triggers in
`FAST_EXECUTION_PROTOCOL.md` section 2; that list is the single definition
home and is not restated here. The `R3` loop in the same protocol (section 3)
keeps the full authority/failure-model framing, independent exact-SHA review,
strongest deterministic verification, hosted CI, post-main/live/release proof,
and durable closeout.

## 6. Parallel review and CI fan-out/fan-in

After a coherent candidate is frozen:

- run deterministic checks/CI and independent read-only review concurrently where possible;
- bind every result to exact repo, branch, task, commit SHA and changed files;
- do not ask multiple reviewers to review moving intermediate commits;
- collect findings once, deduplicate them, classify severity, then repair in one bounded batch;
- do not rerun broad suites or full rereviews unless the repair changes the trusted boundary.

This follows the repository WIP limit (`FAST_EXECUTION_PROTOCOL.md` section 8; numeric source `PROJECT-GRAPH.yaml` `rules.default_wip`; cross-repo accounting under section 1 "Global cross-repo WIP accounting") unless the active work order explicitly narrows or expands it.

## 7. Anti-loop / anti-latency rules

Stop repeating slow loops.

- Do not reread large docs not selected by `PROJECT-GRAPH.yaml`.
- Do not ask the user to type `continue` when a safe next micro-step exists.
- Do not run full suites after every trivial edit.
- Do not open a PR for each small adversarial finding by default.
- Do not create fresh long prompts when a durable WO/task packet exists.
- Do not poll CI forever; inspect once, classify, then checkpoint if external.
- Do not retry transport/tool failure as if it were product failure.
- Do not retry the same repair twice without new evidence; switch to root-cause mode.
- Do not maximize Worker count merely because Workers exist.
- Do not update `CURRENT-WORK.md`, `handoff.md`, or `COLLAB.md` after every tiny step; checkpoint them at material boundaries.

## 8. Tool failure classification

Classify accurately:

- `PLUGIN_NOT_EXPOSED_TO_CHAT`
- `PLUGIN_AUTH_REQUIRED`
- `RATE_LIMITED`
- `TRANSPORT_FAILURE`
- `DEVICE_OFFLINE`
- `DEVICE_IDENTITY_UNKNOWN`
- `TARGET_RUNTIME_UNKNOWN`
- `WORKER_BUSY`
- `WORKER_STATE_UNKNOWN`
- `CONTEXT_DRIFT`
- `ACTIVE_PROJECT_MISMATCH`
- `CLAIM_CONFLICT`
- `DIRTY_WORKTREE_UNEXPLAINED`
- `PERMISSION_DENIED`
- `PERMISSION_FAILURE`
- `RUNTIME_UNVERIFIED`
- `COST_UNKNOWN`
- `UNKNOWN_FAILURE`

`PERMISSION_DENIED` — the harness refused a listed packet path or tool; a
scope blocker: record it, never bypass it, and continue independent ready
work (protocol section 3). `PERMISSION_FAILURE` — a tool failed for a
permission reason outside packet scope.

A failed tool blocks only the dependent step. Continue other safe independent work when possible.

## 9. Cost-first routing

Use existing/free capacity first. Before paid usage or plan upgrade:

1. identify whether the free/current tier is enough;
2. estimate benefit and cost where possible;
3. provide a free fallback;
4. require explicit user authorization for paid plans, credits, or material pay-as-you-go usage.

OpenAI API billing is separate from ChatGPT subscription.

## 10. Completion invariant

Tools accelerate execution. They do not replace authority.

```text
MODEL PROPOSES
-> CORE SURFACES EXECUTE
-> TESTS/CI/DIFFS VERIFY
-> INDEPENDENT REVIEW CHALLENGES
-> GPT/INTEGRATOR ACCEPTS
-> DURABLE STATE REMEMBERS
```

A native goal's completion report is lane output like any other: process exit, native goal completion and an accepted work order are three different states, defined in `FAST_EXECUTION_PROTOCOL.md` section 3.
