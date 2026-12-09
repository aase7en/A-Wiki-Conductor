# WO-P1-808 — Post-attempt Provider Recovery

Identity schema: GITHUB_ISSUE_V1
Issue: #808
Status: R0 BOOTSTRAP CANDIDATE / R1 NOT ADMITTED
Risk: R0 initial document only; proposed R1 pure offline modules reviewed as R2; R2/R3 effect authorization remains gated.
Topology: CONTROL_PLANE_ONLY

## Authority and scope

Parent #790, owner priority [7517158011](https://github.com/aase7en/A-Wiki-Conductor/issues/790#issuecomment-7517158011), recovered proposal [7560770143](https://github.com/aase7en/A-Wiki-Conductor/issues/790#issuecomment-7560770143). Driving issue #808. Repository `aase7en/A-Wiki-Conductor`; bootstrap base `8f5e3a8daf27987ec3d45de6f13737ba6c349925`, verified identical to remote `main` on 2026-12-10 ICT. Isolated GitHub branch `docs/wo808-provider-recovery`; no local checkout mutation. Bootstrap author GPT integrator; no canonical claim acquired. Initial scope: this new WO only under the AGENTS.md bounded governance exception. No product/source mutation, no hand-written COLLAB row, no claim exception for R1. Re-run full claim/WIP/non-overlap gate immediately after bootstrap before any subsequent material edit.

## Reuse and failure model

Reuse #458 pre-attempt provider selection, `RecoveryReconciliationService`, `SQLiteJobStore.checkpoint`, existing execution authority and DEX receipts. Their existing admission, cost, claim/generation, identity and no-replay constraints remain binding. No replacement scheduler, task/claim/secret store, or live provider probe. Do not infer terminal quota from model text; distinguish trusted typed explicit terminal quota, transient throttle, authentication, transport unknown, and ordinary task failure. A stale/mismatched claim, unknown cost/quota, uncertain side effect or unknown active writer blocks dispatch. Reconcile and harvest first. No unattended Alibaba subscription inference, no paid or unknown-cost fallback; only explicitly authorized eligible routes. No source activation under this initial scope.

## Proposed stages (NOT admitted for mutation by this document)

- R1: pure offline modules, exact prospective new paths: `src/a_conductor/provider_attempt_failure.py`, `src/a_conductor/provider_recovery_candidates.py`, `src/a_conductor/goal_recovery_checkpoint.py`, `tests/test_provider_attempt_failure.py`, `tests/test_provider_recovery_candidates.py`, `tests/test_goal_recovery_checkpoint.py`. No existing source changes, live provider calls, production storage, or runtime wiring. Re-pin ownership/claim/WIP/open-PR overlap and inspect accepted contracts before admission. Use synthetic receipts only. Test typed failures, contradictory evidence, no authorized candidate, stale identity/generation, partial/unknown effects, unchanged task/goal identity, duplicate attempt/effect denial. Pure outputs advisory, never authorization.
- R2: writer proof, depends on #796 O9 and process identity/timezone correctness. Separate risk-reviewed exact scope; no mutation until admitted.
- R3: existing activation path only after #551 C1 effect-time authority, owner/security/terms approvals and exact-SHA R3 review. #549 mutable refill remains blocked until the applicable complete authority chain is accepted. No separate authority or automatic wake from a timer.

## Verification and stop conditions

R0: exact new-file diff, UTF-8, repository identity convention, links and CI; integrator review before merge. R1: RED/GREEN on pure functions, related contracts, exact frozen SHA independent review and CI, no live inference. Future runtime acceptance requires proof of no duplicate logical effect and post-main/live verification. No self-merge. No source work while canonical admission is unresolved.

## Checkpoint

2026-12-10 ICT: #808 created after issue/branch dedupe and accepted-main path/COLLAB checks. Remote main confirmed `8f5e3a8daf27987ec3d45de6f13737ba6c349925`; existing dirty Mac checkout protected. #551 R3 framing [7563394605](https://github.com/aase7en/A-Wiki-Conductor/issues/551#issuecomment-7563394605) distinguishes validator precondition from atomic effect authority. A-Wiki #108 remains draft/in progress; no production claim unlock. Next safe action: verify R0 candidate exact diff/CI and review, reconcile canonical claim route; no R1 dispatch while gate HOLD. Preserve the existing Production Goal V3 and session; no replacement Goal.
