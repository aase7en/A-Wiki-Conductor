# WO-P1-792 — CoinTH named binding and Hermes quota admission

Identity schema: GITHUB_ISSUE_V1
Issue: #792
Parent: #791 RP-3; #790/#771 WP-A/J
Status: BOOTSTRAP_ONLY / CLAIM_PENDING / PROPOSED
Risk: R3 for implementation and live activation; initial isolated docs-only bootstrap.
Topology: CONTROL_PLANE_ONLY for the initial admission seam; any substrate change requires a separately bound CROSS_REPO lane.

## Owner direction and current evidence

2026-12-01 ICT: owner explicitly prefers existing CoinTH Proxy GLM-5.4 as main engineering provider and reports remaining quota. Continue eligible work without repeated relay. This is an operator observation, not the fresh authenticated API preflight mandated by #564.

Pinned AWC main: 6e309bc2f3b6235b6755f738371ccfecc2196bad. Windows device DESKTOP-7IB57R4 reachable through SundayMCP; Hermes running; pilot receipt present; named credential binding absent in actual SundayMCP child environment. 65 prior durable execution records reconciled, zero outstanding at entry. Quota UNKNOWN, not EXHAUSTED. Previous #791 c7283102312 establishes creation/recovery and four-tool MCP catalog, not inference; c7284494611 establishes Nous free fallback config, not cost/route admission. Do not substitute a free route for explicitly requested CoinTH work. Preserve existing dirty worktrees.

## Authority and reuse

- #564 and docs/runbooks/cointh-glm-quota.md remain binding; one fresh authenticated GET immediately before each admitted material GLM task, no separate inference smoke, no raw quota response. Use only already-bound COINTH_GLM_AUTH_TOKEN; no searching or reading credential files to obtain it.
- Reuse existing AWikiEnvironmentReferenceResolver, provider configuration/admission store, generation checks and accepted execution authority; the existing provider runtime assembly is Claude/Z.ai-specific and is not automatically a CoinTH/Hermes path.
- The operator-approved credential binding must occur through an admitted narrow local credential/launcher surface before the preflight child runs. Explicitly distinguish code acceptance from local binding/trust approval. No new secret store, proxy, tunnel, scheduler, claims or lifecycle database.
- Existing #551/#709 canonical ownership gates remain. This document does not grant source mutation or release another owner's claim. Initial exact allowed scope is this new document on isolated branch docs/wo792-cointh-hermes-admission, based on the pinned main; no shared-file edit. Post-bootstrap full mutation gate must be rerun.

## Proposed sequence, not admitted implementation

1. Recover the existing pilot (no prompt was submitted at the last verified checkpoint), exact current profile/route, current worktree and task authority. Resolve frozen-session configuration and auxiliary routing before any paid/GLM request.
2. Admit an exact R3 implementation scope for named provider-bound preflight injection using existing resolver/authority primitives. Keep the binding limited to the designated process, not global service or MCP environment. No direct secret retrieval during diagnostics; no raw key in arguments, logs, files, GitHub or result. If the approved binding surface is unavailable, return AUTHORIZATION_REQUIRED/SECRET_SOURCE_UNAVAILABLE and continue independent eligible work.
3. Deterministic fake-secret tests first: missing/incorrect reference; no credential leakage; fixed verified HTTPS origin and no redirects; bounded GET; malformed, missing, inconsistent, expired, zero and positive tuples (including stale window source); auth/TLS/timeout; generation drift, replay/unknown outcomes, parallel admission. Reuse #564's classifier and existing provider state rather than a second policy authority. Pin exact implementation/test files before mutation.
4. R3 independent review, exact SHA CI, post-main verification, local trust/binding activation only if explicitly authorized and verified. Do not make this bootstrap a replacement for accepted work-order, claim and WIP gates.
5. First useful task: bounded read-only repo status/evidence review via existing Hermes/SundayMCP route, with explicit GLM-5.4 CoinTH identity and no unapproved fallback/auxiliary route. Fresh valid positive quota GET immediately before dispatch. Exact task/pilot/attempt identity, durable result and actual tool invocation evidence; verify terminal/harvest/recovery, no duplicate prompt after ambiguous transport. If old frozen pilot policy cannot satisfy route constraints, reconcile and use a distinct admitted deterministic identity, not blind replay. No repo code mutation in this pilot.
6. After verified vertical slice, resume parent WP-A/C/D and shared skills work in existing authority. Skill management symlink bug is a separate unresolved lane; do not overwrite existing skills or modify vendor runtime via this WO.

## Acceptance and stop conditions

Actual provider route, fresh quota, permission, budget, claim and result identity all independently verified. Deterministic and adversarial tests, independent R3 exact-head review, required CI, post-main/live proof and durable closeout required. No DONE, READY or implementation claim until gates pass. Current blocker: missing named runtime binding and canonical mutation admission. Unknown outcome must reconcile before retry. Continue independent safe work automatically; stop only at genuine security/ownership gates.
