# WO-P1-801 — P0 Master Goal V2 Core Runtime Performance Baseline

Identity schema: GITHUB_ISSUE_V1
Issue: #801
Status: IMPLEMENTED / VERIFIED / MERGE_READY — PR #802; automated-review findings repaired; the GPT integrator/owner merges
Risk: R1 tooling + measurement (new script and test only); no change under src/a_conductor; no runtime, provider, security or acceptance-authority change
Topology: CONTROL_PLANE_ONLY

## Authority and scope

Parent #790 (Master Goal V2 roadmap amendment) and operator checkpoint #771. Phase 0 / WP-0.2 of the Master Goal V2 integrated roadmap (Kilo plan `1796654081553-master-goal-v2-p0-p6-execution-plan`): a measurement-only baseline so later phases state targets from evidence. Executor: Kilo Native Goal, `cointh-glm/glm-5.4`, agent `code`, variant `max`. This lane ends at `MERGE_READY`; the GPT integrator/owner merges (no self-merge).

- Authority and execution repository: aase7en/A-Wiki-Conductor.
- Base: `origin/main@8f5e3a8daf27987ec3d45de6f13737ba6c349925`; branch `feat/wo-p1-801-core-perf-baseline`.
- Isolated full-history Mac worktree `AWC-wo801-perf-baseline` beside the canonical checkout (not shallow, clean at bootstrap).
- Allowed scope — exact paths: ADD `scripts/bench_core_baseline.py`; ADD `tests/test_bench_core_baseline.py`.
- Forbidden: `src/a_conductor/`, `web/`, runtime or provider configuration, `AGENTS.md`, `COLLAB.md`, `CURRENT-WORK.md`, `handoff.md`, any A-Wiki path.
- Result/evidence destination: #801, this WO, and the ignored `runs/WO-P1-801/` surface.

## Method (binding; amended 2026-12-07 before implementation)

**Constraint found at bootstrap.** `/api/v1/snapshot` and `/api/v1/monitor/snapshot` sit behind the SF-WEB-1 exact-loopback bearer boundary (`src/a_conductor/web_api_auth.py`). The bearer token is generated in-process when the feed starts and is never handed to another process by design. A loopback probe of a freshly launched `a_conductor.web_api` returned `401 MONITOR_FORBIDDEN` (gate `TOKEN`). An external benchmark client therefore cannot call these endpoints, and adding any token handoff would change a deliberate security boundary, which this work order forbids.

1. **Hosted instance.** The benchmark process builds the application exactly as `a_conductor.web_api.main` wires it — `create_app(database_provider(<temp file>), WebApiConfig(port=…))` on a bound loopback socket with uvicorn in a background thread — and reads the token in-process through `app.state.feed.token`, the same pattern as `tests/test_web_api.py` and the desktop shell. The token never leaves the process and is never written to any output.
2. **Startup time.** From the `create_app` call to the first successful authenticated `/api/v1/snapshot` response.
3. **Memory and CPU.** Sample this hosting process with the standard library plus `ps` at idle and under a fixed request workload (fixed request count and concurrency, stated in the script). Record the harness-only RSS before the application is created, so the application's share is the difference. Record `unavailable` where a platform cannot sample.
4. **Latency.** P50 and P95 of `/api/v1/snapshot` and `/api/v1/monitor/snapshot` over real loopback HTTP under that workload.
5. **Cold start of the real entry point (secondary).** Launch `python -m a_conductor.web_api web --database <temp file> --port <free>` as a subprocess and record the time to its first HTTP response and that process's idle RSS. This needs no token and gives the true separate-process numbers.
6. Write JSON to `runs/WO-P1-801/baseline/<timestamp>-<commit>/` with machine context, commit, sample counts and the method parameters.
7. Throughput metrics come from existing `runs/` records and issue threads (plan section 9.2); they are not measured here.

**Amendment 2026-12-08, after the automated review of PR #802 (binding from schema 2).** Three measurement defects are corrected: the cold-start idle window samples the launched process by its own PID; load samples are taken only while the request workload is running, with the count actually taken, the count requested and a `LOAD_SAMPLES_INSUFFICIENT` marker reported instead of filling the window with idle samples; the hosted application must resolve from this checkout's `src`, or the script stops with `MeasuredSourceError`. The request workload stays fixed per run (request count and concurrency stated in the script and recorded in the result). Because the default workload of 200 requests per endpoint ends after about 0.1 s on the reference machine, too short for the 20 × 0.05 s load window, the baseline of record uses `--requests 4000` with the other parameters at their defaults; a run whose workload is too short says so through the marker.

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
- 2026-12-08 automated review of PR #802: four findings. The token-rotation test was made race-free at `6ed9cb64`. The other three (cold-start idle sampled the harness process; idle samples appended to `memory.load` after the workload; hosted application possibly imported from an installed copy) are repaired in `e381f20`; four notes of the independent review are folded in at `4bad6c7` without changing measurement code. Class stays R1: only `scripts/bench_core_baseline.py` and `tests/test_bench_core_baseline.py` changed against `origin/main`.
- 2026-12-08 independent review (a fresh read-only session per frozen commit): `e381f20` PASS (0 blocking, 0 should-fix, 5 notes); `4bad6c7` PASS (0 blocking, 0 should-fix, 3 notes). The notes left open are wording only and are recorded for the integrator: the measured-checkout rejection message names one of its three possible causes; the docstring's sentence on the first load sample and on `ps` CPU figures is not carried into the result JSON; the rejection test matches fixed words.
- 2026-12-08 verification: `tests/test_bench_core_baseline.py` 34 passed + 1 opt-in skipped on three consecutive runs, 35 passed with the live test against the real hosted application; `git diff --check` clean; no line over 100 characters.
- 2026-12-08 baseline of record (schema 2): five runs at `4bad6c7` with `--requests 4000`, each launched alone, 20 of 20 load samples and zero request errors in every run. Within a 10 % spread: startup, both P50 latencies, the monitor P95, the application RSS delta, idle and load RSS P50, load CPU P50 and P95, cold start and cold-start idle RSS P50. Outside 10 % across the five runs: `/api/v1/snapshot` P95 (1.38–1.57 ms) and idle CPU P50 (4.1–5.9 %, a `ps` figure quantised to 0.1); both are reported as ranges. The schema 1 figures for `cold_start.idle` and `memory.load` posted earlier on #801 are withdrawn: they measured the harness process and post-workload idle samples.
- Next safe action: push this checkpoint, record the exact-head CI run on #801, then the GPT integrator/owner merges.
