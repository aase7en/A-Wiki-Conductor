# Master Goal V2 unified design — migration contracts

Status: PROPOSED / NON-BINDING

Nothing in this document is implemented, moved or decided until the owner decides O-REPO and the GPT integrator completes an architecture review; no Phase 5 or Phase 6 mutation starts before both.

These contracts state what later, separately gated work must evidence before any component is moved behind a stable interface; nothing migrates now and no adapter option is chosen (deliverable "Migration contracts", plan-phase4-excerpt.md).

Companion documents: [architecture record](2026-12-08-mgv2-unified-design-architecture-record.md), [repository evaluation](2026-12-08-mgv2-repository-evaluation.md), [security model](2026-12-08-mgv2-security-model.md).

How to read: a source is named in parentheses: a repository path, an issue or PR number, or an input file resolved by the source key of the architecture record. "Requirements addendum" means `docs/plans/2026-11-17-sundayfamily-ai-edge-production-requirements.md`. The origin and state at this head of every input file cited here are given in the source key of the [architecture record](2026-12-08-mgv2-unified-design-architecture-record.md): `v2-roadmap-section15.md` is section 15 as proposed in PR #799, which is open and not merged at this head, so statements cited to it rest on a proposed section; `pr754-rust-ui-feasibility.md` is the body of PR #754, parked, proposal only. Proposed homes are the proposed modules of the architecture record; existing modules are named as research-facts.md lists them.

## 1. Purpose and limits

