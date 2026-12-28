# Master Goal V2 unified design — architecture record

Status: PROPOSED / NON-BINDING

Nothing in this document is implemented, moved or decided until the owner decides O-REPO and the GPT integrator completes an architecture review; no Phase 5 or Phase 6 mutation starts before both.

This record proposes, for review only, the modular-monolith boundaries, the mapping of the proposed `sunday-*` modules onto existing modules, the single authorities, the typed contracts, the data stance and the headless-core stance that later, separately gated work must be checked against (deliverable "Architecture record", plan-phase4-excerpt.md).

Companion documents: [repository evaluation](2026-12-08-mgv2-repository-evaluation.md), [security model](2026-12-08-mgv2-security-model.md), [migration contracts](2026-12-08-mgv2-migration-contracts.md).

How to read: a source is named in parentheses: a repository path, an issue or PR number, or an input file resolved by the source key below. "Requirements addendum" means `docs/plans/2026-11-17-sundayfamily-ai-edge-production-requirements.md`. A statement with no source starts with `Proposed:` or sits in a section marked as a proposal. Conditions are stated, not dated statuses.

Source key: the durable origin and the state at this head of every input file cited in this record; the three companion documents link here.

| Input file | Durable origin | State at this head |
|---|---|---|
| `plan-phase4-excerpt.md` | Phase 4 table and binding decisions D10 to D12 of the Master Goal V2 plan (Kilo plan `1796654081553-master-goal-v2-p0-p6-execution-plan`), raised for issue #790 / WO-P1-790; the plan is not a repository file (docs/work-orders/WO-P1-803-unified-design.md, Authority and scope) | Not a repository file. Its Phase 4 table is restated in the Deliverable table of `docs/work-orders/WO-P1-803-unified-design.md`; the D10 to D12 wording is cited to the plan itself |
| `v2-roadmap-section15.md` | Section 15 of `docs/plans/2026-11-13-sunday-family-unified-dashboard-routing-roadmap.md`, as proposed in PR #799 | PR #799 is open, not merged at this head: the section is a proposal, and every statement cited to it rests on a proposed section |
| `pr754-rust-ui-feasibility.md` | The body of PR #754 | Parked, a foreign lane that is read and never edited (docs/work-orders/WO-P1-803-unified-design.md, Checkpoint); proposal only |
| `research-facts.md` | The first docstring line of each module under `src/a_conductor/`, gathered read-only for `docs/work-orders/WO-P1-803-unified-design.md` (its Checkpoint); the Hermes rows of §8 come from a Hermes Agent clone at commit `0f459803909560c4b2cfd4e4d9dd83e63fbf49ce` (research-facts.md; docs/work-orders/WO-P1-803-unified-design.md, Checkpoint) | A fact sheet on an ignored surface; any line can be checked against the module file itself |

## 1. Stance

The first column is the plan's wording; the middle column is this record's reading of it.

| Stance item | What it means here | Source |
|---|---|---|
| Modular monolith | One Python package with explicit module boundaries; no service split is proposed | plan-phase4-excerpt.md (deliverable "Architecture record"); pyproject.toml (one package and its `graph` subpackage under `src`) |
| Headless core with an optional shell | The authorities and the API run without a window; the Tk desktop app and the web subapp are shells over them; an optional Tauri / React shell is a proposal only | plan-phase4-excerpt.md; PROJECT-PLAN.md §27 |
| Local-first SQLite | Durable state stays in local SQLite stores; no remote store is proposed | plan-phase4-excerpt.md; research-facts.md (`execution_store.py`, `job_store.py`, `graph/store.py`, `persistence.py`) |
| No second scheduler | `graph/scheduler.py` ("Pure deterministic scheduler") is the only module whose description names it a scheduler; `orchestration_dispatcher.py` is recorded as "No scheduler, store, retry or lock" | research-facts.md; PROJECT-PLAN.md §24 rule 4 |
| Single authorities | Each authority is held by the module or authority named in the table below; four modules were read in full, the rest are known by their research-facts.md description | research-facts.md; plan-phase4-excerpt.md ("single authorities") |
| Layout today | `src/a_conductor` is flat and `graph/` is its only subpackage | research-facts.md (module table) |

