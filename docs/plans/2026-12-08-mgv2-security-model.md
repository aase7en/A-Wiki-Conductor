# Master Goal V2 unified design — security model

Status: PROPOSED / NON-BINDING

Nothing in this document is implemented, moved or decided until the owner decides O-REPO and the GPT integrator completes an architecture review; no Phase 5 or Phase 6 mutation starts before both.

This model states, area by area, what enforces a security property today, where the gap is and which control is proposed; it changes no existing rule and is a review instrument for the GPT integrator (deliverable "Security model", plan-phase4-excerpt.md).

Companion documents: [architecture record](2026-12-08-mgv2-unified-design-architecture-record.md), [repository evaluation](2026-12-08-mgv2-repository-evaluation.md), [migration contracts](2026-12-08-mgv2-migration-contracts.md).

How to read: a source is named in parentheses. "Read in full" marks one of the seven modules this lane read (`command_gateway.py`, `provider_policy.py`, `provider_service_authorization.py`, `web_api_auth.py`, `awiki_secret_writer.py`, `update_checker.py`, `dex_admission.py`); everything else relies on the one-line descriptions in research-facts.md. "Requirements addendum" means `docs/plans/2026-11-17-sundayfamily-ai-edge-production-requirements.md`. The origin and state at this head of every input file cited here are given in the source key of the [architecture record](2026-12-08-mgv2-unified-design-architecture-record.md): `v2-roadmap-section15.md` is section 15 as proposed in PR #799, which is open and not merged at this head, so statements cited to it rest on a proposed section; `pr754-rust-ui-feasibility.md` is the body of PR #754, parked, proposal only.

## 1. Scope and non-goals

- Scope: the areas the plan and the work order name (plan-phase4-excerpt.md; docs/work-orders/WO-P1-803-unified-design.md, Deliverable table). Both list twelve; least privilege is treated here as the opening principle (§3) and the other eleven follow as areas (§4 to §14).
- Non-goal: this model changes no existing rule (docs/work-orders/WO-P1-803-unified-design.md, gate 2) and retires nothing, including the Tk application, which remains the accepted current shell (PROJECT-PLAN.md §27).
- Non-goal: it is not an accepted threat model; the requirements addendum records an R3 threat model for a browser companion as still pending (requirements addendum §10.4).
- Non-goal: it grants no claim, scope, merge, release, repository, visibility or acceptance authority; the work order forbids any repository, visibility or release decision and leaves merging to the GPT integrator and owner (docs/work-orders/WO-P1-803-unified-design.md, Authority and scope).
- "Today" cites the module that implements the property or states that no implementing module was found in research-facts.md; "Gap" and "Proposed control" are proposals.
- Conditions are stated, not dated statuses.

## 2. Trust boundaries

| Boundary | What crosses | Existing enforcement (source) | Open point (Proposed) |
|---|---|---|---|
| Agent ↔ device | Bounded operator commands, job creation, native execution requests | Command Gateway: typed ADMIT or DENY, intent derived from the action class, observed identity, scope coverage, dedupe and fence (`command_gateway.py`, read in full); lease-bound launch-time guard (`pre_dispatch_guard.py`, research-facts.md) | Which agent identities may hold a lease at all |
| Agent ↔ provider | Prompts, task data, credential references | Privacy classes and egress boundaries fail closed; SECRET or secret-access tasks are denied any external route (`provider_policy.py`, read in full); service authorization with stale-evidence denial (`provider_service_authorization.py`, read in full); immutable execution authority (`provider_execution_authority.py`, research-facts.md) | The credential resolution path at call time is not in the read set |
| Conductor ↔ A-Wiki | Claims, work-order conventions, skills and model intelligence, secret references | Read-only claim adapter: "a satisfied claim is not runtime mutation authority" (`awiki_claim_reader.py`, research-facts.md); secrets resolved through the private Drive contract (`awiki_environment_resolver.py`, research-facts.md); bounded writer with a key allowlist (`awiki_secret_writer.py`, read in full); no copied second SSOT (requirements addendum §1) | None raised by this lane |
| Conductor ↔ SRM | Admission, dispatch, collection evidence, receipt | DEX wire "admission → dispatch → collect → receipt wiring" (`dex_wire.py`, research-facts.md); idempotent admission bound to claim generation, denials frozen (`dex_admission.py`, read in full); SRM owns physical supervision and immutable collection evidence only (PROJECT-PLAN.md §19) | None raised by this lane |
| User ↔ local API | Loopback HTTP requests from the operator | Exact Host and Origin on loopback, constant-time bearer comparison, duplicate Host, Origin or Authorization headers rejected, WebSockets closed, connection cap, method allow-list per path prefix, `Cache-Control: no-store` (`web_api_auth.py`, read in full) | How the bearer token reaches the browser is not in the read set |