| Item | Statement | Source |
|---|---|---|
| Purpose | Contracts for later, separately gated work, if a component is ever moved behind a stable interface; Strangler Fig only: Inventory → Baseline → Isolated Pilot → Compatibility Adapter → Parity → Verification → Controlled Cutover | plan-phase4-excerpt.md (D10) |
| Nothing migrates now | Phase 4 is read-only research; nothing is mutated | plan-phase4-excerpt.md (Phase 4) |
| No authority moves | No claim, lease or admission semantic moves; each stays with the module named in the architecture record §1. Review, merge, release and acceptance stay with the GPT integrator and owner (architecture record §9; AGENTS.md, default delivery model) | research-facts.md |
| Gate before any step | Owner decision O-REPO plus the GPT integrator's architecture review, before any Phase 5 or Phase 6 mutation | plan-phase4-excerpt.md |
| Status of this document | Every parity row is NOT_STARTED; no adapter option is chosen | this document, §3 and §4 |
| Evidence of record | The WP-0.2 baseline (#801) for performance; its figures are not in this lane's read set, so none is quoted | #801; the instruction to use it comes from the drafting brief and is carried by neither the plan excerpt nor the work order, so it is not a sourced fact |

## 2. Strangler-Fig gates

Five named gate classes; all are proposals. "Who accepts" names existing authorities only: the GPT integrator holds architecture, trust-boundary, merge, release and acceptance (PROJECT-GRAPH.yaml, `architecture_trust_ssot_acceptance_merge_default`); a lane needs an admitted Work Order and claim (PROJECT-GRAPH.yaml, `claim_before_product_or_source_mutation`); release needs explicit permission (O3, v2-roadmap-section15.md §15.9).

| Gate class | Entry condition | Evidence required | Who accepts |
|---|---|---|---|
| Contract freeze | The component's inputs, outputs and failure types are written as a typed contract, and the existing tests pass on the exact head | The contract text or schema; a CI run on that exact head (T31, v2-roadmap-section15.md §15.5) | GPT integrator (architecture and trust boundary) |
| Parity | The frozen contract is accepted | Identical fixtures run through incumbent and candidate with matching outputs, and the fixture set itself | GPT integrator; independent review by risk (requirements addendum §7; PROJECT-PLAN.md §15) |
| Shadow run | Parity is accepted | The candidate runs beside the incumbent on real workloads with every divergence typed; p95 CPU, memory and startup benchmarks; crash, restart and lock consistency tests; Windows packaged end-to-end run (pr754-rust-ui-feasibility.md) | GPT integrator; R3 work needs GPT failure-model framing before implementation, not only before this gate (AGENTS.md, default delivery model; PROJECT-PLAN.md, primary delivery operating model) |
| Cutover | Shadow evidence is accepted and an admitted Work Order and claim exist for the exact head | Exact-head CI run, independent review, post-main CI run (T31 and T32, v2-roadmap-section15.md §15.5) | GPT integrator and owner (merge authority O1, v2-roadmap-section15.md §15.9); owner where release is involved (O3) |
| Rollback | Proven before any cutover | A test that disables the adapter and shows the incumbent path serving the same fixtures | Same as cutover |

### Gates per component

Which gate classes apply to which component group (proposed). The groups are convenience labels over existing modules, not decisions to move them.

| Component group (existing modules) | Gate classes | Note |
|---|---|---|
| Admission and policy authorities: `command_gateway.py`, `provider_policy.py`, `provider_service_authorization.py`, `dex_admission.py` | Freeze, parity, cutover, rollback | Proposed: no shadow run on live authority; the shadow comparison runs on recorded fixtures, because the authority must stay single (research-facts.md describes each as an admission or policy module) |
| Execution: `supervised_execution.py`, `supervised_run_coordinator.py`, `native_execution.py` | All five | The PR #754 candidate area: an isolated supervisor or daemon behind a stable boundary (pr754-rust-ui-feasibility.md). A Rust pilot also passes O4 (toolchain and CI job); a broad rewrite needs an owner ADR (v2-roadmap-section15.md §15.9, O4; plan-phase4-excerpt.md, D10; architecture record §7) |
| Network and DEX wire: `web_api.py`, `dex_wire.py`, `dex_evidence.py`, `dex_identity.py` | All five | The wire is a contract between two repositories; a freeze needs the exact-SHA set of both (PROJECT-GRAPH.yaml, `cross_repo_freeze_requires_exact_sha_set`) |
| Providers: `provider_configuration.py`, `provider_fallback_policy.py`, `semantic_decision.py` | All five | No live external provider call is part of a parity run; live invocation needs its own proof first (requirements addendum §8) |
| Telemetry projections: `cockpit_projection.py`, `route_telemetry_projection.py` | Freeze, parity, cutover, rollback | Projections are read-only; parity is equality of the projection over the same fixtures (Proposed) |
| Shell: `desktop_ui.py` and the web subapp | All five | Parity precedes any Tk retirement (PROJECT-PLAN.md §27, SF-WEB-6); the UX-2 gate stays an owner decision (v2-roadmap-section15.md §15.6) |

## 3. Feature-parity matrix

Template applied to components of the architecture record. "Target" names the proposed home, or "undecided" where the record proposes none; no move is decided. "Parity evidence" states what would have to be shown; nothing has been shown.

| Capability | Existing module | Target | Parity evidence | Status |
|---|---|---|---|---|
| Command admission | `command_gateway.py` | `sunday-conductor` | Identical ADMIT or DENY with identical reason code and evidence digest for one fixture set | NOT_STARTED |
| Repository claim reading | `awiki_claim_reader.py` | `sunday-conductor` | Same claim view for the same repository state; a satisfied claim still grants no mutation authority | NOT_STARTED |
| Worker leasing | `worker_lease.py` | `sunday-conductor` | Same lease decisions under the same contention fixtures | NOT_STARTED |
| Scheduling | `graph/scheduler.py` | `sunday-core` | Same ready sets and order on the same graphs | NOT_STARTED |
| Supervised execution | `supervised_execution.py` | `sunday-execution` | Same launch, inspect and collect outcomes under the fault-injection fixtures (`fault_injection.py`, research-facts.md) | NOT_STARTED |
| DEX admission and receipt | `dex_wire.py`, `dex_admission.py` | `sunday-network` | Same frozen decisions on replay; the fake substrate produces the same collection evidence (`dex_fake_substrate.py`, research-facts.md) | NOT_STARTED |
| Provider policy | `provider_policy.py` | `sunday-security` | Same allow or deny with the same reason code for every vocabulary combination | NOT_STARTED |
| Service authorization | `provider_service_authorization.py` | `sunday-security` | Same decision for every state, mode, terms and generation combination | NOT_STARTED |
| Loopback API | `web_api.py` | `sunday-network` | Same status codes and bodies for the read-only and admitted-write cases | NOT_STARTED |
| API boundary | `web_api_auth.py` | `sunday-security` | Same status codes and bodies for the gate, capacity and method allow-list cases | NOT_STARTED |
| Secret writing | `awiki_secret_writer.py` | `sunday-security` | Same typed outcomes, including rollback and RECOVERY_REQUIRED cases | NOT_STARTED |
| Update check | `update_checker.py` | undecided | Same result, including the error field, for the same release metadata | NOT_STARTED |
| Desktop shell | `desktop_ui.py` | undecided | Operator task parity against the accepted Tk behaviour (PROJECT-PLAN.md §27, SF-WEB-6) | NOT_STARTED |

## 4. Compatibility adapters

The three options the plan names, compared; there is no winner. The comparisons are general engineering expectations (proposed), not measurements; the coupling and failure-isolation cells are to be measured, and as written they read uniformly in favour of the sidecar; PR #754 asks for evidence of exactly the kind listed in the last column before any is chosen (pr754-rust-ui-feasibility.md).

| Option | Coupling | Failure isolation | Packaging | Testability | Evidence each would need |
|---|---|---|---|---|---|
| PyO3 in process with a Python fallback | High: a compiled extension tied to the interpreter's ABI and loaded into the same process | Low: a native fault is expected to take the interpreter down | Compiled wheels per platform and interpreter version | Direct import in the existing per-file pytest loop; the fallback path is testable on its own | Crash, restart and lock consistency tests; a wheel matrix for the supported platforms; parity tests for both paths |
| Sidecar binary | Low: a process boundary and a wire protocol | High: the supervisor can observe, stop and restart it independently | A second executable shipped and versioned with the package; the wire is an OS IPC channel or loopback only — no other listener | Contract tests over the wire with a fake producer, as the DEX tests already use a fake substrate (`dex_fake_substrate.py`, research-facts.md) | A frozen wire contract; transport-loss and restart tests; a packaged end-to-end run on each supported platform |
| cdylib + ctypes | Medium: a C ABI loaded into the process, independent of the interpreter's ABI | Low to medium: in-process, without interpreter ABI coupling | One dynamic library per platform beside the application; the library is verified against the signed release manifest (security model §9) before it is loaded | ctypes binding tests and C ABI conformance tests | ABI stability tests across builds; crash tests; library loading on each supported platform |

Existing names only, not implementations of these options: `sidecar_relay.py` ("dumb carrier") and `sidecar_codex_bridge.py` (research-facts.md). These contracts name no winning adapter; the choice is a later decision behind the gate.

## 5. Cutover and rollback

Procedure outline (proposed), one component at a time, in the plan's Strangler Fig order (plan-phase4-excerpt.md, D10):

1. Inventory: name the component, its callers and its typed contract.
2. Baseline: record the incumbent's behaviour and performance on the fixture set; performance numbers come from the WP-0.2 baseline (#801) with its stated variance, never as targets (#801; an instruction of the drafting brief, carried by neither the plan excerpt nor the work order).
3. Isolated pilot: the candidate sits behind the stable interface, inside an additive directory (D11, plan-phase4-excerpt.md).
4. Compatibility adapter: the incumbent stays callable; the adapter is the only switch.
5. Parity and shadow run: pass the gates in §2.
6. Verification: exact-head CI and independent review (T31, v2-roadmap-section15.md §15.5).
7. Controlled cutover: only under an admitted Work Order and claim, merged by the existing merge authority (O1, v2-roadmap-section15.md §15.9).

Rollback: disable the adapter, so that the incumbent path serves again. This wording is recorded by the drafting brief as the plan's Phase 5 acceptance wording; the plan's Phase 5 text itself is not in this lane's read set, and neither the plan excerpt nor `docs/work-orders/WO-P1-803-unified-design.md` carries it, so it is not a sourced fact; it was not verified in this lane and is listed as an open point for the architecture review. The rollback test of §2 must have passed before the cutover.

## 6. Evidence hooks

| Hook | What it provides here | Source |
|---|---|---|
| WP-0.2 baseline (#801) | The evidence of record for parity and performance; quote it only as measurements with the stated variance; its figures are not in this lane's read set | #801; the instruction to use it comes from the drafting brief and is carried by neither the plan excerpt nor the work order, so it is not a sourced fact |
| #551 effect fence | Authority hook: the read-only strict claim reader is merged (PR #734), but the effect fence and the mutable refill are not accepted; old-writer fencing is not proven (T17); a satisfied claim is not runtime mutation authority | v2-roadmap-section15.md §15.5, §15.6; research-facts.md (`awiki_claim_reader.py`) |
| Exact-head CI | Every gate in §2 cites a CI run on the exact head and an independent review bound to a frozen SHA; a cross-repository freeze needs the exact-SHA set | v2-roadmap-section15.md §15.5 (T31); PROJECT-PLAN.md (risk-tier fast execution); PROJECT-GRAPH.yaml (`cross_repo_freeze_requires_exact_sha_set`) |