The single authorities and the modules that hold them today (quoted descriptions are from research-facts.md):

| Authority | Module today | What it holds |
|---|---|---|
| Work order and claim authority | No module: the issue-bound Work Order and claim record (AGENTS.md, Development discipline; PROJECT-GRAPH.yaml `claim_before_product_or_source_mutation`); `awiki_claim_reader.py` is its read adapter only | Every multi-step implementation chunk has a work order; a lane is classified and claimed before any product or source mutation (AGENTS.md, Development discipline and startup path) |
| Command admission | `command_gateway.py` | Read in full: pure, no I/O; one consequential operator command becomes a typed ADMIT bound to the exact evidence set or a typed DENY; the intent is derived from the action class, never from the caller's label; observed worktree identity is the only truth; MUTATE needs an active lease covering the whole scope, a safe dedupe decision and a fence held here |
| Repository claim, read adapter | `awiki_claim_reader.py` | "Read-only #551 adapter; a satisfied claim is not runtime mutation authority." |
| Provider execution authority | `provider_execution_authority.py` | "Immutable provider-execution authority derived from exact task-contract bytes." |
| Provider service authorization | `provider_service_authorization.py` | Read in full: owns only SERVICE_AUTHORIZED; performs no I/O; authorization evidence is a SHA-256 digest; stale terms, generation or evidence is denied |
| Provider trust and egress policy | `provider_policy.py` | Read in full: pure; unknown or missing policy evidence always fails closed |
| Semantic admission | `semantic_admission.py` | "Production admission boundary for provider-neutral semantic decisions." |
| DEX admission | `dex_admission.py` | Read in full: authority-gated admission issuer that creates no new claim authority; the first decision for an identity is permanent |
| Worker lease | `worker_lease.py` | "AHA-4A atomic worker leasing and deterministic fallback." |
| Scheduler | `graph/scheduler.py` | "GE-6 — Pure deterministic scheduler (ADR GE-0006)." |

## 2. Proposed modules onto existing modules

Responsibilities, homes and the "missing" column are proposals. The "existing modules" column names only modules listed in research-facts.md and does not assert that any of them moves.

