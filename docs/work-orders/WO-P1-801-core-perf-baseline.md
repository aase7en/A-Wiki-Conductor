# WO-P1-801 — P0 Master Goal V2 Core Runtime Performance Baseline

Identity schema: GITHUB_ISSUE_V1
Issue: #801
Status: BOOTSTRAP_COMPLETE / CLAIMED_UNDER_BOOTSTRAP_EXCEPTION — no file added yet
Risk: R1 tooling + measurement (new script and test only); no change under src/a_conductor; no runtime, provider, security or acceptance-authority change
Topology: CONTROL_PLANE_ONLY

## Authority and scope

Parent #790 (Master Goal V2 roadmap amendment) and operator checkpoint #771. Phase 0 / WP-0.2 of the Master Goal V2 integrated roadmap (Kilo plan `1796654081553-master-goal-v2-p0-p6-execution-plan`): a measurement-only baseline so later phases state targets from evidence. Executor: Kilo Native Goal, `cointh-glm/glm-5.4`, agent `code`, variant `max`. This lane ends at `MERGE_READY`; the GPT integrator/owner merges (no self-merge).

- Authority and execution repository: aase7en/A-Wiki-Conductor.
- Base: `origin/main@8f5e3a8daf27987ec3d45de6f13737ba6c349925`; branch `feat/wo-p1-801-core-perf-baseline`.
- Isolated full-history Mac worktree: `/Volumes/MAC_WORK/DevWorkspace/Github/AWC-wo801-perf-baseline` (not shallow, clean at bootstrap).
- Allowed scope — exact paths: ADD `scripts/bench_core_baseline.py`; ADD `tests/test_bench_core_baseline.py`.
- Forbidden: `src/a_conductor/`, `web/`, runtime or provider configuration, `AGENTS.md`, `COLLAB.md`, `CURRENT-WORK.md`, `handoff.md`, any A-Wiki path.
- Result/evidence destination: #801, this WO, and the ignored `runs/WO-P1-801/` surface.

## Method (binding)

1. Launch `a_conductor.web_api` as a subprocess with a temporary database (`--database <temp file>`), a loopback host and a free port. Record startup time from process start to the first successful `/api/v1/snapshot` response.
2. Sample per-process RSS and CPU at idle and under a fixed request/tick workload (fixed request count and concurrency, stated in the script). Use the standard library plus `ps`; record `unavailable` where a platform cannot sample.
3. Record the P50 and P95 latency of `/api/v1/snapshot` and `/api/v1/monitor/snapshot` under that workload.
4. Write JSON to `runs/WO-P1-801/baseline/<timestamp>-<commit>/` with machine context, commit, sample counts and the method parameters.
5. Throughput metrics come from existing `runs/` records and issue threads (plan section 9.2); they are not measured here.

## Verification and gates

1. `PYTHONPATH=src python3 -m pytest tests/test_bench_core_baseline.py -q`: self-contained tests (`tmp_path`, `monkeypatch`); the live-server path is opt-in.
2. Acceptance: two baseline runs within a stated variance; method documented in the script header and the result JSON; results posted on #801 with no target claims; a regression check is added only if it is deterministic.
3. Freeze → push → PR → exact-head CI run ID on #801 → `MERGE_READY`. Class R1: no independent model review unless risk escalates.

## Checkpoint

- 2026-12-07 bootstrap: re-pin clean (GitHub `main` = `8f5e3a8`); worktree created from the pinned base; identity, UTF-8 and diff checks green on this commit.
- Reuse gate: no existing core-runtime baseline tool. Follows the existing `scripts/jev_shadow_benchmark.py` + `tests/test_jev_shadow_benchmark.py` pattern (classification NEW, same pattern). `psutil` is not a project dependency, so the script stays standard-library plus `ps`.
- Claim route: the canonical durable claim waits on A-Wiki #102. This lane uses the governance-bootstrap exception (docs-only WO + claim comment on #801); the mutation gate is rerun before the lane starts.
- Collision: no open issue, branch or parked PR adds these paths; WO-P1-752 (telemetry baseline) is disjoint.
- Replay safety: bootstrap commit only. Next safe action: dispatch the implementation lane in this worktree; the orchestrator runs the tests and the two baseline runs.