## 3. Least privilege (opening principle)

| Part | Statement |
|---|---|
| Today | The Command Gateway admits read-only actions with a digest only; mutate-class actions also need an active lease covering every requested path, an observed worktree identity equal to the request, a safe dedupe decision and a fence held there; a caller's label cannot change an action's authority class (`command_gateway.py`, read in full). The web boundary allows methods per path prefix (`web_api_auth.py`, read in full). The secret writer accepts an explicit allowlist of at most 64 keys and one target file, and never creates a missing target (`awiki_secret_writer.py`, read in full). The installer requirement states "Least privilege by default" (requirements addendum §6 item 2). |
| Gap | No inventory of what each process may read, write or spawn is named in research-facts.md; scope approval for installer privileges is a requirement without a named module (requirements addendum §7); the orchestrator permission profile is an open owner decision (O8, v2-roadmap-section15.md §15.9). |
| Proposed control | Proposed: a privilege inventory per component (files, network, processes, secrets) that the Command Gateway and the launch-time guard check, with a typed deny when a request exceeds it. |

## 4. Agent and device authorization

| Part | Statement |
|---|---|
| Today | Admission requires a live claim view whose reference and generation match the binding; denials are typed and frozen (`dex_admission.py`, read in full). Provider service authorization has three states, requires an evidence digest for AUTHORIZED and denies stale terms, generation or evidence (`provider_service_authorization.py`, read in full). Physical identity and binding digest helpers exist (`dex_identity.py`, research-facts.md). A Device Agent is named for preflight, doctor, enrollment and autostart, with no second device bootstrap identity system (requirements addendum §8). Actual-iPhone authentication is not proven, and transport and device-trust approvals are separate owner decisions (v2-roadmap-section15.md §15.5 T25, §15.7). |
| Gap | No device-identity or device-trust module is found in research-facts.md; the authenticated remote operator mode is last in the web dependency order (PROJECT-PLAN.md §27, SF-WEB-7); agent identity and device binding are not stated in one place. |
| Proposed control | Proposed: a device enrollment record bound to the existing lease and claim authorities, reusing the named Device Agent and no new identity system (requirements addendum §8). |

## 5. Workspace isolation

| Part | Statement |
|---|---|
| Today | Requested scope must be covered by the lease scope, with traversal and absolute paths rejected, and identity drift is denied (`command_gateway.py`, read in full). The lease module carries local hotspot mutation fencing and the worktree lifecycle module is a pure fail-closed classifier (requirements addendum §10.5). A lease-bound launch-time guard, runtime ownership and collision classification, and project-confined native execution exist (`pre_dispatch_guard.py`, `runtime_safety.py`, `native_execution.py`, research-facts.md). A separate process and home per Serena-backed worker with project pinning is validated (PROJECT-PLAN.md §3). |
| Gap | No module in research-facts.md shows operating-system-level confinement of an agent process; wrong-folder rejection is not proven (T10, v2-roadmap-section15.md §15.5). |
| Proposed control | Proposed: a confinement test per workspace kind (worktree, connector instance) that produces typed rejection evidence and reuses the gateway's scope vocabulary. |

## 6. Keychain

| Part | Statement |
|---|---|
| Today | Secrets are resolved through the private A-Wiki Drive contract (`awiki_environment_resolver.py`, research-facts.md) and, among the modules this lane read, written only by the bounded writer, with atomic replace, read-back verification and proven rollback; raw values never appear in that writer's results or errors (`awiki_secret_writer.py`, read in full). At rest a secret is a plain `KEY=value` line in `secrets/global.env` under the private Drive root (awiki_secret_writer.py); tunnel IDs are kept in a markdown file in the private layer AGENTS.md names (AGENTS.md, Important/secret files). Whether that layer is encrypted at rest is not in the read set. Provider configuration in SQLite is non-secret (`provider_config_store.py`, research-facts.md). Keys never appear in logs or UI and never in source-controlled configuration (PROJECT-PLAN.md §12). |
| Gap | The requirement says secrets remain in approved encrypted or OS-backed storage (requirements addendum §3); no OS keychain module is found in research-facts.md, and whether the private layer is encrypted is not in the read set. |
| Proposed control | Proposed: an OS-backed credential store behind the same resolver contract, so no caller changes; the encryption state of the private layer was not verified in this lane and is listed as an open point for the architecture review. |

## 7. TLS

