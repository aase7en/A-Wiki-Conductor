# WO-P1-814 — Preserve collector-specific failure diagnostics on materialization

Identity schema: GITHUB_ISSUE_V1
Issue: #814
Status: R0 BOOTSTRAP CANDIDATE / R2 SOURCE NOT ADMITTED
Risk: R0 document only; proposed R2 bounded shared diagnostic contract
Topology: CONTROL_PLANE_ONLY

## Authority and exact scope

New GitHub-backed child of [#739](https://github.com/aase7en/A-Wiki-Conductor/issues/739), specifically the delivered read-only Inspector provider seam from [WO-P1-750 / PR #751](https://github.com/aase7en/A-Wiki-Conductor/pull/751). Prior #739 slice 1 PR #740 and slice 2 #751 are merged and post-main verified; their identities and history remain unchanged. The child is a separate bounded repair, not a new Inspector, scheduler, router, provider or UI. Do not reuse WO739 or WO750 identities, amend their historical work orders, alter #776 UI scope or close the umbrella issue.

Verified remote main/base during proposal: `78bfd92a8cb7ab54bc5937d03091451c6ad4d84b`. R0 mutable scope is only this newly allocated child WO file. Proposed branch `docs/wo-p1-814-monitor-collector-materialization` must be proven absent and created from fresh exact main in an isolated clean scope. No source/claim/shared continuity/runtime mutation is granted by this document. Live ownership and WIP remain UNKNOWN until full gate rerun. Use 00-AGENT-ENTRY.md -> PROJECT-GRAPH.yaml -> AGENTS.md -> actual Git/claim -> CURRENT-WORK -> relevant WO, fast-execution and multi-agent nodes. No new claim store or manually fabricated COLLAB row.

Prospective R2 scope, not admitted: only `src/a_conductor/monitor_live_provider.py` and `tests/test_monitor_live_provider.py`. Exact pinned source blob `45dc51949e9bc51f2afefc1f3ba969947e85bf9c`; tests blob `f7703f26c0f682eebaa4eb2eade1f1cfa43dae50`. Re-pin base, remote PR scope, branches, actual clear owner, worktree/HEAD, dirty state and claim before touching either file. Historical slice-2 claim release in [#739 checkpoint](https://github.com/aase7en/A-Wiki-Conductor/issues/739#issuecomment-6861895283) is not current ownership proof.

## Verified defect boundary

At pinned [monitor_live_provider.py:130-146](https://github.com/aase7en/A-Wiki-Conductor/blob/78bfd92a8cb7ab54bc5937d03091451c6ad4d84b/src/a_conductor/monitor_live_provider.py#L130-L146), provider() invokes/unpacks tools, hooks and skills inside their distinct exception guards, then calls list() on each returned row collection outside those guards. A malformed injected collection (None, or an iterable raising while materialized) bypasses the intended section-specific typed MONITOR_LIVE_PROJECTION_FAILED gate. Existing WebFeed catches escaped exceptions as generic PROJECTION; this is a synthetic diagnostic-fidelity defect, not evidence of a live production failure, secret leak or failed runtime. Existing [test:87-99](https://github.com/aase7en/A-Wiki-Conductor/blob/78bfd92a8cb7ab54bc5937d03091451c6ad4d84b/tests/test_monitor_live_provider.py#L87-L99) tests collector-invocation failure, but not materialization; [test:144-156](https://github.com/aase7en/A-Wiki-Conductor/blob/78bfd92a8cb7ab54bc5937d03091451c6ad4d84b/tests/test_monitor_live_provider.py#L144-L156) guards malformed individual rows as DEGRADED, a different case.

## Proposed R2 implementation contract — requires separate admission

Reuse the existing per-section try/except and _error_child helper. Catch collection materialization failure within its corresponding TOOLS, HOOKS or SKILLS guard; preserve exact successful collection, projection, kill switch, summary/truncation, typed PROJECTION fallback, no raw exception detail and existing invalid-row DEGRADED semantics. Preserve result values for valid finite lists, tuples and generators. If preserving collector invocation sequencing requires a separate bounded materialization pass instead of moving list() adjacent to collector calls, use existing guard semantics with explicit test evidence; never add a new scheduler, source collector, provider route, WebFeed schema, network access or runtime wiring. Do not modify security/redaction policy. Any need beyond the prospective two source/test paths or a higher-risk authority boundary stops this proposal.

## Future separately admitted acceptance

1. Actual RED-first in isolated public source using injected fake collectors only: for each section return (None, ()) and an iterable raising on iteration (including a yielded synthetic row before failure); exact result {"mode":"error","monitor":{"error":"MONITOR_LIVE_PROJECTION_FAILED","gate":"TOOLS|HOOKS|SKILLS"}} where the gate is that section; synthetic diagnostic marker never serialized. No assertion of a production fault.
2. GREEN all six primary cases, plus valid empty/normal/finite-generator collections and existing malformed individual row DEGRADED behavior; kill-switch and current section ordering/short-circuit contract pinned explicitly. Preserve source bounds/truncation and related typed projection behavior; no real filesystem collections, network, user data, model calls or native runtime.
3. Run targeted `python -m pytest -q tests/test_monitor_live_provider.py`, directly related existing monitor projection/API/WebFeed tests using synthetic fixtures, syntax/UTF-8/diff and exact-scope checks. Freeze exact candidate SHA; independent nonauthoring R2 review, exact-head hosted CI, explicit integrator acceptance/merge authority and post-main verification. Reviewer absent = REVIEW_BLOCKED, not self-approval. No claim based on a scheduler receipt.
4. Revert only eventual isolated source/test candidate if regression; preserve historical delivered WOs, existing process, production and user config. No direct main write, no self-merge.

R0 evidence and exit: child Issue numeric identity must be the actual newly allocated GitHub ID >=381; matching filename and one Issue line, one added UTF-8 document, exact base comparison, public-safe links, no duplicate WO or other path. No live claim established by this draft. Before any source mutation, qualified GPT integrator must accept the R2 contract and full entry/ownership/WIP/non-overlap checks must establish a sole implementer and isolated worktree; otherwise HOLD. Continue unrelated ready work rather than repeat unchanged gates.
