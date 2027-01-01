# WO-P1-810 — ZCode Process Truth UTC Normalization

Identity schema: GITHUB_ISSUE_V1
Issue: #810
Status: R0 BOOTSTRAP CANDIDATE / R3 SOURCE NOT ADMITTED
Risk: R0 initial document only; proposed R3 process-identity boundary.
Topology: CONTROL_PLANE_ONLY

## Authority and exact scope

Driving issue [#810](https://github.com/aase7en/A-Wiki-Conductor/issues/810), separate follow-up to the package defect reported in [#806 comment 7545416162](https://github.com/aase7en/A-Wiki-Conductor/issues/806#issuecomment-7545416162). The original #806/#807 lane excludes package-source changes. Repository `aase7en/A-Wiki-Conductor`; observed remote main/base `78bfd92a8cb7ab54bc5937d03091451c6ad4d84b`; isolated branch `fix/zcode-process-truth-utc`. Initial R0 scope: this one new WO only under the AGENTS.md bounded governance exception. No canonical claim has been acquired. Re-run the full entry, ownership, non-overlap, WIP and authority gate after this bootstrap; R3 source mutation is not authorized by this document.

Prospective exact source/test scope (not admitted): `src/a_conductor/zcode_process_truth.py` and new `tests/test_zcode_process_truth_timezone.py`. The proposed test path is absent at this base; it is a repository destination for the isolated synthetic draft, not an existing native test or proof of execution. Preserve existing Windows and Linux implementations, existing process-identity consumers, #806/#807, and every other file. Any scope change requires integrator review. No COLLAB.md, CURRENT-WORK.md or handoff.md mutation under this R0 bootstrap, no hand-created claim, and no replacement claim/lease or process-truth store.

## Problem, reuse and failure model

REUSE and narrowly EXTEND the existing read-only `observe_child_process` primitive. Public base source blob `119baab6402ee585f1ceb65d5783f234bda2e222` at [zcode_process_truth.py](https://github.com/aase7en/A-Wiki-Conductor/blob/78bfd92a8cb7ab54bc5937d03091451c6ad4d84b/src/a_conductor/zcode_process_truth.py#L178-L218). POSIX/macOS `_observe_ps` reads `ps -p PID -o ppid= -o lstart= -o comm=` and interprets its textual start timestamp as UTC. When child timezone differs, the observed epoch can shift by the local offset and produce an incorrect identity. In the UTC+7 synthetic fixture the shift is 25,200,000 ms.

Proposed narrow correction: supply the `ps` subprocess a copy of its inherited environment with `TZ=UTC0` and `LC_ALL=C`, without changing the parent/global environment. Keep the established argv, five-second timeout, no shell, OS routing and fact shape (`pid`, `created_epoch_ms`, `executable`, `parent_pid`). Do not broaden process authority or weaken any existing identity check. POSIX timestamps are second-resolution, not precise subsecond identities. The isolated candidate remains unintegrated; compare against the byte-pinned draft and inspect any difference before a later accepted R3 implementation.

R3 failure model for integrator adjudication: a missing, malformed, failed, timed-out, ambiguous or otherwise unobservable observation cannot be treated as authoritative identity; return the existing failure representation and do not substitute wall-clock data. Timestamp normalization must not conceal PID reuse, unexpected parent/executable, process absence, output ambiguity, or changing identity. No decision to cancel, signal, launch, retry or acquire ownership may be inferred from a corrected timestamp alone. Native OS evidence and the existing authority chain must remain distinct from mocked parser results. Preserve existing behavior on Windows/Linux and document limitations rather than claiming stronger guarantees than the implementation provides. Any newly observed adjacent defect is a separate adjudication, not permission for scope creep.

## Evidence and proposed acceptance

Evidence from the public-source-only isolated draft (not production or native runtime): baseline mocked 4/6 passed (two failures, including UTC/locale behavior); candidate 6/6 passed; independent synthetic rollover and executable-name-with-spaces checks 2/2 passed. Native macOS positive/negative verification remains NOT_RUN. Actual base source unchanged. Candidate source SHA-256 `acf874db3e7aeab50f0ae24efc02316085c5d9c9f991d3860d5f8a586a029537`; candidate focused test SHA-256 `eeb0c5a2c5445584ef2806fe9d87da38b05d1cea4b2fa5d1469c0e963cde73a1`. No credentials, live process intervention, actual model or worker call, or global environment change occurred in this draft.

Future R3, only after accepted authority and separate claim:
1. Re-pin main/branch, exact worktree/dirty-state and the active ownership/claim; prove non-overlap with existing process authority and #806/#807. Record GPT integrator risk/failure-model acceptance and a qualified independent read-only review lane.
2. Reproduce timezone/locale drift RED from the exact admitted source; add focused synthetic cases for same instant under UTC and UTC+7, day/year rollover, executable names with spaces, malformed timestamps/parent/executable, missing process, subprocess failure/timeout and unchanged parent environment. Demonstrate no subprocess environment modification outside the single child; preserve existing identity data and fail-closed semantics.
3. GREEN focused and related tests, adversarial checks and real macOS controlled dummy process observations within the primitive's one-second resolution for two timezones, negative/gone-process and mismatch cases. Use newly owned harmless fixtures only, never inspect unrelated or live protected workers. Record unsupported platform/negative checks as NOT_RUN, not PASS. Verify Linux/Windows unchanged by scope and appropriate CI evidence.
4. Freeze exact source/test head; independent exact-SHA R3 review, required hosted CI on that head, integrator final acceptance and separately authorized expected-head merge/post-main verification. No author self-merge. Native verification, runtime readiness and release are not implied by the R0 document or mocked tests.

## Forbidden

No product/source, test, existing work order, claim, policy, production, runtime, installer, credentials, provider/worker dispatch, actual process kill or restart, global environment mutation, or release under this bootstrap. Do not change #806/#807 or write shared continuity hotspots. No unsafely widened permissions, no direct main push, no merge by the bootstrap author.

## Verify commands and stop conditions

R0: compare `78bfd92a8cb7ab54bc5937d03091451c6ad4d84b` to the named branch and verify exactly this new UTF-8 WO; inspect identity line, link targets, public privacy/scope, no tracked source/config/claim changes; independent integrator review/CI before merge. Future admitted R3: `python -m pytest -q tests/test_zcode_process_truth_timezone.py`, related existing process-identity tests, synthetic plus controlled native checks and exact-head CI. Stop on stale/changed base, overlapping claim, insufficient native approval or fit, ambiguous identity, unmet review or test gate. Preserve candidate, record blocker, and do not repeatedly dispatch unchanged failures.

## Checkpoint

2027-01-01 ICT: #810 and remote base verified; named branch created from exact base. No duplicate #810 PR or matching branch before creation, and proposed WO/test destination absent at base. Source/test overlap review of the eleven open PR file sets found none; existing #806 package source exclusion enforced. R0 documentation only; candidate evidence above is prior offline evidence. Native macOS NOT_RUN and source claim not admitted. Next: verify the single-file branch/PR, then integrator review and re-run full entry/ownership/risk gate. Do not start R3 while canonical admission is unresolved.