| Part | Statement |
|---|---|
| Today | The update checker calls an `https://` releases endpoint with the standard library and an 8-second timeout (`update_checker.py`, read in full). The local API boundary accepts an absent Origin or an `http://` origin on the configured host, `127.0.0.1` unless configured otherwise (`web_api_auth.py`, read in full). Tunnel references are described as secret-safe (`tunnel_boundaries.py`, research-facts.md); the tunnel transport's encryption is not described in the read set. |
| Gap | No TLS termination, certificate or pinning module is found in research-facts.md; the remote operator mode (SF-WEB-7) has no transport decision recorded (PROJECT-PLAN.md §27 names SF-WEB-7; v2-roadmap-section15.md §15.7 records the transport approval as a separate owner decision); the installer verification matrix requires network and TLS failure tests (requirements addendum §6). |
| Proposed control | Proposed: a TLS profile decision for any non-loopback surface; plain HTTP stays limited to loopback until then. |

## 8. Audit log

| Part | Statement |
|---|---|
| Today | Lifecycle and control events are stored as append-only, payload-free references (`control_events.py`, research-facts.md) and lifecycle checkpoints in an append-only SQLite journal (`lifecycle_journal.py`, research-facts.md). Admission decisions, including denials, are journaled in the existing execution store when the issuer is journal-backed (the production composition per the module docstring); the default issuer keeps decisions in memory (`dex_admission.py`, read in full). Gateway admissions carry an evidence digest over every bound field (`command_gateway.py`, read in full). Privacy-preserving origin references and safe log read models exist (`origin_provenance.py`, `settings_activity_projection.py`, research-facts.md). |
| Gap | No single cross-authority audit trail or retention rule is found in research-facts.md; the exact-action approval inbox is not accepted (WP-K, v2-roadmap-section15.md §15.2). |
| Proposed control | Proposed: one append-only audit event vocabulary that references existing records by digest and stays payload-free. |

## 9. Signed releases and updates

| Part | Statement |
|---|---|
| Today | The update checker only reads the latest release metadata, compares version numbers and returns the release page address; it downloads nothing and verifies no hash or signature (`update_checker.py`, read in full). The requirements ask for pinned, signed and verified artifacts and signed updates (requirements addendum §6, items 2 and 6). Post-main and release verification is not proven (T32) and release needs explicit permission (O3) (v2-roadmap-section15.md §15.5, §15.9). The build and installer scripts are outside this lane's read set. |
| Gap | No signature-verification module is found in research-facts.md. |
| Proposed control | Proposed: a signed release manifest verified before any install or update; a newer-version result never triggers a download by itself. |

## 10. Dependency verification

| Part | Statement |
|---|---|
| Today | Python: dependencies are declared as version ranges (pyproject.toml), the repository contract records no lockfile (AGENTS.md, Repo map & developer commands), and CI pins the interpreter version and installs the package with its test extra by version range, with no lockfile or hashes, using `pip install -e .[test]`; the Windows `test` job then installs one exactly pinned build tool without a hash (`pyinstaller==6.22.2`) and builds the Windows executables from the set resolved by range (`.github/workflows/ci.yml`); the build scripts themselves are outside this lane's read set. Web: dependencies are declared as ranges (web/sunday-family/package.json) and pinned by a tracked lockfile with a resolved address and an integrity hash for each of its 204 `node_modules` entries (web/sunday-family/package-lock.json, lockfile version 3); the CI `web` job installs from that lockfile with `npm --prefix web/sunday-family ci` before the frontend tests and build (`.github/workflows/ci.yml`). One semantic provider is pinned to a single model version (requirements addendum §10.5). The HTTP baseline is planned to receive a dependency and provenance review (PROJECT-PLAN.md §27); a planning statement, not a control in force. PR #754 (parked; proposal only) names one tool-specific review step, for `npx impeccable install`, inside a protocol marked not yet run; it is not a rule in force (pr754-rust-ui-feasibility.md). Vendoring in A-Wiki is an open owner decision (O13, v2-roadmap-section15.md §15.9). |
| Gap | Python: no lockfile (AGENTS.md, Repo map & developer commands) and no hash-checking install step (`.github/workflows/ci.yml`). Web: the lockfile is in place and the CI `web` job, besides checkout and the Node setup, runs only install, test and build, with no provenance review step (`.github/workflows/ci.yml`). No dependency-verification module is found in research-facts.md for the Python set. |
| Proposed control | Proposed: for Python, a locked and hashed dependency set, matching what the web lockfile already gives the web build; a provenance review recorded for each new dependency in either set. |

## 11. Skill provenance

