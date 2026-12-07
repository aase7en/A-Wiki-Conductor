# WO-P1-798 — P0 Master Goal V2 Execution-Protocol Simplification Batch

Identity schema: GITHUB_ISSUE_V1
Issue: #798
Status: BOOTSTRAP_COMPLETE / CLAIMED_UNDER_BOOTSTRAP_EXCEPTION — no protocol doc or test mutated yet
Risk: R2 binding coordination-policy docs + contract tests; no source, runtime, provider, security or acceptance-authority change
Topology: CONTROL_PLANE_ONLY

## Authority and scope

Parent #790 (Master Goal V2 roadmap amendment) and operator checkpoint #771. Phase 1 / WP-1.1 of the Master Goal V2 integrated roadmap (Kilo plan `1796654081553-master-goal-v2-p0-p6-execution-plan`, verdict `PLAN_READY` 2026-12-07). Binding decisions D1–D14 of that plan apply; this lane ends at `MERGE_READY` and the GPT integrator/owner merges (D1, no self-merge).

- Authority and execution repository: aase7en/A-Wiki-Conductor.
- Base: `origin/main@8f5e3a8daf27987ec3d45de6f13737ba6c349925`; branch `feat/wo-p1-798-protocol-simplification`.
- Isolated full-history Mac worktree: `/Volumes/MAC_WORK/DevWorkspace/Github/AWC-wo798-protocol-batch` (not shallow, clean at bootstrap).
- Allowed scope — exact paths, sequential Goals, commit after each:

| Goal | EDIT | READ |
|---|---|---|
| B1 | `docs/agent-collab/FAST_EXECUTION_PROTOCOL.md`, `docs/agent-collab/TOOL_AND_FAST_PATH_ROUTING.md`, `.agents/skills/a-fasttask/SKILL.md` | `.agents/skills/a-fasttask/references/material-boundary.md`, `conductor.md`, `closeout.md`, `docs/agent-collab/COLLAB_PROTOCOL.md`, `PROJECT-GRAPH.yaml`, `docs/work-orders/WO-P1-792-cointh-hermes-admission.md`, this WO |
| B2 | `.agents/skills/a-faster/SKILL.md`, `tests/test_a_faster_invocation_contract.py` | `.agents/skills/a-faster/references/durable-lanes.md`, `multidevice.md`, `short-burst.md`, `jev-semantic-fast-path.md`, B1 outputs |
| B3 | `.agents/skills/a-nightshift/SKILL.md`, `.agents/skills/a-nightshift/references/overnight-supervisor.md`, `tests/test_a_nightshift_skill_contract.py` | harvested NightShift candidate + its `review-evidence.md`, B2 outputs, `docs/agent-collab/EXECUTION_LIVENESS_PROTOCOL.md` |

- Forbidden: `src/a_conductor/`, `web/`, runtime, provider or secret configuration, `AGENTS.md`, `COLLAB.md`, `CURRENT-WORK.md`, `handoff.md`, any A-Wiki path, merge, release, retroactive claim on #795 / PR #796.
- Result/evidence destination: #798, this WO, and the ignored `runs/WO-P1-798/` surface.

## Goals

Each Goal runs: read exact files → dedupe per the definition-home map → apply improvements → self-verify invariants → write `review-evidence.md`. A-FastTask edits touch only Conductor-specific sections; the generic policy stays owned by the A-Wiki canonical skill.

Improvements: I1 one long multi-phase Goal with same-session phase checkpoints; I2 exact-path packet and scoped autonomy, denied read = typed blocker; I3 native completion semantics (process exit ≠ goal completion ≠ accepted WO, `goal_report` ≤ 700 chars, schema failure after edits → reconcile, never replay); I4 event-first wake, no timer; I5 dependency-blocked versus independent READY, `AUTO_REFILL_REQUIRED` truthful pass-through while #549 is undeployed; I6 one scoped GLM-5.4 execution-first pointer to WO-P1-792.

The orchestrator pre-applies the routing candidate before B1 and the NightShift candidate before B3. B3 lands at ≤ ~90 net lines across both files; dated status pins are removed.

## Definition-home map (dedupe without losing a home)

- `FAST_EXECUTION_PROTOCOL.md`: risk tiers, loops, batch admission/revalidation, WIP budget.
- `TOOL_AND_FAST_PATH_ROUTING.md`: topology, binding tuple, cross-repo WIP, dispatch-first/harvest-later.
- `.agents/skills/a-fasttask/SKILL.md`: routing loop.
- `.agents/skills/a-faster/SKILL.md`: device/harness routing, collision + dedupe gates, child-goal routing.
- `.agents/skills/a-nightshift/SKILL.md` + `overnight-supervisor.md`: overnight continuation, stop gates, turn receipts (placeholder set unchanged).
- Provider/quota policy: WO-P1-792 + `docs/runbooks/cointh-glm-quota.md`; GLM-5.3 text and its pinned tests stay verbatim.

## Verification and gates

1. After each Goal: `PYTHONPATH=src python3 -m pytest tests/test_a_faster_invocation_contract.py tests/test_a_nightshift_skill_contract.py tests/test_work_order_identity.py tests/test_a_faster_utilization_guard.py -q`, plus UTF-8, trailing newline, intra-document link check and `git diff --check`. Tests run only inside the lane worktree, never against the live control-center database.
2. Acceptance: contract tests green with every test change listed and justified; net line change reported per file (preference: A-Faster ≥ 20% smaller); no dated live state in skills; every removed duplicate keeps a definition home.
3. Freeze → push → PR → independent read-only exact-SHA review → exact-head CI run ID on #798 → `MERGE_READY`.

## Checkpoint

- 2026-12-07 bootstrap: re-pin clean (GitHub `main` = `8f5e3a8`, newest #790 comment c7484249338); worktree created from the pinned base; identity, UTF-8 and diff checks green on this commit.
- Claim route: the canonical durable claim waits on A-Wiki #102. This lane uses the governance-bootstrap exception (docs-only WO + claim comment on #798); the mutation gate is rerun before B1.
- Collision/dedupe: no live `COLLAB.md` row, open issue, branch or parked PR mutates an allowed path as an active lane. Parked foreign PR #749 (`docs/wo748-sundaymcp-first-routing`, `BEHIND`, no review) also edits `TOOL_AND_FAST_PATH_ROUTING.md`; merge ordering is an integrator decision and this lane neither rebases onto nor absorbs it.
- NightShift candidate: harvested hash-verified into `runs/WO-P1-790-mgv2/candidates/nightshift-20261207/` (`nightshift.md` c4cabbb6…, `supervisor.md` 166a8cdd…, `review-evidence.md` b1a45e4d…); both base blobs equal the `origin/main` blobs.
- Replay safety: bootstrap commit only; inspect the exact remote branch head before any retry. Next safe action: rerun the mutation gate, then dispatch Goal B1 in this worktree.
