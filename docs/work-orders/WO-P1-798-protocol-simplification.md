# WO-P1-798 — P0 Master Goal V2 Execution-Protocol Simplification Batch

Identity schema: GITHUB_ISSUE_V1
Issue: #798
Status: MERGE_READY — PR #800; automated-review finding repaired in b0d39fb and 936597a; independent re-review PASS at 936597a; MERGE_READY is declared on #798 together with the exact-head CI run; GPT integrator merge pending
Risk: R2 binding coordination-policy docs + contract tests; no source, runtime, provider, security or acceptance-authority change
Topology: CONTROL_PLANE_ONLY

## Authority and scope

Parent #790 (Master Goal V2 roadmap amendment) and operator checkpoint #771. Phase 1 / WP-1.1 of the Master Goal V2 integrated roadmap (Kilo plan `1796654081553-master-goal-v2-p0-p6-execution-plan`, verdict `PLAN_READY` 2026-12-07). Binding decisions D1–D14 of that plan apply; this lane ends at `MERGE_READY` and the GPT integrator/owner merges (D1, no self-merge).

- Authority and execution repository: aase7en/A-Wiki-Conductor.
- Base: `origin/main@8f5e3a8daf27987ec3d45de6f13737ba6c349925`; branch `feat/wo-p1-798-protocol-simplification`.
- Isolated full-history Mac worktree `AWC-wo798-protocol-batch` beside the canonical checkout (not shallow, clean at bootstrap).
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
- 2026-12-07 implementation (one lane worktree, isolated child sessions with exact-path read/edit scopes): B1 `c65dc9e` — protocol +12 net, routing −5, A-FastTask restored to base outside its Conductor-specific steps; B2 `40cd7a2` — A-Faster 984 → about 784 lines with zero test changes; B3 `da86d0a` — the pre-applied NightShift candidate (`db1ea34`, +326 net) minimized to about +85 net against the accepted base with its three dated status sections removed.
- Independent review (a fresh read-only session, no shared context with the authors): `da86d0a` FAIL — 2 blocking, 12 should-fix. Repair pass `518c0d0` and residual fold `3ea860b`: re-review PASS WITH SHOULD-FIX (12 resolved, S-5 partly, S-9 referred, no new defect). Neither test file changed; 168 passed in the lane worktree at every freeze.
- Residuals for the integrator: (1) `references/multidevice.md` still names RDC as the primary macOS surface while A-Faster prefers a verified `SundayMCP Mac` — outside this WO's EDIT scope, needs a scope extension or its own WO; (2) S-9, pre-existing test-pinned GLM-5.3 quota wording in A-Faster (`UPSTREAM_PROVIDER_READINESS`), is the subject of WO-P1-792 A1; (3) the GLM-5.4 execution-first pointer records the operator decision in WO-P1-792 and keeps the quota paragraph binding until that sequence is admitted; (4) the pre-dispatch gate lists still differ between routing section 2A, A-FastTask step 3 and `references/conductor.md` — no home decided.
- Lane mechanics observed (evidence behind the completion-semantics text): an all-upfront planning turn at `max` ends in a reasoning-only length stop; every process exit pauses the native goal; a text-only turn ends the prompt loop; request-rate limits (`1302`) cut long lanes, so lanes run sequentially under a bounded foreground wait.
- Replay safety: do not re-run Goals B1–B3; lane evidence is under `runs/WO-P1-798/{B1,B2,B3,REVIEW,REPAIR}/` on the executor machine. Next safe action: exact-head CI, then `MERGE_READY` on #798; integrator consistency check and merge.
- 2026-12-08 automated review of PR #800: one finding (P2). The pass-through text derived `NO_INDEPENDENT_READY_WORK` from a lane-local dependency state, contradicting `classify_utilization()`, which adds that blocker only when idle capacity in either lane kind exceeds that kind's independent READY candidates, and sets `AUTO_REFILL_REQUIRED` only for an active receipt with fillable capacity, `QUOTA_AVAILABLE` and a ready GLM route. The protocol bullet and the A-Faster paragraph now take both markers from the classifier's verdict and pass through the verdict's typed blocker otherwise; a dependency-blocked lane names its blocker. One regression test pins the corrected rule; no other test changed. Lane evidence: `runs/WO-P1-798/REPAIR-01/attempt-0001-r3a2/`, `runs/WO-P1-798/REPAIR-01/attempt-0002-r3a2/` and `runs/WO-P1-798/REVIEW-01/attempt-0001-r3a2/` on the executor machine.
- 2026-12-08 work-order hygiene: the local absolute worktree path is replaced by the worktree name; no local filesystem path or machine name remains in this file.
- 2026-12-08 independent re-review of the repair (a read-only session bound to each frozen commit; the same reviewer resumed on the delta): `b0d39fb` PASS WITH SHOULD-FIX — 3 should-fix, 4 notes (the gloss dropped the per-lane-kind comparison; the refill marker was not tied to the verdict; the status line pre-stated a verdict). Second repair `936597a`: PASS — 0 blocking, 0 should-fix, 5 notes. Notes left for the integrator: the regression test pins part of the rule; the `A_FASTER_ACTIVE` condition limits the refill marker to A-Faster sessions, as the classifier does; the bullets above from 2026-12-07 describe the freezes before this repair (168 passed then, 169 now).
- 2026-12-08 verification of the repair: 169 passed (168 plus one regression test, which fails on the pre-repair text and on the first repair); `git diff --check` clean; the four changed files are UTF-8 and end with a newline; no link changed; the A-Faster skill is 790 lines against the 984-line baseline (19.7 % smaller; the 20 % figure is a preference, not a gate). Lane evidence of the re-review: `runs/WO-P1-798/REVIEW-01/attempt-0002-r3a2/` on the executor machine.
- Next safe action: push, exact-head CI on this checkpoint commit, `MERGE_READY` on #798; the GPT integrator/owner merges.