| Part | Statement |
|---|---|
| Today | A canonical skill shortlist hint projection exists (`skill_shortlist_projection.py`, research-facts.md), as does a read-only freshness projection over A-Wiki model-intelligence artifacts (`model_artifact_freshness_projection.py`, research-facts.md). A-Wiki is the source of skills and canonical skill and model intelligence, with no copied second SSOT (requirements addendum §1). A skills audit and per-platform skill enablement are reference points the plan names from Hermes; they were not inspected (plan-phase4-excerpt.md). |
| Gap | No module in research-facts.md records where a skill came from or verifies it before use. |
| Proposed control | Proposed: a provenance record per skill (source repository, revision, digest) carried by the shortlist projection; an unproven skill is shown as unproven; whether it may be used is decided by the existing admission path, not by this model. |

## 12. Backup and rollback

| Part | Statement |
|---|---|
| Today | Connector-instance deletion takes a zip backup (`instance_delete.py`, research-facts.md). Resume planning from durable checkpoints and recovery reconciliation exist (`lifecycle_recovery.py`, `recovery_reconciliation.py`, research-facts.md). The secret writer proves a rollback by byte and mode comparison or reports RECOVERY_REQUIRED (`awiki_secret_writer.py`, read in full). The requirements ask for a snapshot before upgrade, a tested rollback without loss of user data, and an uninstall that never silently destroys user data (requirements addendum §6 item 6). |
| Gap | No user-data or work-order backup module is found in research-facts.md beyond connector-instance deletion; process and OS restart shows substrate recovery only (T21, v2-roadmap-section15.md §15.5). |
| Proposed control | Proposed: a pre-upgrade snapshot with a restore test, offered as a new release gate for the GPT integrator and owner (O3) to accept or reject. |

## 13. Data migration

| Part | Statement |
|---|---|
| Today | Several SQLite persistence modules exist (`execution_store.py`, `job_store.py`, `graph/store.py`, `persistence.py`, `provider_config_store.py`, research-facts.md), and `serena_config_store.py` is listed with durable non-secret metadata but no storage type stated in research-facts.md; their schema-migration approach was not read in this lane. A compatible migration is an installer responsibility (requirements addendum §6 item 6); discovery work must not migrate data (pr754-rust-ui-feasibility.md). |
| Gap | Could not verify: no migration module or versioned schema policy is visible in research-facts.md. |
| Proposed control | Proposed: versioned, forward-only migrations preceded by a snapshot; a migration carried out under Phase 5 or Phase 6 passes the gate named in the status line. |

## 14. Public / private separation

| Part | Statement |
|---|---|
| Today | A-Wiki and A-Wiki-Conductor are public; SRM, the extension and other repositories are private; no private code, data, local paths, credentials or hospital information enters a public repo (D12, plan-phase4-excerpt.md). The provider policy carries the privacy classes PUBLIC, INTERNAL, SENSITIVE and SECRET (`provider_policy.py`, read in full). Privacy-preserving origin references and a secret-free inspector contract exist (`origin_provenance.py`, `inspector_projection.py`, research-facts.md). Secret redaction is not proven (T28, v2-roadmap-section15.md §15.5). |
| Gap | No automated check that a public commit carries no private path or credential is found in research-facts.md. |
| Proposed control | Proposed: a redaction check before publish and a CI check for private paths and credentials; private content stays in private repositories (D12, plan-phase4-excerpt.md). |

## 15. Open security decisions for the integrator

Listed, not decided. Each item is a question for the GPT architecture review or the owner.

- Transport and TLS profile for any non-loopback surface, including the authenticated remote operator mode (PROJECT-PLAN.md §27; T25 in v2-roadmap-section15.md §15.5).
- The device-trust model and how a device binds to leases and claims: transport approval and device-trust approval stay separate owner decisions (v2-roadmap-section15.md §15.7); O7 and O8 are separately open (v2-roadmap-section15.md §15.9).
- The signature scheme and release channel for signed artifacts and updates (O3, v2-roadmap-section15.md §15.9; requirements addendum §6).
- Whether the private secret layer is encrypted, and whether an OS-backed store is required (requirements addendum §3).
- Retention and tamper-evidence of one cross-authority audit trail.
- Whether Python dependencies are locked by a lockfile or by another hashed pin, to match the web lockfile, and a provenance review for both dependency sets, including vendoring in A-Wiki (O13, v2-roadmap-section15.md §15.9).
- Whether operating-system-level workspace confinement is required, or the gateway's scope rules suffice (`command_gateway.py`, read in full).
- An observation to reconcile: research-facts.md describes `web_api.py` as a "headless read-only ASGI view", while the boundary admits POST and DELETE under the workers and connectors prefixes and PATCH under the connectors prefix (`web_api_auth.py`, read in full); the accepted scope of those write paths is not in the read set.
- How the loopback bearer token reaches the browser (`web_api_auth.py` was read in full; token issuance was not).
- Which of these, if any, become R3 work; R3 needs GPT integrator framing before implementation and final GPT acceptance (PROJECT-PLAN.md, primary delivery operating model).