| Proposed module | Responsibility (Proposed) | Existing modules that already do part of it | What is missing |
|---|---|---|---|
| `sunday-core` | Domain types, durable records and stores, lifecycle policy, graph engine | `domain.py`, `persistence.py`, `execution_record.py`, `execution_store.py`, `job_store.py`, `lifecycle.py`, `graph/dag.py`, `graph/scheduler.py`, `graph/store.py` | A written rule that nothing in the core reaches a shell, a provider or the network; the layout is flat today (research-facts.md) |
| `sunday-conductor` | Admission and coordination: command gateway, claim reading, leases, WIP, dedupe, closeout; it calls the single scheduler in `sunday-core` and schedules nothing itself | `command_gateway.py`, `awiki_claim_reader.py`, `worker_lease.py`, `elastic_wip_policy.py`, `execution_deduplication.py`, `job_control.py`, `job_execution.py`, `goal_closeout.py`, `next_ready_continuation.py`, `graph/dispatch.py` | Nothing new to build; an explicit rule that no other module may schedule (Proposed) |
| `sunday-memory` | Durable continuity and provenance references only; knowledge stays in A-Wiki | `continuity_guard.py`, `continuity_projection.py`, `context_rollover_guard.py`, `origin_provenance.py`, `memory_presence.py` | Cross-device retrieval is not proven (T24 and WP-H in v2-roadmap-section15.md); any retrieval layer is Proposed |
| `sunday-skills` | Skill shortlist and provenance hints; no second skill SSOT | `skill_shortlist_projection.py` | Skill provenance and per-platform enablement: no implementing module found in research-facts.md (Proposed) |
| `sunday-execution` | Supervised native execution, runners, harness adapters, recovery | `supervised_execution.py`, `supervised_run_coordinator.py`, `native_execution.py`, `native_operations.py`, `owned_process.py`, `recovery_reconciliation.py`, `transport_recovery.py`, `claude_code_harness.py`, `kilo_harness.py`, `zcode_runner.py` | A stable interface behind which an isolated pilot could sit (pr754-rust-ui-feasibility.md); none is named in research-facts.md (Proposed) |
| `sunday-mcp` | MCP transport adapters and health classification | `serena_transport_adapter.py`, `kilo_mcp_health.py`, `sidecar_codex_bridge.py` | A typed client contract for further native MCP clients (the `sunday_family_architecture` node in PROJECT-GRAPH.yaml makes native MCP/API/CLI client integration a required reading topic; no implementing module found in research-facts.md — Proposed) |
| `sunday-security` | Trust and egress policy, service authorization, API boundary, secret handling | `provider_policy.py`, `provider_service_authorization.py`, `web_api_auth.py`, `awiki_secret_writer.py`, `awiki_environment_resolver.py`, `tunnel_boundaries.py`, `runtime_setup.py` | Keychain, TLS, audit trail, signature verification, dependency verification: no implementing module found in research-facts.md (Proposed); see the security model |
| `sunday-network` | Loopback API, monitor views, tunnel boundaries, the DEX wire to SRM | `web_api.py`, `monitor_api.py`, `monitor_projection.py`, `monitor_live_provider.py`, `sidecar_relay.py`, `dex_wire.py`, `dex_evidence.py`, `dex_identity.py`, `dex_admission.py` | Authenticated remote operator mode (SF-WEB-7, PROJECT-PLAN.md §27) and an approved transport (T25, v2-roadmap-section15.md) are not proven; Proposed |
| `sunday-providers` | Provider configuration, selection and fallback, quota, cost, semantic decision, provider admission | `provider_config_store.py`, `provider_configuration.py`, `provider_fallback_policy.py`, `provider_cost_preference.py`, `zai_quota_probe.py`, `typesafe_semantic_provider.py`, `semantic_decision.py`, `semantic_admission.py`, `provider_execution_authority.py`, `eval_corpus.py` | A verified alias or failover runtime does not exist (v2-roadmap-section15.md §15.4); Proposed |
| `sunday-telemetry` | Read-only projections: cockpit, fleet, evidence pack, route usage, hook bus | `cockpit_projection.py`, `fleet_projection.py`, `evidence_pack_projection.py`, `route_telemetry_projection.py`, `provider_selection_observability.py`, `model_artifact_freshness_projection.py`, `hook_bus.py`, `hook_stm.py` | Measured end-to-end resource and cost acceptance (T29, v2-roadmap-section15.md); Proposed |
| `sunday-cli` | Command-line entry points over the same authorities | `desktop_app.py`, `operator_protocol.py`, `operator_wire.py`, `operator_dispatch.py`, `telegram_operator_commands.py` | A `doctor` / readiness command (requirements addendum §6 item 5): no implementing module found in research-facts.md (Proposed) |

## 3. Boundaries

This section is a proposal: it states who may depend on whom. The "existing basis" column cites the rule that already binds the same direction.

