# WO-P1-803 — P0 Master Goal V2 Unified Design Documents

Identity schema: GITHUB_ISSUE_V1
Issue: #803
Status: BOOTSTRAP_COMPLETE / CLAIMED_UNDER_BOOTSTRAP_EXCEPTION — no document drafted yet
Risk: R0 planning documentation; no product, source, runtime, security or repository change; nothing decided — O-REPO and a GPT architecture review gate any later implementation
Topology: CONTROL_PLANE_ONLY

## Authority and scope

Parent #790 (Master Goal V2 roadmap amendment) and operator checkpoint #771. Phase 4 of the Master Goal V2 integrated roadmap (Kilo plan `1796654081553-master-goal-v2-p0-p6-execution-plan`): the unified design documents that later Rust, packaging or repository work must be checked against. Executor: Kilo Native Goal, `cointh-glm/glm-5.4`, agent `code`, variant `max`. This lane ends at `MERGE_READY`; the GPT integrator/owner merges (no self-merge).

- Authority and execution repository: aase7en/A-Wiki-Conductor.
- Base: `origin/main@8f5e3a8daf27987ec3d45de6f13737ba6c349925`; branch `docs/wo-p1-803-unified-design`.
- Isolated full-history Mac worktree: `/Volumes/MAC_WORK/DevWorkspace/Github/AWC-wo803-unified-design` (not shallow, clean at bootstrap).
- Allowed scope — exact paths, all new: `docs/plans/2026-12-08-mgv2-unified-design-architecture-record.md`, `docs/plans/2026-12-08-mgv2-repository-evaluation.md`, `docs/plans/2026-12-08-mgv2-security-model.md`, `docs/plans/2026-12-08-mgv2-migration-contracts.md`.
- Forbidden: `src/a_conductor/`, `web/`, `tests/`, `scripts/`, every existing document, `AGENTS.md`, `COLLAB.md`, `CURRENT-WORK.md`, `handoff.md`, any A-Wiki path, any repository, visibility or release decision.
- Result/evidence destination: #803, this WO, and the ignored `runs/WO-P1-803/` surface.

## Deliverable (binding, from the plan's Phase 4 table)

| Document | Content |
|---|---|
| Architecture record | Modular-monolith boundaries; proposed modules `sunday-core`, `-conductor`, `-memory`, `-skills`, `-execution`, `-mcp`, `-security`, `-network`, `-providers`, `-telemetry`, `-cli` mapped onto existing modules; single authorities (Command Gateway, work order / claim, provider admission); typed contracts (`schemas/`, DEX wire); local-first SQLite; headless core with an optional Tauri / React shell; no second scheduler |
| Repository evaluation | A reuse the MV3 extension · B evolve A-Wiki-Conductor · C new private monorepo; criteria: history preservation, migration complexity, security and public / private split, CI, maintainability, backward compatibility; one recommendation for O-REPO |
| Security model | Least privilege, agent and device authorization, workspace isolation, keychain, TLS, audit log, signed releases and updates, dependency verification, skill provenance, backup and rollback, data migration, public / private separation |
| Migration contracts | Strangler-Fig gates per component, feature-parity matrix, compatibility adapter options (PyO3 in process with Python fallback / sidecar binary / cdylib + ctypes), cutover and rollback |

Reuse PR #754 as the starting point for the Rust question and the Hermes Agent reference for installation, extensibility, memory, skills and CLI usability only; its `curl | sh` installer pattern is not adopted. Read-only research only; nothing is mutated.

## Verification and gates

1. Every document opens with `Status: PROPOSED / NON-BINDING` and names the gate: owner O-REPO plus a GPT architecture review before any Phase 5 or Phase 6 mutation.
2. Every factual statement cites its source (path, issue or PR); unsourced content is labelled a proposal. The evaluation recommends and does not decide. The security model changes no existing rule.
3. `PYTHONPATH=src python3 -m pytest tests/test_work_order_identity.py -q`; UTF-8, trailing newline, intra-repository links resolve, `git diff --check`.
4. Freeze → push → PR → exact-head CI run ID on #803 → `MERGE_READY`. Class R0: an independent read-only review is run because the content is architecture- and security-sensitive, even though R0 does not require one.

## Checkpoint

- 2026-12-07 bootstrap: re-pin clean (GitHub `main` = `8f5e3a8`); worktree created from the pinned base; identity, UTF-8 and diff checks green on this commit.
- Research inputs gathered read-only by the orchestrator: a fact sheet (191 `src/a_conductor` modules with docstrings, sibling-repository facts, Hermes Agent reference layout at `0f459803…`), PR #754's feasibility note (`6cabf0c789fb`), roadmap section 15 from PR #799. The MV3 extension has no local checkout: option A rests on the plan's recorded fact and is cited as such.
- Claim route: the canonical durable claim waits on A-Wiki #102. This lane uses the governance-bootstrap exception (docs-only WO + claim comment on #803); the mutation gate is rerun before the lane starts.
- Collision: no open issue, branch or parked PR adds these paths. Parked PR #754 (foreign lane) is read, never edited.
- Replay safety: bootstrap commit only. Next safe action: dispatch the drafting lane in this worktree.
