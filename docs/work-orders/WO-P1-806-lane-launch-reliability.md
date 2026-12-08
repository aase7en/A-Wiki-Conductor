# WO-P1-806 — Lane Preflight and Launch Reliability Tooling

Identity schema: GITHUB_ISSUE_V1
Issue: #806
Status: IMPLEMENTED_REVIEWED — deliverable 1 (the lane preflight) is frozen at `d3ed200` with independent review PASS; deliverable 2 is not started; MERGE_READY for deliverable 1 is declared on #806 together with the exact-head CI run
Risk: R2 coordination tooling under `scripts/` with tests; no change to `src/a_conductor/`; independent review required at every freeze
Topology: CONTROL_PLANE_ONLY

## Authority and scope

Parent #790 (Production Goal V3, Stage B, WP-B.1). The reuse-before-build gate was run before this work order existed and is recorded on #806: WRAP of the detached spawn that `local_instances.py` already uses, REUSE of `zcode_process_truth.observe_child_process`, the existing delegated-run identity grammar, and nothing replaced.

- Authority and execution repository: aase7en/A-Wiki-Conductor.
- Bootstrap base: `8f5e3a8daf27987ec3d45de6f13737ba6c349925`; branch `feat/wo-p1-806-lane-launcher`, created from `origin/main`; the GitHub issue was created first.
- Isolated full-history worktree `AWC-wo806-lane-launcher` beside the canonical checkout (not shallow).
- Allowed scope, exact paths, all new: `scripts/lane_preflight.py`, `scripts/lane_launch.py`, `tests/test_lane_preflight.py`, `tests/test_lane_launch.py`; and this work order (status line and checkpoint bullets only).
- Forbidden: `src/a_conductor/`; every other script, test and document; shared continuity hotspots; provider or secret configuration; binding policy changes; and, in what is built, any scheduler, queue, timer, retry loop, router, claim or lease record, and any census or liveness deriver (parked PR #796 owns that).
- Result and evidence destination: #806, this work order, exact PR and CI references.

## Deliverable

1. `scripts/lane_preflight.py`: deterministic preflight of a lane packet. It checks the repository identity, the expected `HEAD`, that no tracked file is modified, that every manifest path on disk equals its `HEAD` blob, that the objective names each manifest path exactly once (the working directory itself may be named once), and the deny-and-allow shape of the scope. It fails closed and prints what failed.
2. `scripts/lane_launch.py`: one-shot detached launch of an argv in a worktree, with a receipt.
   - `start` returns promptly; the child outlives the tool call; the receipt records the PID, the process creation time, an argv digest, the worktree, `HEAD`, the start time and the run id read from the attempt's pointer.
   - `status` answers `RUNNING`, `EXITED` or `UNKNOWN` from the receipt and the operating system, comparing the observed process creation time with the recorded one, so a reused PID is not mistaken for the child.
   - `wait` is bounded and reports the recorded exit code; a timeout is reported as recovery required and kills nothing.
   - `reconcile` reports the exit state, whether the event stream grew after the last recorded event, and any stream-error label with its evidence line. A label is a candidate for the orchestrator, never quota evidence.
   - It never relaunches, schedules or claims.
3. Tests for both, with a dummy `python -c` child and zero model calls.

## Verification and gates

1. Re-pin repository, worktree, branch, `HEAD` and dirty state; post the descriptive claim on #806 before the first lane (governance-bootstrap exception; the canonical claim route waits on A-Wiki #102; no `COLLAB.md` row).
2. Failing test first for each behaviour. `PYTHONPATH=src python -m pytest tests/test_lane_preflight.py -q` and `PYTHONPATH=src python -m pytest tests/test_lane_launch.py -q` green on macOS, with three consecutive runs for the process tests; exact-head CI on hosted Windows and Linux.
3. Freeze each script at an exact commit; independent read-only review bound to that commit; exact-head CI; the GPT integrator or owner merges. No self-merge.

## Checkpoint

- 2026-12-08: issue #806 and this work order created (governance bootstrap). Reuse gate passed as WRAP and REUSE without overlap. Replay safety: bootstrap only; do not recreate the issue, the branch or the worktree. Next safe action: post the descriptive claim, then dispatch the preflight lane.
- 2026-12-08: descriptive claim 7517119905 posted on #806 before the first lane. Lane IMPL-01 (one session, five segments plus two one-line repairs) wrote `scripts/lane_preflight.py` and `tests/test_lane_preflight.py` in commits `b9e15d3`, `824ad9f`, `4235157` and `d3ed200`. The script is a port of the orchestrator helper that ran before every lane of the last two goals; its standard output was compared with the helper's on a real packet and was identical.
- 2026-12-08: rules the independent reviews added to deliverable 1, each fail-closed: a permission key the preflight does not cover must deny; a manifest key must be a normalised relative file path without glob characters, and a directory is refused; an untracked path under `runs/` is accepted only when git ignores it and neither it nor a parent is a link out of the work tree; git is called without stdin, with a timeout, and without caller variables that could redirect it; a path followed by punctuation or a URL in the objective is not taken for a path; existence is decided by the literal name, because Windows strips a trailing period.
- 2026-12-08 independent review of deliverable 1 (a read-only session bound to each frozen commit; the same reviewer resumed on each delta): `b9e15d3` PASS WITH SHOULD-FIX (0 blocking, 5 should-fix, 9 notes); `824ad9f` PASS (0 blocking, 0 should-fix, 11 notes); `4235157` FAIL (1 blocking: an existence guard that behaves differently on Windows); `d3ed200` **PASS** (0 blocking, 0 should-fix, 2 notes). Notes left open, both docstring-level and recorded for the integrator: the literal-name check is case-sensitive on macOS and Windows; the Windows-only junction test must keep its target under the test's temporary directory, which it does. Lane evidence: `runs/WO-P1-806/IMPL-01/` and `runs/WO-P1-806/REVIEW-01/` on the executor machine.
- 2026-12-08 verification of deliverable 1: `tests/test_lane_preflight.py` 32 passed and 2 skipped on macOS (both skips are Windows-only tests); 65 passed with the identity suite; no line over 100 characters; `git diff --check` clean; the script prints `PREFLIGHT PASS` on real packets in clean work trees and was used to preflight its own review packets. The Windows and Linux runs exist only in the exact-head CI of PR #807.
- Next safe action: push, exact-head CI for deliverable 1, `MERGE_READY` for deliverable 1 on #806; then lane IMPL-02 for `scripts/lane_launch.py`.
