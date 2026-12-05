# WO-P1-792 — CoinTH GLM-5.4 execution-first and Hermes admission

Identity schema: GITHUB_ISSUE_V1
Issue: #792; parent #791 RP-3, #790/#771 WP-A/J; policy history #564.
Status: BOOTSTRAP_ONLY / CLAIM_PENDING / PROPOSED — NOT A RUNTIME OR MUTATION GRANT
Risk: R3; topology CONTROL_PLANE_ONLY (separate CROSS_REPO admission for substrate/vendor changes).
Base: 411dab8a716bfae1909c6098e9ffc1ede31b8fed.
Historical bootstrap preserved at 93cad5a71f5f3fc0ada39bf2b8797be0946e4a8a, branch docs/wo792-cointh-hermes-admission.

## Operator decision and scope

2026-12-05 ICT: standing execution-first policy approved by operator (#564 comment 7439963622, #790 comments 7439975033 and 7440024142). For the already-authorized CoinTH GLM-5.4 route, do not make quota GET, quota-only binding, or separate inference smoke a recurring prerequisite for useful work. Actual provider response is the observation. Optional quota diagnostics only when requested or material to an observed failure. Do not assert AVAILABLE from UNKNOWN. This supersedes the historical mandatory quota-preflight preference for this exact route, not general security, provider authentication, budget, or ownership constraints. Preserve GLM-5.3 and other provider policies unless separately authorized. Do not expose keys or search/copy credential stores. Reported 5-hour-only limit and Dec15 expiry are operator observations, not verified entitlement facts.

Native Hermes Kanban+Goal preferred where admitted and verified; normal native session/Bot fallback where admitted. Recover existing task/session/attempt, no duplicate goal or shadow scheduler. Parallel independent work within existing WIP, one writer per hotspot. A-Wiki writer #102, AWC/Sunday Family #790 existing dependency cards; ENV has independent ownership and no SAFE_READY at last exact-main check. Do not send PHI or private operational data. Actual explicit 429/expiry/auth error: preserve task, session/attempt, claim, branch/HEAD, tests, evidence, last progress and provider reset if supplied; reconcile ambiguous effects before retry; resume same task after recovery. No silent provider substitution, paid fallback, fabricated reset, completion or dispatch.

## Proposed exact change sequence — not yet admitted

A0: this document only, on isolated current-main proposal branch. No source, AGENTS hotspot, COLLAB, installed hook, runtime config or live session mutation in A0. Review and merge through protected main; rerun canonical claim/scope gate.

A1: request exact nonoverlapping scope for AGENTS.md (one stable pointer), docs/runbooks/cointh-glm-quota.md (canonical route policy), docs/runbooks/codex-global-cointh-quota-hook.md (accurate coverage), relevant existing #792 work-order and corresponding tests/source only if actual behavior requires it. Coordinate #787 and other owners. Do not change shared files until accepted claim. No second policy/registry. Existing main Codex hook explicitly matches GLM-5.3, not GLM-5.4, and is not Hermes-native admission; do not disable it globally or assume it blocks Hermes. Determine exact native admission denial from supported evidence, not by bypassing a refused tool call. Keep tool security/permission and trust hashes intact. Existing #792 narrow credential reference/binding is retained for optional diagnostics, not a default GLM-5.4 dispatch prerequisite; actual model authentication remains mandatory.

A2: RED/GREEN route-policy tests: exact authorized CoinTH GLM-5.4 with missing quota-only binding does not block solely on quota when admitted; actual 429/auth/expiry/unknown-outcome handling; other providers and 5.3 unaffected; wrong model/provider, unknown ownership, budget, generation, permissions fail closed; no hidden fallback, replay, duplicate effects, secret output or new authority. R3 independent exact-SHA review + hosted CI + protected merge + post-main verification; install only reviewed exact matching hook if necessary with normal local trust approval. No modification to OpenAI/platform safety controls.

A3: useful bounded real native Hermes task only through a supported permitted interface, exact route/task/attempt identity, durable receipt, terminal harvest and restart recovery. Do not retry the previously safety-refused session attachment through alternative transport. Prove Kanban+Goal continuation on existing board (10 cards, two historical runs; diagnostic success is not production readiness), actual long-running checkpoint/resume and independently verified completion before claiming autonomous production. Scale independent lanes after actual eligibility, not blindly raise WIP.

## Acceptance

Owner direction is recorded, but no new canonical claim, runtime change, dispatch, or production readiness is asserted. Existing #551/#709 and #102 authority gates remain. Exact current-main claim and independent R3 review required for A1. A0 is a governance proposal only.

## Historical bootstrap

The original WO at 93cad5a71f5f3fc0ada39bf2b8797be0946e4a8a retains the former required quota GET, credential binding and initial pilot plan for audit. Its mandatory quota-first preference is superseded for the specified CoinTH GLM-5.4 route by the operator decision above; all non-quota safety, reconciliation and acceptance requirements are preserved.
