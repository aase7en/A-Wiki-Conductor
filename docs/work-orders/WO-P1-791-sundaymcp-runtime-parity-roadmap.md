# WO-P1-791 — SundayMCP runtime parity roadmap amendment

Identity schema: GITHUB_ISSUE_V1
Issue: #791
Status: BOOTSTRAP_ONLY / CLAIM_PENDING / PROPOSED — no implementation or live configuration authority
Risk: R2 planning; R3 for subsequent security, process, retry, transport and authority changes
Topology: CONTROL_PLANE_ONLY planning; implementation children individually classified CROSS_REPO or EXECUTION_SUBSTRATE_ONLY

## Parent and actual evidence

Owner requests a step-by-step operator guide and a durable, agent-visible roadmap update (2026-11-30 ICT). This is an additive proposal to existing DWB convergence roadmap (#397) and device fabric (#495); SFU26 Master Goal V2 #790 consumes a pointer, not a duplicate plan. Existing accepted #507 async receipt/route semantics, #526 admission, #653 runtime doctor, #683 config roots, #748 tool routing, #763 fleet projection and #564 quota admission take precedence. Evidence: [#771 c7264667468](https://github.com/aase7en/A-Wiki-Conductor/issues/771#issuecomment-7264667468), [#771 c7264634377](https://github.com/aase7en/A-Wiki-Conductor/issues/771#issuecomment-7264634377).

Observed baseline: AWC main `6e309bc2f3b6235b6755f738371ccfecc2196bad`; SRM main `06265f7af67af56c5ffb653edb262c0639cd8677` matches Windows tracked HEAD. RDC and SundayMCP on DESKTOP-7IB57R4 resolve different Hermes executable paths. Same exact venv executable with ACP check: RDC 4.82 s and SundayMCP durable exec mx2hhkl5-7x7tepuj 4.918 s, both exit 0. Mac durable exec mx2hcioh-0oa2s79z also exit 0. This proves dependency/import check only, not ACP session/inference readiness. Earlier batch timeout does not prove transport or feature failure. CoinTH named environment binding absent in observed runtimes; allowlist denial and provider binding are separate from execution capability. No causal claim about executable wrapper performance without a controlled experiment.

## Scope / ownership

Initial bootstrap only: this new WO in isolated remote branch `docs/wo791-runtime-parity-roadmap` based on exact main above. No canonical claim acquired. After gate, intended additive amendment target `docs/plans/2026-09-20-dwb-convergence-product-acceleration-roadmap.md` plus this WO. Coordinate a pointer with existing #790 owner for SFU26; do not edit #790's roadmap or shared hotspots here. Do not change SRM source, permission allowlists, installer, credential store, live services, tunnels, legacy workers, claims or paid provider settings. No new authority/store/daemon. #551/#709 canonical claim compatibility defect blocks real roadmap mutation; do not bypass.

## Roadmap amendment proposal — runtime parity and safe execution

All six labels below are planning labels, not admitted implementation WOs. Reconcile existing WOs first; create successor only for an uncovered, independently bounded scope.

| Label / priority | Reuse / proposed work | Required acceptance evidence |
|---|---|---|
| RP-1 P0 Smart Tool Routing | #507, #748. Batch for short bounded independent calls, durable dispatch for uncertain/long operations, exact worktree and task binding; no second scheduler | Return durable ID before long work, recover existing ID after simulated disconnect, batch vs dispatch decision fixtures, no duplicate side effect, preserve exact task/claim authority |
| RP-2 P0 Runtime Discovery | #653/#683/#763. Resolve OS-specific allowlisted executable and version; distinguish launcher/shim vs actual binary, process cwd and permitted tool capabilities | Windows/Mac fixture PATH conflicts, missing/ambiguous binary typed denial, exact binary parity with RDC where available, no execution of arbitrary discovered path |
| RP-3 P0 Secure Secret Binding | #564/#683 and accepted secret resolver. Named reference and presence-only diagnostics; use approved local launcher secret injection, no raw credential arguments, logs, persistence or new secret store | missing/expired binding, valid quota tuple, 401/403/transport/invalid tuple separately typed, fake secret redaction end-to-end, explicit local operator binding/trust approval, no paid fallback |
| RP-4 P0 Timeout Recovery | #507, existing durable status/output/harvest/collect/recover and DEX authority | Timeout is UNKNOWN until reconciliation; disconnect before/after receipt, late terminal exit, duplicate request, exact cancel and replay fencing tests; no automatic consequential retry |
| RP-5 P1 Environment Parity | #495/#725/#683, OS-specific startup/doctor; compare sanitized identity, paths, working directory, environment presence, capabilities, no global shell/profile changes | Mac/Windows same supported command, correct executable and exit evidence, typed difference not false READY, restart/reconnect on approved test fixture, legacy routes preserved |
| RP-6 P1 Capability Doctor | #653/#739/#763, existing doctor/fleet read projection; bounded read-only CLI availability, ACP imports, transport, secret presence and execution health | no provider calls/credential values/config dumps, missing vs stale vs denied vs available, bounded timing, invalid config/foreign root protection, exact provenance, separate dependency check vs actual inference |

Dependency direction: RP-1/2/4 use existing receipt and exact executable semantics first; RP-3 in parallel only under admitted security scope; RP-5 and RP-6 compose the verified results rather than reimplement routing. R3 authority/secret/transport work requires exact SHA-set, independent review, negative/security/fault tests, CI and post-main proof. Real enrollment/credential change/public endpoint/restart remains separate operator gate. No latency target guessed; measure repeatable median/p95 on same device, executable, operation, and equivalent request lifecycle before setting threshold. Distinguish provider readiness from transport.

## Operator diagnostics — Windows and macOS

Read-only commands below are for an operator on their own machine. For an agent use OS-matched SundayMCP first; RDC only verified fallback. No secret values or process command lines in output.

1. Identity and discovery (Windows PowerShell): `hostname`; `Get-Command hermes,kilo | Select-Object Name,Source`; `kilo --version`. Mac terminal: `hostname`; `command -v hermes kilo`; `kilo --version`. Compare exact executable with target device.
2. ACP dependency (Windows): `& "$env:LOCALAPPDATA\hermes\hermes-agent\venv\Scripts\hermes.exe" acp --check`; `$LASTEXITCODE`. Mac: `"$HOME/.local/bin/hermes" acp --check`; `echo $?`. Expected Hermes ACP check OK / exit 0, not live inference. If foreground timeout, reconcile matching process/receipt before retry; prefer exact binary durable dispatch.
3. Model discovery: `kilo models cointh-glm`. Enumeration not inference.
4. Credential presence only: Windows `[bool]$env:COINTH_GLM_AUTH_TOKEN`; Mac `test -n "$COINTH_GLM_AUTH_TOKEN" && echo PRESENT || echo ABSENT`. Check inside actual SRM child runtime as well as interactive shell. Never read/print raw secret; approved secret source binding is a separate local human/security action (private protocol, not copied here).
5. Live quota only with approved already-bound env, verified HTTPS and one fresh no-cache GET before each useful material request, per `docs/runbooks/cointh-glm-quota.md`. Validate complete consistent five-hour tuple and expiry; positive AVAILABLE, zero EXHAUSTED, missing/invalid/auth/transport UNKNOWN. No extra inference probe before useful task; no raw quota body/log or token output.
6. Durable execution: agent calls `sunday_dispatch` with exact approved executable, args, read mode and explicit scope/cwd as appropriate, saves execId; uses status and harvest/collect. If transport lost, recover exact ID and reconcile side effects before retry. Do not terminate unknown processes or assume an online connector is safe to mutate.
7. Verify Git truth and clean scope: `git status --short`; `git rev-parse HEAD`; `git branch --show-current` in intended repo. GitHub remote truth and accepted claim are independent. No reset/clean/stash.
8. Existing A-NightShift/A-Faster supervisor is not activated by Hermes ACP or connector health. Require existing explicit overlay invocation and complete authority/provider/WIP/continuity gates. No new runtime or scheduler.

## Delivery and verification

Before roadmap mutation, re-pin both repo SHAs, recover existing execution/WIP/claims, prove non-overlap and current canonical claim. Validate exact scope, stable existing roadmap and all prior gates, UTF-8, link/identity checks, independent R2 review, exact-head CI, expected-head integration, post-main evidence. Reuse accepted child WOs rather than inventing source scopes here. Bootstrap only: verify exactly one added WO and publish issue/parent pointers. No implementation PASS labels from this proposal. Results go to #791, #495 and #790/#771.
