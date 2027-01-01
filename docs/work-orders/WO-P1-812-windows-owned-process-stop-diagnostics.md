# WO-P1-812 — Windows Owned-Process Stop Diagnostics

Identity schema: GITHUB_ISSUE_V1
Issue: #812
Status: R0 BOOTSTRAP CANDIDATE / R3 SOURCE NOT ADMITTED
Risk: R0 initial document only; proposed R3 process-ownership boundary.
Scheduling priority: P3 (non-blocking for P0-B)
Topology: CONTROL_PLANE_ONLY

## Authority, identity and exact scope

Driving [child issue #812](https://github.com/aase7en/A-Wiki-Conductor/issues/812), follow-up to the open [parent defect #227](https://github.com/aase7en/A-Wiki-Conductor/issues/227). Repository `aase7en/A-Wiki-Conductor`, verified remote main/base `78bfd92a8cb7ab54bc5937d03091451c6ad4d84b`; isolated remote branch `docs/wo-p1-812-windows-owned-process-stop-diagnostics` was created from this exact base and compared identical before editing. The owner approved opening the child issue and a WO draft only. No canonical implementation claim exists for this child; live ownership of prospective source remains UNKNOWN. R0 mutable scope: this one new WO document only under the bounded governance exception in AGENTS.md. No shared continuity or existing WO change. Re-run the full entry, WIP, ownership, authority and non-overlap gate before R3. No product/source/test mutation is authorized here.

Historical [PR #310](https://github.com/aase7en/A-Wiki-Conductor/pull/310) closed/unmerged at `a7ffb47c7b38d55d5687dce0675001f5aeef0bcb`; old WO227 was a ZRA-3 historical identity, not this defect. [Canonical WO-P1-447](https://github.com/aase7en/A-Wiki-Conductor/blob/78bfd92a8cb7ab54bc5937d03091451c6ad4d84b/docs/work-orders/WO-P1-447-zra3-automatic-next-ready-authority-reconciliation.md#L73-L96) records the aliases. The [identity guard](https://github.com/aase7en/A-Wiki-Conductor/blob/78bfd92a8cb7ab54bc5937d03091451c6ad4d84b/tests/test_work_order_identity.py#L119-L160) rejects new legacy-shaped identities absent the frozen exception set. Use canonical WO-P1 filename/Issue identity for #812; P3 is scheduling priority, not a naming change. Do not revive or mutate ZRA-3 history, change the identity guard or legacy fixture, or close #227.

Prospective exact source/test scope, **not admitted**: `src/a_conductor/owned_process.py` and `tests/test_owned_process.py` only. Reuse the existing terminator and bounded `last_stop_diagnostics`; WO-P2-140/PR #193 released its historical source claim, which is not evidence that a live claim is presently available. No second claim store, diagnostic store, or changes to shared policy.

## Evidence and proposed R3 failure model

Parent #227 records historical hosted Windows failures: CI 34143787452 attempt 1, and recurrence in CI 35557843880, `terminate_returned=False`, subsequent ownership OWNED and `RECOVERY_REQUIRED / PROCESS_STOP_FAILED`, around 5.8 seconds in recurrence. Some reruns passed. This establishes intermittent failure evidence, **not its runtime cause**. No new native reproduction was run to prepare this draft.

[Exact source](https://github.com/aase7en/A-Wiki-Conductor/blob/78bfd92a8cb7ab54bc5937d03091451c6ad4d84b/src/a_conductor/owned_process.py#L263-L287) blob `81a82df85f9facef57f2acf96d260330d83bcf65`: WindowsExactPidTerminator returns False alike for TimeoutExpired, OSError and nonzero exit. [Existing stop decision](https://github.com/aase7en/A-Wiki-Conductor/blob/78bfd92a8cb7ab54bc5937d03091451c6ad4d84b/src/a_conductor/owned_process.py#L489-L509) re-observes ownership after termination; OWNED yields PROCESS_STOP_FAILED, uncertain/mismatched identity remains fail-closed, only STALE can proceed to cleanup subject to existing guards. Existing `last_stop_diagnostics` is bounded under WO140. These static facts were independently examined through a read-only Codex Cloud engineering task and cross-checked against the same pinned source and GitHub history. No source, tests, live process or runtime provider settings changed.

Proposed R3 frame for qualified GPT integrator review: distinguish bounded diagnostic categories TIMEOUT, OS_ERROR and NONZERO_EXIT (exact representation for integrator adjudication), without changing the existing Boolean return contract or stop/cleanup semantics. A failed or ambiguous termination result is never proof of absence or ownership. Do not relax PID, creation-time, executable or parent checks; do not introduce automatic retries, additional termination operations, timeout changes, cleanup bypass, raw command/stderr/environment logging, global settings, or live process intervention. Missing/error/malformed diagnostic data must not make the stop flow permissive. Preserve existing bounded diagnostic storage and redaction. Success must not retain stale failure data. This diagnostic improvement is not proof of the historical Windows flake's root cause or repair.

## Proposed acceptance for a later admitted R3 candidate

1. Re-pin remote and actual worktree/branch/HEAD/dirty state; identify exact implementer, sole current claim, safe scope, reviewer and GPT integrator R3 approval. Preserve WO140, WO447 and all other current lanes. Resolve any overlap before implementation.
2. Actual baseline RED for reproduction of diagnostic indistinguishability using deterministic mocks of TimeoutExpired, OSError, and nonzero exit; GREEN each category, success/no stale failure, unchanged Boolean response and ownership decisions. Preserve bounded diagnostics despite repeated failures; reject sensitive raw inputs. No unrelated process inspection or operation.
3. Targeted tests plus established owned-process and related identity/regression assertions, failure/ambiguous/stale and race-boundary review. Controlled native Windows dummy fixture only after actual native authority, resource fit and exact process ownership are established; never test on user services or active workers. Record NOT_RUN when unsupported, not PASS. Preserve native macOS/Linux behavior.
4. Freeze exact candidate SHA and scope, qualified independent R3 review, required hosted exact-head CI, integrator acceptance and separately authorized expected-head merge/post-main verification. Do not infer a fix of the historical flake from deterministic tests alone. Keep parent #227 open until evidence warrants reclassification.
5. Rollback after any eventual regression: revert only the separately admitted diagnostic/test candidate and preserve original WO140 behavior. Do not alter root runtime/profile or unrelated branches.

## Forbidden during R0 and verification

Only this document may change. No source/test, claim, shared continuity, identity fixture, other Work Order, provider, user files, credential, production, installer, native process action, runtime config, release or direct main write. No self-merge, no implicit R3 approval. The new issue and WO do not change the parent status or canonical allocation for ZRA-3.

R0 verify: exact-base branch comparison, exactly one new UTF-8 file, canonical filename/one matching Issue line, public evidence links and scope/privacy check; hosted CI and integrator disposition of draft. For future explicitly admitted R3: `python -m pytest -q tests/test_owned_process.py`, related tests, independent adversarial/native verification and exact-head CI. Stop on stale base, overlap, ambiguous claim, missing R3 authority, failed test/CI or unavailable native verification; preserve evidence and do not repeat unchanged failure.

## Checkpoint

2027-01-01 ICT: fresh main and parent #227 verified; separate child issue #812 created and read back; named branch created at exact base, identical comparison before writing. Target document and named branch were absent before creation. Prior read-only external worker report verified the identity conflict and diagnostic gap; this is documentation only. Live source claim remains UNKNOWN; no implementation dispatch. Next: verify one-file candidate and draft PR, then obtain integrator review and re-run full R3 admission.