| From | To | Proposed rule | Existing basis |
|---|---|---|---|
| Any shell (Tk, web subapp, optional Tauri / React shell) | Core | A shell reads typed projections and submits bounded operator requests; it never reads a store directly and never holds authority | PROJECT-PLAN.md §27 (presentation and bounded operator intent, never SSoT) |
| Core | Any shell | Never: the core carries no user-interface dependency and imports nothing from a shell | Proposed; PROJECT-PLAN.md §27 (headless authority and API) |
| Execution modules | Admission authorities | Execution consumes an admission and never derives one | `command_gateway.py` (only consuming an ADMIT's exact digest claims admission downstream) |
| Observability (hook bus, STM, monitor projections) | Authority state | Read-only; a monitoring failure may degrade visibility but never rewrites task truth | PROJECT-PLAN.md §25 |
| Conductor | SunDayRemoteMCP (SRM) | Conductor owns admission, reconciliation, receipt and acceptance; SRM owns physical supervision and immutable collection evidence only | PROJECT-PLAN.md §19 (ADR-0002 boundary); research-facts.md (`dex_wire.py`) |
| Conductor | A-Wiki | Reuse or wrap A-Wiki orchestration primitives when practical; no second incompatible memory, claim, work-order or orchestration universe | PROJECT-PLAN.md §15, §16; requirements addendum §1 |
| Browser code | SRM mutation surfaces | Never; consequential controls go through the Command Gateway | PROJECT-PLAN.md §27 |
| Proposed `sunday-core` | Every other proposed module | Depends on none of them; this is a new rule, because the layout is flat today | research-facts.md |

Not verified in this lane: whether any module outside the desktop family imports `desktop_ui.py` or `desktop_control.py`. research-facts.md describes the first as the Tk adapter and the second as a facade over services; import direction was not inspected.

## 4. Typed contracts

What exists is cited; the last column is a proposal.

| Contract | What exists | Source | What is proposed |
|---|---|---|---|
| Operator wire | `operator_protocol.py` (transport-neutral bounded operator protocol), `operator_wire.py` (strict bounded JSON wire codec), `operator_dispatch.py` | research-facts.md | No change; freeze it as the only shell-to-authority command contract (Proposed) |
| DEX wire | `dex_wire.py` ("admission → dispatch → collect → receipt wiring"), `dex_admission.py` (read in full: idempotent decisions bound to a binding digest; denials are frozen), `dex_evidence.py` (strict collection-evidence decoder), `dex_identity.py` (physical identity and binding digest helpers) | research-facts.md; dex_admission.py | No change to semantics; an explicit wire version (Proposed) |
| DEX boundary documents | `docs/adr/ADR-0002-dex-execution-admission-receipt-boundary.md` and its normative contract `docs/contracts/execution-admission-receipt-v1.md` are named as the frozen cross-repo boundary | PROJECT-PLAN.md §19 | None |
| Hook contract | `hook_bus.py` (Hook Contract 1.0.0 consumer), `control_hook_adapter.py` (Hook Contract v1 OBSERVE envelope) | research-facts.md; PROJECT-PLAN.md §25 | None |
| Orchestration signal | `orchestration.py` (`orch-signal.v1`; "Decoding data never grants execution authority") | research-facts.md | None |
| `schemas/` | No `schemas/` path of this repository appears in this lane's read set; `jsonschema` is a test dependency | pyproject.toml | Proposed: one versioned `schemas/` home for the contracts above, reconciled first with the documents under `docs/contracts/` (PROJECT-PLAN.md §16, §19, §27) under the REUSE-before-build gate (PROJECT-PLAN.md §16) |

## 5. Data

| Item | What it is | Source |
|---|---|---|
| `provider_config_store.py` | SQLite persistence for non-secret provider configuration and observations | research-facts.md; requirements addendum §10.5 |
| Control-center database | The addendum calls it "the existing control SQLite" and places non-secret provider config in it; the repository contract names a live default database that a smoke test must not target (AGENTS.md, Repo map & developer commands); the path is not reproduced here | requirements addendum §10.5 |
| Other local stores | `execution_store.py` (durable execution records), `job_store.py` (durable job state), `graph/store.py` (TaskGraph), `persistence.py` (Project and worker registry), `lifecycle_journal.py` (append-only lifecycle checkpoints), `serena_config_store.py` (non-secret runtime configuration metadata; storage type not stated in research-facts.md) | research-facts.md |
| Secrets today | Resolved through the private A-Wiki Drive contract (`awiki_environment_resolver.py`); written, among the modules this lane read, only by the bounded writer, for allowlisted keys, into one `secrets/global.env` file under an explicitly supplied private root | research-facts.md; awiki_secret_writer.py |
| Secrets kept out of | Logs and UI; source-controlled configuration; the frontend, which keeps only reference handles and metadata; any external model by default | PROJECT-PLAN.md §12; requirements addendum §2, §3 |

Proposed: secrets never live in any SQLite store, in this repository, in the browser or in a public repository (D12, plan-phase4-excerpt.md). The private layer itself is described by the repository contract (AGENTS.md, Important/secret files); whether that description is complete was not verified in this lane and is listed as an open point for the architecture review.

## 6. Headless core and shells

| Kind | Item | Statement | Source |
|---|---|---|---|
| Today | Tk desktop entry point | Console script `a-conductor` pointing at `a_conductor.desktop_app:main`; `desktop_app.py` is the "desktop bootstrap and CLI entrypoint"; `desktop_ui.py` is the Tkinter adapter; `tkinterweb` packages are dependencies | pyproject.toml; research-facts.md |
| Today | Loopback API | Console script `a-conductor-web` pointing at `a_conductor.web_api:main`; `web_api.py` is the "headless read-only ASGI view over existing cockpit authorities"; the boundary admits POST and DELETE under the workers and connectors prefixes and PATCH under the connectors prefix (`web_api_auth.py`); see the security model §15; `fastapi` and `uvicorn` are dependencies | pyproject.toml; research-facts.md; web_api_auth.py |
| Today | Bearer boundary | `web_api_auth.py` (read in full): exact Host and Origin checks on loopback, a bearer token compared in constant time, duplicate Host, Origin or Authorization headers rejected, WebSockets closed, a connection cap, `Cache-Control: no-store` | web_api_auth.py |
| Today | React + Vite web subapp | `web/sunday-family/package.json`: private package, React 19, Vite 6, TypeScript 5.9, a type-check-then-build script and a Vitest test script; 13 files under `src` | web/sunday-family/package.json; research-facts.md |
| Today | Tk stays | Tk/Ttk remains the accepted current shell until Web/PWA parity and rollback gates pass; the long-term direction is headless authority and API, SRM headless execution and a React/TypeScript/Vite PWA | PROJECT-PLAN.md §27 |
| Proposed | Optional Tauri / React shell | A shell behind the same authorities; before any step, compare size, startup time, memory, accessibility, feature parity, update path, Windows security and recovery | plan-phase4-excerpt.md; pr754-rust-ui-feasibility.md |
| Proposed | No second authority | A shell is presentation plus bounded operator intent; browser code never calls SRM mutation surfaces directly; an optional launcher must not create a second UI or state authority | PROJECT-PLAN.md §27 |

## 7. The Rust question

The stance is fixed by the plan (D10) and is not reopened here: Strangler Fig only, Inventory → Baseline → Isolated Pilot → Compatibility Adapter → Parity → Verification → Controlled Cutover (plan-phase4-excerpt.md). The actual repository basis is a Python control plane with a native Tk GUI and a separate React/Vite web subapp, not a Tauri or Rust product (pr754-rust-ui-feasibility.md).

| Option | What the record rests on | Source |
|---|---|---|
| PR #754 option A (Rust) — keep and optimize the current stack | The default until PR #754 option B (Rust) demonstrates a durable total-cost advantage | pr754-rust-ui-feasibility.md |
| PR #754 option B (Rust) — isolated Rust behind a stable interface | An isolated supervisor or daemon, a log or trace parser, a queue or event throughput kernel, or low-overhead local tooling, only if real profiling reveals Python bottlenecks and a stable IPC boundary can isolate the change; accepted only behind a stable interface, with compatibility tests and an explicit rollback path | pr754-rust-ui-feasibility.md; D10 in plan-phase4-excerpt.md |
| PR #754 option C (Rust) — broad rewrite | Needs a separate owner-approved ADR and rollback plan | pr754-rust-ui-feasibility.md; D10 in plan-phase4-excerpt.md |
| Recommendation on record | "Partial exploration rather than rewrite"; the stack is not rewritten for packaging convenience; a mature Python orchestrator already owns job, lease and security semantics | pr754-rust-ui-feasibility.md; D10 in plan-phase4-excerpt.md (accepted addendum §6) |

### Baseline and gates

Baseline: the WP-0.2 baseline (#801) is to be treated as the evidence of record for performance, to be quoted only as measurements with its stated variance, never as targets. This is an instruction of the drafting brief that neither the plan excerpt nor `docs/work-orders/WO-P1-803-unified-design.md` carries, so it is recorded as an instruction, not as a sourced fact; the baseline itself is #801. Its figures are not in this lane's read set, so this record quotes no number; any later use takes them from #801 with that variance.

v2-roadmap-section15.md carries no list titled "Phase 5". The gates it records, which any later mutation must pass, are:

| Gate | What it covers | Source |
|---|---|---|
| Gate before any Phase 5 or Phase 6 mutation | Owner decision O-REPO plus the GPT integrator's architecture review | plan-phase4-excerpt.md |
| Rust row | Parked: keep-and-optimize until an isolated pilot shows a measured advantage; a broad rewrite needs an owner ADR | v2-roadmap-section15.md §15.6 |
| O4 | Rust toolchain and CI job: open | v2-roadmap-section15.md §15.9 |
| G-OWN | Every lane: repo, worktree, branch, HEAD, claim, non-overlap, global WIP | v2-roadmap-section15.md §15.6 |
| G-TRUTH | Before any UI reads V2 state | v2-roadmap-section15.md §15.6 |
| G-ACTION | Exact-action approval (T26, T27) | v2-roadmap-section15.md §15.6 |
| G-GOAL | Durable recovery (T11–T17, T21–T23) | v2-roadmap-section15.md §15.6 |
| G-RELEASE | Wave 5: exact-SHA CI and independent review (T31), post-main and release verification (T32); needs explicit release permission (O3) | v2-roadmap-section15.md §15.5, §15.6, §15.9 |
| PR #754 go/no-go | Parity against the accepted state machine and typed telemetry contracts, crash, restart and lock consistency tests, Windows packaged end-to-end runs, log diagnostics, p95 CPU, memory and startup benchmarks, transparent ownership and rollback; implementation waits for UX-1 and a new scoped work order | pr754-rust-ui-feasibility.md |

## 8. Reference take-aways

The Hermes Agent reference is used for installation, extensibility, memory, skills and CLI usability observations only (plan-phase4-excerpt.md).

| Observation | Statement | Source |
|---|---|---|
| Layout | Top-level directories named `skills`, `optional-skills`, `plugins`, `plugin-catalog`, `persistence`, `cron`, `acp_adapter`, `locales`, beside shell-specific activation scripts and per-OS setup scripts | research-facts.md (Hermes Agent reference) |
| Documentation | README headings "Quick Install", "Getting Started" and "CLI vs Messaging Quick Reference"; the `docs/` directory holds no files | research-facts.md |
| Reference points named by the plan | Install layout, desktop packages, a skills audit, per-platform skill enablement, profiles, built-in memory | plan-phase4-excerpt.md |
| Take-aways | Proposed, from the rows above: compare our install layout and readiness command with that layout; read the skills and optional-skills directories as one extensibility layout to compare, not to copy; read a CLI-versus-messaging reference as a usability pattern to compare for the Thai-first CLI | Proposed |

Not inspected in this lane: the mechanisms behind the plan's reference points (skills audit, per-platform enablement, profiles, memory). Installer sentence: the Hermes `curl | sh` installer pattern is not adopted (plan-phase4-excerpt.md); the requirement is pinned, signed and verified artifacts and no unverified pipe-to-shell (requirements addendum §6 item 2).

## 9. What this record does not decide

| Open point | Gate owner | Source |
|---|---|---|
| Repository structure (repository option A, B or C) | Owner, through O-REPO, after the Phase 4 evaluation | plan-phase4-excerpt.md (D11) |
| Any Phase 5 or Phase 6 mutation | Owner (O-REPO) and the GPT integrator (architecture review) | plan-phase4-excerpt.md |
| Any Rust step beyond keep-and-optimize | Owner ADR for a broad rewrite; O4 for toolchain and CI job | plan-phase4-excerpt.md (D10); v2-roadmap-section15.md §15.9 |
| Tk retirement | Separately proven parity and rollback gates; not this record | PROJECT-PLAN.md §27 (SF-WEB-6) |
| UX and visual direction | Owner; the UX-1 decisions are recorded as accepted and not reopened; UX-2 remains open | v2-roadmap-section15.md §15.6 |
| Merge authority | GPT integrator and owner (O1) | v2-roadmap-section15.md §15.9 |
| Public release | Owner (O3) | v2-roadmap-section15.md §15.9 |
| Transport and device trust | Owner; separate decisions, not granted here | v2-roadmap-section15.md §15.7 |
| Consolidating SRM into a public repository | Owner (O3); D12 names no further condition | plan-phase4-excerpt.md (D12) |
| Claim and scope for any later lane | Existing Work Order and claim authority; the canonical claim route is recorded as not accepted | v2-roadmap-section15.md §15.6; PROJECT-GRAPH.yaml |
